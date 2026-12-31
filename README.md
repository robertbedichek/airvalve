# airvalve

Timer for the garage compressed-air valve. One press of a lighted button opens the valve; the next press closes it.
If nobody closes it, it closes by itself after `autooff` minutes (default 60; this unit is set to 120). Each opening
restarts the timer. It always starts closed after a reboot or a power failure.

- **Valve:** U.S. Solid 2-wire auto-return motorized ball valve, 12 VDC. It's open while powered and closes when power
  is removed. It gates air from the CAT-20040DCAD compressor into the garage distribution line.
- **Controller:** Waveshare [ESP32-S3-Relay-1CH](https://www.waveshare.com/wiki/ESP32-S3-Relay-1CH), the same board
  as [recirc](https://github.com/robertbedichek/recirc), mounted near the valve.
- **Button:** a 22 mm momentary stainless button with a **bi-color (red/green), common-anode LED ring** (Adafruit
  3423), in a 3D-printed box with an aluminum front plate about 60 ft away, connected by Cat5. One button for now; a
  second can be wired in parallel later.
- **Distances:** button box to controller about 60 ft of Cat5; controller to valve about 6 ft of 2-wire 18-20 AWG.

**Schematic:** [docs/airvalve_schematic.pdf](docs/airvalve_schematic.pdf) (sheet 1: circuit; sheet 2: parts, terminals, power-up
checks), drawn by `docs/schematic.py`. More in the [wiki](https://github.com/robertbedichek/airvalve/wiki).

The relay contact sets the light color (no GPIO involved), so it is right even if the firmware hangs:

| Light | Means |
|---|---|
| **Green** | Valve powered (air on) |
| **Red** | Relay at rest, valve closed |
| **Dark** | No 12 V |

## Power

The board needs **5 V only** at its screw terminals.

**Bench build (as tested 2026-12):** 12 VDC supply, then 4 × 1N4007 in series (anode toward 12 V; about 3 V drop and
reverse-polarity protection), then an AMS1117-5.0 module into the Waveshare 5 V / GND terminals. Without the diodes
the LDO ran warm. TVS diodes and bulk caps are left out on the bench.

**Final build, all on DIN rail in the controller box** (parts on hand 2026-12; PS2 = DDR-15G-5 from the 12 V):

| Part | Does |
|---|---|
| Mean Well HDR-30-12 (HDR-15-12 if the valve draws ≤ 0.5 A) | 120 VAC to 12 VDC for the valve, the lights and the 5 V converter |
| Mean Well DDR-15G-5 (or HDR-15-5 straight from AC) | 12 V to 5 V for the Waveshare |
| Waveshare ESP32-S3-Relay-1CH | DIN-mount controller and relay |

Buy the Mean Well parts from Digi-Key or Mouser; Amazon listings can't be verified as genuine.

- **Why not a cheap buck module:** the one in poolpumpcontrol drifted to 6-9 V output, which made that controller
  unreliable.
- **Wall-supply size:** it must cover the valve while it moves plus about 0.2 A for the board and lights. Check the
  valve's rated current.

## Wiring

The relay is **1 Form A (NO only)**; there is no NC terminal. It switches the **low side**: COM is ground, and NO goes to
ground when the relay is on.

**Relay and lights (in the controller box):**

| Point | Goes to |
|---|---|
| COM | 12 V return (PS1 −V) |
| NO | valve − wire; green LED cathode (via Cat5); 4.7 kΩ pull-up to +12 V; 33 kΩ to the 2N3904 base (47 kΩ also works) |
| Valve + wire | +12 V |
| 2N3904 | emitter to ground, collector to the red LED cathode (via Cat5) |

- **Relay on (valve open):** NO is at ground, so the green LED lights and the transistor is off, so red is dark.
- **Relay off (valve closed):** the pull-up holds NO near 12 V, so green is dark and the transistor turns red on.
- **Why 4.7 k / 47 k:** with 10 k / 10 k the base current dragged NO down to 8.8 V and green glowed dimly. With
  4.7 k / 47 k NO sits at about 11 V and green is fully off (checked on the bench). The final build uses 33 k
  (what was on hand): NO sits near 10.6 V, still well below what lights green, and Q1 gets more base drive.
- With the valve connected it also pulls NO up toward 12 V when the relay is off. Not yet tested with the valve, which is
  installed on the compressor.

**Button input (in the controller box, at the board):**
- IO2 on the 4-pin header. Header leads: black GND, red 3V3, **orange IO2**, yellow IO1 (unused).
- **2.2 kΩ from IO2 to 3V3** (4.7 kΩ on the bench), **220 Ω in series from the cable (R3)** and **68 nF from IO2 to GND** (anything 47-100 nF works); the internal pull-up alone is too weak for 60 ft.
- **220 Ω in series** between the Cat5 blue wire and IO2, to limit current from spikes picked up on the long run.
- The button's other contact goes to GND. The firmware accepts a press held at least 0.15 s.
- A press while the valve is open closes it.

**+12 V to the button box:** through a **220 Ω ¼ W resistor (R7)** in the controller box, so a short in the cable or box
draws at most 55 mA and can't take down the controller. At 0.65 W R7 overheats and opens,
acting as a thermal fuse (replace it after a short); mount it off the board, clear of plastic. There are no fuses: the HDR-30-12 limits its own output.

**In the button box:** only the button and **one 1 kΩ resistor in each LED cathode lead** (about 8 mA per color at 12 V with R7).
The LED's common anode goes to +12 V.

**Cat5 (T568B colors):**

| Pair | Wire | Use |
|---|---|---|
| Blue | blue | IO2 (button contact) |
| Blue | white/blue | board GND (button contact; not the 12 V return) |
| Orange | orange | +12 V (LED common anode), via R7 220 Ω |
| Orange | white/orange | spare |
| Green | green | green LED cathode (from NO) |
| Green | white/green | red LED cathode (from the 2N3904 collector) |
| Brown | brown + white/brown | spare |

**Valve:** 2 wires, 18-20 AWG, about 6 ft: + to +12 V, − to the relay's NO.

**Connectors (no RJ45, nothing soldered to the Cat5).** The Cat5 must slide back out through either box's sleeve,
and the button must come out of its box, so every field wire ends in a clamp that lets go:

- **Button box: Wago 221 compact lever connectors** (24-12 AWG; from a Peppy 90-piece kit with 221-412, -413, -415
  and the inline 221-2401). Five 221-412s (or 221-2401s) join orange, green,
  white/green, blue and white/blue to the button leads. The 1 kΩ cathode resistors stay soldered on the button's own
  leads. To remove the button: lift the levers, unscrew its ring nut, push it out the front. Tin or ferrule the
  stranded button leads; Cat5's solid wire goes in bare (strip about 11 mm).
- **Controller box: 7 screw-clamp DIN terminal blocks** (generic UK2.5B-style kit with end plates, end stops,
  jumpers, markers and ferrules), left to right:

  | Block | Wire | Inside connection |
  |---|---|---|
  | 1 (red) | orange | +12 V via R7 220 Ω |
  | 2 | green | relay NO |
  | 3 | white/green | 2N3904 collector |
  | 4 (blue) | blue | 220 Ω to IO2 |
  | 5 (grey) | white/blue | GND |
  | 6 | valve + | +12 V |
  | 7 | valve − | relay NO |

  Strip Cat5 about 8 mm and fold it back on itself (or use the smallest ferrule), tighten firmly, tug-test. Seven
  blocks plus end plate and two stops take about 45 mm of rail; check the fit beside the supplies and the Waveshare.
  Leave about 10 cm of slack in each box with a zip tie at the entry so a pull on the cable doesn't load the clamps.
- Not used: the Wago 2002 (22-12 AWG, too large for 24 AWG Cat5) and Wago 2773 push-in Wall Nuts (too large, and
  wires come out only by twisting).

## Enclosures and plate

- **Button:** 22 mm, momentary (not latching), stainless anti-vandal style, bi-color red/green common-anode LED
  (Adafruit 3423).
- **Button box:** 3D printed in PLA, 85 × 85 × 45 mm deep, 6 mm corner radius. The plate sits in a lip; four corner
  bosses take M3 heat-set inserts; two M4 holes in the back for the wall; the Cat5 enters through a side sleeve with a
  zip-tie anchor. Model: [`hardware/air_valve_box.scad`](hardware/air_valve_box.scad) (three planned, one per garage location).
- **Front plate:** Front Panel Express, 80.5 × 80.5 × 2.5 mm, natural anodized aluminum, 3.75 mm corner radius,
  22 mm button hole at the center, four Ø3.4 mm plain holes (no countersink) for M3 pan-head screws, 6.25 mm in from
  each edge (68 mm square). Engraved "Compressed Air" above and "Valve Control" below the button, each centered.
  FPD file: `~/Documents/air_valve_box_panel_v1.fpd`. Ordered 2026-12-26.
- **Controller box:** 3D printed, 130 × 130 mm inside, holding a 100 mm DIN rail with the Waveshare, the 5 V converter
  and the 12 V supply. Recessed 1/8" plexiglass lid (cut on the Shaper Origin) on four M3 pan screws into inserts; four
  back holes near the corners so the rail can be populated before the box goes on the wall; three bottom ports (AC,
  12 V to the valve, Cat5). Model: [`hardware/controller_box.scad`](hardware/controller_box.scad); lid outline
  `hardware/lid_plexiglass_v3.dxf`/`.svg`.
- **Proto-board carrier (draft):** [`hardware/proto_carrier.scad`](hardware/proto_carrier.scad) clips onto the DIN rail and holds
  the small proto board on edge in two grooves, with a zip tie over its top edge. Renders in `hardware/renders/`.

## Firmware (`airvalve_esp32/`)

- **Button:** a press toggles the valve.
- **Auto-off:** an open valve closes after `autooff` minutes (1-720, default 60, saved in flash; this unit: 120).
  Each opening restarts the timer.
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

- Mount the small proto board (the controller-side resistors, Q1 and C2) to the case or the DIN rail; on the bench it hangs on its wires.
- Telemetry to bedichek.org and pulling firmware updates from it, the way recirc does.
- An optional flow or pressure switch to confirm the valve really opened.
