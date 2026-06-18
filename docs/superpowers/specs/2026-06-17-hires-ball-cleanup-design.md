# Relocate the procedural pokeball + generic plugin-transition config — Design

**Date:** 2026-06-17
**Status:** Approved (brainstorm with James)

## Context

After the arcade migration (Phase 3, merged: led-ticker #229), core's
`transitions/_hires_loader.py:render_hires_frame` STILL contains
pokeball-specific procedural-ball painting (`_paint_procedural_pokeball`) gated
by `show_pokeball` / `show_pikachu` kwargs, and the `show_pikachu` /
`show_pokeball` knobs live in core's config (`config.py` `_BUILTIN_TRANSITION_KEYS`
+ `TransitionConfig` fields) and are threaded by `app/factories.py`. These are
retained as a hook the merged `led-ticker-arcade` pokeball transition consumes —
but they are pokeball-specific code with no in-core consumer (nyancat/baseball
don't use the ball). This cleanup relocates the ball into the plugin and makes
`render_hires_frame` generic sprite-only infra.

### Findings that shape the design (verified)

- **Plugin transitions already receive per-transition TOML config via
  `trans_cfg.extra`** (`factories._build_trans_obj` → `_build_plugin_style(cls,
  trans_cfg.extra, …)`). `extra` = every transition-table key NOT in
  `config._BUILTIN_TRANSITION_KEYS`.
- **`show_pikachu`/`show_pokeball` are IN `_BUILTIN_TRANSITION_KEYS`** → pulled out
  as dedicated `TransitionConfig` fields and threaded ONLY to built-in transitions
  (special-cased in `_build_trans_obj`); they are NEVER placed in `extra`.
- **Latent bug (this cleanup fixes it):** `transition = {type = "arcade.pokeball",
  show_pikachu = false}` is **silently ignored** today — the key is excluded from
  `extra`, so the arcade plugin (whose `Pokeball.__init__` has `show_pikachu` /
  `show_pokeball` params) never receives it and falls back to its `True` defaults.
- **`_paint_procedural_pokeball`** (`_hires_loader.py:157-219`) is self-contained
  (stdlib `math` + PIL + the canvas's `SetPixel`; no core internals) — **cleanly
  liftable** into the plugin.
- `render_hires_frame` reads `show_pokeball`/`show_pikachu` from `**kwargs`
  (`_hires_loader.py:282-283`); only the arcade pokeball passes them.

## Decision

**Option A (chosen):** route `show_pikachu`/`show_pokeball` through the existing
generic `extra` passthrough (rather than builtin-special-casing), and relocate
the ball painting into the arcade plugin. This fixes the latent bug, keeps the
nice `show_pikachu`/`show_pokeball` key names, and establishes the general
"plugin transitions take TOML config via `extra`" pattern. (Rejected Option B:
arcade invents its own key names with zero core change — lighter, but
user-facing inconsistency and leaves the latent bug + the pokeball-specific code
in core.)

## Architecture — 3 coordinated, merge-gated steps

The same visual (the ball) is produced by core today and must be produced by
arcade after, so the steps are ordered to guarantee the ball is always painted by
**exactly one** side (no double-ball, no gap):

### Step 1 — Core: generic config passthrough (additive/safe; merges first)
- `config.py`: remove `"show_pikachu"` / `"show_pokeball"` from
  `_BUILTIN_TRANSITION_KEYS`; drop the dedicated `TransitionConfig.show_pikachu` /
  `show_pokeball` fields + their extraction in `_parse_transition` (they now fall
  into `extra` like any other plugin-transition key).
- `app/factories.py`: remove the built-in special-casing in `_build_trans_obj`
  that injects `show_pikachu=False`/`show_pokeball=False` kwargs. No remaining
  CORE transition declares these (nyancat/pokeball are gone), so this is a no-op
  for built-ins; plugin transitions now receive the keys via `extra`.
- **Behavior change (the bug fix):** `transition = {type="arcade.pokeball",
  show_pikachu=false}` now flows `show_pikachu=False` into `extra` →
  `_build_plugin_style` → the arcade `Pokeball.__init__`. (Arcade can't yet ACT on
  it until Step 2, but the plumbing is in place and harmless.)
- Tests: a parsed `arcade.pokeball` transition table with `show_pikachu=false`
  puts it in `trans_cfg.extra`; built-in transitions still build unchanged; no
  validation rejects the now-generic keys.

### Step 2 — Arcade: pokeball paints its own ball (merges second)
- Lift `_paint_procedural_pokeball` (and any pikachu helper) into
  `arcade/pokeball.py` (or a small `_ball.py`), verbatim (stdlib + PIL).
- `Pokeball._frame_at_hires` (and reverse/alternating): call core's
  `render_hires_frame` for the SPRITE only (stop passing `show_pokeball` /
  `show_pikachu`), then paint the ball itself at the SAME compositing point
  relative to the sprite/trail that core used (preserve visual output exactly).
  Read `show_pikachu`/`show_pokeball` from the instance (delivered via `extra` →
  `__init__`, now wired by Step 1).
- After this merges, core's `render_hires_frame` ball branch is dormant (arcade
  no longer passes the kwargs) — no double-ball, no gap.
- Tests: hi-res render at `scale=4` with `show_pokeball=True` paints ball pixels
  (assert lit pixels in the ball region); `show_pokeball=False` omits the ball;
  `show_pikachu=false` honored end-to-end (smoke through the plugin loader if
  feasible).

### Step 3 — Core: render cleanup (merges last)
- Remove `_paint_procedural_pokeball` + the `show_pokeball`/`show_pikachu`
  handling from `render_hires_frame` → generic sprite-only infra. Drop the
  retained-hook smoke test added during the #229 review
  (`test_render_hires_frame_honors_show_pokeball_and_pikachu`) — that hook is gone.
- Update the CLAUDE.md retained-hooks note: `render_hires_frame`/`HiresSpec` stay
  public infra, but the pokeball-specific ball + `show_*` knobs are no longer in
  core (they live in arcade). Sweep any remaining `show_pokeball`/`show_pikachu`
  reference in core (config docs, etc.).
- Tests: `render_hires_frame` no longer references `show_pokeball`; generic
  sprite render tests stay green; baseball/arcade still import the public infra.

## Sequencing & gates

`Step 1 (core) → Step 2 (arcade) → Step 3 (core)` — an A→B→A sandwich. Each is
independently green and merge-gated with explicit per-PR consent. Step 1 must
merge before Step 2 (arcade needs the `extra` passthrough + the merged core on
its sibling-checkout CI). Step 3 must merge after Step 2 (core's ball branch is
dead only once arcade self-paints + stops passing the kwargs).

## Testing

- **Step 1 (core):** `make test` green; new test asserting `arcade.pokeball` +
  `show_pikachu=false` lands in `extra` and that built-in transitions are
  unaffected; lint/docs-lint clean.
- **Step 2 (arcade):** `uv run pytest` green incl. hardware-free hi-res ball
  render tests (ball present with `show_pokeball=True`, absent with `False`);
  import-purity green; the lifted helper imports only the public surface + PIL.
- **Step 3 (core):** `make test` green with the ball logic + its smoke test
  removed; `render_hires_frame` is sprite-only; the public hi-res surface
  unchanged for baseball/arcade.

## Out of scope

- A formal `validate_config`-style surface for plugin transitions (the `extra`
  passthrough is sufficient here; revisit only if a plugin transition needs
  pre-coercion validation).
- Any visual change to the ball/pikachu — the relocation must be pixel-faithful.
- Re-rendering demo gifs.

## Delivery

Three PRs, two merge gates: Step 1 (core) → Step 2 (arcade) → Step 3 (core).
Spec + plans live in this repo (`led-ticker-arcade/docs/superpowers/`); Steps 1
and 3 land in led-ticker core, Step 2 in led-ticker-arcade.
