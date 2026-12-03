"""Behaviour of the blueprint, one outage per test."""

from __future__ import annotations

from .conftest import Calls, Fleet

# The integration names a sensor after its device, but users may rename the
# entity ID to anything, for example after Home Assistant's own naming scheme.
RENAMED = "binary_sensor.kitchen_humidity_sensor_connectivity"
LEGACY = "binary_sensor.kitchen_plug_connection_state"
BRIDGE = "binary_sensor.zigbee2mqtt_bridge_connection_state"
OTHER = "binary_sensor.router_connectivity"


async def test_renamed_sensor_is_reported_offline(
    setup_blueprint, fleet: Fleet, calls: Calls
) -> None:
    await fleet.add_sensor(RENAMED, "Kitchen Humidity Sensor Connectivity")
    await setup_blueprint()

    await fleet.offline(RENAMED)
    await fleet.advance(20)

    assert calls.titles() == ["🔴 Kitchen Humidity Sensor Connectivity offline"]
    assert fleet.notified() == ["kitchen_humidity_sensor_connectivity"]


async def test_renamed_sensor_is_reported_back_online(
    setup_blueprint, fleet: Fleet, calls: Calls
) -> None:
    await fleet.add_sensor(RENAMED, "Kitchen Humidity Sensor Connectivity")
    await setup_blueprint()
    await fleet.offline(RENAMED)
    await fleet.advance(20)

    await fleet.online(RENAMED)

    assert calls.titles()[-1] == "🟢 Kitchen Humidity Sensor Connectivity online"
    assert fleet.notified() == []


async def test_legacy_entity_id_keeps_its_helper_key(
    setup_blueprint, fleet: Fleet, calls: Calls
) -> None:
    """Helpers written by earlier versions must still match after an upgrade."""
    await fleet.add_sensor(LEGACY, "Kitchen Plug")
    await setup_blueprint()

    await fleet.offline(LEGACY)
    await fleet.advance(20)

    assert calls.titles() == ["🔴 Kitchen Plug offline"]
    assert fleet.notified() == ["kitchen_plug"]


async def test_connection_state_sensor_from_elsewhere_is_still_monitored(
    setup_blueprint, fleet: Fleet, calls: Calls
) -> None:
    await fleet.add_sensor(BRIDGE, "Zigbee2MQTT Bridge", integration=False)
    await setup_blueprint()

    await fleet.offline(BRIDGE)
    await fleet.advance(20)

    assert calls.titles() == ["🔴 Zigbee2MQTT Bridge offline"]


async def test_unrelated_connectivity_sensor_is_ignored(
    setup_blueprint, fleet: Fleet, calls: Calls
) -> None:
    await fleet.add_sensor(OTHER, "Router", integration=False)
    await setup_blueprint()

    await fleet.offline(OTHER)
    await fleet.advance(20)

    assert calls.notify == []


async def test_excluded_sensor_is_not_reported(
    setup_blueprint, fleet: Fleet, calls: Calls
) -> None:
    await fleet.add_sensor(RENAMED, "Kitchen Humidity Sensor Connectivity")
    await setup_blueprint(exclude_entities=[RENAMED])

    await fleet.offline(RENAMED)
    await fleet.advance(20)

    assert calls.notify == []


async def test_short_outage_is_not_reported(
    setup_blueprint, fleet: Fleet, calls: Calls
) -> None:
    await fleet.add_sensor(RENAMED, "Kitchen Humidity Sensor Connectivity")
    await setup_blueprint()

    await fleet.offline(RENAMED)
    await fleet.advance(10)
    await fleet.online(RENAMED)
    await fleet.advance(20)

    assert calls.notify == []


async def test_title_names_area_and_device(
    setup_blueprint, fleet: Fleet, calls: Calls
) -> None:
    """Device names without the area must still say where the device is."""
    await fleet.add_sensor(
        RENAMED, "Connectivity", device="Humidity Sensor", area="Kitchen"
    )
    await setup_blueprint()

    await fleet.offline(RENAMED)
    await fleet.advance(20)
    await fleet.online(RENAMED)

    assert calls.titles() == [
        "🔴 Kitchen Humidity Sensor offline",
        "🟢 Kitchen Humidity Sensor online",
    ]
    assert calls.notify[0].data["message"] == (
        "Kitchen Humidity Sensor has been offline for 15 minutes."
    )


async def test_area_already_in_device_name_is_not_repeated(
    setup_blueprint, fleet: Fleet, calls: Calls
) -> None:
    await fleet.add_sensor(
        RENAMED, "Connectivity", device="Humidity Sensor (kitchen)", area="Kitchen"
    )
    await setup_blueprint()

    await fleet.offline(RENAMED)
    await fleet.advance(20)

    assert calls.titles() == ["🔴 Humidity Sensor (kitchen) offline"]


async def test_device_without_area_uses_the_device_name(
    setup_blueprint, fleet: Fleet, calls: Calls
) -> None:
    await fleet.add_sensor(RENAMED, "Connectivity", device="Humidity Sensor")
    await setup_blueprint()

    await fleet.offline(RENAMED)
    await fleet.advance(20)

    assert calls.titles() == ["🔴 Humidity Sensor offline"]
