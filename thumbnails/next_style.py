#!/usr/bin/env python3
"""Pick this Sunday's thumbnail look, so it changes every week.

Dakota, 2026-12-20: "Let's mix and match every Sunday and change the colors as well. We should also change
the side every Sunday that Josh sits on. Not always the right."

    python3 next_style.py                 # what this week should be (reads style-history.json)
    python3 next_style.py --skip teal     # that palette melted into this week's wall: give the next one
    python3 next_style.py --record 2026-12-27 --style impact-bar --palette teal --side left \
        --video XXXXXXXXXXX               # after the thumbnail is uploaded, log what was used

Rules: the style cycles through STYLES in order and the side flips every week. The palette is never last
week's; among the rest it takes the one this style has gone longest without (then the one used longest ago
overall), so every style meets every colour instead of locking into a 3-week loop. The suggestion prints
the exact cutout_thumb.py flags. cutout_thumb.py prints a CONTRAST line; if it says LOW, re-run this with
--skip <palette>.
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HIST = os.path.join(HERE, "style-history.json")
STYLES = ["impact-bar", "black-bar", "rockwell"]      # the three Dakota picked 12/20 (cutout_thumb.STYLES)
PALETTES = ["teal", "gold", "brick", "navy"]          # cutout_thumb.PALETTES (tie-break order; teal = the site's river teal)
ALLOWED = {"rockwell": ["gold", "teal", "brick"]}     # navy's pale-aqua text line is too close to white without a bar


def load():
    return json.load(open(HIST)) if os.path.exists(HIST) else {"history": []}


def after(seq, last):
    return seq[(seq.index(last) + 1) % len(seq)] if last in seq else seq[0]


def pick_palette(hist, style, skip):
    last = hist[-1]["palette"] if hist else None
    cands = [p for p in ALLOWED.get(style, PALETTES) if p != last and p not in skip]
    if not cands:
        sys.exit("no palette left to try (all skipped)")
    def last_use(pred):
        idx = [i for i, w in enumerate(hist) if pred(w)]
        return idx[-1] if idx else -1
    # least-recent pairing with this style, then least-recent overall, then PALETTES order
    return min(cands, key=lambda p: (last_use(lambda w: w["style"] == style and w["palette"] == p),
                                     last_use(lambda w: w["palette"] == p), PALETTES.index(p)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip", action="append", default=[], choices=PALETTES, help="palette(s) to pass over this week")
    ap.add_argument("--record", metavar="DATE", help="log a finished week (YYYY-MM-DD of the sermon)")
    ap.add_argument("--style", choices=STYLES + ["impact"]); ap.add_argument("--palette", choices=PALETTES)
    ap.add_argument("--side", choices=["left", "right"]); ap.add_argument("--video", default="")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    h = load()
    if a.record:
        if not (a.style and a.palette and a.side):
            sys.exit("--record needs --style, --palette and --side")
        h["history"].append({"date": a.record, "style": a.style, "palette": a.palette, "side": a.side,
                             "video": a.video, "note": a.note})
        h["history"].sort(key=lambda w: w["date"])
        json.dump(h, open(HIST, "w"), indent=1)
        print("recorded", h["history"][-1])
        return
    h["history"].sort(key=lambda w: w["date"])           # a catch-up week recorded late must not count as "last"
    last = h["history"][-1] if h["history"] else {}
    style = after(STYLES, last.get("style"))
    palette = pick_palette(h["history"], style, a.skip)
    side = "left" if last.get("side", "right") == "right" else "right"
    print(f"last week: {last.get('date', '-')}  {last.get('style', '-')} / {last.get('palette', '-')} / "
          f"pastor {last.get('side', '-')}")
    print(f"this week: {style} / {palette} / pastor {side}")
    print(f"flags:     --style {style} --palette {palette} --side {side}")
    if side == "left":
        print("note:      pick a frame where Josh faces or turns toward camera RIGHT (into the title); "
              "--face-x is measured from the title's side, so the usual numbers still work")


if __name__ == "__main__":
    main()
