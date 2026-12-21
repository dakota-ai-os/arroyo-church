# Arroyo sermon thumbnails

**Automated + manual.** A weekly job preps the pastor image and drops it into Canva;
you do the final composite in Canva (full control) and upload to YouTube.

```
Thu 8:37am  pastor_weekly.py  →  next screenshot → upscale + cutout → into Canva Uploads
Sunday      you, in Canva     →  open template → drop pastor in → edit hook → export 1280×720 → YouTube
```

## What we actually use now: `cutout_thumb.py` + a weekly look rotation

Since 2026-09-13 thumbnails are code-rendered by `cutout_thumb.py` (real stage frame, rembg cutout of
the pastor, text behind him). The Canva flow below is the older method, kept for reference.

**From the 12/27 sermon on, the look changes every Sunday** (Dakota, 2026-12-20: "mix and match every
Sunday and change the colors as well ... change the side every Sunday that Josh sits on"):

```
python3 next_style.py            # -> e.g. "--style impact-bar --palette teal --side left"
python3 cutout_thumb.py --src <frame> --l1 ... --l2 ... --eyebrow ... <the week's colour-grade flags> \
        --style impact-bar --palette teal --side left --out out/<week>/thumb.png
#   it prints CONTRAST ok / LOW. LOW = that colour melts into this week's wall:
python3 next_style.py --skip teal   # and re-render with the palette it gives
python3 next_style.py --record 2026-12-27 --style impact-bar --palette teal --side left --video <id>
```

- **Styles**: `impact-bar` (Impact, last line on a solid colour bar that runs off the outer edge),
  `fraunces` (Fraunces Black, the website's own heading family, white / coloured line; added 12/21),
  `black-bar` (Arial Black, same bar as impact-bar), `rockwell` (Rockwell slab, white / coloured line).
  `impact` (the old plain two-colour look) still works but is not in the rotation.
- **Palettes**: `teal` (the website's river teal), `gold`, `brick`, `navy`. Navy is for the bar styles
  only (its pale text line is too close to white on its own), and Fraunces uses only gold and teal (brick
  matched the wood wall and failed contrast on the curtain). Defined in `cutout_thumb.py` `PALETTES`.
- **Fonts**: everything is a macOS system font except Fraunces, which lives in `fonts/` (free, SIL Open
  Font License, from Google Fonts; the licence is `fonts/Fraunces-OFL.txt` and must stay beside it). It
  is a variable font: `FONTS["fraunces"]` sets its axes (Black, optical size 80: the 144 display cut's
  thin strokes vanished under the shadow at phone size). `--axes 'SOFT=100'` overrides one for a test.
- **Side**: `--side left` puts the pastor on the left (never mirrored), the title flush right, the
  eyebrow and logo on the right. On those weeks pick a frame where he faces camera right (into the
  title). `--face-x` is measured from the title's side, so the usual numbers still work.
- The picker follows an 8-week cycle of style + side (`SEQ` in `next_style.py`): the side flips every
  week, and every style comes up on both sides. Each week's colour is never last week's, avoids the week
  before's when it can, and goes to the colour that style has gone longest without. History:
  `style-history.json`.
- With none of the new flags, `cutout_thumb.py` renders the old Impact white/gold pixel for pixel.

## The weekly automation (older Canva flow)

- **Scheduled task** `arroyo-pastor-thumbnail` (Claude Code → Scheduled), runs Thursdays.
  It runs `pastor_weekly.py`, then uploads the 3 results into your Canva **Uploads**.
- **`pastor_weekly.py`** — picks the **next** screenshot from `pastor-library/` (rotation
  tracked in `rotation.json`), then produces and hosts two versions:
  1. **FULL** — upscaled/enhanced, real stage background
  2. **CUTOUT** — transparent background (rembg)
  The **series green background** + its **feathered-edge** version are static assets
  already in Canva Uploads (same every week, so not regenerated here).
- Runs on your Mac when Claude Code is open (or next launch). Uses `tools/media-gen`
  (kie.ai) for the upscale and `rembg` for the cutout.

## Your Sunday step (~2 min, any computer, no install)

1. In Canva, duplicate **"⚙️ Thumbnail Template — Transformational Stories"**.
2. From **Uploads**, drag the pastor (full or cutout) onto the right, and the
   feathered green over the left so its edge blends into him.
3. Change the hook text (Brixton, `#f47524`), tweak scripture/eyebrows.
4. Export 1280×720 → set as the YouTube thumbnail.

## Rotating his image week to week

`pastor-library/` holds the screenshots; each week the job uses the next one.
**Add more** by dropping PNGs into `pastor-library/` (or hand them to Claude) — they
join the rotation automatically.

## Text strategy

See `COPY-PROMPT.md` — thumbnail = a short benefit **hook**; the YouTube title field
is a separate, longer, searchable line.

## Files

- `cutout_thumb.py` — the thumbnail renderer in use since 2026-09-13 (type options: `--help`)
- `next_style.py` + `style-history.json` — the weekly look rotation (since 2026-12-27)
- `pastor_weekly.py` — the weekly pastor-prep script (older Canva pipeline)
- `pastor-library/` — Josh screenshots (rotation source)
- `rotation.json` — which screenshot is next
- `COPY-PROMPT.md` — how to write the hook + YouTube title
- `assets/` — Arroyo logos (`logo-white.png` / `logo-black.png`)
- `make_thumb.py` — an earlier *fully*-automated PIL compositor (kept for reference;
  the Canva-template flow above is what we use now)
- `out/`, `frames/` — scratch (git-ignored)
```
