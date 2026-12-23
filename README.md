# airvalve

Timer for the garage compressed-air valve. One press of a lighted button opens the valve; the next press closes it.
If nobody closes it, it closes by itself after an hour. It always starts closed after a reboot or a power failure.

- **Valve:** U.S. Solid 2-wire auto-return motorized ball valve, 12 VDC. It's open while powered and closes when power
  is removed. It gates air from the CAT-20040DCAD compressor into the garage distribution line.
- **Controller:** Waveshare [ESP32-S3-Relay-1CH](https://www.waveshare.com/wiki/ESP32-S3-Relay-1CH), the same board
  as [recirc](https://github.com/robertbedichek/recirc), mounted near the valve.
- **Button:** a 22 mm momentary stainless button with a **bi-color (red/green), common-cathode, 12 V LED ring**, on a
  single-gang plate about 60 ft away, connected by Cat5.

The relay sets the light color, so it is right even if the firmware hangs:

| Light | Means |
|---|---|
| **Green** | Valve powered (air on) |
| **Red** | Relay at rest, valve closed |
| **Dark** | No 12 V |

## Power

The board needs **5 V only** at its screw terminals. Power comes from a 12 VDC wall wart, through an
AMS1117-5.0 module, with a diode string ahead of it to take part of the heat.

| Step | Part |
|---|---|
| 1 | 12 V wall wart, then a 1 A fuse |
| 2 | SMBJ15A TVS across the 12 V line (clamps spikes) |
| 3 | 4 × 1N4001 in series, anode toward 12 V (drops about 3 V and protects against reverse polarity), then 100 µF |
| 4 | AMS1117-5.0 module, heatsink glued to the back of the board under the tab |
| 5 | 500 mA-hold polyfuse, then an SMBJ5.0A TVS across the 5 V rail |
| 6 | Waveshare 5 V / GND screw terminals |

The same 12 V (after the fuse, before the diodes) feeds the relay's COM for the valve and lights.

- **Why an LDO:** the buck converter in poolpumpcontrol drifted to 6–9 V output, which made that controller
  unreliable.
- **Heat:** the board averages about 0.1–0.15 A. With the diodes, the LDO sees about 9 V and dissipates about
  0.6 W instead of about 1 W.
- **Check after an hour** with Wi-Fi up and the valve open: the tab should be under about 60–70 °C.
- **If the LDO fails shorted:** the 5 V TVS conducts and the polyfuse trips, so the board loses power instead of
  getting 9 V.
- **Wall wart size:** it must cover the valve while it moves plus about 0.2 A for the board and lights. Check the
  valve's rated current against the wall wart's label.

## Wiring

**Relay (onboard, SPDT):**

| Terminal | Goes to |
|---|---|
| COM | +12 V (after the fuse) |
| NO | valve + wire, and button green LED (via Cat5) |
| NC | button red LED (via Cat5) |

The valve's − wire and the LED common both go to 12 V ground.

**Button input:**
- IO2 on the 4-pin header (orange lead), with the button's other contact to GND.
- At the board, add a **4.7 kΩ pull-up from IO2 to 3V3** and **100 nF from IO2 to GND**. The internal pull-up alone
  is too weak for a 60 ft run.
- The firmware accepts a press held at least 0.15 s.

**Cat5 (T568B colors):**

| Pair | Wire | Use |
|---|---|---|
| Blue | blue | IO2 (button) |
| Blue | white/blue | GND (button) |
| Orange | orange | green LED (from NO) |
| Orange | white/orange | red LED (from NC) |
| Green | green + white/green | LED common (12 V ground) |
| Brown | | spare |

## Button and plate

- **Button:** 22 mm, momentary (not latching), stainless anti-vandal style, **bi-color red/green common-cathode
  LED, 12 V** (with a built-in resistor).
- **Plate:** single-gang, with one 7/8" (22.2 mm) hole in the center (knockout punch or step bit).
- **Engraving "COMPRESSOR AIR VALVE":**
  - Front Panel Express (chosen): 69.9 x 114.3 mm aluminum, 2-2.5 mm; button hole 22.3 mm at center; two 3.7 mm
    holes countersunk for 6-32 flat-head screws at 0, +/-41.65 mm (box screws are 3-9/32" = 83.3 mm apart);
    engraved "COMPRESSOR" / "AIR VALVE" (5 mm caps, at +27 and +20 mm) and "PUSH ON / PUSH OFF" / "AUTO-OFF 1 HR"
    (3 mm, at -20 and -26 mm). Check the button's datasheet for its panel hole and thickness range first.
  - A trophy shop on a stainless blank.
  - A 3D print with a filament change at the lettering layer.

## Firmware (`airvalve_esp32/`)

- **Button:** a press toggles the valve.
- **Auto-off:** an open valve closes after `autooff` minutes (default 60, saved in flash).
- **Boot:** the relay is driven off before anything else, so the valve is closed after any reset.
- **Web:**

  | Endpoint | Does |
  |---|---|
  | `http://airvalve.local/status` | JSON state |
  | `http://airvalve.local/log` | recent events |
  | `POST /cmd` | a console command (needs X-Token) |
  | `POST /update` | load firmware over the LAN (needs X-Token) |

- **Console** (USB serial or `/cmd`):
  - `on [minutes]`
  - `off`
  - `set autooff <minutes>`
  - `reboot`
- **Watchdog:** 8 s.

## Building (`avctl`)

```
avctl wifi            # once: network name and password, stored in ~/.config/airvalve (never in git)
avctl flash           # first load over USB-C
avctl update          # later loads over Wi-Fi
avctl status | log | cmd on 30 | cmd off | cmd set autooff 90
```

It uses the same FQBN and partition layout as recirc (16 MB flash, two 3 MB OTA slots).

## Not done yet

- Telemetry to bedichek.org and pulling firmware updates from it, the way recirc does.
- An optional flow or pressure switch to confirm the valve really opened.
