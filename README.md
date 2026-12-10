# MQTT Connection State Monitor

[![Release](https://img.shields.io/github/v/release/dabo53ck/mqtt-connection-state-monitor?label=release)](https://github.com/dabo53ck/mqtt-connection-state-monitor/releases)
[![Validate](https://github.com/dabo53ck/mqtt-connection-state-monitor/actions/workflows/validate.yml/badge.svg)](https://github.com/dabo53ck/mqtt-connection-state-monitor/actions/workflows/validate.yml)
[![Tests](https://github.com/dabo53ck/mqtt-connection-state-monitor/actions/workflows/tests.yml/badge.svg)](https://github.com/dabo53ck/mqtt-connection-state-monitor/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A Home Assistant blueprint that tells you when an MQTT device stays offline
longer than you allow, and again when it comes back. It watches the
connectivity sensors of the
[MQTT Connection State integration](https://github.com/studioIngrid/mqtt_connection_state),
ignores short drops and sends one notification per outage to your phones.

> [!NOTE]
> **Not affiliated** with or endorsed by the MQTT Connection State project.
>
> This blueprint was written with [Claude](https://claude.ai) (AI-assisted)
> and is reviewed and tested by the maintainer on a live Home Assistant instance.
> See [AI-DECLARATION.md](AI-DECLARATION.md) for details.

## Features

- **Delayed offline detection:** a device is reported only after it stayed
  offline longer than *Offline Duration*.
- **Every sensor of the integration:** connection sensors are found through the
  integration, whatever you renamed their entity IDs to.
- **Battery-device threshold:** an optional, longer threshold for
  battery-powered Zigbee devices, detected automatically.
- **Mass outage detection:** when a coordinator, bridge or hub fails, you get
  one aggregated alert instead of a flood, an optional one-time remediation
  action and a two-phase recovery report. Off by default.
- **One notification per outage:** each device is reported once per offline
  event, and again when it is back online.
- **Self-healing tracking list:** devices that recovered while their online
  event was missed (for example during a restart) are cleared on the next scan.
- **Companion App notifications:** several phones at once, separate iOS and
  Android options, optional timestamp and your own title and message templates.
- **Custom actions:** run scripts, webhooks or other notify services when a
  device goes offline or comes back.
- **Warnings:** a persistent notification when the tracking helper is full or
  a threshold is shorter than the check interval.
- **Exclusion list:** leave out sensors you do not want to hear about.

## Requirements

- Home Assistant **2026.3.0** or newer
- [MQTT Connection State integration](https://github.com/studioIngrid/mqtt_connection_state),
  installed through the Marketplace (HACS)
- One Input Text helper with a maximum length of **255** characters

## Installation

### One-click import

[![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fdabo53ck%2Fmqtt-connection-state-monitor%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdabo53ck%2Fmqtt-connection-state-monitor.yaml)

Needs the [My Home Assistant](https://my.home-assistant.io/) redirect, which is
on by default. Confirm with **Preview** → **Import**.

### Import via URL

**Settings → Automations & Scenes → Blueprints → Import Blueprint**, then paste:

```text
https://github.com/dabo53ck/mqtt-connection-state-monitor/blob/main/blueprints/automation/dabo53ck/mqtt-connection-state-monitor.yaml
```

Confirm with **Preview** → **Import**.

### Manual

1. Copy `blueprints/automation/dabo53ck/mqtt-connection-state-monitor.yaml` to
   `/config/blueprints/automation/dabo53ck/mqtt-connection-state-monitor.yaml`
2. **Settings → Automations & Scenes → Blueprints → ⋮ → Reload**

Up to v0.3.1 the blueprint lived at the root of this repository. If you
imported it from there, import it once more from the new URL; see the
[CHANGELOG](CHANGELOG.md).

## Setup

1. Create the tracking helper: **Settings → Devices & services → Helpers →
   Create helper → Text**. Give it a name (for example *MQTT notification
   tracker*) and set **Maximum length** to `255`. With a shorter limit the
   blueprint can track only a few devices.
2. **Settings → Automations & Scenes → Blueprints → MQTT Connection State
   Monitor → Create automation.**
3. Select the helper as *Notification Tracking Helper* and the phones under
   *Notification Devices*.
4. Set *Offline Duration* (default `3 h 0 min`) and, if you like, *Check
   Interval* (5, 10, 15 or 30 minutes, default 15).
5. Optional: *Battery Device Offline Duration*, *Mass Outage Detection*, iOS
   and Android options, excluded entities and custom actions.
6. Save the automation.

## Offline duration and battery devices

*Offline Duration* sets how long a monitored device must stay offline before
it is reported. Detection runs on the periodic scan set by *Check Interval*, so
a value shorter than one interval is treated as one interval, and a report can
come up to one interval after the threshold.

Every scan also heals the tracking helper. A device still listed as offline
but reporting online again (usually because its recovery event was missed
during a restart) is removed from the helper, so its next outage is reported
again. *Notify on Self-Healed Recovery* (on by default) decides whether that
also sends the normal online notification and runs *Online Actions*, or clears
the entry silently.

*Battery Device Offline Duration* is an optional, usually longer threshold for
battery-powered Zigbee devices, which check in far less often than mains
devices. When it is above zero, the blueprint looks for devices with a battery
entity (a battery-percentage `sensor` or a Low/OK `binary_sensor`) and notes
their device IDs and registry identifiers. A monitored connection sensor whose
device ID or identifier is in that set uses this threshold instead of the
normal one. Leave it at `0 h 0 min` and every device uses *Offline Duration*.

The integration registers its connection sensor on a different device than the
Zigbee2MQTT device that owns the battery entity, so the match uses the shared
Zigbee identifier (IEEE address) as well as the device ID. Device names are
never used: they are not unique in Home Assistant. Only monitored sensors are
checked, so other battery devices (phones, a UPS, a vacuum) are never affected.

## Which sensors are monitored

- Every `binary_sensor` of the MQTT Connection State integration, whatever its
  entity ID is.
- Every other `binary_sensor` whose entity ID ends in `connection_state` (for
  example a Zigbee2MQTT bridge sensor). Earlier versions matched only this
  suffix, and these sensors stay monitored.
- Minus everything under *Exclude Devices*.

The tracking helper stores each device under its entity ID without
`binary_sensor.` and without `_connection_state`, so entries written by earlier
versions keep matching.

## Mass outage detection

*Off by default.* When a Zigbee coordinator, MQTT bridge or hub fails, every
device behind it reports offline in the same scan. Without this feature each
one counts as its own outage: you get a flood of notifications, and beyond
about 10 to 15 devices the 255-character helper overflows and alerts repeat.

With *Enable Mass Outage Detection* on, a scan declares a mass outage when:

- at least *Trigger Count* monitored devices went offline, **or**
- at least *Trigger Fraction (%)* of all monitored devices went offline, **or**
- one of the *Bridge / Coordinator Entities* you listed has been `off` or
  `unavailable` for at least one *Check Interval*.

Set at least one of the three, otherwise the feature does nothing. Count and
fraction must hold for two scans in a row. A bridge that reconnects within the
*Check Interval* (a restart of Zigbee2MQTT, for example) is not an outage.

Only devices that went offline within about two *Check Intervals* of the outage
belong to it. A device that was already offline keeps its normal
per-device notification and is not listed as "did not recover".

While a mass outage is active:

- **one** aggregated notification is sent (*Mass Outage Notification Title*
  and *Message*), repeated every *Reminder Interval (hours)* while the
  infrastructure is down (`0` turns reminders off);
- per-device offline and online handling is paused, Companion App pushes and
  custom actions alike, so a burst of recovery events cannot flood you;
- *Mass Outage Actions* run **once**, *Action Delay* after detection and only
  if the outage is still going on, for example `button.press` on the
  coordinator's restart button;
- the helper holds one short marker, so the 255-character limit does not
  matter however many devices are down.

Recovery comes in two phases:

1. **Infrastructure recovered:** every listed bridge entity is `on` again, or
   at least 90 % of the mains-powered monitored devices are back (battery
   devices do not count here). One *Mass Recovery Notification* is sent and
   reminders stop.
2. **Not-recovered follow-ups:** mains devices still offline after twice the
   *Check Interval*, and battery devices still offline after *Battery Recovery
   Grace* (default `1 h`), each in one *Not-Recovered Follow-up* message.

*Maximum Outage Duration* (default `24 h`) closes the episode; anything still
offline after that falls back to normal per-device tracking.

Variables for the mass templates and *Mass Outage Actions*: `offline_count`,
`monitored_count`, `offline_fraction`, `affected_devices`, `outage_started`,
`outage_duration`, `trigger_reason` (`count`, `fraction` or `bridge`),
`bridge_entity`, `is_reminder`, `recovered_count`, `still_offline_count`,
`still_offline_devices`, `followup_kind` (`mains` or `battery`),
`notification_time`.

### Persistent-notification warnings

Two toggles under *Monitoring Options* (both on by default) raise a
persistent notification that clears itself:

- *Warn When Tracking Helper Is Full*: the 255-character limit was hit, the
  list is cut off and devices beyond it may be reported repeatedly. Clear the
  helper, split the automation or turn on mass outage detection.
- *Warn When Threshold Is Clamped*: *Offline Duration* or *Battery Device
  Offline Duration* is shorter than *Check Interval* and is treated as one
  interval.

## Companion App notifications

Notifications go to the **Home Assistant Companion App** on iOS and Android.

- **iOS:** interruption level for offline and online alerts, grouping under
  Group ID `mqtt_connection_state`, timestamp as subtitle.
- **Android:** high priority delivery, sticky notifications, a notification
  channel with its own sound and importance, timestamp as subject.

*Include Timestamp in Notifications* (on by default) adds the send time with
seconds, in the 24-hour (`14:23:15`, default) or 12-hour (`02:23:15 PM`)
*Timestamp Format*. Title and message stay as they are.

Default wording:

- Offline: title `🔴 {{ display_name }} offline`, message
  `{{ display_name }} has been offline for {duration} minutes.`
- Online: title `🟢 {{ display_name }} online`, message
  `{{ display_name }} is back online.`

`display_name` is the area followed by the device name, for example
*Kitchen Humidity Sensor*. If the device name already contains the area, or
the device has no area, it is the device name alone; a sensor without a device
uses its entity name. With Home Assistant's area and device naming (2026.11),
`friendly_name` usually leaves the area out (*Plug Connectivity*), which is
why the defaults use `display_name`.

Change them with *Offline/Online Notification Title* and *Message* under
*Notifications*. The fields accept templates with `display_name`, `friendly_name`,
`device_name`, `entity_id`, `notification_time` and, for offline only,
`offline_seconds`.

For other targets (Alexa, Telegram, email and so on), use custom actions.

## Custom actions

*Offline Actions* and *Online Actions* run alongside or instead of the
Companion App notifications: scripts, webhooks, Telegram, Discord, email,
persistent notifications or anything else an action can do.

Variables in *Offline Actions*:

| Variable | Description | Example |
|---|---|---|
| `display_name` | Area and device name | `Kitchen Plug` |
| `device_name` | Entity ID without domain and suffix | `kitchen_plug` |
| `friendly_name` | Entity name as shown in Home Assistant | `Plug Connectivity` |
| `entity_id` | Full entity ID | `binary_sensor.kitchen_plug_connection_state` |
| `offline_seconds` | Seconds since the state changed | `10800` |
| `threshold_seconds` | Threshold used for this device (battery or normal) | `10800` |
| `battery_powered` | `true` if the device was detected as battery-powered | `false` |
| `offline_time` | Time it went offline (`YYYY-MM-DD HH:MM:SS`) | `2026-07-20 14:23:15` |
| `offline_timestamp` | Same as ISO timestamp with time zone | `2026-07-20T14:23:15+02:00` |
| `notification_time` | Send time in the *Timestamp Format* | `14:23:15` |

Variables in *Online Actions*:

| Variable | Description | Example |
|---|---|---|
| `display_name` | Area and device name | `Kitchen Plug` |
| `device_name` | Entity ID without domain and suffix | `kitchen_plug` |
| `friendly_name` | Entity name as shown in Home Assistant | `Plug Connectivity` |
| `entity_id` | Full entity ID | `binary_sensor.kitchen_plug_connection_state` |
| `online_time` | Time it came back (`YYYY-MM-DD HH:MM:SS`) | `2026-07-20 17:45:30` |
| `online_timestamp` | Same as ISO timestamp with time zone | `2026-07-20T17:45:30+02:00` |
| `notification_time` | Send time in the *Timestamp Format* | `17:45:30` |

Example for Telegram:

```yaml
# Offline Actions
- action: notify.telegram_bot
  data:
    message: "Device {{ display_name }} is offline ({{ offline_seconds }} s)"

# Online Actions
- action: notify.telegram_bot
  data:
    message: "Device {{ display_name }} is back online"
```

## Troubleshooting

Start with the trace: **Settings → Automations & Scenes → your automation → ⋮ →
Traces**. It shows which trigger fired and where the run stopped.

- **A device is offline but nothing arrives:** check that its sensor is not
  under *Exclude Devices* and that it has been offline longer than *Offline
  Duration* plus one *Check Interval*. Up to v0.3.1, sensors whose entity ID
  no longer ends in `connection_state` (for example after renaming entities to
  Home Assistant's area and device naming) were silently skipped; update to
  v0.3.2 or later.
- **The same device is reported again and again:** the helper is probably full
  (see *Warn When Tracking Helper Is Full*) or shorter than 255 characters.
- **No online notification after an outage:** the device was not in the
  helper (for example the helper was cleared), or a mass outage is active and
  per-device handling is paused.
- **"Action notify.mobile_app_xxx not found" in the trace:** the selected
  device has no Companion App notify service of that name. Select the device
  again, or the new one if the app was registered again.

More questions: [Discussions](https://github.com/dabo53ck/mqtt-connection-state-monitor/discussions).
Bugs and ideas: [Issues](https://github.com/dabo53ck/mqtt-connection-state-monitor/issues).

## Known limitations

The tracking helper holds at most **255 characters**, which is enough for
about 10 to 15 devices offline at the same time, depending on the length of
their names. Beyond that the list is cut off and *Warn When Tracking Helper Is
Full* raises a notification.

Mass outage detection removes this limit for coordinator or bridge failures,
because those are tracked as one marker. For many independent devices, split
them across several automations with their own helpers.

## License

[MIT](LICENSE)

Built on the [MQTT Connection State integration](https://github.com/studioIngrid/mqtt_connection_state)
by [@studioIngrid](https://github.com/studioIngrid). Thank you!
