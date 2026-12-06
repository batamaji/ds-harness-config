#!/usr/bin/env python3
"""Slide 4: the harness as three columns — you, the harness, what it touches."""
import pathlib

from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(__file__).resolve().parent / "img"
W, H = 1700, 800
BG, CARD, INK, MUTED, RULE = (250, 249, 245), (255, 255, 253), (20, 18, 15), (111, 106, 98), (215, 210, 199)
ACCENT, GREEN, AMBER, RED, BLUE = (201, 100, 66), (64, 102, 82), (166, 116, 36), (166, 61, 48), (87, 134, 254)
SB = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
f_col = ImageFont.truetype(SB, 30)
f_box = ImageFont.truetype(SANS, 22)
f_sm = ImageFont.truetype(SANS, 18)
f_xs = ImageFont.truetype(SANS, 16)
f_num = ImageFont.truetype(SB, 26)

im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im)


def panel(x0, y0, x1, y1, colour, title=None):
    d.rounded_rectangle((x0, y0, x1, y1), radius=12, fill=CARD, outline=RULE, width=2)
    d.rectangle((x0 + 1, y0 + 1, x0 + 7, y1 - 1), fill=colour)
    if title:
        d.text((x0 + 24, y0 + 16), title, font=f_col, fill=colour)


def chip(x, y, w, label, colour=INK, size=f_box):
    d.rounded_rectangle((x, y, x + w, y + 42), radius=9, fill=BG, outline=RULE, width=1)
    d.text((x + 14, y + 10), label, font=size, fill=colour)


def logo(name, x, y, size):
    p = OUT / f"logo-{name}.png"
    if not p.exists():
        return x
    lg = Image.open(p).convert("RGBA")
    lg = lg.resize((size, size), Image.LANCZOS)
    im.paste(lg, (x, y), lg)
    return x + size


# ---- column 1: you
panel(50, 40, 430, 330, MUTED, "You")
for i, t in enumerate(["a terminal", "a chat window", "one written goal"]):
    chip(76, 100 + i * 56, 328, t)
d.text((76, 280), "one request goes in", font=f_xs, fill=MUTED)
d.line([(440, 185), (516, 185)], fill=MUTED, width=2)
d.polygon([(516, 185), (505, 179), (505, 191)], fill=MUTED)

# ---- column 2: the harness
panel(530, 40, 1270, 700, ACCENT, "The harness  ·  WSL, Ubuntu")
panel(556, 104, 1244, 176, ACCENT)
d.text((578, 118), "DeepSeek Harness web app  :3080", font=f_box, fill=INK)
d.text((578, 146), "the thing you type into", font=f_xs, fill=MUTED)
for i, t in enumerate(["agent loop", "goal loop", "subagents", "checkpoints"]):
    chip(556 + i * 172, 192, 160, t, size=f_sm)
panel(556, 262, 1244, 396, BLUE, "Two harnesses, on purpose")
end = logo("claude", 584, 320, 46)
d.text((end + 16, 330), "Claude Code — stricter, refuses some work", font=f_sm, fill=INK)
end = logo("deepseek", 584, 366, 40)
d.text((end + 16, 372), "DeepSeek — looser, runs the local tools", font=f_sm, fill=INK)
panel(556, 420, 862, 660, GREEN, "75 skills")
for i, (t, c) in enumerate([("41 Trail of Bits", INK), ("12 written here", INK),
                            ("12 CTF  ·  6 curated", MUTED), ("4 preset · 2 vendored", MUTED)]):
    d.text((580, 470 + i * 30), t, font=f_sm, fill=c)
d.text((580, 604), "75 load; 2 are slash-only", font=f_xs, fill=MUTED)
panel(886, 420, 1244, 660, AMBER, "6 tool servers")
for i, t in enumerate(["Burp — 28 tools", "context7 · exa", "pyghidra · serena",
                       "obsidian — vault"]):
    d.text((910, 470 + i * 30), t, font=f_sm, fill=INK)
d.text((910, 604), "tools it can hold", font=f_xs, fill=MUTED)
d.line([(1280, 370), (1356, 370)], fill=MUTED, width=2)
d.polygon([(1356, 370), (1345, 364), (1345, 376)], fill=MUTED)

# ---- column 3: what it touches
panel(1370, 40, 1650, 700, (255, 102, 51), "It reaches")
logo("burpsuite", 1394, 104, 40)
d.text((1444, 110), "Burp Suite", font=f_box, fill=INK)
d.text((1394, 150), "Windows", font=f_xs, fill=MUTED)
d.text((1394, 172), "proxy :8080", font=f_sm, fill=INK)
d.text((1394, 198), "MCP  :9876", font=f_sm, fill=INK)
d.line([(1394, 240), (1626, 240)], fill=RULE, width=1)
for i, (t, c) in enumerate([("the web", INK), ("local files", INK),
                            ("binaries", INK), ("your shell", RED)]):
    d.text((1394, 258 + i * 34), t, font=f_sm, fill=c)
d.text((1394, 410), "all of it,", font=f_xs, fill=MUTED)
d.text((1394, 432), "not a slice", font=f_xs, fill=MUTED)

# ---- bottom: guardrails wrap everything
d.rounded_rectangle((50, 716, 1650, 790), radius=12, fill=(252, 246, 242), outline=RED, width=2)
d.text((74, 728), "Before any of that runs", font=f_box, fill=RED)
for i, g in enumerate(["no recursive delete", "no push to main", "no sudo", "no credentials", "no npm here"]):
    x = 430 + i * 236
    d.rounded_rectangle((x, 730, x + 224, 772), radius=8, fill=CARD, outline=(230, 190, 182), width=1)
    d.text((x + 12, 740), g, font=f_xs, fill=RED)

im.save(OUT / "fig-harness.png")
print("fig-harness.png three columns", im.size)
