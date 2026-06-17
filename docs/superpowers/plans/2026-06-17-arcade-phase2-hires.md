# led-ticker-arcade Phase 2 — hi-res nyancat/pokeball + pokeball emoji — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the two hi-res sprite-trail transition families (`arcade.nyancat`, `arcade.pokeball`, each with `_reverse`/`_alternating`) plus the `arcade.pokeball` emoji in led-ticker-arcade — bundling sprites and using the public `is_scaled` + `render_hires_frame` dispatch (no core changes, no Pillow dep).

**Architecture:** Per-family modules (`nyancat.py`, `pokeball.py`) port core near-verbatim, swapping core's internal `isinstance(canvas, ScaledCanvas) and self._registry_name in HIRES_REGISTRY` gate for the public `is_scaled(canvas)` → `render_hires_frame(t, canvas, outgoing, incoming, <module-level HiresSpec>, **kwargs)` (the baseball/spike pattern). Sprites are bundled in `src/led_ticker_arcade/sprites/`; each family holds its own `HiresSpec`. The pokeball emoji ports to `emoji.py` (self-contained generator, no core internals) and registers via `api.emoji` + `api.hires_emoji`.

**Tech Stack:** Python 3.14, uv, hatchling, pytest (+cov), ruff, pyright. rgbmatrix stub on pytest path; led-ticker (editable sibling) provides the public `led_ticker.plugin` surface incl. `render_hires_frame`/`HiresSpec`/`is_scaled`/`HiResEmoji`. **No Pillow dep** — arcade calls core's `render_hires_frame`; its modules don't `import PIL`.

**Repo / branch:** `/Users/james/projects/github/jamesawesome/led-ticker-arcade`, branch `feat/hires-transitions` (created; Phase 2 spec committed). Tests: `uv run pytest`. `git commit` is sandbox-blocked in subagents — stage `git add -A`, controller commits. NEVER touch `main`. NO merge without explicit per-PR consent. **NO core changes** (Phase 3).

**De-risked:** the spike confirmed a plugin-bundled sprite + plugin-owned `HiresSpec` renders through public `render_hires_frame` at `scale=4` (9,542 lit pixels). Pattern is proven.

**Reference sources (READ, copy-with-edits):**
- `/Users/james/projects/github/jamesawesome/led-ticker/src/led_ticker/transitions/nyancat.py` (357 LOC; classes `NyanCat`, `NyanCatReverse`, `NyanCatAlternating`; lowres `draw_nyan_frame` + `NYAN_CAT`).
- `.../transitions/pokeball.py` (978 LOC; classes `Pokeball`, `PokeballReverse`, `PokeballAlternating`; `show_pikachu`/`show_pokeball` kwargs).
- The pokeball emoji in `.../src/led_ticker/pixel_emoji.py`: lowres `POKEBALL` + `_PB_R`/`_PB_W`/`_PB_K` (≈ lines 501-574), `_generate_pokeball_hires` (≈ lines 2391-2451), `POKEBALL_HIRES = HiResEmoji(pixels=_generate_pokeball_hires(size=32), physical_size=32)` (≈ line 2598-ish), registry entries `EMOJI_REGISTRY["pokeball"]` (≈ 2506) / `HIRES_REGISTRY["pokeball"]` (≈ 2598).
- Core tests `.../tests/test_nyancat.py`, `.../tests/test_pokeball.py`, `.../tests/test_hires_loader.py` (the `ScaledCanvas(scale=4)` + `render_hires_frame` invocation pattern lives at ~line 219).
- The merged Phase 1 (`src/led_ticker_arcade/pacman.py`, `__init__.py`, `tests/`) is the in-repo port + smoke/import-purity pattern.

---

### Task 1: Bundle the sprite assets + packaging verification

**Files:**
- Create: `src/led_ticker_arcade/sprites/nyancat.webp`, `src/led_ticker_arcade/sprites/pikachu-run-transparent.gif`
- Modify: `pyproject.toml` (only if the packaging test shows assets are omitted)
- Create: `tests/test_packaging.py`

- [ ] **Step 1: Copy the sprites**

```bash
cd /Users/james/projects/github/jamesawesome/led-ticker-arcade
mkdir -p src/led_ticker_arcade/sprites
cp ../led-ticker/src/led_ticker/transitions/sprites/nyancat.webp src/led_ticker_arcade/sprites/
cp ../led-ticker/src/led_ticker/transitions/sprites/pikachu-run-transparent.gif src/led_ticker_arcade/sprites/
ls -la src/led_ticker_arcade/sprites/
```
Expected: both files present (~2.5K, ~20K).

- [ ] **Step 2: Write the packaging test**

Create `tests/test_packaging.py`:
```python
"""The bundled hi-res sprite assets must ship with the package."""

from pathlib import Path

import led_ticker_arcade


def _sprites_dir() -> Path:
    return Path(led_ticker_arcade.__file__).resolve().parent / "sprites"


def test_nyancat_sprite_present():
    p = _sprites_dir() / "nyancat.webp"
    assert p.is_file(), f"missing bundled sprite: {p}"


def test_pikachu_sprite_present():
    p = _sprites_dir() / "pikachu-run-transparent.gif"
    assert p.is_file(), f"missing bundled sprite: {p}"
```

- [ ] **Step 3: Run the packaging test (editable install)**

```bash
uv run pytest tests/test_packaging.py -q
```
Expected: PASS (editable install resolves `led_ticker_arcade.__file__` to the source tree, so the just-copied sprites are found).

- [ ] **Step 4: Verify the BUILT WHEEL includes the sprites** (hatchling default may or may not ship non-`.py` data)

```bash
uv build --wheel 2>&1 | tail -3
python -c "import zipfile,glob; w=sorted(glob.glob('dist/*.whl'))[-1]; names=zipfile.ZipFile(w).namelist(); print('nyancat' , any('sprites/nyancat.webp' in n for n in names)); print('pikachu', any('sprites/pikachu-run-transparent.gif' in n for n in names))"
```
Expected: both print `True`. If EITHER is `False`, add to `pyproject.toml` under the wheel target:
```toml
[tool.hatch.build.targets.wheel.force-include]
"src/led_ticker_arcade/sprites" = "led_ticker_arcade/sprites"
```
then re-run `uv build --wheel` and the check until both are `True`. (Clean up `dist/` after — it's gitignored.)

- [ ] **Step 5: Stage** (`git add -A`; controller commits: `feat: bundle nyancat + pikachu hi-res sprites`)

---

### Task 2: Port the nyancat family (hi-res)

**Files:**
- Create: `src/led_ticker_arcade/nyancat.py`
- Modify: `src/led_ticker_arcade/__init__.py`
- Create: `tests/test_nyancat.py`

- [ ] **Step 1: Create `src/led_ticker_arcade/nyancat.py`** — copy core's `nyancat.py` with these edits:
  - **Imports** — replace core's import block (the `from led_ticker._types ...`, `from led_ticker.scaled_canvas import ScaledCanvas`, `from led_ticker.transitions import Transition, register_transition`, `from led_ticker.transitions._hires_loader import SNAP_THRESHOLD`, `from led_ticker.transitions._hires_registry import HIRES_REGISTRY`) with a single public-surface import + the spec setup:
    ```python
    from pathlib import Path
    from typing import Any, ClassVar

    from led_ticker.plugin import (
        Canvas,
        ColorTuple,
        HiresSpec,
        PixelData,
        SNAP_THRESHOLD,
        Transition,
        is_scaled,
        render_hires_frame,
    )

    _SPRITE = Path(__file__).resolve().parent / "sprites" / "nyancat.webp"
    NYANCAT_SPEC = HiresSpec(sprite_path=_SPRITE, flip_horizontal=False, trail="rainbow")
    NYANCAT_SPEC_REVERSE = HiresSpec(sprite_path=_SPRITE, flip_horizontal=True, trail="rainbow")
    ```
    (Drop any import the ported file doesn't use; keep `ColorTuple`/`PixelData` if the lowres code references them.)
  - **Drop** the three `@register_transition(...)` decorators.
  - **Dispatch gate** — in each class's `frame_at`, replace:
    ```python
    if isinstance(canvas, ScaledCanvas) and self._registry_name in HIRES_REGISTRY:
        return self._frame_at_hires(t, canvas, outgoing, incoming, **kwargs)
    ```
    with:
    ```python
    if is_scaled(canvas):
        return self._frame_at_hires(t, canvas, outgoing, incoming, **kwargs)
    ```
  - **Hires method** — replace each `_frame_at_hires` body:
    ```python
    from led_ticker.transitions._hires_loader import render_hires_frame
    spec = HIRES_REGISTRY[self._registry_name]
    return render_hires_frame(t, canvas, outgoing, incoming, spec, **kwargs)
    ```
    with (no inner import — `render_hires_frame` is imported at top):
    ```python
    return render_hires_frame(t, canvas, outgoing, incoming, self._spec, **kwargs)
    ```
  - **Per-class spec** — give each class a `_spec: ClassVar[HiresSpec]`: `NyanCat._spec = NYANCAT_SPEC`; `NyanCatReverse._spec = NYANCAT_SPEC_REVERSE`. For `NyanCatAlternating`, the class toggles direction per visit (it currently switches `_registry_name`); replace that with selecting `self._spec` = `NYANCAT_SPEC` vs `NYANCAT_SPEC_REVERSE` based on the SAME direction toggle the source uses (read the source's alternating logic and mirror it — pick the base spec on even passes, the reverse spec on odd, matching how core picked `nyancat` vs `nyancat_reverse`). Remove the now-unused `_registry_name` attributes.
  - Keep the lowres path (`_frame_at_lowres`, `draw_nyan_frame`, `NYAN_CAT`, the `t >= 1.0` early return) byte-faithful.
  - Confirm the ONLY `led_ticker.*` import is `from led_ticker.plugin import ...` (no `_hires_loader`/`_hires_registry`/`scaled_canvas`/`_types` imports remain).

- [ ] **Step 2: Register nyancat in `__init__.py`** — add to the existing `register()` (keep pacman + sailor_moon):
  ```python
  from led_ticker_arcade.nyancat import NyanCat, NyanCatAlternating, NyanCatReverse
  ...
      api.transition("nyancat")(NyanCat)
      api.transition("nyancat_reverse")(NyanCatReverse)
      api.transition("nyancat_alternating")(NyanCatAlternating)
  ```

- [ ] **Step 3: Port `tests/test_nyancat.py`** — copy core's file; repoint `from led_ticker.transitions.nyancat import (...)` → `from led_ticker_arcade.nyancat import (...)`; leave `from rgbmatrix import ...`; drop/adapt bare-name core-registry assertions (Phase-1 rule; smoke covers registration). If a test imported `HIRES_REGISTRY` or core's `_hires_*` to assert the spec, adapt it to assert against the module-level `NYANCAT_SPEC` instead (report the change).

- [ ] **Step 4: Add a hardware-free hi-res render test** to `tests/test_nyancat.py`:
  ```python
  def test_nyancat_renders_hires_at_scale_4():
      from led_ticker.plugin import ScaledCanvas
      from rgbmatrix import _StubCanvas
      from led_ticker_arcade.nyancat import NyanCat

      real = _StubCanvas(width=256, height=64)
      wrapped = ScaledCanvas(real, scale=4, content_height=16)

      class _W:
          def draw(self, canvas, cursor_pos=0, **kw):
              return canvas, cursor_pos

      NyanCat().frame_at(0.5, wrapped, _W(), _W(), duration_ms=500)
      lit = sum(1 for v in real._pixels.values() if v != (0, 0, 0))
      assert lit > 0, "hi-res nyancat painted nothing at scale=4"
  ```

- [ ] **Step 5: Run** `uv run pytest tests/test_nyancat.py -q` (green) + `uv run ruff check src tests` (clean) + the register print shows the 3 nyancat names added.

- [ ] **Step 6: Stage** (`git add -A`; controller commits: `feat: add arcade.nyancat hi-res transition (ported from core)`)

---

### Task 3: Port the pokeball family (hi-res)

**Files:**
- Create: `src/led_ticker_arcade/pokeball.py`
- Modify: `src/led_ticker_arcade/__init__.py`
- Create: `tests/test_pokeball.py`

- [ ] **Step 1: Create `src/led_ticker_arcade/pokeball.py`** — same treatment as nyancat (Task 2 Step 1), with:
  - Public-surface imports from `led_ticker.plugin` (whatever the file uses — at least `Canvas`, `PixelData`, `HiresSpec`, `SNAP_THRESHOLD`, `Transition`, `is_scaled`, `render_hires_frame`).
  - Specs over the pikachu gif, `trail="black"`:
    ```python
    _SPRITE = Path(__file__).resolve().parent / "sprites" / "pikachu-run-transparent.gif"
    POKEBALL_SPEC = HiresSpec(sprite_path=_SPRITE, flip_horizontal=False, trail="black")
    POKEBALL_SPEC_REVERSE = HiresSpec(sprite_path=_SPRITE, flip_horizontal=True, trail="black")
    ```
  - Same gate refactor (`is_scaled(canvas)`), same `_frame_at_hires` → `render_hires_frame(t, canvas, outgoing, incoming, self._spec, **kwargs)`, per-class `_spec` (base/reverse/alternating-toggle), drop `@register_transition` + `HIRES_REGISTRY`/`_registry_name`.
  - **PRESERVE the `show_pikachu` / `show_pokeball` kwargs** exactly as core threads them — they flow through `**kwargs` into `render_hires_frame` on the hi-res path AND into the lowres path; do not drop or rename them. Keep the procedural lowres pokeball/Pikachu animation byte-faithful.
  - Only `led_ticker.plugin` for `led_ticker.*` imports.

- [ ] **Step 2: Register pokeball in `__init__.py`**:
  ```python
  from led_ticker_arcade.pokeball import Pokeball, PokeballAlternating, PokeballReverse
  ...
      api.transition("pokeball")(Pokeball)
      api.transition("pokeball_reverse")(PokeballReverse)
      api.transition("pokeball_alternating")(PokeballAlternating)
  ```

- [ ] **Step 3: Port `tests/test_pokeball.py`** — copy core's; repoint imports to `led_ticker_arcade.pokeball`; drop/adapt bare-registry + `HIRES_REGISTRY`-spec assertions (assert against `POKEBALL_SPEC` instead); preserve any `show_pikachu`/`show_pokeball` behavior tests.

- [ ] **Step 4: Add a hi-res render test** to `tests/test_pokeball.py` (mirror Task 2 Step 4, swapping `NyanCat` → `Pokeball`; assert `lit > 0` at scale=4). Add one asserting `show_pikachu=False` still renders without error if core has an equivalent.

- [ ] **Step 5: Run** `uv run pytest tests/test_pokeball.py tests/test_nyancat.py -q` (green) + `uv run ruff check src tests` (clean).

- [ ] **Step 6: Stage** (`git add -A`; controller commits: `feat: add arcade.pokeball hi-res transition (ported from core)`)

---

### Task 4: Port the pokeball emoji

**Files:**
- Create: `src/led_ticker_arcade/emoji.py`
- Modify: `src/led_ticker_arcade/__init__.py`
- Create: `tests/test_emoji.py`

- [ ] **Step 1: Create `src/led_ticker_arcade/emoji.py`** — copy from core's `pixel_emoji.py`:
  - The lowres `POKEBALL: PixelData` constant + its color constants `_PB_R`, `_PB_W`, `_PB_K`.
  - `_generate_pokeball_hires(size: int = 32)` VERBATIM (self-contained — uses only `import math` + the `_PB_*` colors; it has NO `GEOMETRIC_SHAPES`/core-internal dependency — confirm during copy).
  - `POKEBALL_HIRES = HiResEmoji(pixels=_generate_pokeball_hires(size=32), physical_size=32)`.
  - Header import: `import math` + `from led_ticker.plugin import HiResEmoji, PixelData`. (Confirm `PixelData` is needed for the annotation; `HiResEmoji` is the only other led_ticker symbol — both public.)

- [ ] **Step 2: Register the emoji in `__init__.py`** — add (import `POKEBALL`, `POKEBALL_HIRES` from `led_ticker_arcade.emoji`):
  ```python
      api.emoji("pokeball", POKEBALL)
      api.hires_emoji("pokeball", POKEBALL_HIRES)
  ```
  (Registers `:arcade.pokeball:` — lowres + hires.)

- [ ] **Step 3: Create `tests/test_emoji.py`**:
  ```python
  from led_ticker.plugin import HiResEmoji
  from led_ticker_arcade.emoji import POKEBALL, POKEBALL_HIRES


  def test_pokeball_lowres_is_pixeldata():
      assert isinstance(POKEBALL, list) and POKEBALL, "POKEBALL must be a non-empty pixel list"
      for px in POKEBALL:
          assert len(px) == 5, "each pixel is (x, y, r, g, b)"


  def test_pokeball_hires_is_hires_emoji():
      assert isinstance(POKEBALL_HIRES, HiResEmoji)
      assert POKEBALL_HIRES.physical_size == 32
      assert POKEBALL_HIRES.pixels, "hires sprite must have pixels"
  ```
  (Adjust the lowres pixel-tuple length/shape to match core's actual `PixelData` element shape — read core's `POKEBALL` to confirm whether tuples are `(x,y,r,g,b)`.)

- [ ] **Step 4: Run** `uv run pytest tests/test_emoji.py -q` (green) + `uv run ruff check src tests` (clean).

- [ ] **Step 5: Stage** (`git add -A`; controller commits: `feat: add arcade.pokeball emoji (lowres + hires, ported from core)`)

---

### Task 5: Extend smoke + full CI-equivalent verify

**Files:**
- Modify: `tests/test_smoke.py`

- [ ] **Step 1: Extend `tests/test_smoke.py`** — add the 6 new transition names (so all 12 are asserted) and the emoji. After the existing `get_transition_class` loop, add `nyancat`/`nyancat_reverse`/`nyancat_alternating`/`pokeball`/`pokeball_reverse`/`pokeball_alternating` (prefixed `arcade.`) to the asserted tuple, and assert the emoji resolves:
  ```python
          # ... existing arcade.pacman / arcade.sailor_moon names ...
          for name in (
              "arcade.nyancat",
              "arcade.nyancat_reverse",
              "arcade.nyancat_alternating",
              "arcade.pokeball",
              "arcade.pokeball_reverse",
              "arcade.pokeball_alternating",
          ):
              assert get_transition_class(name) is not None

          # pokeball emoji registered under the arcade namespace
          from led_ticker.pixel_emoji import EMOJI_REGISTRY, HIRES_REGISTRY
          assert "arcade.pokeball" in EMOJI_REGISTRY
          assert "arcade.pokeball" in HIRES_REGISTRY
  ```
  VERIFY the emoji-resolution surface: after `load_plugins`, plugin emoji merge into `EMOJI_REGISTRY` / `HIRES_REGISTRY` under the namespaced slug — confirm by checking how the loader commits `api.emoji`/`api.hires_emoji` buffers (mirror how the transition merge was confirmed in Phase 1). If the merged lookup differs, assert against whatever actually resolves `arcade.pokeball`. Keep the `reset_plugins()` try/finally.

- [ ] **Step 2: Full CI-equivalent verify**
  ```bash
  uv run pytest --cov=src --cov-report=term-missing -q   # ALL green; coverage >= 90
  uv run ruff check src tests                             # clean
  uv run ruff format --check src tests                    # clean (else `uv run ruff format src tests`)
  uv run pyright src                                      # 0 errors
  ```
  Report real numbers. `test_import_purity` MUST still pass (nyancat/pokeball/emoji import only `led_ticker.plugin`). Confirm no module imports `PIL`.

- [ ] **Step 3: Stage** (`git add -A`; controller commits: `test: smoke covers 12 transitions + arcade.pokeball emoji; full verify green`)

---

### Task 6: Open the Phase 2 PR

- [ ] Controller pushes `feat/hires-transitions` and opens a PR to `main` titled `feat: add hi-res nyancat/pokeball transitions + pokeball emoji`. Body: the 6 new `arcade.*` transitions (12 total) + `arcade.pokeball` emoji; the `is_scaled`/`render_hires_frame` dispatch + bundled sprites; no Pillow dep (rationale); the spike result; notes core removal + the `:pokeball:`/`transition` slug migrations are Phase 3.
- [ ] Confirm CI green (lint + typecheck + test + ci-passed) + MERGEABLE. **Do NOT merge** — report + await explicit per-PR consent. After merge → Phase 3 (core removal + the deferred config migrations).

---

## Notes for the executor
- The transition ports are **near-verbatim** except the documented import + dispatch-gate + spec edits. Don't touch the sprite/animation math.
- The ONLY new `led_ticker` symbols vs Phase 1 are `HiresSpec`, `SNAP_THRESHOLD`, `is_scaled`, `render_hires_frame`, `HiResEmoji`, `ColorTuple` — all on `led_ticker.plugin.__all__`. If any import resolves elsewhere, that's a bug to report (do NOT reach into `led_ticker.transitions._hires_*`).
- Report every test adaptation (dropped bare-registry assertion, a spec-assertion repoint, a `make_widget` tweak) — same discipline as Phase 1.
- If the wheel-packaging check (Task 1 Step 4) needs the `force-include`, that's expected — apply it.
