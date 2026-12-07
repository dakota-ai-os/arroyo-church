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
"""
import argparse, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1280, 720
IMPACT = "/System/Library/Fonts/Supplemental/Impact.ttf"
AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
WHITE, GOLD = (255, 255, 255), (227, 189, 106)


def cutout(src, model="isnet-general-use"):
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


def skin_hue(img, target):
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
    mask = step(C, 7, 13) * (1 - step(C, 36, 46)) * step(H, -20, -5) * (1 - step(H, 55, 75)) * step(L, 0.2, 0.32)
    mask = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.5)
    rad = np.radians(H + 0.85 * mask * (target - H))
    C = C * (1 - 0.12 * mask)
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
    ap.add_argument("--lead", type=float, default=0.94, help="line pitch as a fraction of the font size "
                    "(Impact caps are 0.82 of it, so 0.88 leaves a tight 6%% gap)")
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
    ap.add_argument("--model", default="isnet-general-use",
                    help="rembg model; birefnet-general keeps a dark sweater against the dark wall that isnet "
                         "drops (2026-10-25: isnet lost half of Josh)")
    a = ap.parse_args()

    src = Image.open(a.src).convert("RGB")
    person, alpha = cutout(src, a.model)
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
    plate = wall.crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(5))
    plate = ImageEnhance.Brightness(plate).enhance(a.wall_bright)

    # left scrim so the type reads
    scrim = Image.new("L", (W, H))
    sd = ImageDraw.Draw(scrim)
    for x in range(W):
        sd.line([(x, 0), (x, H)], fill=int(150 * max(0.0, 1 - x / 760) ** 1.3))
    plate = Image.composite(Image.new("RGB", (W, H), (8, 6, 4)), plate, scrim)

    # --- pastor layer, scaled and placed ---
    pw, ph = int(src.width * s), int(src.height * s)
    pl = person.resize((pw, ph), Image.LANCZOS)
    rgb = soften_skin(skin_hue(tame_red(pl.convert("RGB"), a.tame_red), a.skin_hue), a.smooth, a.sharpen)
    rgb.putalpha(pl.split()[-1])
    ox = int(a.face_x - cx * s)
    oy = int(a.head_top - top * s)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(rgb, (ox, oy), rgb)                                    # paste clips off-canvas parts
    mask = np.array(layer.split()[-1])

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
    size = a.max_size
    while size > 90:
        f = ImageFont.truetype(IMPACT, size)
        boxes = [d.textbbox((0, 0), t, font=f) for t in lines]
        lh = int(size * a.lead)
        top = a.text_top if a.ink_top is None else a.ink_top - boxes[0][1]
        ys = [top + i * lh for i in range(len(lines))]
        # the last line's shadow keeps --logo-gap px above the logo (12/06: a 3-line hook that filled
        # the height left ME? 20 px over the logo, the crowding the 11/27 panel rejected)
        fits = (all(x0 + b[2] <= left_edge(y, y + lh) + a.overlap for b, y in zip(boxes, ys))
                and ys[-1] + boxes[-1][3] < H - 96
                and ys[-1] + boxes[-1][3] + 7 <= logo_top - a.logo_gap)
        if fits: break
        size -= 2
    print(f"Impact {size}pt  cap {boxes[0][3] - boxes[0][1]}px  widths " + " ".join(str(b[2]) for b in boxes))

    # a short last line (e.g. "YOU?") can grow into the space above the logo; the panel of 11/27 found
    # 1.5x read as a mismatch and ~1.15-1.2x as intentional, hence the --grow-last cap
    fonts = [f] * len(lines)
    if a.grow_last > 1 and len(lines) > 1:
        ink_top = ys[-1] + boxes[-1][1]
        s2 = size
        while s2 + 2 <= size * a.grow_last:
            g = ImageFont.truetype(IMPACT, s2 + 2)
            b = d.textbbox((0, 0), lines[-1], font=g)
            y = ink_top - b[1]
            if (y + b[3] + 7 > logo_top - a.logo_gap or
                    x0 + b[2] > left_edge(y + b[1], y + b[3]) + a.overlap):
                break
            s2 += 2
        fonts[-1] = ImageFont.truetype(IMPACT, s2)
        ys[-1] = ink_top - d.textbbox((0, 0), lines[-1], font=fonts[-1])[1]
        print(f"last line grown to {s2}pt ({s2 / size:.2f}x)")
    for i, (text, yy) in enumerate(zip(lines, ys)):
        d.text((x0 + 6, yy + 7), text, font=fonts[i], fill=(0, 0, 0))     # hard drop shadow, as on 9/20
        d.text((x0, yy), text, font=fonts[i], fill=WHITE if i == 0 else GOLD)

    if a.eyebrow:
        ef = ImageFont.truetype(AVENIR, 22, index=2)                   # Avenir Next Demi Bold
        d.line([(x0, 64), (x0 + 42, 64)], fill=GOLD, width=3)
        spaced(d, (x0 + 56, 50), a.eyebrow.upper(), ef, GOLD, 3)

    plate.paste(logo, (x0, logo_top), logo)

    out = plate.convert("RGBA"); out.alpha_composite(layer)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    out.convert("RGB").save(a.out, "PNG", optimize=True)
    print("wrote", a.out, os.path.getsize(a.out) // 1024, "KB")


if __name__ == "__main__":
    main()
