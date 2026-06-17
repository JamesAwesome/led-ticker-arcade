# Arcade Phase 3 — core removal + config migrations — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove the four sprite-trail transition families + the pokeball emoji from led-ticker core (they now ship in the merged led-ticker-arcade plugin), wire the `arcade.*` transition migration hints, sweep the user-facing config/doc slug migrations, and keep the public hi-res infra.

**Architecture:** A single core-removal PR mirroring the merged rss/weather/calendar removals (#226 etc.): delete the transition files + the now-dead `_hires_registry` (`HIRES_REGISTRY`/`SPRITES_DIR`) + sprite files (KEEP `_hires_loader`/`render_hires_frame`/`HiresSpec` — public infra used by baseball+arcade); remove the pokeball emoji; add `_TRANSITION_MIGRATION` entries so bare `transition = "nyancat"` surfaces an actionable hint; reverse-coupling test sweep; catalog/requirements/CLAUDE.md; config + docs slug sweep. The emoji needs no runtime hint — an unregistered `:pokeball:` degrades to literal text via `_parse_segments` (registry-checked).

**Tech Stack:** Python 3.14, pytest (`make test` = `PYTHONPATH=tests/stubs uv run --extra dev pytest`), ruff, docs-lint (prettier + astro via nvm).

**Worktree / branch:** The CONTROLLER creates a fresh worktree off latest `origin/main`: `git -C /Users/james/projects/github/jamesawesome/led-ticker worktree add .claude/worktrees/feat+remove-arcade -b feat/remove-arcade origin/main`. ALL Phase 3 work happens in that worktree (`.claude/worktrees/feat+remove-arcade`). Subagents verify `pwd` + branch (`feat/remove-arcade`, NEVER `main`) before git ops; `git commit` is sandbox-blocked for them → they `git add -A`, the controller commits. NO merge without James's explicit per-PR consent. (This plan doc lives in the led-ticker-arcade repo; the PR lands in led-ticker core.)

**Verified footprint:**
- Nothing outside the 4 transition files imports the transitions `_hires_registry`/`HIRES_REGISTRY`. (`webui/inventory.py` uses `pixel_emoji.HIRES_REGISTRY` — the EMOJI registry, which stays.)
- `_TRANSITION_MIGRATION` is an empty dict in `transitions/__init__.py`; `explain_unknown_transition` consumes it.
- `test_transitions_registry.py:14` asserts `"nyancat" in names` — must drop.
- Tracked configs using the transitions (11): `config.showroom-bigsign.example.toml`, `config.pokeball.toml`, `config.nyancat.toml`, `config.testing.toml`, `config.pacman.toml`, `config.longboi.toml`, `config.small_sign.toml`, `config.moonbunny.production.toml`, `config.alternating.toml`, `config.moonbunny.example.toml`, `config.sailor_moon.toml`. (`config.toml` is gitignored — skip.) `:pokeball:` in `config.hires_emoji_test.example.toml`.
- Docs literals: `docs/site/src/content/docs/transitions/index.mdx`, `reference/config-options.mdx`, `docs/content-source/emoji.md`. Demo TOMLs: `docs/site/demos-long/transitions-{pokeball,sailor_moon,pacman,pokeball_modes,nyancat}.toml`.

---

### Task 1: Remove transitions + hires registry + pokeball emoji; wire migration; sweep coupled tests (ONE green commit)

**Files:**
- Delete: `src/led_ticker/transitions/{pacman,sailor_moon,nyancat,pokeball}.py`, `src/led_ticker/transitions/_hires_registry.py`, `src/led_ticker/transitions/sprites/nyancat.webp`, `src/led_ticker/transitions/sprites/pikachu-run-transparent.gif`
- Modify: `src/led_ticker/transitions/__init__.py` (add `_TRANSITION_MIGRATION` entries), `src/led_ticker/pixel_emoji.py` (remove pokeball emoji)
- Delete: `tests/test_pacman.py`, `tests/test_sailor_moon.py`, `tests/test_nyancat.py`, `tests/test_pokeball.py`
- Modify: `tests/test_hires_loader.py`, `tests/test_transitions_registry.py`, + sweep stragglers
- Create/Modify: a migration test (in `tests/test_transitions.py` or a new `tests/test_transition_migration.py`)

- [ ] **Step 1 (TDD): write the migration test, watch it fail**

Add to `tests/test_transition_migration.py` (new file) — mirrors the widget `test_*_migration` tests but uses the transition path:
```python
"""Bare sprite-trail transition names migrated to the led-ticker-arcade plugin."""

import pytest

from led_ticker.transitions import explain_unknown_transition


@pytest.mark.parametrize(
    "name",
    [
        "pacman",
        "sailor_moon",
        "nyancat",
        "pokeball",
        "nyancat_reverse",
        "pokeball_alternating",
    ],
)
def test_bare_arcade_transition_migrates_to_plugin(name):
    message, fix = explain_unknown_transition(name)
    assert "led-ticker-arcade" in message
    assert f"arcade.{name}" in fix


def test_unrelated_unknown_transition_has_no_arcade_hint():
    message, fix = explain_unknown_transition("definitely_not_a_transition")
    assert "led-ticker-arcade" not in message
```
Run: `PYTHONPATH=tests/stubs uv run --extra dev pytest tests/test_transition_migration.py -q` → FAIL (entries not added yet; while the 4 transitions still exist they're REGISTERED, so `explain_unknown_transition` isn't even reached — the test fails until BOTH the files are removed AND the entries added; that's fine, this is the red state).

- [ ] **Step 2: Add the 12 `_TRANSITION_MIGRATION` entries**

In `src/led_ticker/transitions/__init__.py`, replace `_TRANSITION_MIGRATION: dict[str, tuple[str, str]] = {}` with a populated dict built for the four families × three variants:
```python
def _arcade_migration(name: str) -> tuple[str, str]:
    ns = f"arcade.{name}"
    return (
        f"Transition {name!r} was extracted from led-ticker core; it now ships "
        f"in the led-ticker-arcade plugin as {ns!r}.",
        "Install led-ticker-arcade (add it to config/requirements-plugins.txt) "
        f"and use transition = {ns!r}.",
    )


_ARCADE_TRANSITIONS = [
    f"{family}{suffix}"
    for family in ("pacman", "sailor_moon", "nyancat", "pokeball")
    for suffix in ("", "_reverse", "_alternating")
]
_TRANSITION_MIGRATION: dict[str, tuple[str, str]] = {
    name: _arcade_migration(name) for name in _ARCADE_TRANSITIONS
}
```
(Keep `_TRANSITION_MIGRATION`'s name/type — `explain_unknown_transition` reads `_TRANSITION_MIGRATION.get(name)`.)

- [ ] **Step 3: Delete the transition files + the hires registry + sprites**
```bash
cd .claude/worktrees/feat+remove-arcade
git rm src/led_ticker/transitions/pacman.py src/led_ticker/transitions/sailor_moon.py \
       src/led_ticker/transitions/nyancat.py src/led_ticker/transitions/pokeball.py
git rm src/led_ticker/transitions/_hires_registry.py
git rm src/led_ticker/transitions/sprites/nyancat.webp src/led_ticker/transitions/sprites/pikachu-run-transparent.gif
```
KEEP `transitions/_hires_loader.py`. Then grep to confirm nothing else imports the deleted registry:
```bash
grep -rn "_hires_registry\|from led_ticker.transitions._hires_registry import\|transitions import HIRES_REGISTRY" src/ tests/
```
Expected: only references inside `_hires_loader.py` COMMENTS (not imports). If `_hires_loader.py` *imports* `HIRES_REGISTRY` or `SPRITES_DIR`, reconcile (it should not — it takes the spec as a parameter). If any other src module imports the transitions `HIRES_REGISTRY`, STOP and report.

- [ ] **Step 4: Run the migration test → PASS**
```bash
PYTHONPATH=tests/stubs uv run --extra dev pytest tests/test_transition_migration.py -q
```
Expected: PASS (the 4 families are no longer registered → `explain_unknown_transition` reaches the migration dict).

- [ ] **Step 5: Remove the pokeball emoji from `pixel_emoji.py`**

In `src/led_ticker/pixel_emoji.py`, remove: the lowres `POKEBALL` constant, the `_PB_R`/`_PB_W`/`_PB_K` colors, `_generate_pokeball_hires`, `POKEBALL_HIRES`, and both registry entries (`EMOJI_REGISTRY["pokeball"] = POKEBALL` / the materialization entry, and the `pixel_emoji` `HIRES_REGISTRY["pokeball"] = POKEBALL_HIRES`). **NB:** this `HIRES_REGISTRY` is the EMOJI registry in `pixel_emoji.py` — distinct from (and unrelated to) the transitions `_hires_registry.py` deleted in Step 3; do not confuse them. Leave all OTHER emoji (`:sun:`, `:cloud:`, etc.) intact.

- [ ] **Step 6: Delete the pokeball emoji previews**
```bash
git rm docs/site/public/emoji/pokeball-low.png docs/site/public/emoji/pokeball-hi.png 2>/dev/null || true
```
(Adjust the path to wherever `make render-emoji-previews` writes them — grep for `pokeball-low`/`pokeball-hi`. If a preview manifest/index lists pokeball, drop that entry.)

- [ ] **Step 7: Reverse-coupling test sweep**
- `git rm tests/test_pacman.py tests/test_sailor_moon.py tests/test_nyancat.py tests/test_pokeball.py` (ported to the plugin).
- `tests/test_hires_loader.py`: drop the cases that assert the built-in nyancat/pokeball specs via `HIRES_REGISTRY` / `_hires_registry` (e.g. `test_sprite_paths_are_absolute_and_exist`, registry-keyed cases). KEEP the generic loader/render tests that build a `HiresSpec` from a `tmp_path` sprite (e.g. `_make_tiny_sprite`) — they exercise the retained public infra. Remove any `from led_ticker.transitions._hires_registry import ...`.
- `tests/test_transitions_registry.py:14`: remove `"nyancat"` from the expected-names tuple (→ `("cut", "wipe_left", "push_right", "dissolve")`). If there's a count/exact-set assertion elsewhere, drop the 4 families.
- `tests/test_pixel_emoji.py` (+ any emoji test): remove pokeball-emoji cases (e.g. `test_partly_cloudy_in_both_registries`-style cases referencing pokeball; the `baseline_y - 8` tripwire file-list if it lists a removed file). KEEP the generic emoji tests.
- Grep stragglers and fix by principle (transition/emoji-specific → delete; generic/retained-infra → keep):
  ```bash
  grep -rn "pacman\|sailor_moon\|nyancat\|pokeball\|_hires_registry" tests/ src/led_ticker/ | grep -v "_TRANSITION_MIGRATION\|_arcade_migration\|_ARCADE_TRANSITIONS"
  ```
  Likely also: `tests/test_config.py`, `tests/test_app.py`, `tests/test_docs_config_options_drift.py`. `tests/test_plugin_hint.py` should STAY green (it asserts bare `nyancat` is NOT a plugin reference — still true; `plugin_hint` is the generic namespaced helper, unaffected by the migration dict).

- [ ] **Step 8: Full suite green**
```bash
make test          # full suite green
make lint          # clean
```
Also run the exact CI command: `PYTHONPATH=tests/stubs uv run --extra dev pytest --cov=src/led_ticker --cov-report=term-missing "--ignore-glob=*/gif_plan/*" -q` → exit 0. If anything still references a removed transition/emoji, fix by principle. If you hit a PRODUCTION (non-test) dependency you can't resolve, STOP and report (BLOCKED).

- [ ] **Step 9: Sanity checks**
```bash
# bare transition surfaces the arcade hint
PYTHONPATH=tests/stubs uv run python -c "from led_ticker.transitions import explain_unknown_transition as e; m,f=e('nyancat'); print('arcade' in m, 'arcade.nyancat' in f)"
# :pokeball: degrades to literal text (no KeyError); core emoji still resolve
PYTHONPATH=tests/stubs uv run python -c "import led_ticker.pixel_emoji as pe; r=pe._get_registry(); print('pokeball gone:', 'pokeball' not in r, '| sun kept:', 'sun' in r); print(pe._parse_segments('hi :pokeball: x'))"
```
Expected: `True True`; `pokeball gone: True | sun kept: True`; the `:pokeball:` segment classified as `("text", ":pokeball:")`.

- [ ] **Step 10: Stage** (`git add -A`; controller commits: `feat: remove sprite-trail transitions + pokeball emoji from core (extracted to led-ticker-arcade)`)

---

### Task 2: Catalog + requirements + CLAUDE.md

**Files:** `src/led_ticker/plugins_catalog.json`, `config/requirements-plugins.example.txt`, `CLAUDE.md`

- [ ] **Step 1: Catalog entry** — add to `plugins_catalog.json` (mirror the existing `feeds`/`calendar` entries):
```json
{
  "name": "arcade",
  "namespace": "arcade",
  "summary": "Video-game & anime sprite-trail transitions (pacman, sailor_moon, nyancat, pokeball; each + _reverse/_alternating) and the :arcade.pokeball: emoji.",
  "homepage": "https://github.com/JamesAwesome/led-ticker-arcade",
  "provides": [
    "arcade.pacman", "arcade.pacman_reverse", "arcade.pacman_alternating",
    "arcade.sailor_moon", "arcade.sailor_moon_reverse", "arcade.sailor_moon_alternating",
    "arcade.nyancat", "arcade.nyancat_reverse", "arcade.nyancat_alternating",
    "arcade.pokeball", "arcade.pokeball_reverse", "arcade.pokeball_alternating"
  ],
  "sources": [
    { "type": "git", "url": "https://github.com/JamesAwesome/led-ticker-arcade", "ref": "main" }
  ]
}
```
(Match the array/whitespace style of the file; validate JSON.)

- [ ] **Step 2: requirements example** — add to `config/requirements-plugins.example.txt`:
```
# Video-game & anime sprite-trail transitions (transition = "arcade.nyancat" etc.)
# + the :arcade.pokeball: emoji:
git+https://github.com/JamesAwesome/led-ticker-arcade.git@main
```

- [ ] **Step 3: CLAUDE.md** — add `led-ticker-arcade` to the plugin ecosystem list; update the **Transition System** + **Hi-res transitions** invariant sections: the `nyancat`/`pokeball`/`pacman`/`sailor_moon` families now ship in led-ticker-arcade; core RETAINS the public hi-res infra (`render_hires_frame` / `HiresSpec` / `_hires_loader`) consumed by baseball + arcade; the built-in `HIRES_REGISTRY` dispatch + `_hires_registry.py` are removed. Update any "Sprite-trail" transition catalogue line that listed the four as core.

- [ ] **Step 4: Verify + stage**
```bash
PYTHONPATH=tests/stubs uv run --extra dev pytest tests/test_plugin_requirements.py tests/test_plugins/test_catalog.py tests/test_plugins/test_plugin_cli.py -q   # green
```
(`git add -A`; controller commits: `feat: catalog led-ticker-arcade; CLAUDE.md ecosystem update`)

---

### Task 3: Config migrations + docs sweep

**Files:** the 11 tracked configs + `config.hires_emoji_test.example.toml`; `docs/site/src/content/docs/transitions/index.mdx`, `reference/config-options.mdx`, `docs/content-source/emoji.md`, `assets/emoji.mdx`; `docs/site/demos-long/transitions-{pokeball,sailor_moon,pacman,pokeball_modes,nyancat}.toml`

- [ ] **Step 1: Sweep the tracked example/dev configs** — in each of these (TRACKED only; `config/config.toml` is gitignored — skip it), rewrite `transition = "<family>"` / `"<family>_reverse"` / `"<family>_alternating"` → `arcade.<...>`:
  `config.showroom-bigsign.example.toml`, `config.pokeball.toml`, `config.nyancat.toml`, `config.testing.toml`, `config.pacman.toml`, `config.longboi.toml`, `config.small_sign.toml`, `config.moonbunny.production.toml`, `config.alternating.toml`, `config.moonbunny.example.toml`, `config.sailor_moon.toml`.
  Use a careful sed per file or edit each; afterward `grep -rn 'transition = "\(pacman\|sailor_moon\|nyancat\|pokeball\)' config/` must show ZERO (excluding the gitignored config.toml). Also handle any `entry_transition`/`widget_transition`/`between_sections`/`default` keys set to a bare family name.

- [ ] **Step 2: Emoji config** — in `config.hires_emoji_test.example.toml`, `:pokeball:` → `:arcade.pokeball:`.

- [ ] **Step 3: Remove the demo TOMLs from the render pipeline**
```bash
git rm docs/site/demos-long/transitions-pokeball.toml docs/site/demos-long/transitions-sailor_moon.toml \
       docs/site/demos-long/transitions-pacman.toml docs/site/demos-long/transitions-pokeball_modes.toml \
       docs/site/demos-long/transitions-nyancat.toml
```
KEEP the committed gifs in `docs/site/public/demos-long/` (they render in the docs). If a docs page `<DemoGif>` references those gifs, leave the gif refs.

- [ ] **Step 4: Docs reframe** — in `transitions/index.mdx`: note the sprite-trail families (pacman/sailor_moon/nyancat/pokeball) now ship in the **led-ticker-arcade** plugin (referenced as `transition = "arcade.<name>"`), mirroring how the docs handle other plugin transitions; sweep copy-pasteable `transition = "<family>"` literals → `arcade.<...>`. In `reference/config-options.mdx`: same literal sweep. In the emoji catalog (`content-source/emoji.md` + `assets/emoji.mdx`): change `:pokeball:` → `:arcade.pokeball:` and note it's provided by led-ticker-arcade (mirror how `:baseball.ball:` is presented).

- [ ] **Step 5: Regenerate emoji previews without pokeball** (if the toolchain is available)
```bash
make render-emoji-previews   # regenerates previews; pokeball no longer in the registry so its PNGs won't regenerate
```
(If this needs hardware/extra setup and isn't runnable here, ensure the pokeball PNGs were removed in Task 1 Step 6 and note the previews should be regenerated at deploy; don't block on it.)

- [ ] **Step 6: Verify + stage**
```bash
PYTHONPATH=tests/stubs uv run --extra dev pytest tests/test_docs_config_options_drift.py tests/ -k "docs" -q   # green
make docs-lint   # clean (source nvm if pnpm/node not on PATH)
grep -rn 'transition = "\(pacman\|sailor_moon\|nyancat\|pokeball\)"' config/ docs/site/src   # ZERO (excl. gitignored config.toml)
```
(`git add -A`; controller commits: `docs: reframe sprite-trail transitions + pokeball emoji as led-ticker-arcade; sweep config/doc slugs`)

---

### Task 4: Full verify + open the core-removal PR

- [ ] **Step 1: Full local verification**
```bash
make test     # green
make lint      # clean
make docs-lint # clean
```
Re-run the Task 1 Step 9 sanity checks (migration hint fires; `:pokeball:` literal; `:sun:`/`:cloud:` kept). Confirm `render_hires_frame` / `HiresSpec` still import from `led_ticker.plugin` (baseball + arcade depend on them): `PYTHONPATH=tests/stubs uv run python -c "from led_ticker.plugin import render_hires_frame, HiresSpec; print('hires infra retained')"`.

- [ ] **Step 2: Controller opens the PR** — push `feat/remove-arcade`; open a PR to core `main` titled `feat: remove sprite-trail transitions + pokeball emoji from core (extracted to led-ticker-arcade)`. Body: the removal (4 families + emoji + dead `_hires_registry`/sprites; KEEP the public hi-res infra), the `_TRANSITION_MIGRATION` hints, the reverse-coupling sweep, catalog/requirements/CLAUDE.md, and the user-facing config/doc migrations (`arcade.*` + `:arcade.pokeball:`). Note this completes the 3-phase arcade migration (Phases 1+2 merged in the plugin). Flag the known transient self-hosted-runner uv-cache/`setup-uv` flake — re-run `test` if hit.

- [ ] **Step 3: Report, do NOT merge** — confirm all CI checks green + MERGEABLE; await explicit per-PR consent.

---

## Notes for the executor
- One green commit for Task 1 — the removal, migration, and sweep are interdependent (mirrors the rss/weather B1 pattern).
- The two `HIRES_REGISTRY` symbols are DISTINCT: `transitions/_hires_registry.py` (deleted) vs `pixel_emoji.py`'s emoji registry (the pokeball ENTRY is removed, the registry itself stays). Don't conflate them.
- Report every reverse-coupling adaptation (dropped test, edited registry expectation) — same discipline as the rss/weather removals.
- The config sweep is deliberate this phase (per James) — rss/weather left such literals stale; here we fix them. Skip only the gitignored `config/config.toml`.
