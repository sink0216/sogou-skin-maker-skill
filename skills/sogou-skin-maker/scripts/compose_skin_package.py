#!/usr/bin/env python3
"""Universal Sogou Desktop Skin Compositor & Packager (macOS .mssf + Windows classic .ssf).

Engineering capabilities (purely technical, never dictating art style):
- Clean background matting for transparent, pure-white, pure-black, or checkerboard sources
  with RGB fringe decontamination (zero white/dark halo on opposite desktop wallpapers).
- Custom AI-generated candidate-bar frame support (`--trunk-art`) with automatic 9-slice
  stretch-center purification so arbitrary silhouettes (washi tape, tickets, RPG boxes,
  dark terminals, botanical frames) stretch cleanly on long Chinese sentences.
- Three calibrated spatial layouts: `top-left`, `left-stage`, and `frame-only` (no mascot).
- Universal N-frame APNG motion (`--subject-frames` + `--delays`) for any living, mechanical,
  atmospheric, or UI signal animation.
- Deterministic macOS .mssf and Windows classic .ssf packaging with zero-warning validation
  and dynamic interactive HTML live-typing preview.
"""

from __future__ import annotations

import argparse
from collections import deque
import datetime
import json
import math
from pathlib import Path
import plistlib
import sys
import tempfile

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Pillow is required. Install with: python3 -m pip install pillow") from exc

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import apng_tool  # noqa: E402
import inspect_mssf  # noqa: E402
import inspect_ssf  # noqa: E402
import pack_mssf  # noqa: E402
import pack_ssf  # noqa: E402


DEFAULT_TOKENS = {
    "capsule_hex": "#FFFDF8",
    "frame_hex": "#DCE9B2",
    "border_hex": "#829B50",
    "pill_hex": "#FFF0D4",
    "highlight_text_hex": "#E3562B",
    "text_hex": "#2F4127",
}
CALM_MICRO_MOTION_DELAYS_CS = [350, 14, 20, 32, 120]  # 3.5s quiet typing hold -> subtle micro-event -> calm rest


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    clean = value.strip().lstrip("#")
    if len(clean) == 3:
        clean = "".join(ch * 2 for ch in clean)
    if len(clean) != 6:
        raise ValueError(f"invalid hex color: {value}")
    return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, int(round(rgb[0])))),
        max(0, min(255, int(round(rgb[1])))),
        max(0, min(255, int(round(rgb[2])))),
    )


def hex_rgba(hex_str: str, alpha: int = 255) -> tuple[int, int, int, int]:
    r, g, b = hex_to_rgb(hex_str)
    return (r, g, b, alpha)


def plist_rgba_str(hex_str: str, alpha_float: float = 1.0) -> str:
    r, g, b = hex_to_rgb(hex_str)
    return f"{r},{g},{b},{alpha_float:.2f}"


def win_colorref(hex_str: str) -> str:
    r, g, b = hex_to_rgb(hex_str)
    return f"0x{b:02x}{g:02x}{r:02x}"


def blend_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(round(c1[0] * (1 - t) + c2[0] * t)),
        int(round(c1[1] * (1 - t) + c2[1] * t)),
        int(round(c1[2] * (1 - t) + c2[2] * t)),
    )


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    def ch(c: int) -> float:
        v = c / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    return 0.2126 * ch(rgb[0]) + 0.7152 * ch(rgb[1]) + 0.0722 * ch(rgb[2])


def load_cjk_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ):
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# 1. Universal Alpha Matting (Light / Dark / Checkerboard + Edge Decontamination)
# ---------------------------------------------------------------------------

def extract_cutout(im: Image.Image, bg_mode: str = "auto", tol: int | None = None) -> Image.Image:
    """Remove perimeter background cleanly while preserving interior light/dark artwork and decontaminating edge halo.

    When `tol` is None (default), uses adaptive tolerance: tight (`14`) on pure uniform backgrounds so ivory/pastel
    bars (e.g. ceramic white/cream) never get eaten, and `24` on softer/compressed backgrounds.
    """
    rgba = im.convert("RGBA")
    if bg_mode == "transparent":
        return rgba

    w, h = rgba.size
    px = rgba.load()

    border_alphas = [px[x, 0][3] for x in range(w)] + [px[x, h - 1][3] for x in range(w)]
    if sum(1 for a in border_alphas if a < 24) > len(border_alphas) * 0.65:
        return rgba

    edge_samples: list[tuple[int, int, int]] = []
    for x in range(0, w, max(1, w // 20)):
        for y in (0, h - 1):
            if px[x, y][3] > 200:
                edge_samples.append(px[x, y][:3])
    for y in range(0, h, max(1, h // 20)):
        for x in (0, w - 1):
            if px[x, y][3] > 200:
                edge_samples.append(px[x, y][:3])
    if not edge_samples:
        return rgba

    avg_bg = (
        int(sum(c[0] for c in edge_samples) / len(edge_samples)),
        int(sum(c[1] for c in edge_samples) / len(edge_samples)),
        int(sum(c[2] for c in edge_samples) / len(edge_samples)),
    )
    avg_lum = (avg_bg[0] + avg_bg[1] + avg_bg[2]) / 3.0
    max_edge_dev = max(
        math.sqrt((c[0] - avg_bg[0]) ** 2 + (c[1] - avg_bg[1]) ** 2 + (c[2] - avg_bg[2]) ** 2)
        for c in edge_samples
    )

    # Detect baked grey/white checkerboard along borders
    neutrals = [c for c in edge_samples if (max(c) - min(c)) <= 18 and 155 <= sum(c) / 3.0 <= 255]
    is_checkerboard = False
    if bg_mode == "auto" and len(neutrals) >= len(edge_samples) * 0.78:
        lums = sorted(sum(c) / 3.0 for c in neutrals)
        if lums and 12 <= (lums[-1] - lums[0]) <= 80:
            is_checkerboard = True

    effective_mode = bg_mode
    if effective_mode == "auto":
        effective_mode = "dark" if avg_lum < 48 else "light"

    if tol is None:
        eff_tol = 14 if (not is_checkerboard and max_edge_dev <= 6.0) else 24
    else:
        eff_tol = tol

    def is_bg_pixel(r: int, g: int, b: int, a: int) -> bool:
        if a < 20:
            return True
        dist_avg = math.sqrt((r - avg_bg[0]) ** 2 + (g - avg_bg[1]) ** 2 + (b - avg_bg[2]) ** 2)
        if is_checkerboard and (max(r, g, b) - min(r, g, b)) <= 20 and 150 <= (r + g + b) / 3.0 <= 255:
            return True
        if effective_mode == "dark":
            is_near_black = avg_lum <= 24 and r <= eff_tol and g <= eff_tol and b <= eff_tol and (max(r, g, b) - min(r, g, b)) <= 18
            return is_near_black or dist_avg <= eff_tol
        # Only treat generic near-white as background when the perimeter backdrop itself IS pure white!
        # This lets pale/white minimalist bars on a contrasting mid-grey/sage backdrop cut out 100% cleanly!
        is_near_white = (
            avg_lum >= 238
            and r >= (255 - eff_tol)
            and g >= (255 - eff_tol)
            and b >= (255 - eff_tol)
            and (max(r, g, b) - min(r, g, b)) <= 18
        )
        return is_near_white or dist_avg <= eff_tol

    visited = bytearray(w * h)
    bg_mask = Image.new("L", (w, h), 255)
    mpx = bg_mask.load()
    queue: deque[tuple[int, int]] = deque()

    for x in range(w):
        for y in (0, h - 1):
            idx = y * w + x
            if not visited[idx] and is_bg_pixel(*px[x, y]):
                visited[idx] = 1
                queue.append((x, y))
    for y in range(1, h - 1):
        for x in (0, w - 1):
            idx = y * w + x
            if not visited[idx] and is_bg_pixel(*px[x, y]):
                visited[idx] = 1
                queue.append((x, y))

    while queue:
        cx, cy = queue.popleft()
        mpx[cx, cy] = 0
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                nidx = ny * w + nx
                if not visited[nidx] and is_bg_pixel(*px[nx, ny]):
                    visited[nidx] = 1
                    queue.append((nx, ny))

    # Crisp 1px fringe trim + soft AA ramp
    eroded = bg_mask.filter(ImageFilter.MinFilter(size=3))
    feathered = ImageChops.lighter(
        eroded,
        bg_mask.filter(ImageFilter.GaussianBlur(radius=0.8)).point(lambda v: int(v * 0.72)),
    )
    out = rgba.copy()
    final_alpha = ImageChops.darker(rgba.getchannel("A"), feathered)
    out.putalpha(final_alpha)

    # RGB color decontamination on semi-transparent fringe pixels (removes white/black halo on opposite wallpapers!)
    opx = out.load()
    bg_r, bg_g, bg_b = (0, 0, 0) if effective_mode == "dark" else avg_bg
    for y in range(h):
        for x in range(w):
            r, g, b, a = opx[x, y]
            if 10 < a < 245:
                af = a / 255.0
                nr = max(0, min(255, int(round((r - (1.0 - af) * bg_r) / af))))
                ng = max(0, min(255, int(round((g - (1.0 - af) * bg_g) / af))))
                nb = max(0, min(255, int(round((b - (1.0 - af) * bg_b) / af))))
                opx[x, y] = (nr, ng, nb, a)
    return out


def split_ornaments_2x2(grid_path: Path, bg_mode: str = "auto") -> dict[str, Image.Image]:
    with Image.open(grid_path) as raw:
        cut = extract_cutout(raw, bg_mode=bg_mode)
    w, h = cut.size
    mx, my = w // 2, h // 2
    quads = {
        "bl": cut.crop((0, 0, mx, my)),
        "top": cut.crop((mx, 0, w, my)),
        "rt": cut.crop((0, my, mx, h)),
        "rb": cut.crop((mx, my, w, h)),
    }
    cleaned: dict[str, Image.Image] = {}
    for key, q_im in quads.items():
        inset_x = int(q_im.width * 0.04)
        inset_y = int(q_im.height * 0.04)
        trimmed = q_im.crop((inset_x, inset_y, q_im.width - inset_x, q_im.height - inset_y))
        bbox = trimmed.getchannel("A").getbbox()
        if bbox:
            cleaned[key] = trimmed.crop(bbox)
    return cleaned


def place_fitted(dest: Image.Image, sticker: Image.Image, box: tuple[int, int, int, int]) -> None:
    x1, y1, x2, y2 = box
    bw, bh = max(1, x2 - x1), max(1, y2 - y1)
    scale = min(bw / max(1, sticker.width), bh / max(1, sticker.height))
    nw = max(1, int(round(sticker.width * scale)))
    nh = max(1, int(round(sticker.height * scale)))
    resized = sticker.resize((nw, nh), Image.Resampling.LANCZOS)
    dest.alpha_composite(resized, (x1 + (bw - nw) // 2, y1 + (bh - nh) // 2))


# ---------------------------------------------------------------------------
# 2. Universal N-Frame Subject Alignment (Pixel-Locked Contact Line)
# ---------------------------------------------------------------------------

def align_subject_frames(
    frame_paths: list[Path],
    canvas_size: tuple[int, int],
    max_box: tuple[int, int],
    bottom_y: int,
    bg_mode: str = "auto",
) -> list[Image.Image]:
    """Cut out and lock any N frames to frame_0's exact anchor, reserving headroom for upward/falling effects."""
    if not frame_paths:
        return []
    cuts: list[Image.Image] = []
    cache: dict[Path, Image.Image] = {}
    for fp in frame_paths:
        if fp not in cache:
            with Image.open(fp) as raw:
                cache[fp] = extract_cutout(raw, bg_mode=bg_mode)
        cuts.append(cache[fp])

    cut0 = cuts[0]
    bbox0 = solid_alpha_bbox(cut0, threshold=48) or cut0.getchannel("A").getbbox()
    if not bbox0:
        raise SystemExit(f"subject frame 0 is completely empty after cutout: {frame_paths[0]}")

    cw, ch = canvas_size
    mw, mh = max_box
    anchor_src_x = (bbox0[0] + bbox0[2]) / 2.0
    anchor_src_y = float(bbox0[3])

    # Compute union bounds across all same-size frames so falling ice / rising steam NEVER clips at top/sides!
    union_l, union_t, union_r, union_b = bbox0
    for c_im in cuts[1:]:
        if c_im.size == cut0.size:
            bi = solid_alpha_bbox(c_im, threshold=48) or c_im.getchannel("A").getbbox()
            if bi:
                union_l = min(union_l, bi[0])
                union_t = min(union_t, bi[1])
                union_r = max(union_r, bi[2])
                union_b = max(union_b, bi[3])

    ow = bbox0[2] - bbox0[0]
    oh = bbox0[3] - bbox0[1]
    master_scale = min(mw / max(1, ow), mh / max(1, oh))
    # Clamp scale so every frame stays inside [2..cw-2, 2..ch-2] while preserving bottom anchor on frame_0
    up_span = max(1.0, anchor_src_y - union_t)
    down_span = max(0.0, union_b - anchor_src_y)
    left_span = max(1.0, anchor_src_x - union_l)
    right_span = max(1.0, union_r - anchor_src_x)
    master_scale = min(
        master_scale,
        (bottom_y - 2) / up_span,
        (cw / 2.0 - 2) / left_span,
        (cw / 2.0 - 2) / right_span,
    )
    if down_span > 0:
        master_scale = min(master_scale, max(1.0, ch - bottom_y - 2) / down_span)

    def render_locked(cut_im: Image.Image) -> Image.Image:
        if cut_im.size == cut0.size:
            sw = max(1, int(round(cut_im.width * master_scale)))
            sh = max(1, int(round(cut_im.height * master_scale)))
            resized = cut_im.resize((sw, sh), Image.Resampling.LANCZOS)
            dst_x = int(round(cw / 2.0 - anchor_src_x * master_scale))
            dst_y = int(round(bottom_y - anchor_src_y * master_scale))
            frame = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            frame.paste(resized, (dst_x, dst_y), resized)
            return frame

        bbox = solid_alpha_bbox(cut_im, threshold=48) or cut_im.getchannel("A").getbbox() or bbox0
        cropped = cut_im.crop(bbox)
        scale = min(mw / max(1, cropped.width), mh / max(1, cropped.height))
        nw = max(1, int(round(cropped.width * scale)))
        nh = max(1, int(round(cropped.height * scale)))
        resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
        frame = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        frame.paste(resized, (cw // 2 - nw // 2, bottom_y - nh), resized)
        return frame

    return [render_locked(c) for c in cuts]


# ---------------------------------------------------------------------------
# 3. Custom AI Trunk Art + Automatic 9-Slice Stretch-Center Purification
# ---------------------------------------------------------------------------

def purify_stretch_band(im: Image.Image, sx1: int, sx2: int, blend_margin: int = 26) -> Image.Image:
    """Keep outer cap features intact while eliminating left/right studio lighting steps across [sx1..sx2].

    Uses wide exposure equalization into the midpoint column so 9-slice stretching has zero visible vertical seams.
    """
    out = im.copy()
    w, h = out.size
    px = out.load()

    col_l = [px[max(0, sx1 - 1), y] for y in range(h)]
    col_r = [px[min(w - 1, sx2), y] for y in range(h)]
    col_mid = [
        tuple(int(round((col_l[y][k] + col_r[y][k]) / 2.0)) for k in range(4))
        for y in range(h)
    ]

    for x in range(sx1, sx2):
        for y in range(h):
            px[x, y] = col_mid[y]

    # Smooth wide cubic ease transition on both sides of the stretch band
    for i in range(blend_margin):
        u = (i + 1) / (blend_margin + 1)
        t = u * u * (3.0 - 2.0 * u)  # smoothstep
        lx = sx1 - blend_margin + i
        if 0 <= lx < w:
            for y in range(h):
                o = px[lx, y]
                c = col_mid[y]
                px[lx, y] = tuple(int(round(o[k] * (1.0 - t) + c[k] * t)) for k in range(4))
        rx = sx2 + i
        if 0 <= rx < w:
            for y in range(h):
                o = px[rx, y]
                c = col_mid[y]
                px[rx, y] = tuple(int(round(c[k] * (1.0 - t) + o[k] * t)) for k in range(4))
    return out


def measure_reading_slot_1x(trunk_2x: Image.Image) -> dict:
    """Automatically measure the real flat/smooth inner reading slot of a 316x120 @2x trunk in 1x screen points.

    Uses step-wise gradient continuity so subtle leather/paper/starlight shading never falsely stops mid-pane
    (preventing text from drifting off vertical center), while still stopping sharply at bevels, end-cap
    ornaments, or real top titlebars (like Win98).
    """
    w, h = trunk_2x.size
    cx, cy = w // 2, int(round(h * 0.56))
    px = trunk_2x.load()
    base = px[cx, cy]

    def same_canvas(cur: tuple[int, int, int, int], nxt: tuple[int, int, int, int]) -> bool:
        if nxt[3] < 200:
            return False
        step_ok = abs(nxt[0] - cur[0]) <= 10 and abs(nxt[1] - cur[1]) <= 10 and abs(nxt[2] - cur[2]) <= 10
        base_ok = abs(nxt[0] - base[0]) <= 26 and abs(nxt[1] - base[1]) <= 26 and abs(nxt[2] - base[2]) <= 26
        return step_ok and base_ok

    left_2x = cx
    while left_2x > 8 and same_canvas(px[left_2x, cy], px[left_2x - 1, cy]):
        left_2x -= 1

    right_2x = cx
    while right_2x < w - 9 and same_canvas(px[right_2x, cy], px[right_2x + 1, cy]):
        right_2x += 1

    top_2x = cy
    while top_2x > 4 and same_canvas(px[cx, top_2x], px[cx, top_2x - 1]):
        top_2x -= 1

    bot_2x = cy
    while bot_2x < h - 5 and same_canvas(px[cx, bot_2x], px[cx, bot_2x + 1]):
        bot_2x += 1

    # Convert to 1x screen points and clamp to sensible optical bounds
    slot_left_1x = max(12, min(58, int(math.ceil(left_2x / 2.0))))
    slot_right_inset_1x = max(12, min(60, int(math.ceil((w - right_2x) / 2.0))))
    slot_top_1x = max(8, min(30, int(math.ceil(top_2x / 2.0))))
    slot_bottom_inset_1x = max(8, min(24, int(math.ceil((h - bot_2x) / 2.0))))

    return {
        "slot_left_1x": slot_left_1x,
        "slot_right_inset_1x": slot_right_inset_1x,
        "slot_top_1x": slot_top_1x,
        "slot_bottom_inset_1x": slot_bottom_inset_1x,
        "safe_left_1x": slot_left_1x + 8,
        "safe_right_inset_1x": slot_right_inset_1x + 8,
        "safe_top_1x": max(14, slot_top_1x + 2),
        "safe_bottom_1x": max(10, slot_bottom_inset_1x),
    }


def fit_wide_bar_preserving_caps(cropped: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Scale a wide custom bar uniformly by height so circular rivets/corners stay 100% undistorted,
    trimming excess width strictly from the straight middle stretch band (or gently fitting if narrower)."""
    scale = target_h / max(1, cropped.height)
    scaled_w = max(1, int(round(cropped.width * scale)))
    scaled = cropped.resize((scaled_w, target_h), Image.Resampling.LANCZOS)
    if scaled_w <= target_w:
        return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)

    # Keep crisp left & right fixed caps untouched; keep a clean center splice
    cap_w = int(target_w * 0.42)
    mid_w = target_w - cap_w * 2
    out = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    left_part = scaled.crop((0, 0, cap_w, target_h))
    mid_start = max(cap_w, (scaled_w - mid_w) // 2)
    mid_part = scaled.crop((mid_start, 0, mid_start + mid_w, target_h))
    right_part = scaled.crop((scaled_w - cap_w, 0, scaled_w, target_h))
    out.paste(left_part, (0, 0))
    out.paste(mid_part, (cap_w, 0))
    out.paste(right_part, (cap_w + mid_w, 0))
    return out


def solid_alpha_bbox(im: Image.Image, threshold: int = 64) -> tuple[int, int, int, int] | None:
    return im.getchannel("A").point(lambda a: 255 if a >= threshold else 0).getbbox()


def extract_trunk_cutout_safe(raw: Image.Image, bg_mode: str = "auto") -> Image.Image:
    """Cut out a candidate bar while GUARANTEEING its interior reading canvas is never hollowed out.

    If a minimalist white/ivory card with a hairline 1px border is drawn on #FFFFFF, flood-fill can leak
    through the hairline border and turn the reading area transparent. This guard detects a hollow center,
    retries with tight tolerance, and if still hollow seals the enclosed bar rectangle from original RGB.
    """
    cut = extract_cutout(raw, bg_mode=bg_mode)
    bbox = solid_alpha_bbox(cut, threshold=48) or cut.getchannel("A").getbbox()
    if not bbox:
        return cut

    def center_is_hollow(im: Image.Image, box: tuple[int, int, int, int]) -> bool:
        x1, y1, x2, y2 = box
        bw, bh = max(1, x2 - x1), max(1, y2 - y1)
        px = im.load()
        samples = []
        for fx in (0.38, 0.44, 0.50, 0.56, 0.62):
            for fy in (0.42, 0.50, 0.58):
                sx = min(im.width - 1, max(0, x1 + int(bw * fx)))
                sy = min(im.height - 1, max(0, y1 + int(bh * fy)))
                samples.append(px[sx, sy][3])
        return sum(1 for a in samples if a < 200) > len(samples) * 0.4

    if not center_is_hollow(cut, bbox):
        return cut

    # Retry with tight tolerance first (handles pale ivory interiors inside crisp borders)
    tight = extract_cutout(raw, bg_mode=bg_mode, tol=5)
    t_bbox = solid_alpha_bbox(tight, threshold=48) or tight.getchannel("A").getbbox()
    if t_bbox and not center_is_hollow(tight, t_bbox):
        return tight

    # Still hollow (e.g. hairline white-on-white border leaked): seal the enclosed inner bar rectangle from raw RGB
    src_rgba = raw.convert("RGBA")
    sealed = tight.copy() if t_bbox else cut.copy()
    x1, y1, x2, y2 = t_bbox or bbox
    inset_x = max(2, int((x2 - x1) * 0.03))
    inset_y = max(2, int((y2 - y1) * 0.08))
    spx = sealed.load()
    rpx = src_rgba.load()
    for y in range(y1 + inset_y, max(y1 + inset_y, y2 - inset_y)):
        for x in range(x1 + inset_x, max(x1 + inset_x, x2 - inset_x)):
            if spx[x, y][3] < 245:
                r, g, b, _ = rpx[x, y]
                spx[x, y] = (r, g, b, 255)
    return sealed


def prepare_custom_mac_trunk_2x(
    trunk_art: Path,
    bg_mode: str = "auto",
    ornaments: dict[str, Image.Image] | None = None,
    preserve_center: bool = False,
) -> Image.Image:
    """Cut out an AI-drawn custom candidate bar, fit into 316x120 @2x preserving cap proportions, and optionally purify stretch center x=124..180."""
    with Image.open(trunk_art) as raw:
        cut = extract_trunk_cutout_safe(raw, bg_mode=bg_mode)
    bbox = solid_alpha_bbox(cut) or cut.getchannel("A").getbbox()
    if not bbox:
        raise SystemExit(f"trunk art image is empty after cutout: {trunk_art}")
    cropped = cut.crop(bbox)

    canvas = Image.new("RGBA", (316, 120), (0, 0, 0, 0))
    fitted = fit_wide_bar_preserving_caps(cropped, 308, 104)
    canvas.paste(fitted, (4, 8), fitted)
    safe = canvas if preserve_center else purify_stretch_band(canvas, sx1=124, sx2=180, blend_margin=26)

    if ornaments:
        if "bl" in ornaments:
            place_fitted(safe, ornaments["bl"], (4, 54, 62, 116))
        if "top" in ornaments:
            place_fitted(safe, ornaments["top"], (82, 2, 116, 26))
        if "rt" in ornaments:
            place_fitted(safe, ornaments["rt"], (252, 4, 312, 48))
        if "rb" in ornaments:
            place_fitted(safe, ornaments["rb"], (252, 74, 312, 116))
    return safe


def measure_win_reading_slot(skin1: Image.Image) -> dict:
    """Measure the real flat/smooth inner reading slot of a 420x120 Windows skin1.png."""
    w, h = skin1.size
    cx, cy = 200, 74
    px = skin1.load()
    base = px[cx, cy]

    def same_canvas(cur: tuple[int, int, int, int], nxt: tuple[int, int, int, int]) -> bool:
        if nxt[3] < 200:
            return False
        step_ok = abs(nxt[0] - cur[0]) <= 10 and abs(nxt[1] - cur[1]) <= 10 and abs(nxt[2] - cur[2]) <= 10
        base_ok = abs(nxt[0] - base[0]) <= 26 and abs(nxt[1] - base[1]) <= 26 and abs(nxt[2] - base[2]) <= 26
        return step_ok and base_ok

    left_x = cx
    while left_x > 48 and same_canvas(px[left_x, cy], px[left_x - 1, cy]):
        left_x -= 1

    right_x = cx
    while right_x < w - 24 and same_canvas(px[right_x, cy], px[right_x + 1, cy]):
        right_x += 1

    top_y = cy
    while top_y > 20 and same_canvas(px[cx, top_y], px[cx, top_y - 1]):
        top_y -= 1

    bot_y = cy
    while bot_y < h - 6 and same_canvas(px[cx, bot_y], px[cx, bot_y + 1]):
        bot_y += 1

    safe_left = max(66, min(128, left_x + 12))
    safe_right_inset = max(42, min(116, (w - right_x) + 12))
    return {
        "slot_left": left_x,
        "slot_right_inset": w - right_x,
        "slot_top": top_y,
        "slot_bottom": bot_y,
        "safe_left": safe_left,
        "safe_right_inset": safe_right_inset,
    }


def prepare_custom_win_skin1(
    trunk_art: Path,
    bg_mode: str = "auto",
    ornaments: dict[str, Image.Image] | None = None,
    preserve_center: bool = False,
) -> Image.Image:
    """Adapt AI-drawn custom candidate bar into Windows 420x120 Scheme_H1 canvas (headroom y=0..32, bar x=48..398, y=34..114, stretch x=170..230)."""
    with Image.open(trunk_art) as raw:
        cut = extract_trunk_cutout_safe(raw, bg_mode=bg_mode)
    bbox = solid_alpha_bbox(cut) or cut.getchannel("A").getbbox()
    if not bbox:
        raise SystemExit(f"trunk art image is empty after cutout: {trunk_art}")
    cropped = cut.crop(bbox)

    canvas = Image.new("RGBA", (420, 120), (0, 0, 0, 0))
    # Preserve circular cap proportions; give Windows 2-row (pinyin + candidates) generous 92px height (y=22..114)
    fitted = fit_wide_bar_preserving_caps(cropped, 354, 92)
    canvas.paste(fitted, (46, 22), fitted)
    safe = canvas if preserve_center else purify_stretch_band(canvas, sx1=170, sx2=230, blend_margin=26)

    if ornaments:
        if "top" in ornaments:
            place_fitted(safe, ornaments["top"], (122, 28, 158, 46))
        if "rt" in ornaments:
            place_fitted(safe, ornaments["rt"], (346, 26, 398, 64))
        if "rb" in ornaments:
            place_fitted(safe, ornaments["rb"], (346, 78, 398, 116))
    return safe


def render_fallback_mac_trunk_2x(tokens: dict, ornaments: dict[str, Image.Image]) -> Image.Image:
    """Clean 4x-supersampled double-layered capsule used when no custom --trunk-art is passed (supports both light & dark themes)."""
    ss = 4
    W, H = 316 * ss, 120 * ss
    hi = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)

    frame_rgb = hex_to_rgb(tokens["frame_hex"])
    border_rgb = hex_to_rgb(tokens["border_hex"])
    cap_rgb = hex_to_rgb(tokens["capsule_hex"])
    is_dark = relative_luminance(cap_rgb) < 0.28

    outer_stroke = blend_rgb(border_rgb, (255, 255, 255), 0.22) if is_dark else blend_rgb(border_rgb, (52, 46, 38), 0.22)
    inner_rim = (255, 255, 255, 55) if is_dark else (255, 255, 255, 210)

    d.rounded_rectangle((20, 34, W - 20, H - 34), radius=136, fill=(*frame_rgb, 255), outline=(*outer_stroke, 255), width=14)
    d.rounded_rectangle((36, 50, W - 36, H - 50), radius=120, outline=inner_rim, width=7)
    inner_left = 136 if ornaments.get("bl") is not None else 84
    d.rounded_rectangle((inner_left, 86, W - 88, H - 86), radius=82, fill=(*cap_rgb, 255), outline=(*border_rgb, 200), width=8)

    trunk = hi.resize((316, 120), Image.Resampling.LANCZOS)
    if "bl" in ornaments:
        place_fitted(trunk, ornaments["bl"], (4, 54, 62, 116))
    if "top" in ornaments:
        place_fitted(trunk, ornaments["top"], (82, 2, 116, 26))
    if "rt" in ornaments:
        place_fitted(trunk, ornaments["rt"], (252, 4, 312, 48))
    if "rb" in ornaments:
        place_fitted(trunk, ornaments["rb"], (252, 74, 312, 116))
    return trunk


def render_fallback_win_skin1(tokens: dict, ornaments: dict[str, Image.Image]) -> Image.Image:
    ss = 3
    W, H = 420 * ss, 120 * ss
    hi = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)

    frame_rgb = hex_to_rgb(tokens["frame_hex"])
    border_rgb = hex_to_rgb(tokens["border_hex"])
    cap_rgb = hex_to_rgb(tokens["capsule_hex"])
    is_dark = relative_luminance(cap_rgb) < 0.28
    outer_stroke = blend_rgb(border_rgb, (255, 255, 255), 0.22) if is_dark else blend_rgb(border_rgb, (52, 46, 38), 0.22)
    inner_rim = (255, 255, 255, 55) if is_dark else (255, 255, 255, 205)

    d.rounded_rectangle((52 * ss, 42 * ss, 394 * ss, 112 * ss), radius=24 * ss, fill=(*frame_rgb, 255), outline=(*outer_stroke, 255), width=3 * ss)
    d.rounded_rectangle((55 * ss, 45 * ss, 391 * ss, 109 * ss), radius=21 * ss, outline=inner_rim, width=2 * ss)
    d.rounded_rectangle((62 * ss, 49 * ss, 384 * ss, 105 * ss), radius=15 * ss, fill=(*cap_rgb, 255), outline=(*border_rgb, 185), width=2 * ss)

    skin1 = hi.resize((420, 120), Image.Resampling.LANCZOS)
    if "top" in ornaments:
        place_fitted(skin1, ornaments["top"], (122, 36, 158, 54))
    if "rt" in ornaments:
        place_fitted(skin1, ornaments["rt"], (346, 34, 398, 72))
    if "rb" in ornaments:
        place_fitted(skin1, ornaments["rb"], (346, 78, 398, 116))
    return skin1


def detect_sharp_corners(trunk_2x: Image.Image) -> bool:
    """Detect whether a trunk frame uses sharp rectangular corners (e.g. Win98, terminal, pixel) vs rounded pills."""
    bbox = solid_alpha_bbox(trunk_2x, threshold=128)
    if not bbox:
        return False
    x1, y1, x2, y2 = bbox
    w, h = x2 - x1, y2 - y1
    if w < 20 or h < 20:
        return False
    # Sample 4px inside the top-left and bottom-right bounding corners: sharp rects are opaque there, rounded pills are transparent
    px = trunk_2x.load()
    tl_a = px[min(trunk_2x.width - 1, x1 + 4), min(trunk_2x.height - 1, y1 + 4)][3]
    br_a = px[max(0, x2 - 5), max(0, y2 - 5)][3]
    return tl_a >= 180 and br_a >= 180


def render_status_button(
    size: tuple[int, int],
    label: str,
    bg_hex: str,
    fg_hex: str,
    border_hex: str,
    sharp_rect: bool = False,
    state: str = "normal",
) -> Image.Image:
    """Render crisp 4x-supersampled status bar buttons matching either sharp beveled (Win98/retro) or soft tactile pill themes."""
    ss = 4
    w, h = size
    W, H = w * ss, h * ss
    hi = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)

    bg_rgb = hex_to_rgb(bg_hex)
    bd_rgb = hex_to_rgb(border_hex)
    is_dark = relative_luminance(bg_rgb) < 0.25

    if sharp_rect:
        # Classic crisp 3D beveled rectangular button (Win98 / retro OS / pixel)
        pad = ss
        d.rectangle((pad, pad, W - pad - 1, H - pad - 1), fill=(*bg_rgb, 255))
        hi_col = (255, 255, 255, 240) if not is_dark else (255, 255, 255, 90)
        lo_col = (64, 68, 76, 255) if not is_dark else (10, 12, 16, 255)
        mid_col = (140, 144, 152, 255) if not is_dark else (45, 50, 58, 255)
        if state == "pressed":
            hi_col, lo_col = lo_col, hi_col
        # Outer bevel
        d.line([(pad, pad), (W - pad - 1, pad)], fill=hi_col, width=ss)
        d.line([(pad, pad), (pad, H - pad - 1)], fill=hi_col, width=ss)
        d.line([(pad, H - pad - 1), (W - pad - 1, H - pad - 1)], fill=lo_col, width=ss)
        d.line([(W - pad - 1, pad), (W - pad - 1, H - pad - 1)], fill=lo_col, width=ss)
        # Inner subtle shadow bevel
        d.line([(pad + ss, H - pad - ss - 1), (W - pad - ss - 1, H - pad - ss - 1)], fill=mid_col, width=max(1, ss // 2))
        d.line([(W - pad - ss - 1, pad + ss), (W - pad - ss - 1, H - pad - ss - 1)], fill=mid_col, width=max(1, ss // 2))
    else:
        # Soft modern tactile button with whisper-thin refined border (never chunky pixelated outline!)
        stroke_alpha = 115 if state == "normal" else 165
        stroke_rgb = blend_rgb(bd_rgb, bg_rgb, 0.35) if state == "normal" else bd_rgb
        d.rounded_rectangle(
            (ss, ss, W - ss - 1, H - ss - 1),
            radius=9 * ss,
            fill=(*bg_rgb, 255),
            outline=(*stroke_rgb, stroke_alpha),
            width=max(2, int(ss * 1.1)),
        )
        if not is_dark and state != "pressed":
            d.rounded_rectangle(
                (2 * ss, 2 * ss, W - 2 * ss - 1, H - 2 * ss - 1),
                radius=8 * ss,
                outline=(255, 255, 255, 165),
                width=max(1, ss // 2),
            )

    im = hi.resize((w, h), Image.Resampling.LANCZOS)
    d2 = ImageDraw.Draw(im)
    if label == "MENU_DOTS":
        # Draw 3 razor-sharp symmetrical vector dots instead of uneven font glyphs
        dot_rgb = hex_rgba(fg_hex, 235)
        cy = h // 2 + (1 if state == "pressed" else 0)
        cx = w // 2
        r = 1.6
        for dx in (-6, 0, 6):
            d2.ellipse((cx + dx - r, cy - r, cx + dx + r, cy + r), fill=dot_rgb)
    else:
        fsize = 12 if len(label) > 1 else 13
        font = load_cjk_font(fsize)
        bbox = d2.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        y_off = 1 if state == "pressed" else 0
        d2.text(
            ((w - tw) / 2 - bbox[0], (h - th) / 2 - bbox[1] - 0.5 + y_off),
            label,
            font=font,
            fill=hex_rgba(fg_hex, 255),
        )
    return im


def split_status_icons_strip(strip_path: Path, bg_mode: str = "auto") -> dict[str, Image.Image]:
    """Split a 1x3 horizontal AI icon strip into {'cn', 'en', 'menu'} clean transparent cutouts."""
    with Image.open(strip_path) as raw:
        eff_bg = "auto" if (bg_mode == "transparent" and raw.mode != "RGBA") else bg_mode
        cut = extract_cutout(raw, bg_mode=eff_bg)
    w, h = cut.size
    third = w // 3
    slices = {
        "cn": cut.crop((0, 0, third, h)),
        "en": cut.crop((third, 0, third * 2, h)),
        "menu": cut.crop((third * 2, 0, w, h)),
    }
    out: dict[str, Image.Image] = {}
    for key, part in slices.items():
        bbox = solid_alpha_bbox(part, threshold=40) or part.getchannel("A").getbbox()
        if bbox:
            out[key] = part.crop(bbox)
    return out


def render_themed_icon_states(
    icon_rgba: Image.Image,
    size: tuple[int, int],
) -> tuple[Image.Image, Image.Image, Image.Image]:
    """Fit an AI-drawn themed icon cleanly into `size` and synthesize crisp (normal, hover, pressed) states."""
    w, h = size

    def fit_icon(im: Image.Image, scale_mul: float = 1.0, dy: int = 0) -> Image.Image:
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        pad = 2
        avail_w = max(4, int(round((w - pad * 2) * scale_mul)))
        avail_h = max(4, int(round((h - pad * 2) * scale_mul)))
        sc = min(avail_w / max(1, im.width), avail_h / max(1, im.height))
        nw = max(1, int(round(im.width * sc)))
        nh = max(1, int(round(im.height * sc)))
        resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas.alpha_composite(resized, ((w - nw) // 2, max(0, min(h - nh, (h - nh) // 2 + dy))))
        return canvas

    def adjust_rgb(im: Image.Image, gain: float) -> Image.Image:
        out = im.copy()
        px = out.load()
        for y in range(out.height):
            for x in range(out.width):
                r, g, b, a = px[x, y]
                if a > 0:
                    px[x, y] = (
                        max(0, min(255, int(round(r * gain)))),
                        max(0, min(255, int(round(g * gain)))),
                        max(0, min(255, int(round(b * gain)))),
                        a,
                    )
        return out

    normal = fit_icon(icon_rgba, scale_mul=0.94, dy=0)
    hover = adjust_rgb(fit_icon(icon_rgba, scale_mul=1.0, dy=-1), 1.08)
    pressed = adjust_rgb(fit_icon(icon_rgba, scale_mul=0.90, dy=1), 0.86)
    return normal, hover, pressed


def build_matching_win_statusbar(
    trunk_2x: Image.Image | None,
    tokens: dict,
    subject_master: Image.Image | None,
    ornaments: dict[str, Image.Image],
    statusbar_style: str = "auto",
    has_themed_icons: bool = False,
) -> tuple[Image.Image, dict]:
    """Build a crisp Windows status bar.

    - `sticker` (auto default whenever a subject exists): pure transparent subject-only desktop sticker
      (just the coffee cup / Banana Cat / pet itself!) with themed floating `中` & `更多` icons.
    - `mini-bar` (auto default for `frame-only` skins without a subject): miniature version of the custom trunk art.
    """
    has_sub = subject_master is not None
    sharp_rect = detect_sharp_corners(trunk_2x) if trunk_2x is not None else False
    resolved_style = statusbar_style
    if resolved_style == "auto":
        resolved_style = "sticker" if has_sub else "mini-bar"

    if resolved_style == "sticker" and subject_master is not None:
        bw, bh = (154, 100) if has_themed_icons else (136, 98)
        bar = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        s_bbox = solid_alpha_bbox(subject_master, threshold=48) or subject_master.getchannel("A").getbbox()
        s_im = subject_master.crop(s_bbox) if s_bbox else subject_master
        max_sw, max_sh = 76, 84
        sc = min(max_sw / max(1, s_im.width), max_sh / max(1, s_im.height))
        nw, nh = max(1, int(round(s_im.width * sc))), max(1, int(round(s_im.height * sc)))
        s_res = s_im.resize((nw, nh), Image.Resampling.LANCZOS)
        sx = max(4, (82 - nw) // 2)
        sy = max(4, bh - nh - 6)
        bar.alpha_composite(s_res, (sx, sy))

        if has_themed_icons:
            cn_w, cn_h = 34, 34
            menu_w, menu_h = 32, 32
        else:
            cn_w, cn_h = 26, 24
            menu_w, menu_h = 22, 22
        sub_right = sx + nw
        cn_x = min(bw - cn_w - menu_w - 8, max(54, sub_right - 2))
        cn_y = bh - cn_h - 6
        menu_x = cn_x + cn_w + 4
        menu_y = bh - menu_h - 7
        meta = {
            "style": "sticker",
            "bar_size": [bw, bh],
            "sharp_rect": sharp_rect,
            "themed_icons": has_themed_icons,
            "cn_pos": [cn_x, cn_y],
            "cn_size": [cn_w, cn_h],
            "menu_pos": [menu_x, menu_y],
            "menu_size": [menu_w, menu_h],
        }
        return bar, meta

    bar = Image.new("RGBA", (172, 112), (0, 0, 0, 0))
    bar_x = 46 if has_sub else 24
    bar_w = 122 if has_sub else 124
    bar_h = 54
    bar_y = 54

    if trunk_2x is not None:
        bbox = solid_alpha_bbox(trunk_2x, threshold=64) or trunk_2x.getchannel("A").getbbox()
        if bbox:
            cropped = trunk_2x.crop(bbox)
            mini_bar = fit_wide_bar_preserving_caps(cropped, bar_w, bar_h)
            bar.alpha_composite(mini_bar, (bar_x, bar_y))
            m_px = mini_bar.load()
            mcx, mcy = bar_w // 2, int(bar_h * 0.60)
            mbase = m_px[mcx, mcy]

            def same_m(p: tuple[int, int, int, int]) -> bool:
                return p[3] >= 200 and abs(p[0] - mbase[0]) <= 14 and abs(p[1] - mbase[1]) <= 14 and abs(p[2] - mbase[2]) <= 14

            mt = mcy
            while mt > 4 and same_m(m_px[mcx, mt - 1]):
                mt -= 1
            mb = mcy
            while mb < bar_h - 4 and same_m(m_px[mcx, mb + 1]):
                mb += 1
            ml = mcx
            while ml > 6 and same_m(m_px[ml - 1, mcy]):
                ml -= 1
            mr = mcx
            while mr < bar_w - 6 and same_m(m_px[mr + 1, mcy]):
                mr += 1
            slot_cy = bar_y + (mt + mb) // 2 if sharp_rect else bar_y + bar_h // 2
            slot_x1 = bar_x + ml
            slot_x2 = bar_x + mr
        else:
            slot_cy, slot_x1, slot_x2 = bar_y + bar_h // 2, bar_x + 12, bar_x + bar_w - 12
    else:
        ss = 4
        hi = Image.new("RGBA", (bar_w * ss, bar_h * ss), (0, 0, 0, 0))
        hd = ImageDraw.Draw(hi)
        hd.rounded_rectangle(
            (ss, ss, bar_w * ss - ss - 1, bar_h * ss - ss - 1),
            radius=22 * ss,
            fill=hex_rgba(tokens["frame_hex"], 252),
            outline=hex_rgba(tokens["border_hex"], 170),
            width=int(ss * 1.4),
        )
        bar.alpha_composite(hi.resize((bar_w, bar_h), Image.Resampling.LANCZOS), (bar_x, bar_y))
        slot_cy, slot_x1, slot_x2 = bar_y + bar_h // 2, bar_x + 14, bar_x + bar_w - 14

    if subject_master is not None:
        s_bbox = solid_alpha_bbox(subject_master, threshold=48) or subject_master.getchannel("A").getbbox()
        s_im = subject_master.crop(s_bbox) if s_bbox else subject_master
        max_sw, max_sh = 54, 68
        sc = min(max_sw / max(1, s_im.width), max_sh / max(1, s_im.height))
        nw, nh = max(1, int(round(s_im.width * sc))), max(1, int(round(s_im.height * sc)))
        s_res = s_im.resize((nw, nh), Image.Resampling.LANCZOS)
        sx = max(2, bar_x - nw + 10)
        sy = max(4, (bar_y + bar_h) - nh)
        bar.alpha_composite(s_res, (sx, sy))

    if "bl" in ornaments:
        place_fitted(bar, ornaments["bl"], (bar_x - 6, bar_y + bar_h - 26, bar_x + 18, bar_y + bar_h))

    cn_w, cn_h = (28, 24) if sharp_rect else (26, 22)
    menu_w, menu_h = (26, 24) if sharp_rect else (24, 22)
    avail_w = max(56, slot_x2 - slot_x1)
    gap = max(6, min(11, avail_w - cn_w - menu_w - 10))
    total_bw = cn_w + gap + menu_w
    start_x = int(round((slot_x1 + slot_x2 - total_bw) / 2.0))
    if has_sub:
        start_x = max(start_x, bar_x + (16 if sharp_rect else 22))
    cn_x = start_x
    cn_y = int(round(slot_cy - cn_h / 2.0))
    menu_x = cn_x + cn_w + gap
    menu_y = int(round(slot_cy - menu_h / 2.0))

    meta = {
        "style": "mini-bar",
        "bar_size": [172, 112],
        "sharp_rect": sharp_rect,
        "cn_pos": [cn_x, cn_y],
        "cn_size": [cn_w, cn_h],
        "menu_pos": [menu_x, menu_y],
        "menu_size": [menu_w, menu_h],
    }
    return bar, meta


# ---------------------------------------------------------------------------
# 4. Main Multi-Layout Desktop Bundle Builder (.mssf + .ssf + Preview HTML)
# ---------------------------------------------------------------------------

def compose_bundle(
    output_dir: Path,
    skin_name: str,
    tokens: dict | None = None,
    layout: str = "auto",
    trunk_art: Path | None = None,
    subject_frames: list[Path] | None = None,
    frame_delays_cs: list[int] | None = None,
    apng_plays: int = 1,
    ornaments_grid: Path | None = None,
    bg_mode: str = "auto",
    platforms: str = "all",
    version: str = "2.0",
    author: str = "SogouSkinMaker",
    style_title: str = "定制风格",
    design_note: str = "",
    open_preview: bool = False,
    preserve_center: bool = False,
    statusbar_style: str = "auto",
    status_icons_strip: Path | None = None,
) -> dict:
    merged_tokens = dict(DEFAULT_TOKENS)
    if tokens:
        for k, v in tokens.items():
            if v:
                merged_tokens[k] = v

    today_str = datetime.date.today().isoformat()
    today_compact = today_str.replace("-", "")
    is_dark_theme = relative_luminance(hex_to_rgb(merged_tokens["capsule_hex"])) < 0.28

    frames_list = [p for p in (subject_frames or []) if p and p.is_file()]
    has_subject = len(frames_list) > 0
    resolved_layout = layout
    if resolved_layout == "auto":
        resolved_layout = "top-left" if has_subject else "frame-only"
    if resolved_layout == "frame-only":
        has_subject = False
        frames_list = []

    ornaments = split_ornaments_2x2(ornaments_grid, bg_mode=bg_mode) if (ornaments_grid and ornaments_grid.is_file()) else {}

    output_dir.mkdir(parents=True, exist_ok=True)
    source_dir = output_dir / "_editable_source"
    source_dir.mkdir(parents=True, exist_ok=True)

    mac_frames_2x: list[Image.Image] = []
    if has_subject:
        bottom_y = 132 if resolved_layout == "top-left" else 144
        mac_frames_2x = align_subject_frames(frames_list, (200, 160), (150, 124), bottom_y=bottom_y, bg_mode=bg_mode)
        mac_frames_2x[0].save(source_dir / "subject_master.png", "PNG")

    is_animated = len(mac_frames_2x) > 1
    if is_animated:
        if frame_delays_cs and len(frame_delays_cs) == len(mac_frames_2x):
            resolved_delays = frame_delays_cs
        elif len(mac_frames_2x) == len(CALM_MICRO_MOTION_DELAYS_CS):
            resolved_delays = list(CALM_MICRO_MOTION_DELAYS_CS)
        else:
            resolved_delays = [350] + [24] * (len(mac_frames_2x) - 1)
    else:
        resolved_delays = []

    safe_slug = "".join(ch if ch.isalnum() or ch in ("-", "_", "·") else "-" for ch in skin_name).strip("-") or "custom-skin"

    chips = [
        {"label": "CANVAS", "hex": merged_tokens["capsule_hex"]},
        {"label": "FRAME", "hex": merged_tokens["frame_hex"]},
        {"label": "BORDER", "hex": merged_tokens["border_hex"]},
        {"label": "ACCENT", "hex": merged_tokens["highlight_text_hex"]},
        {"label": "INK", "hex": merged_tokens["text_hex"]},
    ]

    artifacts: dict = {
        "skin_name": skin_name,
        "style_title": style_title,
        "design_note": design_note or "左右固定端盖承载材质与装饰，正中拉伸带自动净化，长短句打字均保持原比例不变形。",
        "layout": resolved_layout,
        "has_subject": has_subject,
        "animated": is_animated,
        "frame_count": len(mac_frames_2x),
        "delays_cs": resolved_delays,
        "apng_plays": apng_plays,
        "is_dark_theme": is_dark_theme,
        "author": author,
        "tokens": merged_tokens,
        "chips": chips,
        "output_dir": str(output_dir),
    }

    want_mac = platforms in ("all", "pc", "mac")
    want_win = platforms in ("all", "pc", "win", "windows")
    shared_trunk_2x: Image.Image | None = None

    # --- Build macOS .mssf ---
    if want_mac:
        with tempfile.TemporaryDirectory() as tmp:
            inner = Path(tmp) / "Skin"
            inner.mkdir(parents=True)

            if trunk_art and trunk_art.is_file():
                trunk_2x = prepare_custom_mac_trunk_2x(trunk_art, bg_mode=bg_mode, ornaments=ornaments, preserve_center=preserve_center)
            else:
                trunk_2x = render_fallback_mac_trunk_2x(merged_tokens, ornaments)
            shared_trunk_2x = trunk_2x
            slot_metrics = measure_reading_slot_1x(trunk_2x)
            artifacts["slot_metrics"] = slot_metrics
            trunk_2x.save(inner / "skin@2x.png", "PNG")
            trunk_2x.resize((158, 60), Image.Resampling.LANCZOS).save(inner / "skin.png", "PNG")

            if has_subject:
                if is_animated:
                    f2_paths, f1_paths = [], []
                    for idx, f2 in enumerate(mac_frames_2x):
                        f1 = f2.resize((100, 80), Image.Resampling.LANCZOS)
                        p2 = Path(tmp) / f"m2_{idx}.png"
                        p1 = Path(tmp) / f"m1_{idx}.png"
                        f2.save(p2, "PNG")
                        f1.save(p1, "PNG")
                        f2_paths.append(p2)
                        f1_paths.append(p1)
                    apng_tool.assemble(f2_paths, inner / "chars_0@2x.png", plays=apng_plays, per_frame_delays_cs=resolved_delays)
                    apng_tool.assemble(f1_paths, inner / "chars_0.png", plays=apng_plays, per_frame_delays_cs=resolved_delays)
                else:
                    mac_frames_2x[0].save(inner / "chars_0@2x.png", "PNG")
                    mac_frames_2x[0].resize((100, 80), Image.Resampling.LANCZOS).save(inner / "chars_0.png", "PNG")

            empty_1x = Image.new("RGBA", (2, 2), (0, 0, 0, 0))
            empty_2x = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
            for prefix in ("pageup", "pagedown"):
                for i in range(4):
                    empty_1x.save(inner / f"{prefix}_{i}.png", "PNG")
                    empty_2x.save(inner / f"{prefix}_{i}@2x.png", "PNG")

            hum_2x = Image.new("RGBA", (48, 48), (0, 0, 0, 0))
            ImageDraw.Draw(hum_2x).rounded_rectangle(
                (2, 2, 46, 46), radius=14, fill=hex_rgba(merged_tokens["border_hex"], 240), outline=(255, 255, 255, 210), width=2
            )
            hum_2x.save(inner / "humming_def@2x.png", "PNG")
            hum_2x.resize((24, 24), Image.Resampling.LANCZOS).save(inner / "humming_def.png", "PNG")

            ban_2x = Image.new("RGBA", (340, 110), (0, 0, 0, 0))
            ImageDraw.Draw(ban_2x).rounded_rectangle(
                (4, 4, 336, 106), radius=24, fill=hex_rgba(merged_tokens["capsule_hex"], 248), outline=hex_rgba(merged_tokens["border_hex"], 220), width=3
            )
            ban_2x.save(inner / "banner@2x.png", "PNG")
            ban_2x.resize((170, 55), Image.Resampling.LANCZOS).save(inner / "banner.png", "PNG")

            growl_2x = Image.new("RGBA", (294, 100), (0, 0, 0, 0))
            ImageDraw.Draw(growl_2x).rounded_rectangle(
                (4, 4, 290, 96), radius=22, fill=hex_rgba(merged_tokens["capsule_hex"], 248), outline=hex_rgba(merged_tokens["border_hex"], 220), width=3
            )
            growl_1x = growl_2x.resize((147, 50), Image.Resampling.LANCZOS)
            for i in range(6):
                growl_2x.save(inner / f"growl_{i}@2x.png", "PNG")
                growl_1x.save(inner / f"growl_{i}.png", "PNG")

            def img_node(name: str, stretch: str = "0,0,0,0", empty_st: bool = False) -> dict:
                st = "" if empty_st else "0"
                return {"ImgName": name, "ScalSize": "0,0", "StretchCenter": stretch, "StretchTypeH": st, "StretchTypeV": st}

            # Auto-measured reading slot padding so text NEVER crashes into curved bevels OR leaves dead air!
            s_top = slot_metrics["safe_top_1x"]
            s_bot = slot_metrics["safe_bottom_1x"]
            s_left = slot_metrics["safe_left_1x"]
            s_right = slot_metrics["safe_right_inset_1x"]

            if resolved_layout == "frame-only":
                cur_offset = "-16,-10"
                font_padding = f"{s_top},{s_right},{s_bot},{s_left}"
                char_padding = None
            elif resolved_layout == "left-stage":
                cur_offset = "-76,-22"
                font_padding = f"{s_top},{s_right},{s_bot},{max(s_left, 42)}"
                char_padding = "-24,80,-12,9"
            else:  # top-left
                cur_offset = "-73,-42"
                font_padding = f"{s_top},{s_right},{s_bot},{max(s_left, 37)}"
                char_padding = "-59,80,-28,9"

            skin_info: dict = {
                "FontSetting": {
                    "HotBgColor": plist_rgba_str(merged_tokens["pill_hex"]),
                    "HotBgPadding": "3,8,3,8",
                    "HotStyle": {"FontColor": plist_rgba_str(merged_tokens["highlight_text_hex"]), "FontName": "PingFangSC-Regular", "FontSize": "16", "FontStyle": "2|1"},
                    "Level": "3",
                    "Padding": font_padding,
                    "Shadow": {"Available": "0", "Color": "0,0,0,0.00", "Offset": "0,0", "Radius": "0"},
                    "Style": {"FontColor": plist_rgba_str(merged_tokens["text_hex"]), "FontName": "PingFangSC-Regular", "FontSize": "16", "FontStyle": "2|1"},
                },
                "PageDownInfo": {
                    "Alignment": "33",
                    "Component": [img_node(f"pagedown_{i}.png") for i in range(4)],
                    "Level": "2",
                    "Padding": "4,22,4,0",
                    "Shadow": {"Available": "0", "Color": "0,0,0,0.00", "Offset": "0,0", "Radius": "0"},
                },
                "PageUpInfo": {
                    "Alignment": "33",
                    "Component": [img_node(f"pageup_{i}.png") for i in range(4)],
                    "Level": "1",
                    "Padding": "4,22,4,0",
                    "Shadow": {"Available": "0", "Color": "0,0,0,0.00", "Offset": "0,0", "Radius": "0"},
                },
                "TrunkImageInfo": {
                    "CurOffset": cur_offset,
                    "ImgNode": img_node("skin.png", stretch="62,22,28,16", empty_st=True),
                    "Level": "0",
                    "Shadow": {"Available": "1", "Color": plist_rgba_str(merged_tokens["border_hex"], 0.16), "Offset": "0,-2", "Radius": "4"},
                },
            }

            if has_subject and char_padding is not None:
                skin_info["Characterization"] = [
                    {
                        "Alignment": "11",
                        "Component": [img_node("chars_0.png")],
                        "Level": "4",
                        "Padding": char_padding,
                        "Shadow": {"Available": "0", "Color": "0,0,0,1.00", "Offset": "0,0", "Radius": "0"},
                    }
                ]

            plist_data = {
                "AdditionalInfo": {
                    "AssignedSkinID": "",
                    "AuthorName": author,
                    "MiniumSupportVersion": "2.9",
                    "ProtocolVersion": "1.0.0",
                    "SkinName": skin_name,
                    "SkinVersion": f"{version}.{today_compact}",
                    "TipInformation": "当前皮肤仅支持2.9及以上版本输入法，请您升级输入法。",
                },
                "AuthorInfo": {
                    "AuthorMail": "",
                    "AuthorName": author,
                    "SinaWeibo": "",
                    "SkinDescription": f"{style_title} · 定制输入法皮肤",
                    "TencentWeibo": "",
                },
                "NotificationInfo": {
                    "BannerNotif": {
                        "AnimIn": "201",
                        "AnimOut": "202",
                        "ContentAttr": {"FontColor": plist_rgba_str(merged_tokens["text_hex"]), "FontName": "LucidaGrande", "FontSize": "12", "FontStyle": "2|1"},
                        "ContentPos": "0,0",
                        "ImgNode": img_node("banner.png"),
                        "TitleAttr": {"FontColor": plist_rgba_str(merged_tokens["highlight_text_hex"]), "FontName": "LucidaGrande", "FontSize": "13", "FontStyle": "2|1"},
                        "TitlePos": "15,12",
                    },
                    "GrowlNotif": [
                        {
                            "AnimIn": "101",
                            "AnimOut": "102",
                            "Hidden": "0",
                            "ImgNode": img_node(f"growl_{idx}.png"),
                            "TextAttr": {"FontColor": plist_rgba_str(merged_tokens["text_hex"]), "FontName": "LucidaGrande", "FontSize": "24", "FontStyle": "2|1"},
                            "TextPos": "30,12",
                            "Type": str(idx),
                        }
                        for idx in range(6)
                    ],
                    "HummingNotif": [
                        {
                            "AnimIn": "301",
                            "AnimOut": "302",
                            "Hidden": "0",
                            "ImgNode": img_node("humming_def.png"),
                            "Offset": "1,1",
                            "TextAttr": {"FontColor": "255,255,255,1.00", "FontName": "LucidaGrande", "FontSize": "14", "FontStyle": "2|1"},
                            "TextPos": "4,2" if idx == 1 else "5,2",
                            "Type": str(idx),
                        }
                        for idx in range(6)
                    ],
                },
                "SkinInfo": skin_info,
            }
            (inner / "skin.plist").write_bytes(plistlib.dumps(plist_data))
            mssf_path = output_dir / f"{safe_slug}-Mac双击安装.mssf"
            pack_mssf.pack(inner, mssf_path)
            mac_rep = inspect_mssf.inspect(mssf_path)
            if mac_rep["warnings"]:
                raise RuntimeError("macOS .mssf validation warnings: " + "; ".join(mac_rep["warnings"]))
            artifacts["macos_mssf"] = str(mssf_path)
            artifacts["macos_validation"] = mac_rep

    # --- Build Windows .ssf ---
    if want_win:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "win"
            src.mkdir(parents=True)

            if trunk_art and trunk_art.is_file():
                win_skin1_img = prepare_custom_win_skin1(
                    trunk_art,
                    bg_mode=bg_mode,
                    ornaments=ornaments,
                    preserve_center=preserve_center,
                )
            else:
                win_skin1_img = render_fallback_win_skin1(merged_tokens, ornaments)
            win_slot_metrics = measure_win_reading_slot(win_skin1_img)
            artifacts["win_slot_metrics"] = win_slot_metrics
            win_skin1_img.save(src / "skin1.png", "PNG")

            custom_block = ""
            if has_subject:
                win_frames = align_subject_frames(frames_list, (100, 120), (86, 94), bottom_y=112, bg_mode=bg_mode)
                if len(win_frames) > 1:
                    wf_paths = []
                    for idx, wf in enumerate(win_frames):
                        wp = Path(tmp) / f"wf_{idx}.png"
                        wf.save(wp, "PNG")
                        wf_paths.append(wp)
                    apng_tool.assemble(wf_paths, src / "h1_custom_subject.png", plays=apng_plays, per_frame_delays_cs=resolved_delays)
                else:
                    win_frames[0].save(src / "h1_custom_subject.png", "PNG")
                custom_block = (
                    "custom0_display=1\n"
                    "custom0_align=0,0,0,0,0,2,1,0,5,0\n"
                    "custom0=h1_custom_subject.png\n"
                    "custom_cnt=1\n"
                )

            if shared_trunk_2x is None and trunk_art and trunk_art.is_file():
                shared_trunk_2x = prepare_custom_mac_trunk_2x(
                    trunk_art, bg_mode=bg_mode, ornaments=ornaments, preserve_center=preserve_center
                )
            themed_icons = (
                split_status_icons_strip(status_icons_strip, bg_mode=bg_mode)
                if (status_icons_strip and status_icons_strip.is_file())
                else {}
            )
            has_themed_icons = bool(themed_icons.get("cn") and themed_icons.get("menu"))
            bar, sb_meta = build_matching_win_statusbar(
                trunk_2x=shared_trunk_2x,
                tokens=merged_tokens,
                subject_master=mac_frames_2x[0] if (has_subject and mac_frames_2x) else None,
                ornaments=ornaments,
                statusbar_style=statusbar_style,
                has_themed_icons=has_themed_icons,
            )
            bar.save(src / "bar.png", "PNG")
            artifacts["win_statusbar_meta"] = sb_meta

            sharp_btn = bool(sb_meta["sharp_rect"])
            cn_sz = tuple(sb_meta["cn_size"])
            menu_sz = tuple(sb_meta["menu_size"])
            cn_x, cn_y = sb_meta["cn_pos"]
            menu_x, menu_y = sb_meta["menu_pos"]
            btn_face = merged_tokens["frame_hex"] if sharp_btn else merged_tokens["capsule_hex"]
            pressed_fg = "#111214" if relative_luminance(hex_to_rgb(merged_tokens["highlight_text_hex"])) > 0.55 else "#FFFFFF"

            if themed_icons.get("cn") is not None:
                cn_n, cn_h, cn_p = render_themed_icon_states(themed_icons["cn"], cn_sz)
                cn_n.save(src / "cn_normal.png", "PNG")
                cn_h.save(src / "cn_hover.png", "PNG")
                cn_p.save(src / "cn_pressed.png", "PNG")
            else:
                render_status_button(cn_sz, "中", btn_face, merged_tokens["highlight_text_hex"], merged_tokens["border_hex"], sharp_rect=sharp_btn, state="normal").save(src / "cn_normal.png", "PNG")
                render_status_button(cn_sz, "中", merged_tokens["pill_hex"], merged_tokens["highlight_text_hex"], merged_tokens["border_hex"], sharp_rect=sharp_btn, state="hover").save(src / "cn_hover.png", "PNG")
                render_status_button(cn_sz, "中", merged_tokens["highlight_text_hex"], pressed_fg, merged_tokens["highlight_text_hex"], sharp_rect=sharp_btn, state="pressed").save(src / "cn_pressed.png", "PNG")

            if themed_icons.get("en") is not None:
                en_n, en_h, en_p = render_themed_icon_states(themed_icons["en"], cn_sz)
                en_n.save(src / "en_normal.png", "PNG")
                en_h.save(src / "en_hover.png", "PNG")
                en_p.save(src / "en_pressed.png", "PNG")
            else:
                render_status_button(cn_sz, "EN", btn_face, merged_tokens["text_hex"], merged_tokens["border_hex"], sharp_rect=sharp_btn, state="normal").save(src / "en_normal.png", "PNG")
                render_status_button(cn_sz, "EN", merged_tokens["pill_hex"], merged_tokens["highlight_text_hex"], merged_tokens["border_hex"], sharp_rect=sharp_btn, state="hover").save(src / "en_hover.png", "PNG")
                render_status_button(cn_sz, "EN", merged_tokens["highlight_text_hex"], pressed_fg, merged_tokens["highlight_text_hex"], sharp_rect=sharp_btn, state="pressed").save(src / "en_pressed.png", "PNG")

            if themed_icons.get("menu") is not None:
                mn_n, mn_h, mn_p = render_themed_icon_states(themed_icons["menu"], menu_sz)
                mn_n.save(src / "menu_normal.png", "PNG")
                mn_h.save(src / "menu_hover.png", "PNG")
                mn_p.save(src / "menu_pressed.png", "PNG")
            else:
                render_status_button(menu_sz, "MENU_DOTS", btn_face, merged_tokens["text_hex"], merged_tokens["border_hex"], sharp_rect=sharp_btn, state="normal").save(src / "menu_normal.png", "PNG")
                render_status_button(menu_sz, "MENU_DOTS", merged_tokens["pill_hex"], merged_tokens["highlight_text_hex"], merged_tokens["border_hex"], sharp_rect=sharp_btn, state="hover").save(src / "menu_hover.png", "PNG")
                render_status_button(menu_sz, "MENU_DOTS", merged_tokens["highlight_text_hex"], pressed_fg, merged_tokens["highlight_text_hex"], sharp_rect=sharp_btn, state="pressed").save(src / "menu_pressed.png", "PNG")

            for aux_png, sz in [("cn_biaodian3.png", (20, 23)), ("en_biaodian3.png", (20, 23)), ("quan2.png", (35, 35)), ("quan3.png", (35, 35)), ("ban3.png", (35, 35))]:
                Image.new("RGBA", sz, (0, 0, 0, 0)).save(src / aux_png, "PNG")

            cap_rgb = hex_to_rgb(merged_tokens["capsule_hex"])
            border_rgb = hex_to_rgb(merged_tokens["border_hex"])
            for bmp_name, sz in [("skin1_2.bmp", (6, 25)), ("skin2.bmp", (29, 142)), ("skin2_1.bmp", (28, 27)), ("skin2_2.bmp", (5, 115))]:
                bmp = Image.new("RGB", sz, cap_rgb)
                ImageDraw.Draw(bmp).rectangle((0, 0, sz[0] - 1, sz[1] - 1), outline=border_rgb)
                bmp.save(src / bmp_name, "BMP")

            icon_bmp = Image.new("RGB", (20, 20), cap_rgb)
            for prefix in ("quanpin", "shuanpin", "jian", "fan", "key", "ie"):
                for idx in (1, 2, 3):
                    icon_bmp.save(src / f"{prefix}{idx}.bmp", "BMP")
            icon_bmp.save(src / "pass1.bmp", "BMP")
            for idx in (1, 2, 3):
                icon_bmp.save(src / f"passon{idx}.bmp", "BMP")

            sep_rgb = blend_rgb(cap_rgb, border_rgb, 0.35)
            sep_colorref = win_colorref(rgb_to_hex(sep_rgb))
            left_m = max(win_slot_metrics["safe_left"], 96 if has_subject else 72)
            right_m = max(win_slot_metrics["safe_right_inset"], 74 if ornaments else 56)
            pinyin_top_m = max(42, win_slot_metrics["slot_top"] + 4)

            ini_text = f"""[General]
skin_name={skin_name}
skin_version={version}
skin_author={author}
skin_email=
skin_time={today_str}
skin_info={style_title} · 定制输入法皮肤

[Display]
font_size=16
font_ch=Microsoft YaHei UI
font_en=Microsoft YaHei UI
pinyin_color={win_colorref(merged_tokens['border_hex'])}
zhongwen_first_color={win_colorref(merged_tokens['highlight_text_hex'])}
zhongwen_color={win_colorref(merged_tokens['text_hex'])}
comphint_color={win_colorref(merged_tokens['border_hex'])}
use_gdip=1
aero=0
glow=0
LargeFontSupport=1

[Scheme_H1]
pic=skin1.png
layout_horizontal=0,170,230
layout_vertical=0,74,75
separator={sep_colorref},{left_m},{right_m}
pinyin_marge={pinyin_top_m},1,{left_m},{right_m}
zhongwen_marge=5,14,{left_m},{right_m}
anchor=38,3
{custom_block}
[Scheme_H2]
pinyin_pic=skin2_1.bmp
pinyin_layout_horizontal=0,2,25
pinyin_layout_vertical=0,25,1
pinyin_marge=6,1,6,45
zhongwen_pic=skin1_2.bmp
zhongwen_layout_horizontal=0,2,2
zhongwen_layout_vertical=0,1,1
zhongwen_marge=4,3,4,8

[Scheme_V1]
pic=skin2.bmp
layout_horizontal=0,2,25
layout_vertical=0,31,1
separator={sep_colorref},1,1
pinyin_marge=5,3,8,30
zhongwen_marge=5,18,10,4

[Scheme_V2]
pinyin_pic=skin2_1.bmp
pinyin_layout_horizontal=0,2,25
pinyin_layout_vertical=0,25,1
pinyin_marge=4,3,8,44
zhongwen_pic=skin2_2.bmp
zhongwen_layout_horizontal=0,2,2
zhongwen_layout_vertical=0,6,7
zhongwen_marge=7,10,8,21

[StatusBar]
pic=bar.png
cn_en_display=1
cn_en_pos={cn_x},{cn_y}
cn_en=cn_normal.png,en_normal.png,en_normal.png
cn_en_down=cn_pressed.png,en_pressed.png,en_pressed.png
cn_en_hover=cn_hover.png,en_hover.png,en_hover.png
menu_display=1
menu_pos={menu_x},{menu_y}
menu=menu_normal.png
menu_down=menu_pressed.png
menu_hover=menu_hover.png
biaodian_display=0
biaodian_pos=121,90
biaodian=cn_biaodian3.png,en_biaodian3.png
biaodian_down=cn_biaodian3.png,en_biaodian3.png
biaodian_hover=cn_biaodian3.png,en_biaodian3.png
quan_ban_display=0
quan_ban_pos=92,84
quan_ban=quan3.png,ban3.png
quan_ban_down=quan3.png,ban3.png
quan_ban_hover=quan2.png,ban3.png
quan_shuang_display=0
quan_shuang_pos=126,1
quan_shuang=quanpin1.bmp,shuanpin1.bmp
quan_shuang_down=quanpin3.bmp,shuanpin3.bmp
quan_shuang_hover=quanpin2.bmp,shuanpin2.bmp
fan_jian_display=0
fan_jian_pos=102,1
fan_jian=jian1.bmp,fan1.bmp
fan_jian_down=jian3.bmp,fan3.bmp
fan_jian_hover=jian2.bmp,fan2.bmp
softkeyboard_display=0
softkeyboard_pos=83,1
softkeyboard=key1.bmp
softkeyboard_down=key3.bmp
softkeyboard_hover=key2.bmp
sogousearch_display=0
sogousearch_pos=126,1
sogousearch=ie1.bmp
sogousearch_down=ie3.bmp
sogousearch_hover=ie2.bmp
passport_display=0
passport_pos=103,1
passport=pass1.bmp,passon1.bmp
passport_down=passon3.bmp,passon3.bmp
passport_hover=passon2.bmp,passon2.bmp
"""
            (src / "skin.ini").write_text(ini_text, encoding="utf-8")
            ssf_path = output_dir / f"{safe_slug}-Windows双击安装.ssf"
            pack_ssf.pack(src, ssf_path)
            win_rep = inspect_ssf.inspect(ssf_path)
            if win_rep["warnings"]:
                raise RuntimeError("Windows .ssf validation warnings: " + "; ".join(win_rep["warnings"]))
            artifacts["windows_ssf"] = str(ssf_path)
            artifacts["windows_validation"] = win_rep

    import build_preview_html  # noqa: E402

    preview_path = output_dir / "实时打字预览台.html"
    build_preview_html.generate_preview_html(
        bundle_info=artifacts,
        out_html=preview_path,
        open_browser=open_preview,
    )
    artifacts["preview_html"] = str(preview_path)
    (source_dir / "build_manifest.json").write_text(json.dumps(artifacts, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifacts


def main() -> None:
    parser = argparse.ArgumentParser(description="Universal Sogou desktop skin packager (.mssf + .ssf + live preview).")
    parser.add_argument("--name", type=str, required=True, help="Visible skin name.")
    parser.add_argument("--style-title", type=str, default="定制风格", help="Short label describing the chosen visual style.")
    parser.add_argument("--design-note", type=str, default="", help="Optional 1-sentence caption shown beneath the live preview bar.")
    parser.add_argument("--layout", type=str, default="auto", choices=["auto", "top-left", "left-stage", "frame-only"])
    parser.add_argument("--trunk-art", type=Path, default=None, help="AI-generated custom candidate bar image (auto 9-slice stretch-purified).")
    parser.add_argument("--preserve-center", action="store_true", help="Keep original periodic texture (e.g. leather stitching) in stretch band instead of flattening.")
    parser.add_argument("--subject-frames", nargs="*", type=Path, default=None, help="Optional 1..N aligned animation/static frames (living, object, nature, or UI).")
    parser.add_argument("--delays", type=str, default=None, help="Comma-separated per-frame delays in 1/100s (default starts with 350cs calm typing hold).")
    parser.add_argument("--plays", type=int, default=1, help="APNG loop count: 1 = play once per popup after quiet hold (calm default); 0 = infinite loop.")
    # Shorthand aliases for classic 3-state blink+heart workflows
    parser.add_argument("--mascot-open", type=Path, default=None)
    parser.add_argument("--mascot-blink", type=Path, default=None)
    parser.add_argument("--mascot-heart", type=Path, default=None)
    parser.add_argument("--ornaments-grid", type=Path, default=None, help="Optional 2x2 corner ornaments sheet.")
    parser.add_argument("--bg-mode", type=str, default="auto", choices=["auto", "light", "dark", "transparent"])
    parser.add_argument("--frame-hex", type=str, default=None)
    parser.add_argument("--border-hex", type=str, default=None)
    parser.add_argument("--capsule-hex", type=str, default=None)
    parser.add_argument("--pill-hex", type=str, default=None)
    parser.add_argument("--highlight-hex", type=str, default=None)
    parser.add_argument("--text-hex", type=str, default=None)
    parser.add_argument("--platforms", type=str, default="all", choices=["all", "pc", "mac", "win", "windows"])
    parser.add_argument("--statusbar-style", type=str, default="auto", choices=["auto", "sticker", "mini-bar"], help="Windows status bar style: auto (subject-only sticker when subject exists, else mini-bar), sticker, or mini-bar.")
    parser.add_argument("--status-icons", type=Path, default=None, help="Optional 1x3 AI-drawn themed Windows status icons strip [中, EN, 更多/设置].")
    parser.add_argument("--version", type=str, default="2.0")
    parser.add_argument("--author", type=str, default="SogouSkinMaker")
    parser.add_argument("-o", "--output-dir", type=Path, required=True)
    parser.add_argument("--open-preview", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    frames: list[Path] = []
    delays_cs = [int(x.strip()) for x in args.delays.split(",") if x.strip()] if args.delays else None

    if args.subject_frames:
        frames = [p.resolve() for p in args.subject_frames]
    elif args.mascot_open:
        op = args.mascot_open.resolve()
        if args.mascot_blink or args.mascot_heart:
            bl = args.mascot_blink.resolve() if args.mascot_blink else op
            ht = args.mascot_heart.resolve() if args.mascot_heart else op
            frames = [op, bl, op, ht, op]
            if delays_cs is None:
                delays_cs = list(CALM_MICRO_MOTION_DELAYS_CS)
        else:
            frames = [op]

    tokens = {
        k: v
        for k, v in {
            "frame_hex": args.frame_hex,
            "border_hex": args.border_hex,
            "capsule_hex": args.capsule_hex,
            "pill_hex": args.pill_hex,
            "highlight_text_hex": args.highlight_hex,
            "text_hex": args.text_hex,
        }.items()
        if v
    }

    res = compose_bundle(
        output_dir=args.output_dir.resolve(),
        skin_name=args.name,
        tokens=tokens or None,
        layout=args.layout,
        trunk_art=args.trunk_art.resolve() if args.trunk_art else None,
        subject_frames=frames or None,
        frame_delays_cs=delays_cs,
        apng_plays=args.plays,
        ornaments_grid=args.ornaments_grid.resolve() if args.ornaments_grid else None,
        bg_mode=args.bg_mode,
        platforms=args.platforms,
        version=args.version,
        author=args.author,
        style_title=args.style_title,
        design_note=args.design_note,
        open_preview=args.open_preview,
        preserve_center=args.preserve_center,
        statusbar_style=args.statusbar_style,
        status_icons_strip=args.status_icons.resolve() if args.status_icons else None,
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"✨ 已打包完成：{res['skin_name']}（{res['style_title']} · layout={res['layout']}）")
        if "macos_mssf" in res:
            print(f"  💻 Mac 安装包：{res['macos_mssf']}")
        if "windows_ssf" in res:
            print(f"  🖥️ Win 安装包：{res['windows_ssf']}")
        print(f"  🌐 实时打字预览台：{res['preview_html']}")


if __name__ == "__main__":
    main()
