#!/usr/bin/env python3
"""Code-rendered sermon thumbnail: text layered BEHIND a cutout of the pastor.

The house style since 2026-09-13 (see the thumbnail-pipeline memory): a real stage frame, no AI
relight; the stage wood wall, softened, as the backdrop; a rembg cutout of the pastor placed large on
the right with his head near the top; a two-line Impact hook on the left (white / gold) that tucks
slightly behind him; a gold eyebrow with series + passage; the white logo bottom-left.

    python3 cutout_thumb.py --src frame.png --l1 "STUCK?" --l2 "GOD CAN" \
        --eyebrow "GRACE FOR YOU · EPHESIANS 1:15-23" --out out/josh_2026-09-27/thumb.png

Tuning knobs: --head-w (pastor's head width in px), --face-x (where his face centre lands),
--head-top (px from the top edge to the top of his head), --wall (x0,y0,x1,y1 of clean wall in the
source frame to build the backdrop from; defaults to the band left of the pastor).

Biggest title (Dakota, 2026-11-27: "as big as you can make it"): a long hook goes on THREE lines, the
pastor slides right to free width, and the short last line grows into the space above the logo:
    --l1 "WHAT'S" --l2 "INFLUENCING" --l3 "YOU?" --lead 0.88 --ink-top 104 --overlap 24 \
    --grow-last 1.2 --face-x 1120      (110pt on 2 lines -> 180pt lines + a 216pt last line)

Type options (2026-12-20, Dakota: "switch up the font ... or at least the font colors"); every default
reproduces the Impact white/gold look pixel for pixel:
    --font futura|avenir|helvetica|din|georgia|bodoni|...|path[:index]   --font-last (last line only)
    --colors '#ffffff;#ffd23f'   per line, last repeats; 'top>bottom' = gradient ('#ffe6a0>#e39a2d')
    --shadow hard|soft|none   --stroke N --stroke-color   --box-line 2 --box-color (text on a bar)
    --l1-scale 0.5 (small lead-in line over a huge last line)   --track N (letter spacing)
"""
import argparse, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1280, 720
IMPACT = "/System/Library/Fonts/Supplemental/Impact.ttf"
AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
WHITE, GOLD = (255, 255, 255), (227, 189, 106)
SUP = "/System/Library/Fonts/Supplemental/"
FONTS = {   # --font / --font-last names -> (file, face index); any other value is a path[:index]
    "impact": (IMPACT, 0),                                             # the house face 9/13-12/20
    "futura": (SUP + "Futura.ttc", 4),                                 # Futura Condensed ExtraBold
    "avenir": ("/System/Library/Fonts/Avenir Next Condensed.ttc", 8),  # Avenir Next Condensed Heavy
    "helvetica": ("/System/Library/Fonts/HelveticaNeue.ttc", 9),       # Helvetica Neue Condensed Black
    "din": (SUP + "DIN Condensed Bold.ttf", 0),
    "arialblack": (SUP + "Arial Black.ttf", 0),
    "gill": (SUP + "GillSans.ttc", 6),                                 # Gill Sans UltraBold
    "georgia": (SUP + "Georgia Bold.ttf", 0),
    "georgia-italic": (SUP + "Georgia Bold Italic.ttf", 0),
    "bodoni": (SUP + "Bodoni 72.ttc", 2),                              # Bodoni 72 Bold
    "copperplate": (SUP + "Copperplate.ttc", 2),
    "rounded": (SUP + "Arial Rounded Bold.ttf", 0),                    # Arial Rounded MT Bold
    "rockwell": (SUP + "Rockwell.ttc", 2),                             # Rockwell Bold (slab serif)
    "hoefler": (SUP + "Hoefler Text.ttc", 1),                          # Hoefler Text Black
    # Fraunces = the site's heading family (Google Fonts, SIL OFL; thumbnails/fonts/). One variable file: the 3rd
    # item sets its axes. The site uses it light (300-520); a thumbnail needs Black. Optical size 80, not the 144
    # display cut: at 144 the thin strokes are ~2px under a 6px shadow and vanish at phone size (12/21 review).
    # SOFT 0 = the site's crisp wedge serifs. (WONK does nothing here: it works through font substitution rules,
    # which Pillow only applies with raqm, and Fraunces/Rockwell kerning is GPOS-only for the same reason.)
    "fraunces": (os.path.join(HERE, "fonts", "Fraunces-VF.ttf"), 0, dict(opsz=80, wght=900, SOFT=0)),
}
# (Apple's SF fonts are NOT here: their licence only covers mock-ups of Apple-platform software.)
# Arroyo's brand colours (arroyochurch.com): river teal #2E8FA3, light aqua #5FC2D4, deep teal #1F6B7C,
# navy #0D2530, gold #E3BD6A, cream #FCF4E4.


# Weekly rotation (Dakota, 2026-12-20: "mix and match every Sunday and change the colors as well ... change the
# side every Sunday that Josh sits on"). A style is the type treatment, a palette its colours; next_style.py picks.
PALETTES = {   # bar = solid bar colour, bar_text = words on the bar, text = coloured hook line, accent = eyebrow
    "teal":  dict(bar="#2e8fa3", bar_text="#ffffff", text="#5fc2d4", accent="#5fc2d4", shadow="#0d2530"),
    "gold":  dict(bar="#e3bd6a", bar_text="#0d2530", text="#e3bd6a", accent="#e3bd6a", shadow="#000000"),
    "brick": dict(bar="#b3402e", bar_text="#ffffff", text="#f0806a", accent="#f0806a", shadow="#140806"),
    "navy":  dict(bar="#0d2530", bar_text="#ffffff", text="#bfe7ee", accent="#7fd0e0", shadow="#000000"),
}
WIDE = dict(word_space=0.7, x_scale=0.9, overlap=-20)   # wide faces: squeeze to 90% (the most that still looks
                                                         # undistorted, 12/20 panel) and keep ~20px off the pastor
STYLES = {
    "impact-bar": lambda p: dict(font="impact", box_line=-1, box_bleed=True, box_flat=True,
                                 colors=f"#ffffff;{p['bar_text']}", box_color=p["bar"]),
    "black-bar":  lambda p: dict(font="arialblack", box_line=-1, box_bleed=True, box_flat=True,
                                 colors=f"#ffffff;{p['bar_text']}", box_color=p["bar"], **WIDE),
    "rockwell":   lambda p: dict(font="rockwell", colors=f"#ffffff;{p['text']}", **WIDE),
    # the site's heading face (added 12/21). Not squeezed (a high-contrast serif's hairlines go wrong) and full
    # word spacing (at 0.7 "FIRM AND" ran together), but kept ~20px off the pastor like the other wide faces.
    "fraunces":   lambda p: dict(font="fraunces", colors=f"#ffffff;{p['text']}", overlap=-20),
    "impact":     lambda p: dict(font="impact", colors=f"#ffffff;{p['text']}"),
}


AXIS = {"Optical Size": "opsz", "Weight": "wght", "Softness": "SOFT", "Wonky": "WONK"}
AXES = {}   # --axes overrides for a variable face, e.g. {"SOFT": 100}


def font_at(spec, size):
    axes = None
    if spec in FONTS:
        path, idx, *axes = FONTS[spec]
    else:
        path, _, idx = spec.partition(":") if not os.path.exists(spec) else (spec, "", "0")
        idx = int(idx or 0)
    f = ImageFont.truetype(path, size, index=idx)
    if axes:   # variable font: set every axis, in the file's own order (unknown axes keep their default)
        want = {**axes[0], **AXES}
        f.set_variation_by_axes([want.get(AXIS.get(ax["name"].decode() if isinstance(ax["name"], bytes)
                                                    else ax["name"], ""), ax["default"])
                                 for ax in f.get_variation_axes()])
    return f


def colour(spec):
    """'#ffd43b' or '255,212,59' -> (r,g,b); 'top>bottom' -> ((r,g,b),(r,g,b)), a vertical gradient fill."""
    if ">" in spec:
        return tuple(colour(c) for c in spec.split(">", 1))
    spec = spec.strip()
    if spec.startswith("#"):
        return tuple(int(spec[i:i + 2], 16) for i in (1, 3, 5))
    return tuple(int(v) for v in spec.split(","))


def cutout(src, model="isnet-general-use", trim=0):
    """rembg isnet mask, cleaned: keep the largest blob + a 6px edge so stray alpha can't show through letters."""
    from rembg import remove, new_session
    import cv2
    rgba = remove(src, session=new_session(model))
    a = np.array(rgba.split()[-1])
    solid = (a > 40).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(solid)
    keep = (lab == (1 + np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    keep = cv2.dilate(keep, np.ones((13, 13), np.uint8))          # ~6px edge around the main blob
    a = (a * keep).astype(np.uint8)
    if trim:   # shave the outline: a bright stage curtain leaves a pale fringe on dark hair (12/27)
        a = cv2.GaussianBlur(cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * trim + 1,) * 2)), (3, 3), 0)
    rgba.putalpha(Image.fromarray(a))
    return rgba, a


def head_box(alpha):
    """Top of the person and the width of the head, measured ~0.6 head-heights below the crown."""
    rows = np.where(alpha.max(axis=1) > 128)[0]
    top = int(rows[0])
    probe = []
    for y in range(top + 10, min(top + 260, alpha.shape[0])):
        xs = np.where(alpha[y] > 128)[0]
        if len(xs): probe.append((y, xs[0], xs[-1]))
    # the head is the narrow run before the shoulders widen; take the median width of the first ~120px
    widths = [x1 - x0 for _, x0, x1 in probe[:120]]
    hw = int(np.median(widths))
    y, x0, x1 = probe[min(60, len(probe) - 1)]
    return top, hw, (x0 + x1) / 2


def tame_red(img, k):
    """Stage lights push bright skin (forehead) pink. Pull the red channel back toward g/b, but only in
    the brighter, redder pixels, so shadows, lips and the sweater keep their colour."""
    if k <= 0: return img
    arr = np.array(img.convert("RGB")).astype(np.float32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    excess = np.clip(r - (g + b) / 2 - 18, 0, None)
    w = k * np.clip((lum - 0.35) / 0.3, 0, 1)
    arr[..., 0] = r - w * excess
    arr[..., 2] = b + w * excess * 0.05
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def skin_hue(img, target, chroma=0.88, max_chroma=0.0, shadow_floor=0.2):
    """Turn the pastor's skin toward a natural LAB hue. Warm stage light leaves him at hue 16 (pink-red, a=22
    b=6); the approved 2026-10-01 photos measure hue 47-51 at chroma 18-20. Cutting red alone left him
    "colorless while still being red", and shifting every pixel by one offset turned his jaw olive
    (2026-11-09), so each pixel is pulled toward the target by how far off it is. Colour only, no detail
    change; shirt, mic, dark hair and lips are masked out by chroma, hue and lightness."""
    if not target: return img
    import cv2
    lab = cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2LAB).astype(np.float32)
    L, A, B = lab[..., 0] / 255, lab[..., 1] - 128, lab[..., 2] - 128
    C, H = np.hypot(A, B), np.degrees(np.arctan2(B, A))
    step = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1)
    mask = step(C, 7, 13) * (1 - step(C, 36, 46)) * step(H, -20, -5) * (1 - step(H, 55, 75)) * step(L, shadow_floor, shadow_floor + 0.12)
    mask = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.5)
    rad = np.radians(H + 0.85 * mask * (target - H))
    C = C * (1 - (1 - chroma) * mask)
    if max_chroma:      # 12/20: soft knee so hot temples/hairline don't run sunburnt (judges: C > ~34 reads ruddy)
        over = np.clip(C - max_chroma, 0, None)
        C = C - mask * (over - 6 * np.log1p(over / 6))
    lab[..., 1] = 128 + C * np.cos(rad)
    lab[..., 2] = 128 + C * np.sin(rad)
    return Image.fromarray(cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB))


def soften_skin(img, amount=0.7, sharpen=45):
    """The 'balanced' treatment Dakota approved: gentle bilateral smoothing, light sharpen (not 170%)."""
    import cv2
    arr = np.array(img.convert("RGB"))
    smooth = cv2.bilateralFilter(arr, 7, 40, 7)
    out = Image.fromarray((arr * (1 - amount) + smooth * amount).astype(np.uint8))
    return out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=sharpen, threshold=2))


def vibrance(img, k, alpha=None):
    """Saturation boost weighted toward the LESS saturated pixels (a photo-editor 'vibrance'), so a flat
    stream frame gains colour without already-strong colours (lips, tree lights) going neon. k 0..1."""
    if k <= 0: return img
    import cv2
    hsv = cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2HSV).astype(np.float32)
    sat = hsv[..., 1] / 255
    hsv[..., 1] = np.clip(255 * (sat + k * sat * (1 - sat) * 1.6), 0, 255)
    return Image.fromarray(cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB))


def local_contrast(img, k):
    """CLAHE on LAB L only (no colour shift): gives a soft 1080p frame some punch. k 0..1 blend."""
    if k <= 0: return img
    import cv2
    lab = cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2LAB)
    L = lab[..., 0]
    eq = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(L)
    lab[..., 0] = np.clip(L * (1 - k) + eq * k, 0, 255).astype(np.uint8)
    return Image.fromarray(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB))


def glow(plate, k, warm=(255, 196, 120)):
    """Bloom the backdrop's highlights (Christmas-tree lights) into soft warm orbs: real pixels, no AI.
    Bright points are isolated, spread with a disc blur like lens bokeh, tinted warm and screened back."""
    if k <= 0: return plate
    import cv2
    arr = np.array(plate.convert("RGB")).astype(np.float32) / 255
    lum = arr @ np.array([0.299, 0.587, 0.114], np.float32)
    hi = np.clip((lum - 0.62) / 0.3, 0, 1)
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)).astype(np.float32); disc /= disc.sum()
    orbs = cv2.filter2D(hi, -1, disc)
    halo = cv2.GaussianBlur(hi, (0, 0), 18)
    m = np.clip(orbs * 2.2 + halo * 1.4, 0, 1)[..., None] * k
    tint = np.array(warm, np.float32) / 255
    out = 1 - (1 - arr) * (1 - m * tint)
    return Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8))


def plate_hues(plate, amber=0.0, green=0.0):
    """Backdrop-only colour moves (never touches the pastor layer):
    amber: turn the rose/salmon curtain (LAB hue ~5-35) toward candle-gold (~58) at the same lightness, so it
           stops matching his skin; green: deepen the tree's dull olive (hue ~95-200) toward richer emerald."""
    if amber <= 0 and green <= 0: return plate
    import cv2
    lab = cv2.cvtColor(np.array(plate.convert("RGB")), cv2.COLOR_RGB2LAB).astype(np.float32)
    A, B = lab[..., 1] - 128, lab[..., 2] - 128
    C, Hh = np.hypot(A, B), np.degrees(np.arctan2(B, A))
    step = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1)
    if amber > 0:
        m = amber * step(C, 4, 10) * step(Hh, -5, 8) * (1 - step(Hh, 35, 50))
        Hh = Hh + m * (58 - Hh)
    if green > 0:
        g = green * step(C, 3, 8) * step(Hh, 95, 115) * (1 - step(Hh, 190, 215))
        Hh = Hh + g * 0.35 * (160 - Hh)
        C = C * (1 + 0.35 * g)
    lab[..., 1] = 128 + C * np.cos(np.radians(Hh))
    lab[..., 2] = 128 + C * np.sin(np.radians(Hh))
    return Image.fromarray(cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB))


def spaced(draw, xy, text, font, fill, track):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + track
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--l1", required=True); ap.add_argument("--l2", required=True)
    ap.add_argument("--l3", default="", help="optional third line (gold); a long hook fits much bigger on 3 lines")
    ap.add_argument("--lead", type=float, default=None, help="line pitch as a fraction of the font size "
                    "(default 0.94 for Impact, whose caps are 0.82 of it; other faces get the same gap over "
                    "their own cap height)")
    ap.add_argument("--text-top", type=int, default=108, help="baseline-box top of line 1")
    ap.add_argument("--ink-top", type=int, default=None, help="put the TOP OF THE LETTERS of line 1 here "
                    "instead (overrides --text-top; ~98 clears the eyebrow)")
    ap.add_argument("--max-size", type=int, default=330)
    ap.add_argument("--grow-last", type=float, default=1.0, help="let the last line grow up to this many "
                    "times the others' size into the space above the logo (1.2 reads as intentional)")
    ap.add_argument("--logo-gap", type=int, default=36, help="px kept clear between the grown line's shadow and the logo")
    ap.add_argument("--eyebrow", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--head-w", type=int, default=200)
    ap.add_argument("--face-x", type=int, default=950)
    ap.add_argument("--head-top", type=int, default=34)
    ap.add_argument("--wall", default="")
    ap.add_argument("--wall-src", default="", help="image to cut the backdrop wall from (default: --src)")
    ap.add_argument("--mirror", action="store_true", help="widen the wall crop with its own mirror image")
    ap.add_argument("--wall-bright", type=float, default=0.8)
    ap.add_argument("--tame-red", type=float, default=0.0, help="0..1, calm pink stage-light highlights on skin")
    ap.add_argument("--skin-hue", type=float, default=0.0, help="LAB hue to turn skin toward; 46 matches the approved photos")
    ap.add_argument("--smooth", type=float, default=0.7, help="0..1 skin smoothing blend; keep low on real video frames")
    ap.add_argument("--sharpen", type=int, default=45, help="UnsharpMask percent")
    ap.add_argument("--overlap", type=int, default=22, help="px the text may run behind the pastor")
    ap.add_argument("--skin-chroma", type=float, default=0.88, help="skin chroma kept by --skin-hue (0.88 = "
                    "the 11/09 setting; 12/20 Dakota wanted more colour: try 1.0-1.15)")
    ap.add_argument("--subject-vibrance", type=float, default=0.0, help="0..1 vibrance on the pastor layer")
    ap.add_argument("--subject-contrast", type=float, default=0.0, help="0..1 CLAHE local contrast on the pastor (L only)")
    ap.add_argument("--plate-sat", type=float, default=1.0, help="backdrop saturation (1 = unchanged)")
    ap.add_argument("--plate-vibrance", type=float, default=0.0, help="0..1 vibrance on the backdrop")
    ap.add_argument("--plate-blur", type=float, default=5.0, help="backdrop Gaussian blur radius")
    ap.add_argument("--glow", type=float, default=0.0, help="0..1 warm bloom on backdrop highlights (tree lights)")
    ap.add_argument("--scrim", type=int, default=150, help="max opacity 0..255 of the left scrim behind the type")
    ap.add_argument("--scrim-color", default="8,6,4", help="scrim colour r,g,b (a deep green/red keeps colour)")
    ap.add_argument("--scrim-w", type=int, default=760, help="px the scrim fades over")
    ap.add_argument("--skin-max-chroma", type=float, default=0.0, help="soft cap on skin chroma (0 = off; ~34 keeps "
                    "hot temples from reading sunburnt)")
    ap.add_argument("--skin-shadow-floor", type=float, default=0.2, help="LAB L below which --skin-hue fades out "
                    "(0.2 = old; ~0.12 also corrects pink-mauve jaw/stubble shadows)")
    ap.add_argument("--plate-amber", type=float, default=0.0, help="0..1 turn a rose/salmon backdrop toward candle-gold")
    ap.add_argument("--plate-green", type=float, default=0.0, help="0..1 richer emerald in the backdrop's greens")
    ap.add_argument("--font", default="impact", help="hook face: " + ", ".join(FONTS) + ", or a font path[:index]")
    ap.add_argument("--axes", default="", help="variable-font axes for --font, e.g. 'opsz=72,SOFT=100' (fraunces: "
                    "opsz 9-144, wght 100-900, SOFT 0-100); for tests, the style's own settings live in FONTS")
    ap.add_argument("--font-last", default="", help="a different face for the last line (default: --font)")
    ap.add_argument("--l1-scale", type=float, default=1.0, help="line 1 at this fraction of the hook size "
                    "(e.g. 0.6 for a small lead-in line over a huge last line)")
    ap.add_argument("--colors", default="255,255,255;227,189,106", help="per-line fill, ';'-separated, the last "
                    "repeats: '#fff;#ffd43b'; 'a>b' is a top-to-bottom gradient (default white / gold)")
    ap.add_argument("--shadow", default="hard", choices=["hard", "soft", "both", "none"], help="hard = the 9/20 "
                    "offset drop shadow; soft = blurred shadow; both = soft + a tight hard rim at --rim-alpha")
    ap.add_argument("--shadow-off", default="6,7", help="hard shadow / rim offset dx,dy in px")
    ap.add_argument("--rim-alpha", type=float, default=0.85, help="opacity of the hard rim in --shadow both")
    ap.add_argument("--soft-alpha", type=int, default=215, help="0..255 darkness of the soft shadow (~150 keeps a "
                    "warm wall warm)")
    ap.add_argument("--accent", default="227,189,106", help="eyebrow rule + text colour (match a new title colour)")
    ap.add_argument("--stroke", type=int, default=0, help="outline width in px around the hook letters")
    ap.add_argument("--stroke-color", default="0,0,0")
    ap.add_argument("--box-line", type=int, default=0, help="1-based line to set on a solid bar (0 = none)")
    ap.add_argument("--box-color", default="227,189,106")
    ap.add_argument("--box-pad", type=int, default=18)
    ap.add_argument("--box-bleed", action=argparse.BooleanOptionalAction, default=False,
                    help="run the bar off the outer edge (a deliberate tab)")
    ap.add_argument("--box-flat", action=argparse.BooleanOptionalAction, default=False, help="no drop shadow under the bar")
    ap.add_argument("--shadow-color", default="0,0,0", help="hard shadow colour (navy #0d2530 ties to the site)")
    ap.add_argument("--track", type=int, default=0, help="extra px between letters of the hook (+/-)")
    ap.add_argument("--x-scale", type=float, default=1.0, help="squeeze the hook letters horizontally (0.9 = "
                    "10%% narrower, so they fit ~11%% taller in the same width; Futura is wider than Impact)")
    ap.add_argument("--word-space", type=float, default=1.0, help="scale the space between words (Futura's is "
                    "wide: 'FIRM  AND'; ~0.55 closes it)")
    ap.add_argument("--trim-edge", type=int, default=0, help="shave N source px off the cutout outline "
                    "(2 clears the pale fringe a bright curtain leaves on dark hair)")
    ap.add_argument("--model", default="isnet-general-use",
                    help="rembg model; birefnet-general keeps a dark sweater against the dark wall that isnet "
                         "drops (2026-10-25: isnet lost half of Josh)")
    ap.add_argument("--side", default="right", choices=["right", "left"], help="which side the pastor stands on; "
                    "left mirrors the layout (title flush right, eyebrow + logo on the right), never the pastor")
    ap.add_argument("--style", default="", choices=[""] + list(STYLES), help="a weekly type style (see next_style.py)")
    ap.add_argument("--palette", default="", choices=[""] + list(PALETTES), help="colours for --style")
    pre, _ = ap.parse_known_args()
    preset = {}
    if pre.style or pre.palette:
        pal = PALETTES[pre.palette or "teal"]
        preset = STYLES[pre.style or "impact"](pal)
        ap.set_defaults(accent=pal["accent"], shadow_color=pal["shadow"], **preset)
    a = ap.parse_args()
    for kv in filter(None, (x.strip() for x in a.axes.split(","))):
        k, _, v = (t.strip() for t in kv.partition("="))
        if k not in AXIS.values():
            ap.error(f"--axes: unknown axis {k!r} (use {', '.join(AXIS.values())})")
        try:
            AXES[k] = float(v)
        except ValueError:
            AXES[k] = float("nan")
        if not math.isfinite(AXES[k]):
            ap.error(f"--axes: {kv!r} needs a number, e.g. {k}=<number>")
    if AXES and not any(len(FONTS.get(f, ())) > 2 for f in (a.font, a.font_last)):
        print(f"note: --axes only applies to a named variable face (fraunces); ignored for {a.font}")
    nl = len([t for t in (a.l1, a.l2, a.l3) if t])
    if a.box_line < 0:
        a.box_line = nl                                   # -1 = the last line
    if preset.get("box_line") and a.colors == preset["colors"] and a.box_line:
        # bar styles: white on the wall, bar_text only on the bar (a 3-line hook's middle line stays white)
        a.colors = ";".join(pal["bar_text"] if i + 1 == a.box_line else "#ffffff" for i in range(nl))

    src = Image.open(a.src).convert("RGB")
    person, alpha = cutout(src, a.model, a.trim_edge)
    top, hw, cx = head_box(alpha)
    s = a.head_w / hw
    print(f"crown y={top}  head width={hw}px  face x={cx:.0f}  scale={s:.2f}")

    # --- backdrop: the real stage wall, softened like depth of field ---
    if a.wall:
        wx0, wy0, wx1, wy1 = map(int, a.wall.split(","))
    else:
        xs = np.where(alpha.max(axis=0) > 128)[0]
        wx0, wy0, wx1, wy1 = 0, 0, max(200, int(xs[0]) - 20), int(src.height * 0.5)
    wsrc = Image.open(a.wall_src).convert("RGB") if a.wall_src else src
    wall = wsrc.crop((wx0, wy0, wx1, wy1))
    if a.mirror:
        wide = Image.new("RGB", (wall.width * 2, wall.height))
        wide.paste(wall, (0, 0)); wide.paste(wall.transpose(Image.FLIP_LEFT_RIGHT), (wall.width, 0))
        wall = wide
    k = max(W / wall.width, H / wall.height)
    wall = wall.resize((int(wall.width * k) + 1, int(wall.height * k) + 1), Image.LANCZOS)
    plate = wall.crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(a.plate_blur))
    plate = ImageEnhance.Brightness(plate).enhance(a.wall_bright)
    if a.plate_sat != 1: plate = ImageEnhance.Color(plate).enhance(a.plate_sat)
    plate = glow(plate_hues(vibrance(plate, a.plate_vibrance), a.plate_amber, a.plate_green), a.glow)

    # left scrim so the type reads
    scrim = Image.new("L", (W, H))
    sd = ImageDraw.Draw(scrim)
    for x in range(W):
        sd.line([(x, 0), (x, H)], fill=int(a.scrim * max(0.0, 1 - x / a.scrim_w) ** 1.3))
    plate = Image.composite(Image.new("RGB", (W, H), tuple(map(int, a.scrim_color.split(",")))), plate, scrim)
    left = a.side == "left"
    if left:   # everything below is laid out as if he stood on the right, then mirrored back -- except him and the words
        plate = plate.transpose(Image.FLIP_LEFT_RIGHT)

    # --- pastor layer, scaled and placed ---
    pw, ph = int(src.width * s), int(src.height * s)
    pl = person.resize((pw, ph), Image.LANCZOS)
    rgb = skin_hue(tame_red(pl.convert("RGB"), a.tame_red), a.skin_hue, a.skin_chroma, a.skin_max_chroma, a.skin_shadow_floor)
    rgb = soften_skin(local_contrast(vibrance(rgb, a.subject_vibrance), a.subject_contrast), a.smooth, a.sharpen)
    rgb.putalpha(pl.split()[-1])
    ox = int((W - a.face_x if left else a.face_x) - cx * s)   # --face-x is measured from the title's side
    oy = int(a.head_top - top * s)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(rgb, (ox, oy), rgb)                                    # paste clips off-canvas parts
    mask = np.array(layer.split()[-1])
    rows = np.where(mask[:, 0 if left else W - 1] > 128)[0]
    if len(rows) and rows.min() < H * 0.45:      # a shoulder leaves the frame lower; higher = a raised hand or arm
        print(f"EDGE: the pastor runs off the {'left' if left else 'right'} edge from y={rows.min()} "
              f"-- check it is a shoulder, not a chopped hand (else another frame or --face-x)")
    else:
        print("EDGE ok")
    if left:
        mask = mask[:, ::-1]      # fit the type against him as if mirrored onto the right

    # --- type: as big as fits before running more than `overlap` px behind him ---
    d = ImageDraw.Draw(plate)
    x0 = 44
    def left_edge(y0, y1):
        cols = np.where(mask[max(0, y0):min(H, y1)].max(axis=0) > 128)[0]
        return int(cols[0]) if len(cols) else W
    logo = Image.open(os.path.join(HERE, "assets", "logo-white.png")).convert("RGBA")
    lw = 104; logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    logo_top = H - logo.height - 26

    lines = [t for t in (a.l1, a.l2, a.l3) if t]
    n = len(lines)
    last_face = a.font_last or a.font
    def faces(size):
        out = []
        for i in range(n):
            sz = int(round(size * a.l1_scale)) if (i == 0 and n > 1 and a.l1_scale != 1) else size
            out.append(font_at(a.font if i < n - 1 else last_face, sz))
        return out
    hs = a.x_scale
    optical = a.font != "impact"     # line each line's INK up with the eyebrow rule + logo at x0
    def lx(b):
        return x0 - b[0] * hs if optical else x0
    def segs(text, font):
        """(x offset, piece) runs to draw: the whole line, unless --track / --word-space re-space it.
        Pieces sit at the advance of the text before them, so whatever kerning Pillow applies survives."""
        if not a.track and a.word_space == 1:
            return [(0, text)]
        extra = d.textlength(" ", font=font) * (a.word_space - 1)
        out, nsp = [], 0
        if a.track:                                  # letter by letter
            for k, ch in enumerate(text):
                if ch == " ":
                    nsp += 1; continue
                out.append((d.textlength(text[:k], font=font) + k * a.track + nsp * extra, ch))
        else:                                        # word by word
            k = 0
            for w in text.split(" "):
                out.append((d.textlength(text[:k], font=font) + nsp * extra, w))
                k += len(w) + 1; nsp += 1
        return out
    def put(draw, xy, text, font, fill, **kw):
        x, y = xy
        for dx, piece in segs(text, font):
            draw.text((x + dx, y), piece, font=font, fill=fill, **kw)
    def ink_lr(text, font):
        """real left/right ink edges (textbbox reports the advance box: 0 on the left for Futura, ~11px shy)"""
        m0 = font.size
        m = Image.new("L", (int(d.textlength(text, font=font) + abs(a.track) * len(text) + 3 * m0), int(m0 * 1.7)), 0)
        put(ImageDraw.Draw(m), (m0, 0), text, font, 255, stroke_width=a.stroke)
        bb = m.getbbox()
        return bb[0] - m0, bb[2] - m0
    def bbox(text, font):
        b = d.textbbox((0, 0), text, font=font, stroke_width=a.stroke)
        if optical:
            l, r = ink_lr(text, font)
            return (l, b[1], r, b[3])
        sg = segs(text, font)
        if len(sg) == 1 and sg[0][0] == 0:
            return b
        lx, lt = sg[-1]
        return (b[0], b[1], int(round(lx + d.textbbox((0, 0), lt, font=font, stroke_width=a.stroke)[2])), b[3])
    impact = a.font == "impact"
    if a.lead is None:
        if impact:
            lead = 0.94
        else:
            capr = lambda spec: (lambda b: (b[3] - b[1]) / 400)(d.textbbox((0, 0), "H", font=font_at(spec, 400)))
            lead = 0.94 * capr(a.font) / capr("impact")
    else:
        lead = a.lead
    pad = a.box_pad if a.box_line else 0
    sy0 = int(a.shadow_off.split(",")[1]) if a.shadow != "none" else 0
    def wpad(i):
        return pad if a.box_line == i + 1 else 0
    def pitches(fs):
        pt = [int(f.size * lead) + wpad(i) + wpad(i + 1) for i, f in enumerate(fs)]
        if a.l1_scale != 1 and n > 1:   # a small lead-in line: keep ITS own gap between the two ink boxes
            b0, b1 = bbox(lines[0], fs[0]), bbox(lines[1], fs[1])
            gap = int(fs[0].size * lead) - (b0[3] - b0[1])
            pt[0] = b0[3] + gap - b1[1] + wpad(0) + wpad(1)
        return pt
    size = a.max_size
    while size > 90:
        fs = faces(size)
        boxes = [bbox(t, f) for t, f in zip(lines, fs)]
        if a.ink_top is not None:
            top = a.ink_top - boxes[0][1]
        elif impact:
            top = a.text_top
        else:   # same letter-top as Impact at this size would get
            top = a.text_top + d.textbbox((0, 0), lines[0], font=font_at("impact", fs[0].size))[1] - boxes[0][1]
        top += wpad(0)
        pt = pitches(fs)
        ys = [top + sum(pt[:i]) for i in range(n)]
        lh = pt[0]
        # the last line's shadow keeps --logo-gap px above the logo (12/06: a 3-line hook that filled
        # the height left ME? 20 px over the logo, the crowding the 11/27 panel rejected)
        def band(i, y, b):   # Impact keeps its original pitch band; ink faces/bars use the rows they occupy
            if optical or a.box_line:
                return y + b[1] - wpad(i), y + b[3] + wpad(i) + 1
            return y, y + pt[i]
        fits = (all(lx(b) + (b[2] + wpad(i)) * hs <= left_edge(*band(i, y, b)) + a.overlap
                    for i, (b, y) in enumerate(zip(boxes, ys)))
                and ys[-1] + boxes[-1][3] < H - 96
                and ys[-1] + boxes[-1][3] + max(sy0, 0) + wpad(n - 1) <= logo_top - a.logo_gap)
        if fits: break
        size -= 2
    print(f"{a.font} {size}pt  cap {boxes[0][3] - boxes[0][1]}px  widths " + " ".join(str(b[2]) for b in boxes))

    # a short last line (e.g. "YOU?") can grow into the space above the logo; the panel of 11/27 found
    # 1.5x read as a mismatch and ~1.15-1.2x as intentional, hence the --grow-last cap
    fonts = list(fs)
    if a.grow_last > 1 and n > 1:
        ink_top = ys[-1] + boxes[-1][1]
        s2 = size
        while s2 + 2 <= size * a.grow_last:
            g = font_at(last_face, s2 + 2)
            b = bbox(lines[-1], g)
            y = ink_top - b[1]
            if (y + b[3] + max(sy0, 0) + wpad(n - 1) > logo_top - a.logo_gap or
                    lx(b) + (b[2] + wpad(n - 1)) * hs > left_edge(y + b[1] - wpad(n - 1),
                                                                  y + b[3] + wpad(n - 1)) + a.overlap):
                break
            s2 += 2
        fonts[-1] = font_at(last_face, s2)
        ys[-1] = ink_top - bbox(lines[-1], fonts[-1])[1]
        print(f"last line grown to {s2}pt ({s2 / size:.2f}x)")

    fills = [colour(c) for c in a.colors.split(";")]
    fills += [fills[-1]] * (n - len(fills))
    stroke_fill = colour(a.stroke_color)
    sx, sy = (int(v) for v in a.shadow_off.split(","))
    shadow_fill = colour(a.shadow_color)
    # draw at the font's natural width, on a layer 1/hs wider, then squeeze it back (hs == 1: straight onto the plate)
    LW = W if hs == 1 else int(np.ceil(W / hs))
    k = LW / W                # final px -> layer px (exactly the squeeze that is applied)
    if left:   # flush right: every line's real INK right edge at W - x0 (minus Impact's usual left indent)
        indent = 0 if optical else ink_lr(lines[0], fonts[0])[0]
        X = [(W - x0 - indent) * k - ink_lr(t, f)[1] for t, f in zip(lines, fonts)]
    else:
        X = [lx(bbox(t, f)) for t, f in zip(lines, fonts)]
        if hs != 1:
            X = [x * k for x in X]
    def bar_rect(i, yy, b, dx=0, dy=0):
        r = [X[i] + b[0] - pad, yy + b[1] - pad, X[i] + b[2] + pad, yy + b[3] + pad]
        if a.box_bleed:       # run off the outer edge
            r[2 if left else 0] = LW if left else 0
        return [r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy]
    bg = plate.copy()         # the backdrop under the words, for the contrast report
    if a.shadow in ("soft", "both"):
        sm = Image.new("L", (LW, H), 0); sd2 = ImageDraw.Draw(sm)
        for i, (text, yy) in enumerate(zip(lines, ys)):
            if a.box_line == i + 1:
                b = bbox(text, fonts[i])
                sd2.rectangle(bar_rect(i, yy, b, 0, 8), fill=min(200, a.soft_alpha))
            else:
                put(sd2, (X[i], yy + 8), text, fonts[i], a.soft_alpha, stroke_width=a.stroke + 4)
        sm = sm.filter(ImageFilter.GaussianBlur(14))
        if a.shadow == "both":     # + a tight hard rim so the letter edge holds on busy bokeh at phone size
            rim = Image.new("L", (LW, H), 0); rd = ImageDraw.Draw(rim)
            for i, (text, yy) in enumerate(zip(lines, ys)):
                if a.box_line == i + 1:
                    b = bbox(text, fonts[i])
                    rd.rectangle(bar_rect(i, yy, b, sx, sy), fill=255)
                else:
                    put(rd, (X[i] + sx, yy + sy), text, fonts[i], 255, stroke_width=a.stroke)
            sm = Image.fromarray(np.maximum(np.asarray(sm), (np.asarray(rim) * a.rim_alpha).astype(np.uint8)))
        if hs != 1:
            sm = sm.resize((W, H), Image.BOX)
        plate = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), plate, sm)
        d = ImageDraw.Draw(plate)
    if hs == 1:
        tgt, dt = plate, d
    else:
        tgt = Image.new("RGBA", (LW, H), (0, 0, 0, 0)); dt = ImageDraw.Draw(tgt)
    for i, (text, yy) in enumerate(zip(lines, ys)):
        b = bbox(text, fonts[i]); xi = X[i]
        if a.box_line == i + 1:
            r = bar_rect(i, yy, b)
            if a.shadow == "hard" and not a.box_flat:
                dt.rectangle([r[0] + sx, r[1] + sy, r[2] + sx, r[3] + sy], fill=shadow_fill)
            dt.rectangle(r, fill=colour(a.box_color))
        elif a.shadow == "hard":
            if a.stroke:
                put(dt, (xi + sx, yy + sy), text, fonts[i], shadow_fill, stroke_width=a.stroke, stroke_fill=shadow_fill)
            else:
                put(dt, (xi + sx, yy + sy), text, fonts[i], shadow_fill)     # hard drop shadow, as on 9/20
        fill = fills[i]
        if isinstance(fill[0], tuple):     # vertical gradient through the letter shapes
            if a.stroke:
                put(dt, (xi, yy), text, fonts[i], stroke_fill, stroke_width=a.stroke, stroke_fill=stroke_fill)
            m = Image.new("L", (LW, H), 0); put(ImageDraw.Draw(m), (xi, yy), text, fonts[i], 255)
            t0, t1 = yy + b[1], yy + b[3]
            ramp = np.clip((np.arange(H) - t0) / max(1, t1 - t0), 0, 1)[:, None, None]
            grad = np.repeat((np.array(fill[0]) * (1 - ramp) + np.array(fill[1]) * ramp).astype(np.uint8), LW, axis=1)
            gi = Image.fromarray(grad)
            tgt.paste(gi if tgt.mode == "RGB" else gi.convert("RGBA"), (0, 0), m)
            dt = ImageDraw.Draw(tgt)
            if hs == 1:
                plate, d = tgt, dt
        elif a.stroke:
            put(dt, (xi, yy), text, fonts[i], fill, stroke_width=a.stroke, stroke_fill=stroke_fill)
        else:
            put(dt, (xi, yy), text, fonts[i], fill)
    if hs != 1:
        plate = plate.convert("RGBA"); plate.alpha_composite(tgt.resize((W, H), Image.BOX))   # BOX: no ringing on stems
        plate = plate.convert("RGB"); d = ImageDraw.Draw(plate)

    # contrast report (WCAG ratio) of each coloured line -- or its bar -- against the backdrop right behind the
    # title, so next_style.py can skip a palette that melts into this week's wall (e.g. brick on orange wood)
    def lum(c):
        c = np.asarray(c, float) / 255
        c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return float(c @ [0.2126, 0.7152, 0.0722])
    def ratio(c1, c2):
        l1, l2 = sorted((lum(c1), lum(c2)), reverse=True)
        return (l1 + 0.05) / (l2 + 0.05)
    def de(c1, c2):          # perceptual colour difference (CIE76 in Lab): a bar can stand off by HUE, not just lightness
        import cv2
        lab = cv2.cvtColor(np.uint8([[c1, c2]]), cv2.COLOR_RGB2LAB).astype(float)[0]
        lab[:, 0] *= 100 / 255; lab[:, 1:] -= 128
        return float(np.linalg.norm(lab[0] - lab[1]))
    worst = 99.0
    bgp = bg.convert("RGBA"); bgp.alpha_composite(layer); bgp = np.asarray(bgp.convert("RGB"))   # wall + pastor
    for i, (text, yy) in enumerate(zip(lines, ys)):
        b = bbox(text, fonts[i])
        if a.box_line == i + 1:   # a ring 28 px wide just outside the bar
            rx0, ry0, rx1, ry1 = bar_rect(i, yy, b)
            rx0, rx1, E = rx0 / k, rx1 / k, 28
            m = np.zeros((H, W), bool)
            m[max(0, int(ry0 - E)):min(H, int(ry1 + E)), max(0, int(rx0 - E)):min(W, int(rx1 + E))] = True
            m[max(0, int(ry0)):min(H, int(ry1)), max(0, int(rx0)):min(W, int(rx1))] = False
            patch = bgp[m]
        else:
            x_a, x_b = sorted(((X[i] + b[0]) / k, (X[i] + b[2]) / k))
            patch = np.asarray(bg)[max(0, yy + b[1]):yy + b[3], max(0, int(x_a)):int(x_b)].reshape(-1, 3)
        back = np.median(patch, axis=0) if len(patch) else np.array([0, 0, 0])
        f = fills[i]; f = tuple(np.mean(f, axis=0)) if isinstance(f[0], tuple) else f
        if a.box_line == i + 1:
            bar = colour(a.box_color)
            words, sep = ratio(f, bar), de(bar, tuple(int(v) for v in back))
            print(f"line {i + 1}: words on bar {words:.1f}:1, bar vs wall dE {sep:.0f}")
            worst = min(worst, words, sep / 25 * 3.0)   # words need ~3:1; a bar needs dE ~25 to stand off the wall
        else:
            r = ratio(f, back)
            print(f"line {i + 1}: text vs wall {r:.1f}:1")
            worst = min(worst, r)
    print(f"CONTRAST {'ok' if worst >= 3.0 else 'LOW'} ({worst:.1f} on the text scale; 3.0 = minimum)")
    # clearance: px between the title (letters, bars, hard shadows) and the pastor, row by row; negative = tucked
    # behind him (the Impact house style tucks up to --overlap 22 px on purpose)
    title = np.abs(np.asarray(plate, int) - np.asarray(bg, int)).max(axis=2) > 60
    him = np.asarray(layer.split()[-1]) > 128
    gaps = []
    for y in range(H):
        tc, pc = np.where(title[y])[0], np.where(him[y])[0]
        if len(tc) and len(pc):
            gaps.append(((tc.min() - pc.max()) if left else (pc.min() - tc.max()), y))
    if gaps:
        g, gy = min(gaps)
        print(f"CLEARANCE {g}px at y={gy} ({'tucked behind him' if g < 0 else 'clear'})")
    if os.environ.get("THUMB_QA"):
        for i, (text, yy) in enumerate(zip(lines, ys)):
            b = bbox(text, fonts[i]); rows = title[max(0, yy + b[1]):yy + b[3]]
            cols = np.where(rows.any(axis=0))[0]
            print(f"QA line {i + 1} ink x {cols.min()}..{cols.max()}")

    if a.eyebrow:
        ef = ImageFont.truetype(AVENIR, 22, index=2)                   # Avenir Next Demi Bold
        acc = colour(a.accent)
        if left:      # "SERIES · PASSAGE ——" flush right
            em = Image.new("L", (W, 60), 0)
            spaced(ImageDraw.Draw(em), (20, 10), a.eyebrow.upper(), ef, 255, 3)
            tw = em.getbbox()[2] - 20                   # ink width from the draw origin
            d.line([(W - x0 - 42, 64), (W - x0 - 1, 64)], fill=acc, width=3)
            spaced(d, (W - x0 - 56 - tw, 50), a.eyebrow.upper(), ef, acc, 3)
        else:
            d.line([(x0, 64), (x0 + 42, 64)], fill=acc, width=3)
            spaced(d, (x0 + 56, 50), a.eyebrow.upper(), ef, acc, 3)

    plate.paste(logo, (W - x0 - logo.width if left else x0, logo_top), logo)

    out = plate.convert("RGBA"); out.alpha_composite(layer)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    out.convert("RGB").save(a.out, "PNG", optimize=True)
    print("wrote", a.out, os.path.getsize(a.out) // 1024, "KB")


if __name__ == "__main__":
    main()
