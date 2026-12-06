---
name: slides
description: Builds a presentation deck as rendered slides assembled into a 16:9 pptx with speaker notes and timings. Use when asked for a deck, slides, a talk, or a presentation, especially when it must be checked visually before delivery.
whenToUse: Load when producing a .pptx, or when an existing deck needs a restyle or new figures.
---

# Slides

Two working examples live in `docs/presentation/`:

- `build.py` — renders 17 slides at 1920×1080, assembles the pptx, writes notes
- `figures_light.py` — the figure generator (cream paper, ink type, one accent)

Copy both, change the `SPECS` list and the figure functions. Do not start from a blank
python-pptx deck.

## Why render, not shape

Native python-pptx shapes cannot be checked without an office suite, and this machine
has no LibreOffice. Rendering each slide as an image means:

- every slide can be **viewed** before it is handed over
- the deck looks identical in PowerPoint, Keynote and Google Slides
- the cost is that text is **not editable** in PowerPoint

Say that trade-off out loud when delivering. If the user needs editable text, build
native shapes and warn that layout is unverified.

## The method

1. **Outline first, in words.** One idea per slide, 14–18 slides for fifteen minutes.
   Get the order agreed before rendering anything.
2. **Write `SPECS`**: a list of `(draw_function, seconds, speaker_notes)`. The seconds
   must sum to the talk length; assert it.
3. **Render and look.** Open the PNGs. Fix spacing, not font sizes.
4. **Assemble** at `Inches(13.333) × Inches(7.5)`, one full-bleed picture per slide,
   notes attached to each.
5. **Report** slide count, digest, total seconds, file size.

```bash
uv run --with python-pptx --with pillow python docs/presentation/build.py
```

## Defaults that work

| Choice | Value | Why |
|---|---|---|
| Canvas | 1920×1080 | 16:9, matches pptx exactly |
| Paper | `#FAF9F5` cream | warmer than white, reads as editorial |
| Ink | `#14120F` | near-black, softer than pure black |
| Accent | `#C96442` terracotta | one accent only; more looks like a template |
| Headline | Liberation Serif Bold, 62–96px | serif headlines are what make it look designed |
| Body | DejaVu Sans, 24–31px | sans body stays legible at projector size |
| Voice | sentence case, kicker in small caps | "The problem", not "THE PROBLEM" |

## Checks before delivering

- ≤ 45 words of body text per slide; if a slide needs more, it is two slides
- notes sum to the target time, and each note says what to *say*, not what is written
- one figure per concept, cropped so its own title does not repeat the slide title
- at least one slide admits what is not done; credibility lives there
- the closing slide has one line and no bullet points

## Pitfalls

- **Duplicate headings.** Figures generated with their own title repeat the slide's.
  Crop the top ~150px when embedding.
- **Upscaling.** A 1240px figure on a 1920px canvas stays centred and small; that reads
  as deliberate only if every figure is treated the same way.
- **Unlicensed images.** Brand marks via simple-icons are CC0; blog figures are not.
  Redraw instead of hotlinking.
- **No screenshots of your own work.** Diagrams prove understanding; a screenshot proves
  the thing runs. Ask for them early.
