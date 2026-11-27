# Hey abby grow box: local control in Home Assistant (no cloud)

The **Hey abby AI Grow Box 420 Pro** (model `O1_PRO`, firmware `Abby-2.1.01-231210-T-B`) is a
**Tuya** device inside. With its Tuya `local_key` you can read and control it over your own
Wi-Fi, from Home Assistant (LocalTuya) or Python (tinytuya), with no Hey abby or Tuya cloud
involved. No hardware changes, no firmware flashing.

The useful part is the **datapoint map** below: the box exposes 37+ datapoints locally (the
generic Tuya cloud view shows only 4), and every one was checked by hand, one at a time,
against the app and the physical box in August 2026.

> There was no existing Home Assistant integration and no public write-up for this box when we
> did this. If you have a different Hey abby model, the map may differ: use `dp_watch.py` to check.

## What you need to know first (read this)

- **Getting the key means moving the box from the Hey abby app to the Smart Life app.** The
  Hey abby app is a Tuya "OEM" app with the QR-link feature removed, so a Tuya developer
  account cannot see the box while it lives there. Once re-added in Smart Life, the box leaves
  the Hey abby app. You lose the Hey abby app's grow guidance; the box itself keeps working.
- **Never press the dial 3 times** after you have the key: that is pairing mode, and re-pairing
  makes Tuya issue a new `local_key`, breaking local control until you fetch the new one.
- Turning **master power (DP 1) off and back on resets the grow light, exhaust and intake to
  defaults** (5 / 5 / 1). Avoid toggling it in automations.

## Identity

| Item | Value |
|---|---|
| Tuya product key | `x7ujyj9ua97aotao` (same for every unit of this model) |
| Local protocol | Tuya **3.4**, TCP port **6668** (presence beacon on UDP 6667) |
| MAC prefix | Tuya Smart Inc. |
| iOS app bundle id | `com.cl.Abby` (Tuya Thing SDK) |

The box's UDP 6667 beacon is encrypted with Tuya's publicly known UDP key, so `tinytuya scan`
finds it and shows its device id, IP and protocol version without any secret.

## Getting the local key

1. Add the box to the **Smart Life** app (power it up, put it in pairing mode, add it).
2. Make a free developer project at **iot.tuya.com** (pick the data center for your region),
   subscribe to the free **IoT Core** trial, and under **Devices > Link App Account** scan the
   QR code with Smart Life.
3. Run the tinytuya wizard (`python -m tinytuya wizard`) with that project's Access ID and
   Secret. It lists every linked device with its `local_key`. (We called the same API by hand:
   `GET /v1.0/iot-01/associated-users/devices` returns each device with its `local_key`.)
4. After that the cloud is never needed again. The IoT Core trial can be extended for free if
   you want to fetch keys again later.

## Datapoint map

✅ confirmed on the real box · 🟡 probable. Tuya's own internal names (in brackets) come from
the product schema LocalTuya shows while adding the device.

### Controls (you can write these)

| DP | What | Type / range | Notes | |
|---|---|---|---|---|
| 1 | Master power | bool | ⚠️ off→on resets light / exhaust / intake to 5 / 5 / 1 | ✅ |
| 5 | Grow light | 0-10 | turns itself on when the door opens | ✅ |
| 103 | Exhaust fan (pulls air out) | 0-10 | drops to 0 while the door is open | ✅ |
| 115 | Intake fan (pushes air in) | 0-10 | very weak at 1; mid-drag it briefly mirrors other sliders | ✅ |
| 113 | Drain pump (`pump_water`) | bool | the real drain pump (audible). Self-resets with power on; **did not** self-reset with master power off, so always turn it off yourself | ✅ |
| 116 | Grow light start hour | 0-23 | schedule only | ✅ |
| 117 | Grow light stop hour | 0-23 | schedule only | ✅ |
| 129 | **USB accessory ports** (`on5v`) | 0-7 bitmask | see below | ✅ |
| 132 | Fan enable (`dp_fan_enable`) | bool | side effect: sets exhaust to 1 | ✅ |
| 119 | Child lock (`child_lock`) | bool | linked to DP 142, setting either moves both | ✅ |
| 142 | Auto lock (`dp_auto_lock`) | bool | the physical lock fires from the door sensor regardless | ✅ |
| 133 | Ambient light window | string `lightOn:hh,lightOff:hh` | | 🟡 |
| 141 | Quiet hours | string `muteOn:22,muteOff:07` | | ✅ |
| 136 | Speaker feature enable | bool | cannot send audio locally | ✅ |

### DP 129: the three USB accessory ports

A bitmask: write the **sum** of the ports you want on. All 8 values were set and checked.

| Bit | Add | Port (what we had plugged in) |
|---|---|---|
| 0 | +1 | USB slot 1 (fans) |
| 1 | +2 | USB slot 2 (camera) |
| 2 | +4 | USB slot 3 (extra lights) |

So `0` = all off, `3` = slots 1 + 2, `7` = all three. Our box sat at `4` out of the box.

### Sensors (read only)

| DP | Reading | |
|---|---|---|
| 6 | Air temperature, °F | ✅ |
| 7 | Humidity, % | ✅ |
| 104 | Water temperature, °F | ✅ |
| 105 | Water level (string, e.g. `"0L"`) | ✅ |
| 106 | Door open (true = open) | ✅ |
| 107 | Plant height (ultrasonic); read 800 with no plant | 🟡 |
| 131 | Drain finished (`pump_water_finished`), set by the box after a drain | ✅ |
| 101 | Alarm / message code (8 = normal) | 🟡 |
| 120 | Firmware / model string | ✅ |
| 135 | Status string (`"OK"`) | ✅ |
| 140 | JSON echo of other values (gl, ex, in, wt, wl, hu, t, dr...) | ✅ |

### Flags and dead ends (safe to ignore)

- App notification flags, no physical effect: 102 (`showAppLogo`, a logo on older models'
  dial), 108 (`Add_fertilizer`), 134 (`timetofeedabby`), 137, 138, 143 and 144 (factory magnet
  sensor tests).
- 110 (`o2`) and 118 (`air_pump`): accept or chirp on writes, but nothing is attached on this unit.
- 109, 111, 114: no effect in any test.
- 112 (`weekcycle`) and 130 (`off5v`) exist in Tuya's schema but are cloud-only, never seen locally.
- The front LED (green open, blue closed) follows the door sensor; no datapoint for it.

## Home Assistant (LocalTuya)

We use [xZetsubou/hass-localtuya](https://github.com/xZetsubou/hass-localtuya): add the device
by id + IP + local key, protocol **3.4**, then one entity per DP: `number` for 5 / 103 / 115 /
116 / 117 / 129, `switch` for 1 / 113, `sensor` for 6 / 7 / 104 / 105 / 107, and
`binary_sensor` for 106. Give the box a fixed IP (a DHCP reservation in your router).

Tip: a fast burst of writes can make the very next `status()` come back empty. That is the
box being slow on a fresh connection, not a fault; retry after a second.

## Scripts (read only)

```
pip install tinytuya
export ABBY_ID=<device id> ABBY_KEY=<local key> ABBY_IP=<box ip>
python3 local_read.py      # status + full datapoint scan
python3 dp_watch.py 600    # prints every datapoint that changes for 10 minutes
```

`dp_watch.py` is how the map was built: change one thing in the app, see which DP moves.

## License
MIT, see [LICENSE](LICENSE). Not affiliated with Hey abby or Tuya. Use at your own risk; the
drain pump moves water.
