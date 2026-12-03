"""Drive the blueprint through the real Home Assistant automation engine.

Connection sensors are plain states with entity registry entries, the tracking
helper is a real input_text and every notification is a recording mock, so a
test reads like an outage: set states, advance the clock, assert on the calls.
"""

from __future__ import annotations

import asyncio
import shutil
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import slugify

from .ha_testing import (
    MockConfigEntry,
    MockEntity,
    MockEntityPlatform,
    async_fire_time_changed,
    async_mock_service,
)

BLUEPRINT_PATH = (
    Path(__file__).resolve().parent.parent
    / "blueprints/automation/dabo53ck/mqtt-connection-state-monitor.yaml"
)
BLUEPRINT_RELATIVE = "dabo53ck/mqtt-connection-state-monitor.yaml"

INTEGRATION = "mqtt_connection_state"
HELPER = "input_text.notified"

REQUIRED_INPUTS = {
    "notified_helper": HELPER,
    "check_interval_minutes": "5",
    "offline_duration": {"hours": 0, "minutes": 15},
}


class Calls:
    """Everything the blueprint asked Home Assistant to do."""

    def __init__(self) -> None:
        self.notify: list[ServiceCall] = []
        self.persistent: list[ServiceCall] = []

    def titles(self) -> list[str]:
        return [call.data["title"] for call in self.notify]


class Fleet:
    """MQTT devices as the automation sees them."""

    def __init__(self, hass: HomeAssistant, freezer: Any) -> None:
        self.hass = hass
        self.freezer = freezer
        self._platform: MockEntityPlatform | None = None

    @staticmethod
    async def settle() -> None:
        """Let queued runs finish without waiting on the frozen clock."""
        for _ in range(200):
            await asyncio.sleep(0)

    def _integration_platform(self) -> MockEntityPlatform:
        """The integration's binary_sensor platform, loaded as Home Assistant would."""
        if self._platform is None:
            entry = MockConfigEntry(domain=INTEGRATION, title="MQTT devices")
            entry.add_to_hass(self.hass)
            self._platform = MockEntityPlatform(
                self.hass, domain="binary_sensor", platform_name=INTEGRATION
            )
            self._platform.config_entry = entry
        return self._platform

    async def add_sensor(
        self,
        entity_id: str,
        name: str,
        *,
        integration: bool = True,
        device: str | None = None,
        area: str | None = None,
    ) -> str:
        """Add a connectivity sensor that is online.

        With ``integration`` the sensor belongs to the MQTT Connection State
        integration, under whatever entity ID the user gave it. Without it the
        sensor comes from elsewhere (for example a Zigbee2MQTT bridge) and is
        only a state. ``device`` puts the sensor on a device of that name,
        ``area`` puts that device in an area.
        """
        if integration:
            platform = self._integration_platform()
            domain, object_id = entity_id.split(".", 1)
            # A registry entry with a renamed entity ID, as left by the user.
            er.async_get(self.hass).async_get_or_create(
                domain,
                INTEGRATION,
                object_id,
                config_entry=platform.config_entry,
                suggested_object_id=object_id,
            )
            # The integration pushes its states; polling would overwrite ours.
            await platform.async_add_entities(
                [MockEntity(unique_id=object_id, should_poll=False)]
            )
            assert self.hass.states.get(entity_id) is not None
            if device:
                area_id = (
                    ar.async_get(self.hass).async_get_or_create(area).id if area else None
                )
                dev = dr.async_get(self.hass).async_get_or_create(
                    config_entry_id=platform.config_entry.entry_id,
                    identifiers={(INTEGRATION, object_id)},
                    name=device,
                )
                dr.async_get(self.hass).async_update_device(dev.id, area_id=area_id)
                er.async_get(self.hass).async_update_entity(entity_id, device_id=dev.id)
        self.hass.states.async_set(
            entity_id, "on", {"device_class": "connectivity", "friendly_name": name}
        )
        return entity_id

    async def offline(self, entity_id: str) -> None:
        attributes = dict(self.hass.states.get(entity_id).attributes)
        self.hass.states.async_set(entity_id, "off", attributes)
        await self.settle()

    async def online(self, entity_id: str) -> None:
        """The sensor turns on and the integration announces it."""
        attributes = dict(self.hass.states.get(entity_id).attributes)
        self.hass.states.async_set(entity_id, "on", attributes)
        self.hass.bus.async_fire(
            "mqtt_connection_state_changed",
            {"entity_id": entity_id, "state": "online"},
        )
        await self.settle()

    async def advance(self, minutes: int) -> None:
        """Move the clock in one-minute steps so every check fires."""
        for _ in range(minutes):
            self.freezer.tick(timedelta(minutes=1))
            async_fire_time_changed(self.hass)
            await self.settle()

    def notified(self) -> list[str]:
        raw = self.hass.states.get(HELPER).state
        return [part for part in raw.split("|") if part]


def add_phone(hass: HomeAssistant, name: str) -> str:
    """Register a Companion App device and return its device id."""
    entry = MockConfigEntry(domain="mobile_app", title=name)
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={("mobile_app", slugify(name))},
        name=name,
    )
    return device.id


@pytest.fixture
def calls(hass: HomeAssistant) -> Calls:
    recorded = Calls()
    recorded.notify = async_mock_service(hass, "notify", "mobile_app_phone")
    recorded.persistent = async_mock_service(hass, "persistent_notification", "create")
    async_mock_service(hass, "persistent_notification", "dismiss")
    return recorded


@pytest.fixture
def fleet(hass: HomeAssistant, freezer: Any) -> Fleet:
    return Fleet(hass, freezer)


@pytest.fixture
async def setup_blueprint(hass: HomeAssistant, tmp_path: Path, freezer: Any, calls: Calls):
    """Install the blueprint and create one automation from it.

    The automation notifies one phone, ``phone``, whose notifications end up in
    ``calls.notify``. Add sensors before calling it. The automation is
    switched off afterwards so its time_pattern triggers do not outlive the test.
    """
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-09-19 12:00:30+00:00")

    async def _setup(**overrides: Any) -> None:
        target = tmp_path / "blueprints/automation" / BLUEPRINT_RELATIVE
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(BLUEPRINT_PATH, target)
        hass.config.config_dir = str(tmp_path)

        inputs = {
            **REQUIRED_INPUTS,
            "notification_devices": [add_phone(hass, "phone")],
            **overrides,
        }
        assert await async_setup_component(
            hass, "input_text", {"input_text": {"notified": {"max": 255}}}
        )
        assert await async_setup_component(
            hass,
            "automation",
            {
                "automation": {
                    "alias": "MQTT monitor",
                    "use_blueprint": {"path": BLUEPRINT_RELATIVE, "input": inputs},
                }
            },
        )
        await hass.async_block_till_done()

    yield _setup

    if hass.services.has_service("automation", "turn_off"):
        await hass.services.async_call(
            "automation", "turn_off", {"entity_id": "all"}, blocking=True
        )
        await hass.async_block_till_done()
