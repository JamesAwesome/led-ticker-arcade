# Phase 2 — hi-res nyancat + pokeball (+ pokeball emoji) — Design

**Date:** 2026-06-17
**Status:** Approved (brainstorm with James)
**Parent:** `2026-06-17-arcade-transition-migration-design.md` (overall 3-phase plan)

## Context

Phase 1 (scaffold + the no-hires `arcade.pacman` / `arcade.sailor_moon`) is merged.
Phase 2 extracts the two **hi-res** sprite-trail families — `nyancat` and
`pokeball` — into `led-ticker-arcade`, plus the **pokeball emoji**. Phase 3
(core removal + migration + docs) follows at its gate.

### De-risking spike — PASS (no mini Phase 0)

The one unverified assumption is verified. A plugin-bundled sprite at an
arbitrary path, using ONLY public `led_ticker.plugin` imports
(`HiresSpec`, `render_hires_frame`, `ScaledCanvas`, `is_scaled`), rendered
through `render_hires_frame` at `scale=4` — **9,542 lit physical pixels at
t=0.5**, and the `flip_horizontal=True` reverse variant rendered too. The decode
path (`render_hires_frame → load_hires → _decode → Image.open(spec.sprite_path)`)
uses the spec's own `sprite_path` with **zero coupling** to core's `SPRITES_DIR`
or `HIRES_REGISTRY` (those only build core's *built-in* specs). **The public
surface is fully sufficient** — no additive core prerequisite is required.

### Dependencies — Pillow NOT declared (independent review)

An independent packaging review concluded **do not declare `pillow`** in
`led-ticker-arcade`. Rationale: arcade depends on the `render_hires_frame`
*function* (core's public API), not on Pillow; Pillow is core's API-surface
concern (core hard-depends on `Pillow>=10.0`). The "core drops Pillow" robustness
case is unreal — it would break `render_hires_frame` for everyone (including
core's own transitions), and an arcade `pillow` line wouldn't save it. The ported
arcade transition modules do **not** `import PIL` (lowres is procedural; decode is
core's). **Rule: declare the package whose API you call (`led-ticker`), not the
transitive library it uses internally.** Flip to DECLARE only if an arcade module
ever imports PIL directly. (baseball declares `pillow` only because it
`import PIL.Image` directly — not applicable here.)

## Decisions (from brainstorm)

- **Per-family modules** `src/led_ticker_arcade/nyancat.py` + `pokeball.py`
  (mirrors Phase 1 + core), plus `src/led_ticker_arcade/emoji.py` for the pokeball
  emoji.
- **Dispatch refactor**: replace core's `isinstance(canvas, ScaledCanvas) and
  name in HIRES_REGISTRY` gate with the public `is_scaled(canvas)` →
  `render_hires_frame(t, canvas, outgoing, incoming, SPEC, **kwargs)` (the
  baseball pattern). Each family holds module-level `HiresSpec` constants.
- **No Pillow dependency** (see above).
- **Namespacing (verified in Phase 1):** transitions register as `arcade.<name>`
  and emoji as `:arcade.<slug>:`. The `:pokeball:` emoji becomes `:arcade.pokeball:`.
  These user-facing slug changes are **deferred to Phase 3's config migrations**
  (see "Phase 3 follow-through" below) — NOT handled in Phase 2 (plugin-first; core
  still ships the bare names until Phase 3).

## Package

### `src/led_ticker_arcade/nyancat.py`
Port core's `transitions/nyancat.py` near-verbatim:
- Repoint imports to `led_ticker.plugin` (`Canvas`, `ColorTuple`, `PixelData`,
  `ScaledCanvas`, `Transition`, `is_scaled`, `render_hires_frame`, `SNAP_THRESHOLD`).
- Define module-level specs:
  ```python
  from pathlib import Path
  from led_ticker.plugin import HiresSpec
  _SPRITE = Path(__file__).parent / "sprites" / "nyancat.webp"
  NYANCAT_SPEC = HiresSpec(sprite_path=_SPRITE, flip_horizontal=False, trail="rainbow")
  NYANCAT_SPEC_REVERSE = HiresSpec(sprite_path=_SPRITE, flip_horizontal=True, trail="rainbow")
  ```
- Replace the hi-res dispatch gate: where core checks `isinstance(canvas,
  ScaledCanvas) and self._registry_name in HIRES_REGISTRY`, the plugin checks
  `is_scaled(canvas)` and calls `render_hires_frame(t, canvas, outgoing, incoming,
  <the family/direction's spec>, **kwargs)`. Drop `@register_transition` +
  `HIRES_REGISTRY` import. Keep the lowres procedural `NYAN_CAT` path + all three
  classes (`NyanCat`, `NyanCatReverse`, `NyanCatAlternating`) byte-faithful aside
  from the gate + imports.

### `src/led_ticker_arcade/pokeball.py`
Same treatment for `transitions/pokeball.py`:
- Specs use `sprites/pikachu-run-transparent.gif`, `trail="black"`:
  `POKEBALL_SPEC` (flip_horizontal=False) + `POKEBALL_SPEC_REVERSE` (True).
- Preserve the `show_pikachu` / `show_pokeball` kwargs (forwarded through
  `render_hires_frame(..., **kwargs)` on the hi-res path; honored on the lowres
  path as in core). Keep all three classes + the alternating-direction logic.

### `src/led_ticker_arcade/emoji.py` (the pokeball emoji)
Port from core's `pixel_emoji.py`:
- `POKEBALL` (lowres 8×8 `PixelData`) + the local color constants (`_PB_R`,
  `_PB_W`, `_PB_K`).
- `_generate_pokeball_hires(size=32)` (self-contained — `import math` + local
  colors only; NO `GEOMETRIC_SHAPES` / core internals) and
  `POKEBALL_HIRES = HiResEmoji(pixels=_generate_pokeball_hires(size=32), physical_size=32)`
  (`HiResEmoji` from `led_ticker.plugin`).

### `src/led_ticker_arcade/sprites/`
Copy `nyancat.webp` (2.5K) and `pikachu-run-transparent.gif` (20K) from core's
`src/led_ticker/transitions/sprites/`. Configure hatchling to package the
non-`.py` assets into the wheel (default hatchling includes package data, but
add an explicit `[tool.hatch.build.targets.wheel.force-include]` /
`artifacts`-style include if a packaging test shows they're omitted).

### `src/led_ticker_arcade/__init__.py` (`register`)
Add to the existing register():
```python
api.transition("nyancat")(NyanCat)
api.transition("nyancat_reverse")(NyanCatReverse)
api.transition("nyancat_alternating")(NyanCatAlternating)
api.transition("pokeball")(Pokeball)
api.transition("pokeball_reverse")(PokeballReverse)
api.transition("pokeball_alternating")(PokeballAlternating)
api.emoji("pokeball", POKEBALL)
api.hires_emoji("pokeball", POKEBALL_HIRES)
```
(Use exact class names from the sources.) After Phase 2, the plugin registers
**12 transitions** + the `arcade.pokeball` emoji (lowres + hires).

## Testing (no hardware)

- Port `tests/test_nyancat.py` + `tests/test_pokeball.py` (repoint imports; drop
  bare-name core-registry assertions like Phase 1 — the smoke test covers
  registration).
- **Hi-res render test per family** (the spike pattern): build a
  `ScaledCanvas(real, scale=4, content_height=16)`, call the transition's
  `frame_at` at `t=0.5` (and a `_reverse` at another t), assert lit physical
  pixels > 0. Hardware-free; uses the rgbmatrix stub.
- **Packaging test**: assert each spec's `sprite_path.exists()` relative to the
  installed module (catches a hatchling mis-package).
- **Emoji test**: assert `POKEBALL` is valid `PixelData` and `POKEBALL_HIRES` is a
  `HiResEmoji` with `physical_size == 32`; optionally render via the public
  emoji-draw path.
- Extend `test_smoke.py`: assert the 6 new `arcade.*` transition names resolve
  (12 total) and `:arcade.pokeball:` resolves via the emoji registry / loader.
- `test_import_purity` already covers the new modules (public-surface-only).
- Full `uv run pytest --cov` green (≥90%); ruff + ruff-format + pyright clean.

## Phase 3 follow-through — CONFIG MIGRATIONS (deferred, do NOT forget)

When Phase 3 removes the four families + the pokeball emoji from core, the
migration step MUST cover these **user-facing config migrations** (the namespacing
slug changes), surfaced as actionable load-time hints + a docs/example sweep:

- **Transitions:** `transition = "pacman"` / `"sailor_moon"` / `"nyancat"` /
  `"pokeball"` (and each `_reverse` / `_alternating`) → `arcade.<name>`.
- **Emoji:** `:pokeball:` in any widget text → `:arcade.pokeball:`.
- Sweep core's example configs (`config/*.toml` — ~7 reference the transitions;
  `config.hires_emoji_test.example.toml` references `:pokeball:`) and the docs
  (transitions pages, `assets/emoji.mdx`, `content-source/emoji.md`) + regenerate
  / drop the `pokeball-low.png` / `pokeball-hi.png` emoji previews.

This note exists so the Phase 3 spec/plan rolls ALL of the above into one
config-migration pass rather than discovering them piecemeal.

## Delivery

One plugin PR (Phase 2), plugin-first, merge-gated, explicit per-PR consent.
After merge → Phase 3 (core removal + the config migrations above).

## Out of scope

- Core removal / migration hints / docs reframe (Phase 3).
- Re-rendering demo gifs.
- Any visual change — lift-and-reframe only.
