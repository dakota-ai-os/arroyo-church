#!/usr/bin/env python3
"""Pick this Sunday's thumbnail look, so it changes every week.

Dakota, 2026-12-20: "Let's mix and match every Sunday and change the colors as well. We should also change
the side every Sunday that Josh sits on. Not always the right."

    python3 next_style.py                 # what this week should be (reads style-history.json)
    python3 next_style.py --skip teal     # that palette melted into this week's wall: give the next one
    python3 next_style.py --record 2026-12-27 --style impact-bar --palette teal --side left \
        --video XXXXXXXXXXX               # after the thumbnail is uploaded, log what was used

Rules: the look follows SEQ, an 8-week cycle of (style, side). The side flips every week, and every style
comes up once on each side (with 4 styles and a plain weekly flip, each style would always land on the
same side). Bar and no-bar weeks alternate except twice a cycle, and those back-to-back pairs are mirror
images. The palette is never last week's, and not the week before's either when another is left; among
the rest it takes the one this style has gone longest without (then the one used longest ago overall),
so every style meets every colour. The suggestion prints the exact cutout_thumb.py flags.
cutout_thumb.py prints a CONTRAST line; if it says LOW, re-run this with --skip <palette>.
"""
import argparse, datetime, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HIST = os.path.join(HERE, "style-history.json")
# the three Dakota picked 12/20 + Fraunces (the site's heading face, added 12/21); cutout_thumb.STYLES
SEQ = [("impact-bar", "left"), ("fraunces", "right"), ("black-bar", "left"), ("rockwell", "right"),
       ("fraunces", "left"), ("impact-bar", "right"), ("rockwell", "left"), ("black-bar", "right")]
STYLES = list(dict.fromkeys(st for st, _ in SEQ))
PALETTES = ["teal", "gold", "brick", "navy"]          # cutout_thumb.PALETTES (tie-break order; teal = the site's river teal)
ALLOWED = {"rockwell": ["gold", "teal", "brick"],     # navy's pale-aqua text line is too close to white without a bar
           "fraunces": ["gold", "teal"]}              # + brick's salmon matches the wood wall and is LOW on the curtain


def load():
    return json.load(open(HIST)) if os.path.exists(HIST) else {"history": []}


def next_look(hist):
    """(style, side) after last week's. After a week outside the cycle (the old plain 'impact', a one-off) the
    side still flips, and the cycle carries on from the last in-cycle week instead of restarting."""
    last = hist[-1] if hist else {}
    key = (last.get("style"), last.get("side"))
    if key in SEQ:
        return SEQ[(SEQ.index(key) + 1) % len(SEQ)]
    side = "left" if last.get("side", "right") == "right" else "right"
    prev = next(((w["style"], w["side"]) for w in reversed(hist) if (w["style"], w["side"]) in SEQ), None)
    start = SEQ.index(prev) + 1 if prev else 0
    return next(SEQ[(start + k) % len(SEQ)] for k in range(len(SEQ)) if SEQ[(start + k) % len(SEQ)][1] == side)


def pick_palette(hist, style, skip):
    allowed = [p for p in ALLOWED.get(style, PALETTES) if p not in skip]
    last = hist[-1]["palette"] if hist else None
    if not allowed:
        sys.exit(f"no palette left for {style} (it uses {', '.join(ALLOWED.get(style, PALETTES))}; all skipped). "
                 "Choose one by hand for cutout_thumb.py --palette.")
    cands = [p for p in allowed if p != last]
    if not cands:   # e.g. fraunces (2 colours) with one skipped: repeating last week's colour beats a failed render
        print(f"note:      only {last} is left, which was last week's colour too (style and side still change)")
        cands = allowed
    before = hist[-2]["palette"] if len(hist) > 1 else None
    cands = [p for p in cands if p != before] or cands     # two weeks apart can look alike: avoid if we can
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
        try:   # stored as zero-padded YYYY-MM-DD: the history is sorted as text, so "2027-1-3" would misorder
            date = datetime.date.fromisoformat(a.record).isoformat()
        except ValueError:
            ap.error(f"--record wants the sermon date as YYYY-MM-DD, not {a.record!r}")
        old = [w for w in h["history"] if w["date"] == date]
        if old:   # re-recording a week corrects it rather than adding a second entry
            print("replacing", old)
        h["history"] = [w for w in h["history"] if w["date"] != date]
        h["history"].append({"date": date, "style": a.style, "palette": a.palette, "side": a.side,
                             "video": a.video, "note": a.note})
        h["history"].sort(key=lambda w: w["date"])
        json.dump(h, open(HIST, "w"), indent=1)
        print("recorded", h["history"][-1])
        return
    h["history"].sort(key=lambda w: w["date"])           # a catch-up week recorded late must not count as "last"
    last = h["history"][-1] if h["history"] else {}
    style, side = next_look(h["history"])
    palette = pick_palette(h["history"], style, a.skip)
    print(f"last week: {last.get('date', '-')}  {last.get('style', '-')} / {last.get('palette', '-')} / "
          f"pastor {last.get('side', '-')}")
    print(f"this week: {style} / {palette} / pastor {side}")
    print(f"flags:     --style {style} --palette {palette} --side {side}")
    if side == "left":
        print("note:      pick a frame where Josh faces or turns toward camera RIGHT (into the title); "
              "--face-x is measured from the title's side, so the usual numbers still work")


if __name__ == "__main__":
    main()
