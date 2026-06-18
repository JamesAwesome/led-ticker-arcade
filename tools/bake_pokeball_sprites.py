"""Bake pre-rendered hi-res pokeball sprite GIFs for led-ticker-arcade.

This is a one-time dev tool — run it whenever the source pikachu sprite
changes or the ball geometry constants need updating.  It is entirely
self-contained: **no led_ticker imports**.  The procedural ball drawing
code is lifted verbatim from
``led_ticker.transitions._hires_loader._paint_procedural_pokeball``
(the canonical source of truth) and kept in sync by copy.  If core
updates that function, update ``paint_ball`` below to match.

Usage::

    uv run python tools/bake_pokeball_sprites.py

Outputs::

    src/led_ticker_arcade/sprites/pokeball-pikachu.gif  -- ball leads, pikachu trails
    src/led_ticker_arcade/sprites/pokeball.gif          -- ball only

Both are RGBA animated GIFs (loop=0, disposal=2) sized to PANEL_H=64
tall and transparent where unpainted so the generic render path's
bbox-black-fill + trail logic behave correctly.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
_HERE = Path(__file__).resolve().parent
_SPRITES_DIR = _HERE.parent / "src" / "led_ticker_arcade" / "sprites"
_PIKACHU_SRC = _SPRITES_DIR / "pikachu-run-transparent.gif"

# ---------------------------------------------------------------------------
# Panel geometry (bigsign at scale=4: 256×64 real pixels)
# ---------------------------------------------------------------------------
PANEL_H: int = 64
BALL_RADIUS: int = PANEL_H // 3        # 21
GAP: int = 8
BALL_CY: int = PANEL_H // 2           # 32
ROTATION_STEP: float = math.pi / 4    # 45° per animation frame


# ---------------------------------------------------------------------------
# _PILTarget: exposes SetPixel(x, y, r, g, b) → writes into a PIL RGBA image.
# Bounds-checked so ball pixels that fall outside the canvas are silently
# dropped (same behaviour as the hardware path's canvas.SetPixel clip).
# ---------------------------------------------------------------------------
class _PILTarget:
    """SetPixel adapter that writes (r, g, b, 255) into a PIL RGBA image."""

    def __init__(self, image: Image.Image) -> None:
        self._img = image
        self._px = image.load()

    def SetPixel(self, x: int, y: int, r: int, g: int, b: int) -> None:
        if 0 <= x < self._img.width and 0 <= y < self._img.height:
            self._px[x, y] = (r, g, b, 255)


# ---------------------------------------------------------------------------
# paint_ball — lifted VERBATIM from
# led_ticker.transitions._hires_loader._paint_procedural_pokeball
# (lines 157-219 in the core source).  Parameter name ``canvas`` renamed to
# ``target`` to make the self-contained copy obvious, but the body is
# unchanged.  Uses only ``math`` and ``target.SetPixel``.
# ---------------------------------------------------------------------------
def paint_ball(
    target: _PILTarget,
    cx: int,
    cy: int,
    radius: int,
    band_angle_rad: float,
    panel_w: int,
    panel_h: int,
) -> None:
    """Paint a procedural pokeball via SetPixel.

    Top half red, bottom half white, divided by a black band rotated by
    ``band_angle_rad``, with a small white center button outlined in black,
    and an outer 2px black outline.  Uses dist² (no sqrt) in the hot loop
    and clips at panel bounds.
    """
    set_px = target.SetPixel
    outline_thickness = max(2, radius // 12)
    band_half = max(2, radius // 10)
    button_radius = max(3, radius // 4)
    button_outline = 1

    cos_t = math.cos(band_angle_rad)
    sin_t = math.sin(band_angle_rad)

    radius_sq = radius * radius
    inner_radius_sq = (radius - outline_thickness) ** 2
    button_radius_sq = button_radius * button_radius
    button_inner_sq = (button_radius - button_outline) ** 2

    for dy in range(-radius, radius + 1):
        ry = cy + dy
        if ry < 0 or ry >= panel_h:
            continue
        for dx in range(-radius, radius + 1):
            rx = cx + dx
            if rx < 0 or rx >= panel_w:
                continue
            dist_sq = dx * dx + dy * dy
            if dist_sq > radius_sq:
                continue
            # Outer outline (precedence 1)
            if dist_sq >= inner_radius_sq:
                set_px(rx, ry, 0, 0, 0)
                continue
            # Center button (precedence 2)
            if dist_sq <= button_radius_sq:
                if dist_sq >= button_inner_sq:
                    set_px(rx, ry, 0, 0, 0)
                else:
                    set_px(rx, ry, 255, 255, 255)
                continue
            # Band through center (precedence 3)
            signed = dy * cos_t - dx * sin_t
            if abs(signed) < band_half:
                set_px(rx, ry, 0, 0, 0)
                continue
            # Halves (precedence 4)
            if signed < 0:
                set_px(rx, ry, 255, 30, 30)
            else:
                set_px(rx, ry, 255, 255, 255)


# ---------------------------------------------------------------------------
# PIL-decode the pikachu gif to RGBA frames scaled to PANEL_H tall.
# Replicates the logic from led_ticker.transitions._hires_loader._decode
# without importing it:
#   - scale by height (NEAREST for crisp pixel art)
#   - flatten alpha: paste RGBA onto black RGB, then scan for non-black pixels
#   - capture per-frame duration (default 80 ms if absent)
# ---------------------------------------------------------------------------
def _decode_pikachu(
    src_path: Path, panel_h: int
) -> tuple[int, int, list[int], list[list[tuple[int, int, int, int, int]]]]:
    """Decode pikachu gif → (width, height, durations_ms, non_black_per_frame).

    Each frame in non_black_per_frame is a list of (x, y, r, g, b) for every
    pixel whose flattened-onto-black RGB is non-zero.
    """
    durations: list[int] = []
    non_black: list[list[tuple[int, int, int, int, int]]] = []
    out_w = 0
    out_h = 0

    with Image.open(src_path) as src:
        n_frames = getattr(src, "n_frames", 1)
        for i in range(n_frames):
            src.seek(i)
            rgba = src.convert("RGBA")

            scale = panel_h / rgba.height
            new_w = max(1, round(rgba.width * scale))
            new_h = panel_h
            scaled = rgba.resize((new_w, new_h), Image.Resampling.NEAREST)

            # Flatten onto black (alpha composite → RGB) for scan_non_black
            black = Image.new("RGB", (new_w, new_h), (0, 0, 0))
            black.paste(scaled, (0, 0), mask=scaled.split()[3])
            pixels = black.tobytes()

            # Read duration AFTER convert() (animated WebP / GIF Pillow quirk)
            durations.append(int(src.info.get("duration", 80)))

            # scan_non_black inline
            nb: list[tuple[int, int, int, int, int]] = []
            for y in range(new_h):
                row = y * new_w * 3
                for x in range(new_w):
                    base = row + x * 3
                    r = pixels[base]
                    g = pixels[base + 1]
                    b = pixels[base + 2]
                    if r or g or b:
                        nb.append((x, y, r, g, b))
            non_black.append(nb)
            out_w = new_w
            out_h = new_h

    return out_w, out_h, durations, non_black


# ---------------------------------------------------------------------------
# Bake pokeball-pikachu.gif  (ball leads on the RIGHT, pikachu trails LEFT)
# ---------------------------------------------------------------------------
def bake_combined(
    pikachu_w: int,
    pikachu_h: int,
    durations: list[int],
    pika_non_black: list[list[tuple[int, int, int, int, int]]],
    out_path: Path,
) -> None:
    """Build and save pokeball-pikachu.gif."""
    n_frames = len(durations)
    entity_w = pikachu_w + GAP + BALL_RADIUS * 2
    # Ball center in entity-local coordinates:
    #   [pikachu][gap][ball] — ball cx is right-of-gap + one radius
    ball_cx = pikachu_w + GAP + BALL_RADIUS

    print(f"  entity canvas: {entity_w}x{pikachu_h}")
    print(f"  ball cx={ball_cx}, cy={BALL_CY}, radius={BALL_RADIUS}")

    frames_out: list[Image.Image] = []
    for fi in range(n_frames):
        img = Image.new("RGBA", (entity_w, pikachu_h), (0, 0, 0, 0))
        adapter = _PILTarget(img)

        # Paint pikachu frame (non-black pixels at entity-local x = 0)
        for px, py, r, g, b in pika_non_black[fi]:
            ex = px  # pikachu is at x=0 in entity coords
            if 0 <= ex < entity_w and 0 <= py < pikachu_h:
                img.putpixel((ex, py), (r, g, b, 255))

        # Paint procedural ball at 4 rotation steps (0°, 45°, 90°, 135°)
        ball_rotation_idx = fi % 4
        band_angle = ball_rotation_idx * ROTATION_STEP
        paint_ball(
            adapter,
            cx=ball_cx,
            cy=BALL_CY,
            radius=BALL_RADIUS,
            band_angle_rad=band_angle,
            panel_w=entity_w,
            panel_h=pikachu_h,
        )

        frames_out.append(img)
        print(
            f"    frame {fi}: band_angle={band_angle:.3f} rad "
            f"({math.degrees(band_angle):.1f}°)"
        )

    frames_out[0].save(
        out_path,
        save_all=True,
        append_images=frames_out[1:],
        loop=0,
        duration=durations,
        disposal=2,
    )
    print(f"  saved → {out_path}")
    # Sanity check
    with Image.open(out_path) as check:
        print(f"  confirmed: size={check.size}, n_frames={getattr(check, 'n_frames', 1)}")


# ---------------------------------------------------------------------------
# Bake pokeball.gif  (ball only, same rotation cadence)
# ---------------------------------------------------------------------------
def bake_ball_only(
    n_frames: int,
    durations: list[int],
    out_path: Path,
) -> None:
    """Build and save pokeball.gif (ball centered on a 2*radius wide canvas)."""
    canvas_w = BALL_RADIUS * 2
    ball_cx = BALL_RADIUS  # centered: cx = radius (0-indexed center)

    print(f"  ball-only canvas: {canvas_w}x{PANEL_H}")
    print(f"  ball cx={ball_cx}, cy={BALL_CY}, radius={BALL_RADIUS}")

    frames_out: list[Image.Image] = []
    for fi in range(n_frames):
        img = Image.new("RGBA", (canvas_w, PANEL_H), (0, 0, 0, 0))
        adapter = _PILTarget(img)

        ball_rotation_idx = fi % 4
        band_angle = ball_rotation_idx * ROTATION_STEP
        paint_ball(
            adapter,
            cx=ball_cx,
            cy=BALL_CY,
            radius=BALL_RADIUS,
            band_angle_rad=band_angle,
            panel_w=canvas_w,
            panel_h=PANEL_H,
        )

        frames_out.append(img)
        print(
            f"    frame {fi}: band_angle={band_angle:.3f} rad "
            f"({math.degrees(band_angle):.1f}°)"
        )

    frames_out[0].save(
        out_path,
        save_all=True,
        append_images=frames_out[1:],
        loop=0,
        duration=durations,
        disposal=2,
    )
    print(f"  saved → {out_path}")
    with Image.open(out_path) as check:
        print(f"  confirmed: size={check.size}, n_frames={getattr(check, 'n_frames', 1)}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    print(f"Decoding pikachu source: {_PIKACHU_SRC}")
    pikachu_w, pikachu_h, durations, pika_non_black = _decode_pikachu(
        _PIKACHU_SRC, PANEL_H
    )
    n_frames = len(durations)
    print(
        f"  pikachu decoded: {pikachu_w}x{pikachu_h}, "
        f"{n_frames} frames, durations={durations}"
    )

    print("\nBaking pokeball-pikachu.gif ...")
    bake_combined(
        pikachu_w,
        pikachu_h,
        durations,
        pika_non_black,
        _SPRITES_DIR / "pokeball-pikachu.gif",
    )

    print("\nBaking pokeball.gif ...")
    bake_ball_only(
        n_frames,
        durations,
        _SPRITES_DIR / "pokeball.gif",
    )

    print("\nDone.")


if __name__ == "__main__":
    main()
