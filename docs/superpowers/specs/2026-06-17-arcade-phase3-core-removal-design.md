# Phase 3 — core removal + config migrations — Design

**Date:** 2026-06-17
**Status:** Approved (brainstorm with James)
**Parent:** `2026-06-17-arcade-transition-migration-design.md` (overall 3-phase plan)

## Context

Phases 1 + 2 are merged: `led-ticker-arcade` now ships all four sprite-trail
transition families (`arcade.pacman` / `sailor_moon` / `nyancat` / `pokeball`,
each ×3 variants = 12 transitions) **plus** the `:arcade.pokeball:` emoji
(lowres + hi-res). Phase 3 removes those from led-ticker **core** and rolls in
the user-facing config migrations. This is the final phase. It executes as a
**core-removal PR in a fresh led-ticker worktree off `origin/main`**, mirroring
the merged rss/weather/calendar removals (#226 etc.).

### Two design questions — resolved during the brainstorm

1. **Transition migration hint = the established `_TRANSITION_MIGRATION` pattern.**
   `transitions/__init__.py:explain_unknown_transition(name)` already layers:
   `_TRANSITION_MIGRATION.get(name)` → generic `plugin_hint(name, "transition")`
   → difflib typo suggestion. `_TRANSITION_MIGRATION` is an (empty) dict —
   the transition analog of the widget `_EXTRACTED_TYPES`. We add the 12 bare
   names → `(message, fix)` pointing at led-ticker-arcade + `arcade.<name>`.
   `plugin_hint("nyancat", "transition")` returns `None` for BARE names (only
   namespaced `arcade.nyancat` gets the generic hint), so `test_plugin_hint.py`
   is unaffected; the migration dict is what surfaces the bare-name hint.

2. **Emoji slug = docs-only (no runtime hint).** `pixel_emoji._parse_segments`
   is registry-checked: an unregistered `:pokeball:` becomes a **text** segment
   and renders as the literal characters `:pokeball:` — graceful degradation, no
   crash, no error to hint on. So the emoji migration is purely the
   example-config + docs sweep (`:pokeball:` → `:arcade.pokeball:`), plus an
   emoji-catalog note.

## Scope

### A. Remove the transitions + hi-res registry
- `git rm src/led_ticker/transitions/{pacman,sailor_moon,nyancat,pokeball}.py`.
- After removal, core's `HIRES_REGISTRY` has no entries — `git rm
  src/led_ticker/transitions/_hires_registry.py` (the `HIRES_REGISTRY` +
  `SPRITES_DIR`) and `git rm` the two sprite files under
  `src/led_ticker/transitions/sprites/` (`nyancat.webp`,
  `pikachu-run-transparent.gif`).
- **KEEP** `transitions/_hires_loader.py` / `render_hires_frame` / `HiresSpec`
  (public hi-res infra — baseball + arcade consume it). Verify NOTHING in core
  still imports `HIRES_REGISTRY` / `_hires_registry` after removal (grep); if any
  non-transition module imported it, reconcile. `transitions/__init__.py`
  auto-discovers via `pkgutil`, so removing the four files de-registers them.

### B. Remove the pokeball emoji from core
- In `pixel_emoji.py`: remove `POKEBALL` (lowres), `POKEBALL_HIRES`,
  `_generate_pokeball_hires`, the `_PB_R`/`_PB_W`/`_PB_K` color constants, and
  both registry entries (`EMOJI_REGISTRY["pokeball"]`,
  `HIRES_REGISTRY["pokeball"]` — note this `HIRES_REGISTRY` is the emoji one in
  `pixel_emoji.py`, distinct from the transitions one).
- Regenerate / drop the `pokeball-low.png` / `pokeball-hi.png` emoji-preview
  assets (and any preview-generation manifest entry).

### C. Migration hints
- Add the 12 transition names to `_TRANSITION_MIGRATION` in
  `transitions/__init__.py`:
  ```python
  _ARCADE_MIGRATION_MSG = (
      "Transition {name!r} was extracted from led-ticker core; it now ships in "
      "the led-ticker-arcade plugin as {ns!r}."
  )
  _ARCADE_MIGRATION_FIX = (
      "Install led-ticker-arcade (add it to config/requirements-plugins.txt) "
      "and use transition = {ns!r}."
  )
  # for each of pacman / sailor_moon / nyancat / pokeball + _reverse/_alternating:
  #   _TRANSITION_MIGRATION[name] = (msg, fix)  with ns = f"arcade.{name}"
  ```
  (Build the 12 entries programmatically or literally — match the
  `(message, fix)` tuple shape the existing `explain_unknown_transition`
  consumes.) The emoji needs NO migration entry (resolved above).
- Migration test (mirror the rss/weather `test_*_migration` tests): assert
  `explain_unknown_transition("nyancat")` (and one variant + one other family)
  returns a message naming `led-ticker-arcade` and a fix naming `arcade.<name>`.

### D. Reverse-coupling test sweep (the discovery step)
- `git rm tests/test_{pacman,sailor_moon,nyancat,pokeball}.py` (ported to the
  plugin).
- `tests/test_hires_loader.py`: drop the cases that assert the built-in
  nyancat/pokeball specs via `HIRES_REGISTRY`/`_hires_registry`; KEEP the generic
  loader/render tests that build a `HiresSpec` from a `tmp_path` sprite (those
  exercise the retained public infra). Reconcile imports.
- `tests/test_transitions_registry.py`: drop the four families from the
  expected-registry set + any count assertion.
- Grep `tests/` + `src/` for `pacman`/`sailor_moon`/`nyancat`/`pokeball`/
  `HIRES_REGISTRY`/`_hires_registry`; fix each by the established principle
  (transition-specific → delete; generic-but-named / retained-infra → keep).
  Likely touch points: `test_config.py`, `test_app.py`,
  `test_docs_config_options_drift.py`, `test_plugin_hint.py` (should stay green —
  bare `nyancat` still isn't a plugin reference), and the pixel-emoji tests
  (drop the pokeball-emoji cases).

### E. Catalog / requirements / CLAUDE.md
- `src/led_ticker/plugins_catalog.json`: add the `arcade` entry (namespace
  `arcade`; `provides` the 12 transition names; note the `arcade.pokeball` emoji
  in the summary; homepage + git source).
- `config/requirements-plugins.example.txt`: add the arcade git line.
- `CLAUDE.md`: add `led-ticker-arcade` to the plugin ecosystem list; update the
  **Transition System** + **Hi-res transitions** invariants — the four sprite
  families now ship in the plugin; core RETAINS the public hi-res infra
  (`render_hires_frame` / `HiresSpec` / `_hires_loader`) used by baseball +
  arcade; the `HIRES_REGISTRY` built-in dispatch is gone.

### F. Config migrations + docs sweep (user-facing slug changes)
Per James's explicit instruction to roll ALL the slug migrations into this final
phase (note: the rss/weather PRs LEFT stale type literals in sample configs —
here we deliberately sweep them):
- `config/*.toml` (~7 reference the transitions): `transition = "<family>"` /
  `"<family>_reverse"` / `"<family>_alternating"` → `arcade.<...>`.
- `config.hires_emoji_test.example.toml`: `:pokeball:` → `:arcade.pokeball:`.
- Docs: reframe the transitions page(s) (sprite-trail families now ship in
  led-ticker-arcade); the emoji catalog (`assets/emoji.mdx`,
  `content-source/emoji.md`) — note `:arcade.pokeball:` is plugin-provided;
  sweep copy-pasteable `transition = "<family>"` literals in docs → `arcade.<...>`.
- Remove from the render pipeline any core demo TOMLs that use the removed
  transitions (keep the committed gifs); regenerate `render-emoji-previews`
  output without pokeball.

## Testing

- `make test` green after removal: the migration test passes; the registry/drift
  tests pass without the four families; `render_hires_frame` / `HiresSpec` are
  retained and still exercised by the kept `test_hires_loader.py` cases (and
  remain importable for baseball/arcade); no module references the deleted
  `HIRES_REGISTRY` / `_hires_registry`.
- `make lint` / `make docs-lint` clean.
- Behavioral checks: `transition = "nyancat"` (bare) surfaces the arcade
  migration hint via `explain_unknown_transition` (runtime + validate rule 39);
  a `:pokeball:` in message text renders as literal text (no crash); core's other
  emoji (`:sun:`/`:cloud:`/etc.) still resolve.

## Out of scope

- Re-rendering the arcade demo gifs (committed ones carry over).
- Any change to the retained public hi-res infra.
- PyPI publishing.

## Delivery

A single core-removal PR (led-ticker worktree off `origin/main`), executed
subagent-driven, merge-gated, explicit per-PR consent. This completes the
three-phase arcade migration. The spec + plan live in this repo
(`led-ticker-arcade/docs/superpowers/`); the PR itself lands in led-ticker core.
