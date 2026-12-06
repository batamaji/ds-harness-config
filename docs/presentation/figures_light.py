#!/usr/bin/env python3
"""Light, editorial figures for the deck. Cream paper, ink type, one accent."""
import pathlib
import subprocess

from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(__file__).resolve().parent / "img"
OUT.mkdir(parents=True, exist_ok=True)

BG = (250, 249, 245)
INK = (20, 18, 15)
MUTED = (111, 106, 98)
RULE = (219, 214, 203)
CARD = (255, 255, 253)
ACCENT = (201, 100, 66)
GREEN = (64, 102, 82)
AMBER = (166, 116, 36)
RED = (166, 61, 48)

SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

t = ImageFont.truetype(SERIF_B, 52)
h = ImageFont.truetype(SERIF_B, 34)
b = ImageFont.truetype(SANS, 24)
s = ImageFont.truetype(SANS, 20)
tiny = ImageFont.truetype(SANS, 17)


def logo(slug, size=44):
    png = OUT / f"logo-{slug}.png"
    if not png.exists():
        svg = f"/tmp/light-{slug}.svg"
        subprocess.run(["curl", "-s", "-o", svg, f"https://cdn.simpleicons.org/{slug}/14120F"], check=True)
        subprocess.run(["convert", "-background", "none", "-density", "600", svg,
                        "-resize", f"{size}x{size}", str(png)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return Image.open(png).convert("RGBA").resize((size, size), Image.LANCZOS)


def canvas(w, hh, title, sub=None):
    im = Image.new("RGB", (w, hh), BG)
    d = ImageDraw.Draw(im)
    d.text((70, 44), title, font=t, fill=INK)
    if sub:
        d.text((70, 120), sub, font=s, fill=MUTED)
    return im, d


def frame(d, box, accent=RULE):
    d.rounded_rectangle(box, radius=10, fill=CARD, outline=RULE, width=2)
    if accent != RULE:
        d.rectangle((box[0] + 1, box[1] + 1, box[0] + 6, box[3] - 1), fill=accent)


def stack():
    im, d = canvas(1240, 580, "What the setup is made of",
                   "Five layers. Each can change without touching the others.")
    rows = [("01", "Windows 11", "Burp Suite Pro — sees and changes web traffic", ACCENT),
            ("02", "WSL2 · Ubuntu 26.04", "the machine the agent runs commands on", GREEN),
            ("03", "Two harnesses", "Claude Code and DeepSeek Harness — the agent itself", INK),
            ("04", "75 skills · 6 tool servers", "what it knows how to do, and the tools it can hold", INK),
            ("05", "Guardrails", "rules that stop the worst actions, plus a check before it stops", RED)]
    y = 175
    for num, head, sub, colour in rows:
        frame(d, (70, y, 1170, y + 66), colour)
        d.text((92, y + 18), num, font=s, fill=colour)
        d.text((140, y + 10), head, font=h, fill=INK)
        d.text((140, y + 40), sub, font=s, fill=MUTED)
        y += 76
    im.save(OUT / "fig-stack.png")


def harnesses():
    im, d = canvas(1240, 400, "Two agents, on purpose",
                   "One refuses some legitimate work. The other continues.")
    for i, (slug, name, lines, colour) in enumerate([
        ("claude", "Claude Code", ["Claude models, Max plan", "strict safety checks",
                                   "refuses some authorised work", "harness A"], ACCENT),
        ("deepseek", "DeepSeek Harness", ["deepseek-flash model", "far fewer refusals",
                                          "runs the local tools", "harness B"], GREEN)]):
        x = 70 + i * 580
        frame(d, (x, 150, x + 540, 370), colour)
        try:
            lg = logo(slug, 48)
            im.paste(lg, (x + 24, 172), lg)
            tx = x + 88
        except Exception:
            tx = x + 24
        d.text((tx, 168), name, font=h, fill=INK)
        for j, line in enumerate(lines):
            d.text((x + 26, 226 + j * 30), line, font=s, fill=MUTED)
    im.save(OUT / "fig-harnesses.png")


def guardrails():
    im, d = canvas(1240, 520, "What actually stops it",
                   "Six rules block an action before it runs. They are not a cage.")
    guards = [("no rm -rf", "deleting a whole tree"),
              ("no push to main", "commits land on a branch"),
              ("no sudo / dd / mkfs", "nothing low level"),
              ("no npm in a pnpm repo", "one package manager"),
              ("no credentials", "keys and cloud files are off limits"),
              ("no shell rc edits", "no quiet back doors")]
    for i, (head, sub) in enumerate(guards):
        col, row = i % 3, i // 3
        x, y = 70 + col * 385, 160 + row * 112
        frame(d, (x, y, x + 365, y + 96), GREEN)
        d.text((x + 18, y + 14), head, font=h if False else ImageFont.truetype(SERIF_B, 24), fill=GREEN)
        d.text((x + 18, y + 52), sub, font=s, fill=MUTED)
    frame(d, (70, 396, 1170, 486), RED)
    d.text((92, 410), "Still missing: the sandbox", font=ImageFont.truetype(SERIF_B, 26), fill=RED)
    d.text((92, 448), "A mistake can still reach the whole laptop. A container is next.", font=s, fill=MUTED)
    im.save(OUT / "fig-guardrails.png")


def loop():
    im, d = canvas(1240, 470, "How one task runs",
                   "The last step is the one people skip.")
    steps = [("1", "Scope", "rules and\nthreat model"),
             ("2", "Goal", "one outcome,\nwritten down"),
             ("3", "Run", "tools act,\nresults return"),
             ("4", "Check", "a second agent\nmust reproduce it"),
             ("5", "Report", "findings,\nnot guesses")]
    x = 70
    for i, (num, name, sub) in enumerate(steps):
        frame(d, (x, 160, x + 210, 350), GREEN if i in (3, 4) else INK)
        d.text((x + 20, 172), num, font=s, fill=ACCENT)
        d.text((x + 20, 200), name, font=ImageFont.truetype(SERIF_B, 30), fill=INK)
        d.multiline_text((x + 20, 250), sub, font=tiny, fill=MUTED, spacing=6)
        if i < 4:
            d.line([(x + 214, 255), (x + 226, 255)], fill=(120, 114, 105), width=2)
            d.polygon([(x + 226, 255), (x + 219, 251), (x + 219, 259)], fill=(120, 114, 105))
        x += 232
    d.text((70, 390), "A finding nobody can reproduce is a false positive.",
           font=ImageFont.truetype(SERIF, 26), fill=MUTED)
    im.save(OUT / "fig-loop.png")


def timeline():
    im, d = canvas(1240, 380, "v.39 to v.46, three phases",
                   "21 September to 15 November 2026. Setup is done.")
    phases = [(1, 1, "Setup", GREEN, "done"),
              (2, 6, "Testing and evaluation", INK, "next"),
              (7, 8, "Documentation", AMBER, "planned")]
    for start, end, name, colour, status in phases:
        x0 = 70 + (start - 1) * 146
        x1 = 70 + end * 146 - 8
        frame(d, (x0, 160, x1, 320), colour)
        d.text((x0 + 16, 176), name, font=ImageFont.truetype(SERIF_B, 22), fill=colour)
        d.text((x0 + 16, 206), f"v.{38 + start}" + (f"–{38 + end}" if end != start else ""), font=tiny, fill=MUTED)
        d.text((x0 + 16, 288), status, font=tiny, fill=MUTED)
    for w in range(1, 9):
        d.text((70 + (w - 1) * 146 + 4, 330), f"v.{38 + w}", font=tiny, fill=MUTED)
    im.save(OUT / "fig-timeline.png")


if __name__ == "__main__":
    stack(); harnesses(); guardrails(); loop(); timeline()
    for p in sorted(OUT.glob("fig-*.png")):
        print(p.name, Image.open(p).size)
