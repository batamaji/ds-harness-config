#!/usr/bin/env python3
"""Render the two documentation diagrams as PNGs (no browser, no graphviz)."""
import pathlib
from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(__file__).resolve().parent / "img"
OUT.mkdir(parents=True, exist_ok=True)

BG = (17, 19, 23)
CARD = (30, 34, 40)
LINE = (90, 98, 110)
TEXT = (228, 232, 238)
DIM = (150, 158, 170)
ACCENT = (94, 180, 255)
ACCENT2 = (110, 216, 160)
WARN = (255, 176, 92)

F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
title = ImageFont.truetype(FB, 30)
h = ImageFont.truetype(FB, 19)
body = ImageFont.truetype(F, 16)
small = ImageFont.truetype(F, 14)


def card(d, box, heading, lines, colour=ACCENT):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=14, fill=CARD, outline=LINE, width=1)
    d.rectangle((x0, y0, x0 + 4, y1), fill=colour)
    d.text((x0 + 18, y0 + 14), heading, font=h, fill=colour)
    y = y0 + 44
    for line in lines:
        d.text((x0 + 18, y), line, font=small, fill=DIM)
        y += 21


def arrow(d, start, end, label="", colour=LINE, dashed=False):
    d.line([start, end], fill=colour, width=2)
    (x0, y0), (x1, y1) = start, end
    if x1 > x0:
        d.polygon([(x1, y1), (x1 - 9, y1 - 5), (x1 - 9, y1 + 5)], fill=colour)
    elif x1 < x0:
        d.polygon([(x1, y1), (x1 + 9, y1 - 5), (x1 + 9, y1 + 5)], fill=colour)
    elif y1 > y0:
        d.polygon([(x1, y1), (x1 - 5, y1 - 9), (x1 + 5, y1 - 9)], fill=colour)
    else:
        d.polygon([(x1, y1), (x1 - 5, y1 + 9), (x1 + 5, y1 + 9)], fill=colour)
    if label:
        mx, my = (x0 + x1) // 2, (y0 + y1) // 2
        tw = d.textlength(label, font=small)
        d.rectangle((mx - tw / 2 - 6, my - 10, mx + tw / 2 + 6, my + 10), fill=BG)
        d.text((mx - tw / 2, my - 8), label, font=small, fill=colour)


def architecture():
    W, H = 1240, 700
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((40, 30), "AI hacking agent — runtime layout", font=title, fill=TEXT)
    d.text((40, 72), "WSL and Windows share loopback (mirrored networking), so every arrow is 127.0.0.1",
           font=small, fill=DIM)

    # Windows side
    d.rounded_rectangle((40, 120, 420, 640), radius=18, outline=(70, 90, 120), width=2)
    d.text((60, 134), "WINDOWS", font=h, fill=DIM)
    card(d, (62, 170, 398, 300), "Burp Suite Pro",
         ["proxy listener  127.0.0.1:8080", "MCP extension   127.0.0.1:9876",
          "SSE served at /  (not /sse)"])
    card(d, (62, 330, 398, 450), "Repeater · Intruder · Scanner",
         ["28 MCP tools exposed", "Collaborator for OOB"], colour=ACCENT2)
    card(d, (62, 480, 398, 600), "Project files",
         [".burp saved on the Windows disk", "parsed offline by the burp skill"],
         colour=ACCENT2)

    # WSL side
    d.rounded_rectangle((470, 120, 1200, 640), radius=18, outline=(70, 90, 120), width=2)
    d.text((490, 134), "WSL", font=h, fill=DIM)
    card(d, (492, 170, 800, 320), "DSH web  :3080",
         ["agent loop · goal loop", "75 skills · 6 hook commands",
          "permission preset: full access"])
    card(d, (820, 170, 1178, 320), "Instructions & skills",
         ["~/.dsh/AGENTS.md", "41 Trail of Bits + 6 curated", "+ 14 local + 12 CTF"],
         colour=ACCENT2)
    card(d, (492, 350, 800, 500), "MCP clients",
         ["context7 · exa  (docs, search)", "pyghidra · serena  (RE, symbols)",
          "burp  (via SSE→stdio bridge)"], colour=WARN)
    card(d, (820, 350, 1178, 500), "Toolchain",
         ["recon: subfinder httpx katana gau", "fuzz: ffuf arjun nuclei",
          "RE: radare2 ghidra jadx", "web: sqlmap  lists: SecLists"], colour=WARN)
    card(d, (492, 530, 1178, 618), "Guardrails",
         ["PreToolUse: rm -rf · push main · sudo/dd · npm-in-pnpm · credential paths · shell rc",
          "Stop hook: one completion challenge · pnpm cooldown 24h · telemetry off"],
         colour=WARN)

    arrow(d, (398, 235), (492, 235), "proxy 8080")
    arrow(d, (398, 390), (492, 395), "MCP SSE", colour=WARN)
    im.save(OUT / "architecture.png")


def loop():
    W, H = 1240, 520
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((40, 30), "Engagement loop", font=title, fill=TEXT)
    d.text((40, 72), "Each box is a skill or a command; the loop closes only when a second agent reproduces the finding",
           font=small, fill=DIM)

    steps = [
        ("1  Scope", ["rules of engagement", "threat model"]),
        ("2  Goal", ["draft · red-team", "/goal <objective>"]),
        ("3  Run", ["burp-on · ffuf", "mcp__burp__* · ghidra"]),
        ("4  Validate", ["fp-check", "independent judge"]),
        ("5  Report", ["findings/F-001", "human filter"]),
    ]
    x = 40
    for i, (head, lines) in enumerate(steps):
        colour = ACCENT2 if i in (3, 4) else ACCENT
        card(d, (x, 130, x + 200, 300), head, lines, colour=colour)
        if i:
            arrow(d, (x - 34, 215), (x - 6, 215))
        x += 234

    d.rounded_rectangle((40, 350, 1160, 450), radius=14, fill=CARD, outline=LINE, width=1)
    d.text((60, 366), "Why 4 is not optional", font=h, fill=ACCENT2)
    d.text((60, 398), "A finding nobody could reproduce is a false positive, and one of those costs credibility on every other finding in the report.",
           font=small, fill=DIM)
    d.text((60, 420), "The finder never judges its own work; a fresh subagent must trigger it independently, and both passes must agree.",
           font=small, fill=DIM)

    im.save(OUT / "engagement-loop.png")


if __name__ == "__main__":
    architecture()
    loop()
    for p in sorted(OUT.glob("*.png")):
        print(p, Image.open(p).size)
