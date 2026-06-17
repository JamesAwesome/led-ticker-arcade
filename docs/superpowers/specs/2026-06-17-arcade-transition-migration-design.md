# Migrate sprite-trail transitions into `led-ticker-arcade` — Design

**Date:** 2026-06-17
**Status:** Approved (brainstorm with James)

## Context

The plugin-extraction review recommended moving the themed/novelty sprite-trail
transitions out of led-ticker core into a `led-ticker-arcade` plugin. Four
transition families are in scope: `pacman`, `sailor_moon`, `nyancat`, `pokeball`
(each with `_reverse` and `_alternating` variants → 12 registered transitions).
This follows the widget extractions (rss → `feeds.rss`, weather → `feeds.weather`,
calendar → `calendar.events`) and the transition precedent set by
`led-ticker-baseball` (`baseball.roll*`).

**Grounding (verified against core, 2026-06-17):**
- **No core API prerequisite (no "Phase 0").** The public hi-res surface is
  already sufficient: `HiresSpec`, `render_hires_frame`, `is_scaled`,
  `snap_reset`, `SNAP_THRESHOLD`, `ScaledCanvas`, `unwrap_to_real`, `Transition`,
  `Canvas`, `PixelData`, `ColorTuple` are all on `led_ticker.plugin.__all__`, and
  baseball already ships a hi-res transition through them. The only internals the
  four families touch are `register_transition` (→ becomes `api.transition`) and
  `HIRES_REGISTRY` (→ replaced by the plugin holding its own `HiresSpec` and
  dispatching via `is_scaled`).
- **Two tiers of work.** `pacman` (377 LOC) + `sailor_moon` (254 LOC) are
  no-hires, near-verbatim ports. `nyancat` (357 LOC) + `pokeball` (978 LOC) carry
  hi-res variants that currently dispatch via `isinstance(canvas, ScaledCanvas)` +
  internal `HIRES_REGISTRY` lookup; the plugin must instead hold its own
  `HiresSpec` (pointing at a plugin-bundled sprite) and dispatch via
  `is_scaled(canvas) → render_hires_frame(..., spec)`.
- **Sprite assets.** Core bundles `nyancat.webp` (2.5K) and
  `pikachu-run-transparent.gif` (20K) under
  `src/led_ticker/transitions/sprites/`; the path is hardcoded in core's
  `_hires_registry.py` (`SPRITES_DIR = Path(__file__).parent / "sprites"`). The
  plugin bundles its own copies and computes its own path; `render_hires_frame`
  decodes/caches whatever absolute `sprite_path` a `HiresSpec` carries (the
  per-spec path is independent of core's `SPRITES_DIR`).
- **`led-ticker-arcade` is a bare repo** (only an initial commit + stub README);
  it needs full scaffolding (the secret/deploy key is already configured).
- **Plugin-first is safe**: plugin transitions are namespaced (`arcade.nyancat`),
  so they coexist with core's bare `nyancat` until core removal — no collision.

**Decisions (from brainstorm):**
- Namespace **`arcade`** → config types `arcade.pacman` / `arcade.sailor_moon` /
  `arcade.nyancat` / `arcade.pokeball` (+ `_reverse` / `_alternating`).
- **Per-family modules** under `src/led_ticker_arcade/` (mirrors core; keeps the
  978-line pokeball isolated), NOT one combined transitions module.
- **Pillow deferred to Phase 2** — the no-hires transitions decode no sprites.
- **Three merge-gated phases, plugin-first.** Explicit per-PR merge consent.
- **Phase 2 gets its own brainstorm**; Phase 3 is spec'd at its gate.

## Phase 1 — scaffold + the two no-hires transitions (detailed here)

### Scaffold (templated from `led-ticker-feeds`)
- `pyproject.toml`: `name = "led-ticker-arcade"`, `version = "0.1.0"`,
  `requires-python = ">=3.14"`, `dependencies = ["led-ticker"]` (**no Pillow
  yet**), `[project.entry-points."led_ticker.plugins"] arcade =
  "led_ticker_arcade:register"`, `[tool.uv.sources] led-ticker = { path =
  "../led-ticker", editable = true }`, dev extras (pytest, pytest-asyncio,
  pytest-cov, pre-commit, ruff, pyright), `[tool.pytest.ini_options]
  asyncio_mode = "auto"`, `pythonpath = ["../led-ticker/tests/stubs"]`, ruff
  `target-version = "py314"`, pyright extraPaths the stubs,
  `[tool.coverage.report] fail_under = 90`, hatchling build of
  `src/led_ticker_arcade`.
- `.pre-commit-config.yaml`: ruff-pre-commit pinned to a py314-safe version
  (feeds used `v0.15.7`; NOT the older calendar pin that fails on py314).
- `.github/workflows/ci.yml`: copied from feeds (sibling-checkout of
  `JamesAwesome/led-ticker` via the configured deploy-key secret; lint +
  typecheck + test + `ci-passed` gate). `.github/dependabot.yml`.
- `.gitignore`, `README.md` (arcade intro; transitions table; install; the four
  families framed as the initial set), `CLAUDE.md` (contributor invariants:
  public-surface-only imports enforced by `test_import_purity`; the
  `api.transition` registration shape; the `_reverse`/`_alternating` variant
  convention; a forward note that hi-res families arrive in Phase 2 using the
  `HiresSpec` + `is_scaled` pattern).

### Package
- `src/led_ticker_arcade/pacman.py` — near-verbatim copy of core's
  `transitions/pacman.py`: drop the three `@register_transition(...)` decorators;
  repoint imports to `from led_ticker.plugin import (Canvas, PixelData,
  Transition)`. Keep all sprite logic verbatim (`draw_pacman_frame` /
  `draw_pacman_frame_rtl`, the LTR/RTL/alternating classes).
- `src/led_ticker_arcade/sailor_moon.py` — same treatment for
  `transitions/sailor_moon.py`.
- `src/led_ticker_arcade/__init__.py` — `register(api)`:
  ```python
  from led_ticker_arcade.pacman import Pacman, PacmanReverse, PacmanAlternating
  from led_ticker_arcade.sailor_moon import (
      SailorMoon, SailorMoonReverse, SailorMoonAlternating,
  )

  def register(api):
      api.transition("pacman")(Pacman)
      api.transition("pacman_reverse")(PacmanReverse)
      api.transition("pacman_alternating")(PacmanAlternating)
      api.transition("sailor_moon")(SailorMoon)
      api.transition("sailor_moon_reverse")(SailorMoonReverse)
      api.transition("sailor_moon_alternating")(SailorMoonAlternating)
  ```
  (Exact class names per the source; adjust to the actual exported classes.)
  Shaped so Phase 2 adds nyancat/pokeball import + register lines with no
  structural change.

### Tests (`tests/`)
- Port core's `tests/test_pacman.py` + `tests/test_sailor_moon.py` verbatim,
  imports repointed to `led_ticker_arcade.*`. Leave `rgbmatrix` / stub imports
  alone (resolved via the pythonpath stub, not subject to import-purity).
- `conftest.py` — any canvas/fixture helpers the ported tests need (copied from
  feeds/core conftest; include only what's used).
- `test_import_purity.py` — AST tripwire: every `led_ticker.*` import in
  `src/led_ticker_arcade/` must come from `led_ticker.plugin` (copy feeds').
- `test_smoke.py` — load the entry point through the real plugin loader; assert
  the `arcade` namespace registers and `arcade.pacman` / `arcade.sailor_moon`
  resolve via the transition registry.

### Delivery
Scaffold + ports + tests + CI + README/CLAUDE.md → PR → (await explicit consent)
→ merge.

## Phase 2 — the two hi-res transitions (+ pokeball emoji)

**Now fully specced in `2026-06-17-arcade-phase2-hires-design.md`** (brainstorm
done). The de-risking spike PASSED (plugin-bundled sprite renders through the
public `render_hires_frame` at scale=4 — no mini Phase 0), the pokeball **emoji**
was added to scope (moves to `arcade.pokeball` via `api.emoji`/`api.hires_emoji`;
no nyancat emoji exists), and an independent review settled **no Pillow dep**.
Outline retained for reference:
- Bundle `nyancat.webp` + `pikachu-run-transparent.gif` under
  `src/led_ticker_arcade/sprites/`; configure hatchling to include the non-Python
  assets (force-include / package-data).
- **No `Pillow` dependency** — arcade calls core's public `render_hires_frame`
  (which owns the decode); the ported modules don't `import PIL`. Declare the
  package whose API you call (`led-ticker`), not its transitive lib.
- Port `nyancat.py` + `pokeball.py`: each family defines its own module-level
  `HiresSpec(sprite_path=Path(__file__).parent / "sprites" / "...", ...)`
  (and a `flip_horizontal=True` variant for `_reverse`); replace the
  `isinstance(canvas, ScaledCanvas) and name in HIRES_REGISTRY` dispatch with
  `is_scaled(canvas) → render_hires_frame(t, canvas, outgoing, incoming, SPEC,
  **kwargs)`. Preserve `show_pikachu` / `show_pokeball` kwargs and all variants.
- Add nyancat/pokeball import + `api.transition(...)` lines to `register()`.
- Port `test_nyancat.py` + `test_pokeball.py`; port the nyancat/pokeball
  spec-relevant cases from core's `test_hires_loader.py` as appropriate.
- **De-risk first (spike):** before full porting, confirm a plugin-bundled sprite
  + a plugin-owned `HiresSpec` actually renders through the public
  `render_hires_frame` at `scale > 1`. Baseball proved the *procedural* hi-res
  path; the *bundled-sprite-file* path through a plugin-supplied `HiresSpec` is
  the one assumption not yet exercised by an external plugin. If a gap surfaces
  (hidden coupling to `SPRITES_DIR`/`HIRES_REGISTRY` inside `render_hires_frame`),
  it becomes a small additive core change — handle as a mini Phase 0 for P2.
- README + CLAUDE.md updates for the hi-res families → plugin PR → merge.

## Phase 3 — core removal + migration + cleanup (spec'd at its gate)

Outline:
- Delete `transitions/{pacman,sailor_moon,nyancat,pokeball}.py`. After removal,
  core's `HIRES_REGISTRY` has no entries — delete `transitions/_hires_registry.py`
  (the registry + `SPRITES_DIR`) and the two sprite files under
  `transitions/sprites/`. **KEEP** `transitions/_hires_loader.py` /
  `render_hires_frame` / `HiresSpec` (public hi-res infra used by baseball +
  arcade) — verify nothing else in core references `HIRES_REGISTRY` after removal.
- **Remove the pokeball emoji from core** (`pixel_emoji.py`): the lowres
  `POKEBALL`, the hires `POKEBALL_HIRES`, `_generate_pokeball_hires`, the `_PB_*`
  color constants, and both registry entries (`EMOJI_REGISTRY["pokeball"]`,
  `HIRES_REGISTRY["pokeball"]`). It now ships as `arcade.pokeball`. Regenerate /
  drop the `pokeball-low.png` / `pokeball-hi.png` emoji-preview assets.
- **CONFIG MIGRATIONS — roll ALL user-facing slug changes into one pass** (per
  the Phase 2 spec's "Phase 3 follow-through"): actionable load-time hints +
  example/doc sweeps for the namespacing renames —
  `transition = "<pacman|sailor_moon|nyancat|pokeball>[_reverse|_alternating]"` →
  `arcade.<name>`, and the emoji `:pokeball:` → `:arcade.pokeball:`. Cover the ~7
  example configs that use these transitions and `config.hires_emoji_test.example.toml`
  (`:pokeball:`). Use the existing `test_plugin_hint.py` mechanism for the
  transition hints; decide the emoji-hint surface during the Phase 3 brainstorm.
- Migration hints: make a bare `transition = "nyancat"` (/ pacman / sailor_moon /
  pokeball / their variants) raise (or warn with) an actionable message pointing
  at `led-ticker-arcade` and `arcade.<name>`. Investigate the existing
  `test_plugin_hint.py` mechanism (already mentions nyancat) and extend it rather
  than inventing a new path; this is the transition analog of the widget
  `_EXTRACTED_TYPES`.
- Reverse-coupling sweep (the discovery step, as in the widget removals): delete
  `tests/test_{pacman,sailor_moon,nyancat,pokeball}.py`; reconcile
  `tests/test_hires_loader.py` (its nyancat/pokeball spec cases — move/trim, keep
  the generic loader tests); update `tests/test_transitions_registry.py` (drop the
  4 families from the expected registry); `test_plugin_hint.py`,
  `test_config.py`, `test_docs_config_options_drift.py`, `test_app.py` as needed.
  Grep for stragglers; fix by the established principle (transition-specific →
  delete; generic-but-named → keep).
- `plugins_catalog.json`: add the `arcade` entry (namespace `arcade`, `provides`
  the 12 transition names or the family list, homepage, git source).
- `config/requirements-plugins.example.txt`: add the arcade git line.
- Docs reframe: the transitions docs page(s) note the sprite-trail families now
  ship in `led-ticker-arcade`; remove any core demo TOMLs that use the removed
  transitions from the render pipeline (keep committed gifs); sweep stray
  `transition = "nyancat"` literals in docs to `arcade.nyancat` where they are
  copy-pasteable config.
- `CLAUDE.md` ecosystem section: add `led-ticker-arcade`; update the Transition
  System / Hi-res transitions sections to reflect the families moving out (core
  keeps the hi-res infra; the four sprite families are now plugin).
- Core removal PR → (await explicit consent, after Phases 1 + 2 merged) → merge.

## Testing

- **Plugin (P1):** ported pacman/sailor_moon tests green; `test_import_purity`
  (public-only); `test_smoke` (`arcade.pacman`/`arcade.sailor_moon` register);
  coverage ≥ 90%; CI green (sibling checkout).
- **Plugin (P2):** ported nyancat/pokeball tests green incl. hi-res rendering at
  scale > 1; import-purity green; sprites packaged (importable installed-package
  path resolves).
- **Core (P3):** `make test` green after removal (migration hint fires; registry
  drift tests pass without the 4 families; `render_hires_frame`/`HiresSpec`
  retained and still used by tests/baseball); `make lint` / `make docs-lint`
  clean; a config using a bare removed transition surfaces the arcade hint.

## Out of scope

- Re-rendering demo gifs (committed ones carry over).
- Publishing `led-ticker-arcade` to PyPI.
- Any new transitions or visual changes — this is a lift-and-reframe.

## Delivery

Plugin-first, three phases, two prior merge gates before core removal:
1. **Phase 1** — scaffold + pacman + sailor_moon → PR → merge.
2. **Phase 2** — nyancat + pokeball (own brainstorm first) → PR → merge.
3. **Phase 3** — core removal + migration + cleanup → PR → merge.

Specs + plans live in this repo (`led-ticker-arcade/docs/superpowers/`).
