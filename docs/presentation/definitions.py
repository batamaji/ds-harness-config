#!/usr/bin/env python3
"""Slide 2: model, harness, agent — three definitions and the equation."""
import pathlib

from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(__file__).resolve().parent / "img"
W, H = 1700, 640
BG, CARD, INK, MUTED, RULE = (250, 249, 245), (255, 255, 253), (20, 18, 15), (111, 106, 98), (215, 210, 199)
ACCENT, GREEN, BLUE = (201, 100, 66), (64, 102, 82), (87, 134, 254)
SB = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SM = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
f_name = ImageFont.truetype(SB, 40)
f_label = ImageFont.truetype(SANS, 17)
f_body = ImageFont.truetype(SANS, 21)
f_quote = ImageFont.truetype(SM, 32)
f_note = ImageFont.truetype(SANS, 20)

im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im)

cards = [
    ("MODEL", "The reasoning engine", BLUE,
     ["Reads text, reasons over it,", "writes text.", "", "It cannot see your files,", "run a command, or remember."]),
    ("HARNESS", "Everything around it", ACCENT,
     ["Tools, rules, written state", "and checks.", "", "It decides what the model", "can see, do, and prove."]),
    ("AGENT", "The two, in a loop", GREEN,
     ["Acts, looks at the result,", "acts again.", "", "The loop is what makes it", "an agent, not a chatbot."]),
]

for i, (label, sub, colour, lines) in enumerate(cards):
    x = 40 + i * 552
    d.rounded_rectangle((x, 20, x + 520, 300), radius=12, fill=CARD, outline=RULE, width=2)
    d.rectangle((x + 1, 21, x + 7, 299), fill=colour)
    d.text((x + 26, 38), label, font=f_label, fill=colour)
    d.text((x + 26, 62), sub, font=f_name, fill=INK)
    d.line([(x + 26, 122), (x + 150, 122)], fill=colour, width=2)
    for j, line in enumerate(lines):
        if line:
            d.text((x + 26, 140 + j * 28), line, font=f_body, fill=MUTED)

# ---- the equation
boxes = [("model", BLUE, 300), ("harness", ACCENT, 300), ("agent", GREEN, 380)]
total = sum(b[2] for b in boxes) + 4 * 45
x = (W - total) // 2
y = 340
sign_font = ImageFont.truetype(SM, 44)
for i, (name, colour, bw) in enumerate(boxes):
    d.rounded_rectangle((x, y, x + bw, y + 84), radius=12, fill=colour)
    d.text((x + bw // 2, y + 42), name, font=ImageFont.truetype(SB, 38), fill=(250, 249, 245), anchor="mm")
    x += bw
    if i < 2:
        sign = "+" if i == 0 else "="
        d.text((x + 22, y + 40), sign, font=sign_font, fill=MUTED, anchor="mm")
        x += 45

d.text((W // 2, 490), "A better prompt changes one attempt. A better harness changes every attempt.",
       font=f_quote, fill=INK, anchor="mm")
d.text((W // 2, 550), "A prompt is one try. The harness is the system that runs every try.",
       font=f_note, fill=MUTED, anchor="mm")

im.save(OUT / "fig-definitions.png")
print("fig-definitions.png", im.size)
