#!/usr/bin/env python3
"""Build the AI Hacking Agent 101 deck — light editorial style.

Slides render to 1920x1080 PNGs, then assemble into a 16:9 pptx with notes.
Rendering first is deliberate: no LibreOffice here, so native shapes could not be
checked before delivery.

Run: uv run --with python-pptx --with pillow python docs/presentation/build.py
"""
import hashlib
import pathlib

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Inches

HERE = pathlib.Path(__file__).resolve().parent
SLIDES = HERE / "slides"
IMG = HERE / "img"
OUT = HERE / "AI-Hacking-Agent-101.pptx"

W, H = 1920, 1080
BG = (250, 249, 245)
INK = (20, 18, 15)
MUTED = (111, 106, 98)
RULE = (215, 210, 199)
ACCENT = (201, 100, 66)
BLUE = (87, 134, 254)
GREEN = (64, 102, 82)
AMBER = (166, 116, 36)
RED = (166, 61, 48)

SB = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SR = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

f_title = ImageFont.truetype(SB, 96)
f_h2 = ImageFont.truetype(SB, 62)
f_h3 = ImageFont.truetype(SB, 40)
f_kick = ImageFont.truetype(SANS, 21)
f_body = ImageFont.truetype(SANS, 31)
f_small = ImageFont.truetype(SANS, 24)
f_foot = ImageFont.truetype(SANS, 17)
f_num = ImageFont.truetype(SB, 150)


def new(n):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.line([(90, H - 74), (W - 90, H - 74)], fill=RULE, width=1)
    d.text((90, H - 60), "AI Hacking Agent 101   ·   Abubakar Mvunye", font=f_foot, fill=MUTED)
    if n:
        d.text((W - 120, H - 60), str(n), font=f_foot, fill=MUTED)
    return im, d


def wrap(d, text, font, width):
    out, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if d.textlength(trial, font=font) <= width:
            cur = trial
        else:
            out.append(cur)
            cur = word
    if cur:
        out.append(cur)
    return out


def para(d, text, x, y, width, font=f_body, fill=MUTED, gap=12):
    for line in wrap(d, text, font, width):
        d.text((x, y), line, font=font, fill=fill)
        y += font.size + gap
    return y


def head(d, kicker, title, colour=ACCENT):
    d.text((90, 76), kicker.upper(), font=f_kick, fill=colour)
    d.text((90, 108), title, font=f_h2, fill=colour)


def figure(name, max_w=1480, max_h=600, crop_top=0):
    im = Image.open(IMG / name).convert("RGB")
    if crop_top:
        im = im.crop((0, crop_top, im.width, im.height))
    r = min(max_w / im.width, max_h / im.height, 1)
    return im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)


def figure_slide(kicker, title, name, colour=ACCENT, lead=None, crop_top=150, max_h=600, max_w=1480):
    def draw(n):
        im, d = new(n)
        head(d, kicker, title, colour)
        y = 205
        if lead:
            y = para(d, lead, 90, y, 1420) + 18
        pic = figure(name, max_w=max_w, max_h=max_h, crop_top=crop_top)
        y += max(0, (980 - y - pic.height) // 2)
        im.paste(pic, ((W - pic.width) // 2, y))
        return im
    return draw


def card(d, box, colour=RULE):
    d.rounded_rectangle(box, radius=8, fill=(255, 255, 253), outline=RULE, width=2)
    if colour != RULE:
        d.rectangle((box[0] + 1, box[1] + 1, box[0] + 5, box[3] - 1), fill=colour)


def s_title(n):
    im, d = new(n)
    d.text((120, 250), "AI Hacking Agent 101", font=f_title, fill=ACCENT)
    para(d, "Can an AI agent do security testing on its own? I built one, and I am testing it.",
         120, 380, 1300, font=ImageFont.truetype(SANS, 38), fill=MUTED)
    d.line([(122, 500), (700, 500)], fill=INK, width=2)
    d.text((120, 525), "Abubakar Mvunye", font=ImageFont.truetype(SANS, 25), fill=INK)
    d.text((120, 562), "Supervisor: Ala Sarah Alaqra   ·   Information Systems, Practical Project",
           font=f_small, fill=MUTED)
    for i, nm in enumerate(["claude", "deepseek", "ubuntu"]):
        p = IMG / f"logo-{nm}.png"
        if p.exists():
            lg = Image.open(p).convert("RGBA").resize((54, 54), Image.LANCZOS)
            im.paste(lg, (120 + i * 78, 640), lg)
    tob = IMG / "logo-tob.png"
    if tob.exists():
        lg = Image.open(tob).convert("RGBA").resize((104, 104), Image.LANCZOS)
        im.paste(lg, (1508, 812), lg)
    tux = IMG / "logo-linux.png"
    if tux.exists():
        lg = Image.open(tux).convert("RGBA")
        h = 168
        lg = lg.resize((int(lg.width * h / lg.height), h), Image.LANCZOS)
        im.paste(lg, (1680, 776), lg)
    return im


def s_problem(n):
    im, d = new(n)
    head(d, "The problem", "Security testing is a slow loop with a person in it", AMBER)
    para(d, "Run a tool. Read the output. Guess the next step. Repeat. One lab can take a day, sometimes weeks.",
         90, 215, 1400)
    steps = ["run a tool", "read the output", "guess the next", "repeat"]
    x = 90
    for i, s in enumerate(steps):
        card(d, (x, 400, x + 380, 520))
        d.text((x + 34, 442), s, font=ImageFont.truetype(SB, 34), fill=INK)
        if i < 3:
            d.line([(x + 392, 460), (x + 414, 460)], fill=(140, 134, 124), width=2)
            d.polygon([(x + 414, 460), (x + 405, 455), (x + 405, 465)], fill=(140, 134, 124))
        x += 428
    d.text((90, 600), "That is the loop I want to hand to a machine, carefully.",
           font=ImageFont.truetype(SR, 38), fill=GREEN)
    return im


def s_agent(n):
    im, d = new(n)
    head(d, "Plain English", "A chatbot answers. An agent acts.", GREEN)
    card(d, (90, 250, 900, 690), MUTED)
    d.text((130, 280), "CHATBOT", font=f_kick, fill=MUTED)
    for i, line in enumerate(["You ask", "It writes an answer", "Stop."]):
        d.text((130, 340 + i * 62), line, font=ImageFont.truetype(SR, 38), fill=INK)
    card(d, (1010, 250, 1830, 690), GREEN)
    d.text((1050, 280), "AGENT", font=f_kick, fill=GREEN)
    for i, line in enumerate(["You give a goal", "It picks tools", "It reads results",
                              "It changes course", "It keeps going"]):
        d.text((1050, 340 + i * 62), line, font=ImageFont.truetype(SR, 38), fill=INK)
    d.text((90, 740), "The difference is not the model. It is the loop around it.",
           font=ImageFont.truetype(SR, 38), fill=GREEN)
    return im


def s_scorecard(n):
    im, d = new(n)
    head(d, "What I built", "Does it hold up? The eight parts of a harness", ACCENT)
    fields = [
        ("Contract", "strong", GREEN, "objective, scope, approval list"),
        ("Context", "strong", GREEN, "a map first, detail on demand"),
        ("Tools", "strong", GREEN, "5 servers, 28 Burp tools, timeouts"),
        ("State", "good", GREEN, "facts, decisions, lessons written down"),
        ("Policy", "partial", AMBER, "six rules, but no container yet"),
        ("Verification", "enforced", GREEN, "cannot finish while the check fails"),
        ("Recovery", "written", AMBER, "failure classes, bounded retries"),
        ("Observability", "partial", AMBER, "receipt exists, no live command log"),
    ]
    for i, (name, state, colour, note) in enumerate(fields):
        col, row = i % 2, i // 2
        x = 90 + col * 900
        y = 250 + row * 158
        d.ellipse((x, y + 12, x + 22, y + 34), fill=colour)
        d.text((x + 40, y), name, font=ImageFont.truetype(SB, 40), fill=INK)
        d.text((x + 40, y + 56), state, font=ImageFont.truetype(SANS, 22), fill=colour)
        d.text((x + 40, y + 90), note, font=ImageFont.truetype(SANS, 23), fill=MUTED)
    d.text((90, 930), "Seven of eight are real. The last one is a switch I have not turned on yet.",
           font=ImageFont.truetype(SR, 34), fill=INK)
    return im


def s_meme(n):
    im, d = new(n)
    head(d, "The honest version", "Why two agents, really")
    para(d, "One refuses. You ask the other one. That is the whole design.",
         90, 215, 900, font=ImageFont.truetype(SR, 34), fill=INK)
    para(d, "It is not elegant, but it is what the tools force, and I would rather say it before someone asks.",
         90, 330, 900)
    meme = Image.open(IMG / "meme-two-agents.jpeg").convert("RGB")
    r = min(740 / meme.width, 620 / meme.height)
    meme = meme.resize((int(meme.width * r), int(meme.height * r)), Image.LANCZOS)
    im.paste(meme, (1080, 250))
    d.text((1080, 250 + meme.height + 16), "Not my diagram. Widely circulating.",
           font=f_foot, fill=MUTED)
    return im


def s_skills(n):
    im, d = new(n)
    head(d, "What it knows", "72 written guides, called skills", ACCENT)
    para(d, "A skill is a document the agent loads when a task matches. It holds the method, and it narrows what the agent is allowed to reach for.",
         90, 215, 1450)
    rows = [("Trail of Bits, attached to this setup", 42, ACCENT), ("CTF skills", 12, GREEN),
            ("Written for this project", 11, AMBER), ("Curated third-party", 6, MUTED),
            ("Shipped with the harness", 4, BLUE)]
    y = 400
    for label, count, colour in rows:
        d.text((90, y + 6), label, font=f_small, fill=MUTED)
        d.rectangle((600, y, 600 + count * 26, y + 30), fill=colour)
        d.text((615 + count * 26, y + 2), str(count), font=f_small, fill=colour)
        y += 66
    d.text((90, 760), "Before: 11 skills. Now: 72.", font=ImageFont.truetype(SR, 38), fill=INK)
    return im


def s_tools(n):
    im, d = new(n)
    head(d, "What it can hold", "Five tool servers", AMBER)
    para(d, "A skill is what the agent knows. A tool server is what it can actually touch. You need both.",
         90, 215, 1450)
    tools = [("Burp Suite", "sees and changes web traffic · 28 tools"),
             ("Context7", "current library documentation"),
             ("Exa", "web search, with clean text"),
             ("pyghidra", "takes binaries apart"),
             ("Serena", "finds code by name, not by line")]
    y = 330
    for name, what in tools:
        d.line([(90, y - 12), (1830, y - 12)], fill=RULE, width=1)
        d.text((90, y), name, font=f_h3, fill=INK)
        d.text((560, y + 8), what, font=f_small, fill=MUTED)
        y += 96
    return im


def s_proof(n):
    im, d = new(n)
    head(d, "Early proof", "It has already solved three real challenges", GREEN)
    para(d, "Intigriti publishes one web challenge a month. The agent solved three in a row, end to end.",
         90, 215, 880)
    for i, (num, label, sub, colour) in enumerate([
            ("3", "challenges", "solved end to end", GREEN),
            ("1–3", "months old", "so not in training data", GREEN),
            ("0", "measurements", "so far. That is next.", AMBER)]):
        y = 330 + i * 170
        d.text((90, y), num, font=ImageFont.truetype(SB, 58), fill=colour)
        d.text((90, y + 72), label, font=f_h3, fill=INK)
        d.text((90, y + 114), sub, font=f_small, fill=MUTED)
    shot = Image.open(IMG / "shot-intigriti.png").convert("RGB")
    sw = 840
    shot = shot.resize((sw, int(shot.height * sw / shot.width)), Image.LANCZOS)
    im.paste(shot, (960, 280))
    d.rectangle((960, 280, 960 + sw, 280 + shot.height), outline=RULE, width=2)
    d.text((960, 280 + shot.height + 14), "Intigriti profile: 3 accepted, 100% valid, rank 2,517",
           font=f_foot, fill=MUTED)
    d.text((90, 880), "Three solves is an anecdote, not a dataset.",
           font=ImageFont.truetype(SR, 34), fill=MUTED)
    return im


def s_why(n):
    im, d = new(n)
    head(d, "Why it matters", "Cost and control")
    for i, (tag, body, colour) in enumerate([
            ("MONEY", "If one attack attempt costs almost nothing, the defender still pays what they always paid. How wide is that gap?", ACCENT),
            ("CONTROL", "An agent with a shell and a security toolkit is a powerful system with nobody watching. What limits it?", RED)]):
        x = 90 + i * 900
        d.line([(x, 260), (x + 840, 260)], fill=colour, width=3)
        d.text((x, 285), tag, font=f_kick, fill=colour)
        para(d, body, x, 330, 800, font=ImageFont.truetype(SANS, 30), fill=INK)
    return im


def s_where(n):
    im, d = new(n)
    head(d, "Where I am", "Setup done, testing next", AMBER)
    para(d, "Eight weeks, ISO v.39 to v.46. The build is finished. The measurement has not started.",
         90, 205, 1500)
    tl = Image.open(IMG / "fig-timeline.png").convert("RGB")
    tw = 1060
    tl = tl.resize((tw, int(tl.height * tw / tl.width)), Image.LANCZOS)
    im.paste(tl, (90, 330))
    d.text((90, 330 + tl.height + 18), "The plan, in ISO weeks.", font=ImageFont.truetype(SR, 30), fill=MUTED)
    shot = Image.open(IMG / "shot-tryhackme.png").convert("RGB")
    sw = 760
    shot = shot.resize((sw, int(shot.height * sw / shot.width)), Image.LANCZOS)
    im.paste(shot, (1150, 320))
    d.rectangle((1150, 320, 1150 + sw, 320 + shot.height), outline=RULE, width=2)
    d.text((1150, 320 + shot.height + 14),
           "TryHackMe: 1,593 events this year, 61 capability, top 1%",
           font=f_foot, fill=MUTED)
    return im


def s_measure(n):
    im, d = new(n)
    head(d, "Next phase", "Three questions I will answer with numbers", AMBER)
    qs = [("Q1", "Does it work?", "How many of 12–15 labs it solves, by type and difficulty."),
          ("Q2", "What does it cost?", "Time, tokens, and how often I have to step in."),
          ("Q3", "Where does it fail?", "The cases it cannot do, and what the human still does.")]
    y = 280
    for tag, q, sub in qs:
        d.line([(90, y), (1830, y)], fill=RULE, width=1)
        d.text((90, y + 20), tag, font=f_kick, fill=AMBER)
        d.text((200, y + 10), q, font=f_h3, fill=INK)
        d.text((200, y + 66), sub, font=f_small, fill=MUTED)
        y += 180
    return im


def s_open(n):
    im, d = new(n)
    head(d, "Still working out", "Three things I do not have answers for", RED)
    items = [("The agent can reach the whole laptop",
              "Six rules block the worst actions, but rules are not a wall. A container is next."),
             ("It sometimes refuses real work",
              "Safety filters cannot tell a practice lab from a real target."),
             ("Repetition is not reliability",
              "The same task can succeed once and fail the next. One number would be dishonest.")]
    y = 270
    for title, sub in items:
        d.line([(90, y), (1120, y)], fill=RULE, width=1)
        d.text((90, y + 20), title, font=ImageFont.truetype(SB, 34), fill=INK)
        para(d, sub, 90, y + 72, 1000, font=ImageFont.truetype(SANS, 24), fill=MUTED)
        y += 190
    com = Image.open(IMG / "comic-automation.png").convert("RGB")
    cw = 470
    com = com.resize((cw, int(com.height * cw / com.width)), Image.LANCZOS)
    im.paste(com, (1330, 270))
    d.text((1330, 270 + com.height + 14), "xkcd 1319 — CC BY-NC 2.5, by Randall Munroe",
           font=f_foot, fill=MUTED)
    return im


def s_questions(n):
    im, d = new(n)
    head(d, "Your turn", "Three questions I would like you to answer", GREEN)
    qs = [("A system, not a model",
           "What does the harness give me that a clever prompt does not?"),
          ("Correct or just plausible",
           "If an agent reports a result, how would you tell the two apart?"),
          ("Who is responsible",
           "The agent acts. Who owns the mistake when it is wrong?")]
    y = 260
    for i, (kicker, q) in enumerate(qs):
        d.text((90, y), str(i + 1), font=ImageFont.truetype(SB, 54), fill=GREEN)
        d.text((190, y + 8), kicker, font=f_small, fill=MUTED)
        para(d, q, 190, y + 44, 1560, font=ImageFont.truetype(SR, 40), fill=INK)
        y += 240
    d.text((90, 940), "None of these need a security background.", font=ImageFont.truetype(SR, 28), fill=MUTED)
    return im


def s_close(n):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = int(250 - 18 * t + 4 * t * t)
        d.line([(0, y), (W, y)], fill=(c, c - 1, c - 5))
    box = 104
    x0, y0 = (W - box) // 2, 330
    d.rounded_rectangle((x0, y0, x0 + box, y0 + box), radius=24, fill=ACCENT)
    d.text((x0 + box // 2 - 2, y0 + box // 2 + 2), ">_", font=ImageFont.truetype(SANS, 38),
           fill=BG, anchor="mm")
    d.text((W // 2, 440), "Thank you", font=ImageFont.truetype(SR, 120), fill=INK, anchor="ma")
    d.text((W // 2, 620), "Questions, doubts, and better ideas are all welcome.",
           font=ImageFont.truetype(SR, 34), fill=MUTED, anchor="ma")
    return im


def s_comic(n):
    im, d = new(n)
    head(d, "And the honest caveat", "The weakest link is never the tool", RED)
    para(d, "Everything on the previous slide stops a mistake. None of it stops a person who has your laptop.",
         90, 215, 820, font=ImageFont.truetype(SR, 32), fill=INK)
    para(d, "That is why the sandbox matters more than any rule I wrote: it changes what is physically reachable, "
            "not just what is polite.", 90, 400, 820)
    comic = Image.open(IMG / "comic-wrench.png").convert("RGB")
    cw = 820
    comic = comic.resize((cw, int(comic.height * cw / comic.width)), Image.LANCZOS)
    im.paste(comic, (980, 250))
    d.text((980, 250 + comic.height + 16), "xkcd 538, \"Security\" — CC BY-NC 2.5, by Randall Munroe",
           font=f_foot, fill=MUTED)
    return im



SPECS = [
    (s_title, 45, "Do not read the title. Ask the question out loud, then say what you did: built one, and started testing it. 45 seconds."),
    (figure_slide("Before we start", "Model, agent, harness", "fig-definitions.png", ACCENT, None, 0, 700, 1700),
     45, "Define the three words before using them, because the rest of the talk assumes them. "
         "Model: the reasoning engine. It has no tools and no memory of your files. "
         "Harness: everything around it — tools, rules, written state, checks. "
         "Agent = model + harness, running in a loop. The line at the bottom is the thesis: a better prompt "
         "changes one attempt, a better harness changes every attempt. 45 seconds. "
         "The framing is from OpenAI's harness-engineering post and Lunar's write-up of it."),
    (s_problem, 40, "Describe the loop without jargon. Anyone who has debugged something knows run-read-guess. 40 seconds."),
    (s_agent, 75, "The key slide for a non-technical room. A chatbot stops when it answers; an agent keeps going. Point at the right column. 75 seconds."),
    (figure_slide("What I built", "The whole harness, in one page", "fig-harness.png", ACCENT, None, 0, 740),
     65, "This is the only dense slide in the deck, so walk it top to bottom and do not read every label. "
         "One request goes in, the harness decides, skills and tools do the work, and the guardrails sit underneath everything. "
         "65 seconds.\n\nMermaid source for the same picture:\n"
         "flowchart TB\n  U[You] --> D[DSH web :3080]\n  D --> L[agent loop + goal loop]\n"
         "  L --> H{two harnesses}\n  H --> C[Claude Code]\n  H --> S[DeepSeek Harness]\n"
         "  L --> K[75 skills]\n  L --> M[6 MCP servers]\n  M --> B[Burp :8080 proxy / :9876 MCP]\n"
         "  L --> G[guardrails: 6 hooks, stop check, cooldown]"),
    (s_scorecard, 25, "Eight parts of a harness, and where each one stands. Say the line at the bottom out loud: seven real, one switch away. 25 seconds."),
    (s_meme, 45, "Show the meme. Let them laugh, then say the serious sentence: it is not elegant, and it is what the tools force. 45 seconds."),
    (figure_slide("Two agents", "One refuses. The other continues.", "fig-harnesses.png", ACCENT,
                  "Claude is stricter. DeepSeek is looser. Having both is a design decision, not a workaround."),
     50, "Be fair to both agents: the strict one is not broken, it is doing its job. 50 seconds."),
    (s_skills, 55, "Explain a skill as a written recipe, not code. Anyone in the room could write one. 55 seconds."),
    (s_tools, 55, "A skill is what it knows; a tool server is what it can hold. Burp is the one that sees real traffic. 55 seconds."),
    (figure_slide("How a task runs", "Goal, run, check, report", "fig-loop.png", GREEN,
                  "The last step is the one people skip. A second agent must reproduce the result before it counts."),
     60, "The most important slide for credibility. Say clearly: the agent that found it does not approve it. 60 seconds."),
    (figure_slide("What stops it", "Six rules, and one honest gap", "fig-guardrails.png", RED,
                  "Rules block the worst actions before they run. The sandbox is still missing, and I say so."),
     60, "Read two or three rules aloud, not all six. Then point at the red box: it can still reach the laptop. 60 seconds."),
    (s_proof, 60, "Three challenges solved end to end. Explain why recency matters: older ones sit in the training data. Then the honest part: three is not a result. 60 seconds."),
    (s_why, 40, "This is why an Information Systems student cares: cost and control, not cool tools. 40 seconds."),
    (s_where, 45, "Point at the three phases. Say plainly: this is a progress talk, not a results talk. 45 seconds."),
    (s_measure, 55, "Name the three questions and what data answers each. Do not promise results you do not have. 55 seconds."),
    (s_open, 40, "Admit the three problems. Non-technical audiences trust this slide more than any success slide. 40 seconds."),
    (s_comic, 40, "One line only: the rules stop mistakes, not a person. Then move to the questions. 40 seconds."),
    (s_questions, None, "Hand over. Read each question, then stop talking. Budget the full fifteen minutes here. The room is informatics students, not security people, so expect questions about systems rather than exploits. Prepared answers:\n- What does the harness add over a good prompt? A prompt changes one attempt; the harness changes every attempt: tools, written state, checks that must pass, and a rule layer that runs before an action.\n- How do you tell correct from plausible? Reproduce it. A second agent, or a person, runs the same steps from a clean state. If it cannot be reproduced, it is a false positive, however good the write-up is.\n- Does it need special hardware? No. It runs on the laptop: a Windows machine with Burp, Ubuntu in WSL, and two agents.\n- What does it cost per task? Time and tokens per run, plus the human minutes spent checking. That ratio is the metric I am measuring next, not raw solves.\n- Is this just prompt engineering? No. Most of the work is the environment: what tools exist, what state persists, what is checked, and what is blocked.\n- Could it do normal software work? Yes, and most of what I built is not security-specific. The security skills are files the agent loads when a task matches.\n- Why not just use an existing scanner? A scanner reports signatures. This reads the code, forms a hypothesis, and then has to prove it. The scanner is one of the tools it can call.\n- What happens when the model changes? That is the open risk. The harness is the part I control, which is exactly why I measured it separately from the model."),
    (s_close, None, "One line, then silence. Do not fill the room."),
]


def build():
    SLIDES.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    for i, (fn, _secs, notes) in enumerate(SPECS, start=1):
        fn(i).save(SLIDES / f"slide-{i:02d}.png")
        s = prs.slides.add_slide(blank)
        s.shapes.add_picture(str(SLIDES / f"slide-{i:02d}.png"), 0, 0,
                             width=prs.slide_width, height=prs.slide_height)
        s.notes_slide.notes_text_frame.text = notes
    prs.core_properties.title = "AI Hacking Agent 101"
    prs.core_properties.author = "Abubakar Mvunye"
    prs.core_properties.subject = "Information Systems practical project"
    prs.save(OUT)


if __name__ == "__main__":
    build()
    names = sorted(p.name for p in SLIDES.glob("*.png"))
    digest = hashlib.sha256()
    for n in names:
        digest.update((SLIDES / n).read_bytes())
    secs = sum(s for _, s, _ in SPECS if s)
    print(f"slides : {len(names)}")
    print(f"digest : {digest.hexdigest()[:16]}")
    print(f"talk   : {secs}s = {secs / 60:.1f} min")
    print(f"pptx   : {OUT.stat().st_size // 1024} KB")
