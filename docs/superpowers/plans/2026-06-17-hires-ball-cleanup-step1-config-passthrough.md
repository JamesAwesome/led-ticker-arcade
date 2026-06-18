# Hi-res ball cleanup — Step 1: core config passthrough — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `show_pikachu` / `show_pokeball` flow to plugin transitions through the generic `TransitionConfig.extra` passthrough (instead of being built-in-special-cased), so the arcade pokeball transition can receive them from TOML — fixing the latent "silently ignored" bug and unblocking Steps 2–3.

**Architecture:** Drop the two knobs from core's built-in transition-key set + the dedicated `TransitionConfig` fields + the factory special-casing. Any non-built-in transition-table key already falls into `extra` and is forwarded to plugin transitions via `_build_plugin_style`; removing `show_pikachu`/`show_pokeball` from the built-in set simply lets them ride that existing path. No core transition consumes them anymore (nyancat/pokeball were extracted in #229), so it's a no-op for built-ins.

**Tech Stack:** Python 3.14; `make test` (= `PYTHONPATH=tests/stubs uv run --extra dev pytest`), ruff, docs-lint.

**Worktree / branch:** The CONTROLLER creates a fresh worktree off latest `origin/main` (which is `1f93fab4`, post-arcade-removal): `git -C /Users/james/projects/github/jamesawesome/led-ticker worktree add .claude/worktrees/feat+transition-config-passthrough -b feat/transition-config-passthrough origin/main`. ALL work happens there. Subagents verify `pwd` + branch (`feat/transition-config-passthrough`, NEVER `main`); `git commit` is sandbox-blocked → `git add -A`, controller commits. NO merge without explicit per-PR consent. (Plan doc lives in led-ticker-arcade; the PR lands in led-ticker core.)

**Scope guard:** Step 1 ONLY. Do NOT touch `render_hires_frame` / `_paint_procedural_pokeball` (Step 3) or anything in the arcade plugin (Step 2). The procedural ball + the `render_hires_frame(show_pokeball=…)` kwargs stay exactly as-is this step.

**IMPORTANT — re-derive the test footprint in the worktree.** The grep below was taken on a stale checkout; in the worktree (off `origin/main`) `tests/test_pokeball.py` is already deleted. Before editing tests, run `grep -rn "show_pikachu\|show_pokeball\|_BUILTIN_TRANSITION_KEYS" tests/ src/led_ticker docs/` in the worktree to get the ACTUAL references. NOTE the distinction: `render_hires_frame`'s `show_pokeball`/`show_pikachu` are **kwargs** (left untouched this step — Step 3 removes them); this step only touches the `TransitionConfig` FIELDS + `_BUILTIN_TRANSITION_KEYS` + the factory special-casing. `tests/test_hires_loader.py`'s `show_*` references are about the render kwargs → leave them.

---

### Task 1: Route `show_pikachu`/`show_pokeball` through `extra`; reverse-coupling sweep (one green commit)

**Files:**
- Modify: `src/led_ticker/config.py` (`_BUILTIN_TRANSITION_KEYS`, `TransitionConfig`, `_parse_transition`)
- Modify: `src/led_ticker/app/factories.py` (`_build_trans_obj`)
- Modify: `docs/site/src/content/docs/reference/config-options.mdx` (if it documents the two transition fields) + reconcile `tests/test_docs_config_options_drift.py`
- Add/modify: a config-parse test (extra passthrough) + sweep `tests/test_app.py` and any other live referencer

- [ ] **Step 1 (TDD): write the passthrough test, watch it fail**

Find the config-parse test file (likely `tests/test_config.py`; confirm in the worktree). Add:
```python
def test_plugin_transition_show_flags_flow_through_extra():
    """show_pikachu/show_pokeball on a namespaced (plugin) transition are
    carried in TransitionConfig.extra (not silently dropped), so the plugin
    constructor receives them."""
    from led_ticker.config import _parse_transition, TransitionConfig

    cfg = _parse_transition(
        {"type": "arcade.pokeball", "show_pikachu": False, "show_pokeball": True},
        TransitionConfig(),
    )
    assert cfg.type == "arcade.pokeball"
    assert cfg.extra.get("show_pikachu") is False
    assert cfg.extra.get("show_pokeball") is True
```
(Match `_parse_transition`'s real signature — verify it takes `(raw, default)`.)
Run it → FAIL (today `show_*` are excluded from `extra`).

- [ ] **Step 2: `config.py` — drop the two keys from the built-in set**

In `_BUILTIN_TRANSITION_KEYS`, remove `"show_pikachu"` and `"show_pokeball"`:
```python
_BUILTIN_TRANSITION_KEYS: frozenset[str] = frozenset(
    {
        "type",
        "duration",
        "easing",
        "transition_color",
        "transition_colors",
        "transition_fps",
    }
)
```
Update the nearby comment if it enumerates the knobs.

- [ ] **Step 3: `config.py` — drop the dedicated `TransitionConfig` fields**

Remove the `show_pikachu: bool = True` and `show_pokeball: bool = True` lines from the `TransitionConfig` dataclass (keep `type`/`duration`/`easing`/`color`/`colors`/`transition_fps`/`extra`).

- [ ] **Step 4: `config.py` — drop the extraction in `_parse_transition`**

Remove the `show_pikachu=raw.get("show_pikachu", default.show_pikachu),` and `show_pokeball=raw.get("show_pokeball", default.show_pokeball),` lines from the `TransitionConfig(...)` construction. The existing `extra = {k: v for k, v in raw.items() if k not in _BUILTIN_TRANSITION_KEYS}` now naturally includes `show_pikachu`/`show_pokeball` for any transition table that sets them.

- [ ] **Step 5: Run the passthrough test → PASS**

Run the test from Step 1 → PASS. The keys now land in `extra`.

- [ ] **Step 6: `factories.py` — remove the built-in special-casing**

In `_build_trans_obj`, delete the two blocks that inject the kwargs (the plugin path via `_build_plugin_style(cls, trans_cfg.extra, …)` is unchanged):
```python
    if not trans_cfg.show_pikachu:
        kwargs["show_pikachu"] = False
    if not trans_cfg.show_pokeball:
        kwargs["show_pokeball"] = False
```
Result: the built-in path builds `cls(**kwargs)` with only `colors`/`color`; plugin transitions get `show_*` (and any other extra key) via `_build_plugin_style`. (Confirm no other code reads `trans_cfg.show_pikachu`/`trans_cfg.show_pokeball` — grep `src/`; if `app/run.py` or a status/inventory path reads them, reconcile.)

- [ ] **Step 7: Reverse-coupling sweep (re-derived in the worktree)**

Run `grep -rn "show_pikachu\|show_pokeball" src/led_ticker tests/ docs/site/src docs/content-source` and fix each remaining FIELD reference (NOT the `render_hires_frame` kwargs in `_hires_loader.py` / `test_hires_loader.py` — those are Step 3):
- **`docs/site/src/content/docs/reference/config-options.mdx`** — if it documents `show_pikachu`/`show_pokeball` as built-in transition options, remove those rows (they're now plugin-provided by arcade; optionally add a one-line "provided by the led-ticker-arcade pokeball transition" note). This must stay consistent with `tests/test_docs_config_options_drift.py` (which audits config-options.mdx against the `config.py` dataclasses) — after dropping the `TransitionConfig` fields, the drift test should pass only once the doc no longer lists them. Run `PYTHONPATH=tests/stubs uv run --extra dev pytest tests/test_docs_config_options_drift.py -q` and reconcile until green.
- **`tests/test_app.py`** (and any other test) — remove/adjust any assertion on `TransitionConfig.show_pikachu`/`show_pokeball` defaults or on the factory injecting those kwargs for a built-in. Apply the established principle: a test asserting the OLD built-in-field behavior → update to the new extra-passthrough behavior or delete if it's now meaningless. Report each change.

- [ ] **Step 8: Full green**

```bash
make test     # full suite green
make lint      # clean
make docs-lint # clean (config-options.mdx change)
```
Also run the exact CI command: `PYTHONPATH=tests/stubs uv run --extra dev pytest --cov=src/led_ticker --cov-report=term-missing "--ignore-glob=*/gif_plan/*" -q` → exit 0.

- [ ] **Step 9: Sanity**

```bash
# show_* now ride extra for a plugin transition:
PYTHONPATH=tests/stubs uv run python -c "from led_ticker.config import _parse_transition, TransitionConfig as T; c=_parse_transition({'type':'arcade.pokeball','show_pikachu':False}, T()); print('in extra:', c.extra.get('show_pikachu') is False); print('no field:', not hasattr(c,'show_pikachu'))"
# render_hires_frame untouched (Step 3 owns it):
PYTHONPATH=tests/stubs uv run python -c "import inspect,led_ticker.transitions._hires_loader as h; print('render_hires_frame intact:', 'render_hires_frame' in dir(h))"
```
Expected: `in extra: True`, `no field: True`, `render_hires_frame intact: True`.

- [ ] **Step 10: Stage** (`git add -A`; controller commits: `feat: route show_pikachu/show_pokeball to plugin transitions via extra`)

---

### Task 2: Open the Step 1 PR

- [ ] Controller pushes `feat/transition-config-passthrough`; opens a PR to core `main` titled `feat: generic plugin-transition config passthrough for show_pikachu/show_pokeball`. Body: explains the two knobs now ride `TransitionConfig.extra` to plugin transitions (the general "plugin transitions take TOML config via extra" pattern); fixes the latent bug where `show_pikachu=false` on `arcade.pokeball` was silently ignored; NO behavior change for built-in transitions (none consume the knobs after #229); the procedural ball + `render_hires_frame` kwargs are untouched (Step 3). Note this is Step 1 of 3 (Step 2 = arcade self-paints the ball; Step 3 = core render cleanup). Flag the known transient self-hosted-runner `setup-uv` CI stall — re-run `test` if it hangs.
- [ ] Confirm CI green + MERGEABLE. **Do NOT merge** — report + await explicit per-PR consent. (Step 2 needs this on core `main` for the arcade sibling-checkout CI + to receive the knobs.)

---

## Notes for the executor
- This is a SMALL, surgical change — the entire behavior delta is "two keys move from a special-cased field to the generic `extra` dict." Resist scope creep into Steps 2/3.
- The single real gotcha is the docs-drift test: dropping the `TransitionConfig` fields must be matched by removing them from `config-options.mdx` or the drift test fails. Handle in Step 7.
- Do NOT touch `render_hires_frame`, `_paint_procedural_pokeball`, or `test_hires_loader.py`'s render-kwarg tests — those are Step 3.
