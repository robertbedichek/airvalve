#!/usr/bin/env python3
"""Draws the air-valve controller schematic (page 1) and its parts/wiring tables (page 2) as HTML+SVG, then prints
docs/airvalve_schematic.pdf with headless Chrome. Run: python3 docs/schematic.py  (no packages needed)."""
import html
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
S = []          # SVG elements

ORANGE, GREEN, BLUE, RED = "#e07b16", "#1f9a4a", "#2563c9", "#c0392b"


def line(x1, y1, x2, y2, c="#111", w=1.6, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    S.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"{d} stroke-linecap="round"/>')


def poly(pts, c="#111", w=1.6, fill="none"):
    p = " ".join(f"{x},{y}" for x, y in pts)
    S.append(f'<polyline points="{p}" stroke="{c}" stroke-width="{w}" fill="{fill}" stroke-linejoin="round"/>')


def text(x, y, s, size=11, anchor="start", weight="normal", c="#111", italic=False):
    st = ' font-style="italic"' if italic else ""
    S.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{c}"{st}>'
             f'{html.escape(s)}</text>')


def dot(x, y):
    S.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#111"/>')


def rect(x, y, w, h, dash=None, fill="none", c="#111", sw=1.6, r=0):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    S.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{c}" stroke-width="{sw}"{d}/>')


def res_h(x1, x2, y, label=None, lx=None, ly=None):
    """Zig-zag resistor between x1 and x2 (leads included)."""
    a, b = x1 + (x2 - x1) * 0.2, x2 - (x2 - x1) * 0.2
    line(x1, y, a, y); line(b, y, x2, y)
    n, h = 6, 6
    pts = [(a, y)] + [(a + (b - a) * (i + 0.5) / n, y + (h if i % 2 == 0 else -h)) for i in range(n)] + [(b, y)]
    poly(pts)
    if label:
        text(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else y - 10, label, 10, "middle")


def res_v(x, y1, y2, label=None, side="right"):
    a, b = y1 + (y2 - y1) * 0.2, y2 - (y2 - y1) * 0.2
    line(x, y1, x, a); line(x, b, x, y2)
    n, h = 6, 6
    pts = [(x, a)] + [(x + (h if i % 2 == 0 else -h), a + (b - a) * (i + 0.5) / n) for i in range(n)] + [(x, b)]
    poly(pts)
    if label:
        if side == "right":
            text(x + 11, (y1 + y2) / 2 + 4, label, 10)
        else:
            text(x - 11, (y1 + y2) / 2 + 4, label, 10, "end")


def fuse_h(x1, x2, y, label, ptc=False):
    a, b = x1 + 8, x2 - 8
    line(x1, y, a, y); line(b, y, x2, y)
    rect(a, y - 6, b - a, 12)
    if ptc:
        poly([(a - 4, y + 10), (a + 4, y + 10), (b + 2, y - 12)])
    else:
        line(a, y, b, y, w=1)
    text((x1 + x2) / 2, y - 12 if not ptc else y + 24, label, 10, "middle")


def cap_v(x, y1, y2, label):
    m = (y1 + y2) / 2
    line(x, y1, x, m - 4); line(x, m + 4, x, y2)
    line(x - 10, m - 4, x + 10, m - 4, w=2.2); line(x - 10, m + 4, x + 10, m + 4, w=2.2)
    text(x + 14, m + 4, label, 10)


def gnd(x, y, lead=12):
    line(x, y, x, y + lead)
    yy = y + lead
    line(x - 10, yy, x + 10, yy, w=1.8); line(x - 6, yy + 4, x + 6, yy + 4, w=1.6); line(x - 2, yy + 8, x + 2, yy + 8, w=1.4)


def gnd_b(x, y, lead=12):
    """Board (5 V side) ground: open triangle. Not connected to the 12 V return."""
    line(x, y, x, y + lead)
    yy = y + lead
    poly([(x - 9, yy), (x + 9, yy), (x, yy + 10), (x - 9, yy)], w=1.6)


def flag(x, y, s="+12 V", up=True):
    """Supply net label: a short stub and a bar with the name."""
    yy = y - 14 if up else y + 14
    line(x, y, x, yy); line(x - 8, yy, x + 8, yy, w=2)
    text(x, yy - 5 if up else yy + 13, s, 10, "middle", "bold", RED if "12" in s else "#7a3db8")


def netlabel(x, y, s, anchor="end"):
    text(x, y + 4, s, 10, anchor, "bold", "#555")


def diode_v_up(x, y_an, y_cat, color="#111", fill="none"):
    """Diode with anode at the bottom (y_an) and cathode at the top (y_cat)."""
    m = (y_an + y_cat) / 2
    line(x, y_an, x, m + 8); line(x, m - 8, x, y_cat)
    S.append(f'<polygon points="{x-9},{m+8} {x+9},{m+8} {x},{m-8}" fill="{fill}" stroke="{color}" stroke-width="1.6"/>')
    poly([(x - 12, m - 12), (x - 9, m - 8), (x + 9, m - 8), (x + 12, m - 4)])   # TVS (zener-style) bar


def led_left(xc, xa, y, color, fill):
    """LED with the cathode on the left (xc) and the anode on the right (xa)."""
    m = (xc + xa) / 2
    line(xc, y, m - 8, y); line(m + 8, y, xa, y)
    S.append(f'<polygon points="{m+8},{y-9} {m+8},{y+9} {m-8},{y}" fill="{fill}" stroke="{color}" stroke-width="1.6"/>')
    line(m - 8, y - 9, m - 8, y + 9, c=color, w=2)
    for dx in (-2, 6):
        line(m + dx, y - 11, m + dx - 6, y - 19, c=color, w=1.2)
        S.append(f'<polygon points="{m+dx-6},{y-19} {m+dx-6},{y-14} {m+dx-2},{y-17}" fill="{color}"/>')


def npn(bx, by):
    """2N3904 with the base lead entering at (bx, by); returns (collector top, emitter bottom) points."""
    bar = bx + 14
    line(bx, by, bar, by)
    line(bar, by - 14, bar, by + 14, w=2.4)
    line(bar, by - 6, bar + 20, by - 20); line(bar + 20, by - 20, bar + 20, by - 30)
    line(bar, by + 6, bar + 20, by + 20); line(bar + 20, by + 20, bar + 20, by + 32)
    S.append(f'<polygon points="{bar+20},{by+20} {bar+10},{by+18} {bar+16},{by+11}" fill="#111"/>')
    S.append(f'<circle cx="{bar+8}" cy="{by}" r="22" fill="none" stroke="#111" stroke-width="1.2"/>')
    return (bar + 20, by - 30), (bar + 20, by + 32)


# ---------------------------------------------------------------------------------------------------------- page 1
W, H = 1100, 850
text(14, 30, "Garage compressed-air valve controller — schematic", 18, weight="bold")
text(14, 48, "One press opens the valve, the next closes it; it closes by itself after the auto-off time. The relay contact "
             "itself sets the button light: green = air on, red = closed, dark = no 12 V.", 11, c="#444")

# boxes
rect(10, 80, 795, 645, dash="7 5", c="#888", sw=1.2, r=6)
text(18, 96, "CONTROLLER BOX (DIN rail, next to the valve)", 11, weight="bold", c="#666")
rect(878, 135, 210, 470, dash="7 5", c="#888", sw=1.2, r=6)
text(883, 128, "BUTTON BOX (~60 ft away)", 11, weight="bold", c="#666")

# --- PS1: 120 VAC -> 12 V
rect(90, 140, 100, 100, fill="#f7f7f7")
text(90, 133, "PS1  Mean Well HDR-30-12", 11, weight="bold")
text(140, 196, "120 VAC → 12 V", 9, "middle", c="#444"); text(140, 208, "2 A", 9, "middle", c="#444")
text(96, 169, "L", 10); text(96, 219, "N", 10)
text(184, 169, "+V", 10, "end"); text(184, 219, "−V", 10, "end")
text(20, 128, "120 VAC cord", 10, weight="bold")
line(20, 165, 90, 165); text(22, 160, "L (black)", 9, c="#444")
line(20, 215, 90, 215); text(22, 210, "N (white)", 9, c="#444")
line(20, 250, 46, 250, c=GREEN); text(22, 245, "G (green)", 9, c="#444")
text(50, 254, "capped — PS1 has no", 8, c="#444"); text(50, 264, "earth pin; plastic box", 8, c="#444")
line(190, 165, 205, 165)
line(205, 165, 290, 165); dot(290, 165); flag(290, 165)
diode_v_up(290, 235, 165, fill="#fff")
text(304, 196, "D1 P6KE18A", 10); text(304, 208, "TVS", 9, c="#444")
gnd(290, 235, 6)
line(190, 215, 240, 215); gnd(240, 215)

# --- PS2: 12 V -> 5 V (isolated)
rect(90, 320, 100, 100, fill="#f7f7f7")
text(90, 313, "PS2  Mean Well DDR-15G-5", 11, weight="bold")
text(140, 370, "12 V → 5 V, 3 A", 9, "middle", c="#444"); text(140, 382, "(isolated)", 9, "middle", c="#444")
text(96, 349, "+Vin", 10); text(96, 399, "−Vin", 10)
text(184, 349, "+Vo", 10, "end"); text(184, 399, "−Vo", 10, "end")
line(50, 345, 90, 345); flag(50, 345)
line(60, 395, 90, 395); gnd(60, 395)
line(190, 345, 300, 345)
line(190, 395, 300, 395); dot(250, 395); gnd_b(250, 395)
text(196, 440, "−Vo = board ground; not", 9, c="#444"); text(196, 451, "joined to the 12 V return", 9, c="#444")

# --- U1: Waveshare ESP32-S3-Relay-1CH
rect(300, 290, 150, 330, fill="#eef4fb")
text(375, 310, "U1  Waveshare", 11, "middle", "bold"); text(375, 324, "ESP32-S3-Relay-1CH", 10, "middle", "bold")
text(306, 349, "5V", 10); text(306, 399, "GND", 10)
text(455, 324, "COM", 9, c="#444")
# relay K1 inside
line(450, 330, 425, 330); line(450, 370, 425, 370)
S.append('<circle cx="422" cy="330" r="2.5" fill="none" stroke="#111"/>'); S.append('<circle cx="422" cy="370" r="2.5" fill="none" stroke="#111"/>')
line(422, 332, 408, 364)
rect(362, 343, 24, 32); line(362, 375, 386, 343, w=1)
line(386, 358, 413, 350, w=1, dash="3 3")
text(374, 386, "K1 coil", 8, "middle", c="#444"); text(375, 410, "K1: 1 Form A (NO only)", 8, "middle", c="#444")
text(375, 424, "4-pin header:", 9, "middle", c="#444")
text(444, 444, "3V3 (red)", 10, "end"); text(444, 504, "IO2 (orange)", 10, "end"); text(444, 564, "GND (black)", 10, "end")
text(375, 470, "firmware: press ≥ 0.15 s toggles;", 8, "middle", c="#444")
text(375, 481, "auto-off 120 min; boots closed", 8, "middle", c="#444")
text(444, 604, "IO1 (yellow)", 10, "end"); line(450, 600, 486, 600)
line(482, 594, 492, 606, w=1.6); line(482, 606, 492, 594, w=1.6); text(498, 604, "NC / spare", 9, c="#444")

# relay COM to ground
line(450, 330, 480, 330); gnd(480, 330)
# NO node
line(450, 370, 500, 370); dot(500, 370)
line(500, 370, 500, 260); line(500, 260, 760, 260)
netlabel(512, 388, "NO", "start")
res_v(540, 175, 260, "R1 4.7 kΩ"); flag(540, 175); dot(540, 260)
dot(610, 260); res_v(610, 260, 312, "R2 33 kΩ", side="left"); line(610, 312, 610, 330)
(cx, cy), (ex, ey) = npn(610, 330)
line(cx, cy, cx, 300); line(cx, 300, 760, 300)
text(cx + 26, 346, "Q1 2N3904", 10)
gnd(ex, ey, 4)
# current limit to the button box
flag(600, 200); line(600, 200, 615, 200)
res_h(615, 690, 200, "R7 220 Ω ¼ W"); text(652, 222, "sacrificial (thermal fuse)", 8, "middle", c="#444")
line(690, 200, 760, 200)

# button conditioning
line(450, 440, 500, 440); res_v(500, 440, 500, "R4 2.2 kΩ")
line(450, 500, 600, 500); dot(500, 500); dot(560, 500)
cap_v(560, 500, 560, "C2 68 nF")
res_h(600, 690, 500, "R3 220 Ω")
line(690, 500, 760, 500)
line(450, 560, 760, 560); dot(560, 560); dot(640, 560); gnd_b(640, 560)

# valve terminals
flag(700, 650); line(700, 650, 760, 650)
line(700, 700, 760, 700); netlabel(694, 700, "NO")

# terminal strip X1
tb = [(1, 200, "#f6d0d0"), (2, 260, "#fff"), (3, 300, "#fff"), (4, 500, "#d3e2f7"), (5, 560, "#e2e2e2"), (6, 650, "#fff"),
      (7, 700, "#fff")]
text(775, 172, "X1", 10, "middle", "bold")
for n, y, f in tb:
    rect(760, y - 11, 30, 22, fill=f, sw=1.2)
    text(775, y + 4, str(n), 10, "middle", "bold")

# Cat5 run
text(842, 390, "Cat5", 10, "middle", "bold"); text(842, 403, "≈ 60 ft", 9, "middle", c="#444"); text(842, 416, "T568B;", 8, "middle", c="#444"); text(842, 427, "spare: wht/orange", 8, "middle", c="#444"); text(842, 438, "and brown pair", 8, "middle", c="#444")
line(790, 200, 885, 200, c=ORANGE, w=2.2)
line(790, 260, 885, 260, c=GREEN, w=2.2); line(790, 300, 885, 300, c=GREEN, w=2.2, dash="5 4")
line(790, 500, 885, 500, c=BLUE, w=2.2); line(790, 560, 885, 560, c=BLUE, w=2.2, dash="5 4")
for y, s in ((195, "orange"), (255, "green"), (295, "wht/green"), (495, "blue"), (555, "wht/blue")):
    text(842, y - 2, s, 8, "middle", c="#444")

# button box
for y in (200, 260, 300, 500, 560):
    rect(885, y - 6, 12, 12, fill="#ffe9a8", sw=1.2)
line(897, 200, 1050, 200); line(1050, 200, 1050, 300)
res_h(897, 965, 260, "R5 1 kΩ"); line(965, 260, 985, 260)
led_left(985, 1030, 260, GREEN, "#bfe8cc"); line(1030, 260, 1050, 260); dot(1050, 260)
res_h(897, 965, 300, "R6 1 kΩ", ly=318); line(965, 300, 985, 300)
led_left(985, 1030, 300, RED, "#f4c4c0"); line(1030, 300, 1050, 300)
text(1029, 340, "LED1 bi-colour,", 9, "middle", c="#444"); text(1029, 351, "common anode", 9, "middle", c="#444")
text(1029, 362, "green top, red bottom", 8, "middle", c="#444")
# switch
line(897, 500, 1010, 500); line(1010, 500, 1010, 512)
S.append('<circle cx="1010" cy="515" r="3" fill="#fff" stroke="#111" stroke-width="1.4"/>')
S.append('<circle cx="1010" cy="545" r="3" fill="#fff" stroke="#111" stroke-width="1.4"/>')
line(1020, 508, 1020, 552, w=2); line(1020, 530, 1036, 530); line(1036, 523, 1036, 537, w=2)
line(1010, 548, 1010, 560); line(1010, 560, 897, 560)
text(1000, 534, "S1 momentary", 10, "end")
rect(975, 225, 108, 345, dash="3 3", c="#aaa", sw=1, r=4)
text(1029, 584, "Adafruit 3423 button", 9, "middle", c="#444"); text(1029, 595, "(switch + LED ring)", 8, "middle", c="#444")
text(892, 410, "▫ = Wago 221", 9, c="#444"); text(892, 422, "lever connector", 9, c="#444")
text(892, 440, "R5, R6 soldered on", 8, c="#444"); text(892, 451, "the button's leads", 8, c="#444")

# valve
line(790, 650, 920, 650, c=RED, w=2); line(790, 700, 920, 700, w=2)
text(862, 640, "2-wire 18–20 AWG, ≈ 6 ft", 9, "middle", c="#444")
rect(920, 638, 50, 74, fill="#f7f7f7")
S.append('<circle cx="952" cy="675" r="13" fill="#fff" stroke="#111" stroke-width="1.4"/>'); text(952, 679, "M", 11, "middle", "bold")
text(925, 655, "+", 11, weight="bold"); text(925, 706, "−", 11, weight="bold")
text(978, 652, "VALVE (at the compressor)", 9, weight="bold")
text(978, 665, "U.S. Solid 12 VDC motorized", 9, c="#444"); text(978, 677, "ball valve, 2-wire auto-return:", 9, c="#444")
text(978, 689, "open while powered,", 9, c="#444"); text(978, 701, "closes when power is removed", 9, c="#444")

# notes
notes = [
    "Relay ON: NO is at ground → valve powered (open), green lit, Q1 off so red is dark.",
    "Relay OFF: R1 (and the valve) pull NO to ≈ 11 V → valve closed, green dark, Q1 on so red is lit.   No 12 V: both dark.",
    "R1/R2 = 4.7 k / 33 k so NO sits near 10.6 V when off (10 k / 10 k left green dimly lit).   R7 + R5/R6 ≈ 8 mA per LED colour.",
    "Button: R4 pull-up + C2 filter at the board (internal pull-up too weak for 60 ft); R3 limits spikes from the cable. Pressed: IO2 ≈ 0.3 V.",
    "Two separate grounds: ⏚ = 12 V return (relay COM, Q1, valve, LEDs); ▽ = board ground (PS2 −Vo, U1, button). PS2 is isolated: don't join them.",
    "R7 limits a Cat5 or button-box short to 55 mA, then overheats and opens (thermal fuse; mount clear of plastic). No other fuses: PS1 limits itself.",
]
text(14, 745, "How it works", 11, weight="bold")
for i, s in enumerate(notes):
    text(14, 762 + i * 15, s, 10)

# title block
rect(845, 735, 243, 100, sw=1.2)
text(853, 755, "airvalve — controller schematic", 11, weight="bold")
text(853, 773, "Rev H   2026-12-31", 10); text(853, 789, "Sheet 1 of 2 (parts and wiring: sheet 2)", 9, c="#444")
text(853, 805, "Source: airvalve/docs/schematic.py", 9, c="#444"); text(853, 821, "Wire colours: T568B", 9, c="#444")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="11in" height="8.5in" '
       f'font-family="Helvetica, Arial, sans-serif">' + "".join(S) + "</svg>")

# ---------------------------------------------------------------------------------------------------------- page 2
def table(head, rows):
    h = "".join(f"<th>{html.escape(c)}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{h}</tr>{b}</table>"


bom = [
    ("PS1", "Mean Well HDR-30-12", "120 VAC → 12 V 2 A, DIN (two bought; one is a spare)"),
    ("PS2", "Mean Well DDR-15G-5", "12 V → 5 V 3 A isolated DC/DC, DIN (wired)"),
    ("U1", "Waveshare ESP32-S3-Relay-1CH", "controller + 1 Form A relay, DIN"),
    ("R7", "220 Ω ¼ W (a fusible type opens most reliably)", "+12 V to the button box; sacrificial: limits a short to 55 mA, then opens"),
    ("D1", "P6KE18A TVS diode", "across the 12 V rail; cathode to +12 V"),
    ("Q1", "2N3904 NPN", "drives the red LED"),
    ("R1", "4.7 kΩ ¼ W", "NO pull-up"),
    ("R2", "33 kΩ ¼ W (as built; 47 k also works)", "NO → Q1 base"),
    ("R4", "2.2 kΩ ¼ W", "IO2 pull-up to 3V3; a press reads ≈ 0.3 V (spec: below 0.83 V)"),
    ("R3", "220 Ω ¼ W", "IO2 series, limits spikes from the cable"),
    ("R5, R6", "1 kΩ ¼ W", "LED cathodes (on the button leads)"),
    ("C2", "68 nF ceramic (anything 47–100 nF works)", "IO2 to GND"),
    ("S1 + LED1", "Adafruit 3423, 22 mm, bi-colour common anode", "in the button box"),
    ("X1", "7 DIN screw terminal blocks + end plate, 2 end stops", "field wires in the controller box"),
    ("—", "Wago 221-412 (or 221-2401) ×5", "field wires in the button box"),
    ("—", "Cat5 ≈ 60 ft; 2-wire 18–20 AWG ≈ 6 ft; 3-wire AC cord", ""),
    ("(spare)", "Mean Well HDR-15-5", "alternative for PS2 (5 V straight from AC); not used"),
]
x1 = [
    ("1 (red)", "orange", "+12 V via R7 220 Ω", "LED common anode"),
    ("2", "green", "relay NO", "green LED cathode (via R5)"),
    ("3", "wht/green", "Q1 collector", "red LED cathode (via R6)"),
    ("4 (blue)", "blue", "R3 220 Ω → IO2", "button contact"),
    ("5 (grey)", "wht/blue", "board GND (not 12 V return)", "button contact"),
    ("6", "valve +", "+12 V", "valve +"),
    ("7", "valve −", "relay NO", "valve −"),
]
checks = [
    "PS1 alone, no load: 12.0 V at +V/−V (trim with its V ADJ pot if needed).",
    "PS2: 5.0–5.1 V at U1's 5V/GND terminals; with AC off, confirm no continuity between −Vo and PS1 −V (the grounds stay separate).",
    "Valve disconnected, cable connected: red lit at rest. avctl cmd on 1 → green lit, red dark; X1-2 ≈ 0 V. "
    "avctl cmd off → X1-2 ≈ 11 V, red lit.",
    "Press the button: the valve state toggles (watch avctl log).",
    "Connect the valve: it opens on 'on' and closes on 'off'. Measure its current while it moves and check PS1 (2 A) against it.",
    "Unplug the AC: the valve closes (auto-return) and the light goes dark; at power-up the valve stays closed and red lights.",
]
page2 = f"""
<h1>airvalve — parts and wiring (sheet 2 of 2)</h1>
<div class="cols"><div>
<h2>Parts</h2>{table(("Ref", "Part", "Notes"), bom)}
</div><div>
<h2>X1 terminal blocks (controller box, left to right)</h2>{table(("Block", "Field wire", "Inside the box", "Far end"), x1)}
<p class="small">Strip Cat5 about 8 mm and fold it back on itself (or use the smallest ferrule); tighten firmly and tug-test.
Leave about 10 cm of slack in each box with a zip tie at the entry so a pull on the cable doesn't load the clamps.
R1, R2, Q1, R3, R4 and C2 sit on a small perfboard (or on U1's header leads) beside the terminals.</p>
<h2>Button box (Wago 221)</h2>
<p class="small">Five 221-412s: orange → LED common anode, green → R5 → green cathode,
wht/green → R6 → red cathode, and blue / wht/blue → the two switch contacts. Strip Cat5 about 11 mm; tin or ferrule the
button's stranded leads.</p>
<h2>Power-up checks</h2><ol>{"".join(f"<li>{html.escape(c)}</li>" for c in checks)}</ol>
</div></div>"""

doc = f"""<!doctype html><meta charset="utf-8"><title>airvalve schematic</title>
<style>
@page {{ size: 11in 8.5in; margin: 0 }}
body {{ margin: 0; font-family: Helvetica, Arial, sans-serif; color: #111 }}
.page {{ width: 11in; height: 8.5in; box-sizing: border-box; page-break-after: always; overflow: hidden }}
.p2 {{ padding: 0.45in 0.5in }}
h1 {{ font-size: 18px; margin: 0 0 10px }} h2 {{ font-size: 13px; margin: 12px 0 6px }}
.cols {{ display: grid; grid-template-columns: 1.05fr 1fr; gap: 0.35in }}
table {{ border-collapse: collapse; font-size: 10px; width: 100% }}
th, td {{ border: 1px solid #bbb; padding: 3px 5px; text-align: left; vertical-align: top }}
th {{ background: #eef2f7 }}
.small, ol {{ font-size: 10px; line-height: 1.35 }} ol {{ padding-left: 18px; margin: 4px 0 }}
</style>
<div class="page">{svg}</div><div class="page p2">{page2}</div>"""

out_html = os.path.join(HERE, "airvalve_schematic.html")
out_pdf = os.path.join(HERE, "airvalve_schematic.pdf")
with open(out_html, "w") as fh:
    fh.write(doc)
with open(os.path.join(HERE, "airvalve_schematic.svg"), "w") as fh:
    fh.write(svg)
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={out_pdf}",
                "file://" + out_html], check=True, capture_output=True)
print("wrote", out_pdf)
