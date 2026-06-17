# led-ticker-arcade Phase 1 — Scaffold + no-hires transitions — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Scaffold the `led-ticker-arcade` plugin and ship the two no-hires sprite-trail transitions (`arcade.pacman`, `arcade.sailor_moon`, each with `_reverse` / `_alternating`).

**Architecture:** Mirror `led-ticker-feeds`' scaffold (pyproject entry-point + sibling-checkout CI + import-purity tripwire). Port core's `transitions/pacman.py` and `transitions/sailor_moon.py` near-verbatim — drop the `@register_transition` decorators, repoint imports to `led_ticker.plugin`, and register all six names through a `register(api)` calling `api.transition(name)` (the baseball precedent). No hi-res, no sprite assets, **no Pillow** this phase.

**Tech Stack:** Python 3.14, uv, hatchling, pytest (+cov), ruff, pyright. rgbmatrix stub on the pytest path via `pythonpath = ["../led-ticker/tests/stubs"]`. led-ticker resolves from the sibling editable checkout.

**Repo / branch:** `/Users/james/projects/github/jamesawesome/led-ticker-arcade`, branch `feat/scaffold-arcade` (already created; the spec lives at `docs/superpowers/specs/2026-06-17-arcade-transition-migration-design.md`). Tests run with `uv run pytest`. `git commit` is sandbox-blocked inside subagents — stage with `git add -A` and let the controller commit. NEVER touch `main`. NO merge without James's explicit per-PR consent.

**Out of scope (later phases):** nyancat/pokeball + hi-res + sprites + Pillow (Phase 2, own brainstorm); core removal + migration + docs (Phase 3).

---

### Task 1: Scaffold the plugin repo

**Files (all Create):** `pyproject.toml`, `.pre-commit-config.yaml`, `.gitignore`, `.github/workflows/ci.yml`, `.github/dependabot.yml`, `src/led_ticker_arcade/__init__.py`, `README.md`, `CLAUDE.md`.

- [ ] **Step 1: Create `pyproject.toml`**

```toml
[project]
name = "led-ticker-arcade"
version = "0.1.0"
description = "Video-game & anime sprite-trail transitions for led-ticker (arcade.*)."
readme = "README.md"
requires-python = ">=3.14"
authors = [{ name = "James Awesome", email = "james@morelli.nyc" }]
dependencies = [
    "led-ticker",
]

# The entry-point NAME ("arcade") becomes the plugin namespace, so a transition
# is referenced in TOML as `transition = "arcade.pacman"`.
[project.entry-points."led_ticker.plugins"]
arcade = "led_ticker_arcade:register"

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "pytest-cov>=5.0",
    "pre-commit>=4.0",
    "ruff>=0.4",
    "pyright>=1.1",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/led_ticker_arcade"]

[tool.uv.sources]
led-ticker = { path = "../led-ticker", editable = true }

[tool.pytest.ini_options]
asyncio_mode = "auto"
pythonpath = ["../led-ticker/tests/stubs"]

[tool.ruff]
target-version = "py314"
src = ["src"]

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.pyright]
pythonPlatform = "All"
pythonVersion = "3.14"
extraPaths = ["../led-ticker/tests/stubs"]

[tool.coverage.report]
fail_under = 90
```

- [ ] **Step 2: Create `.pre-commit-config.yaml`** (ruff pinned to the py314-safe version feeds uses)

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.15.7
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: local
    hooks:
      - id: pyright
        name: pyright
        entry: uv run pyright src
        language: system
        pass_filenames: false
        always_run: true
        stages: [pre-push]
```

- [ ] **Step 3: Create `.gitignore`**

```
.venv/
__pycache__/
*.py[cod]
*.egg-info/
dist/
build/
.pytest_cache/
.ruff_cache/
.env

# Coverage artifacts
.coverage
.coverage.*
```

- [ ] **Step 4: Create `.github/workflows/ci.yml`** (feeds' workflow with paths swapped `led-ticker-feeds` → `led-ticker-arcade`)

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout led-ticker-arcade
        uses: actions/checkout@v6.0.3
        with:
          path: led-ticker-arcade
      - name: Checkout led-ticker (sibling dependency)
        uses: actions/checkout@v6.0.3
        with:
          repository: JamesAwesome/led-ticker
          path: led-ticker
          ssh-key: ${{ secrets.LED_TICKER_DEPLOY_KEY }}
      - name: Install uv
        uses: astral-sh/setup-uv@v8.2.0
        with:
          python-version: "3.14"
      - name: Sync
        working-directory: led-ticker-arcade
        run: uv sync --extra dev
      - name: Ruff check
        working-directory: led-ticker-arcade
        run: uv run ruff check src tests
      - name: Ruff format check
        working-directory: led-ticker-arcade
        run: uv run ruff format --check src tests

  typecheck:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout led-ticker-arcade
        uses: actions/checkout@v6.0.3
        with:
          path: led-ticker-arcade
      - name: Checkout led-ticker (sibling dependency)
        uses: actions/checkout@v6.0.3
        with:
          repository: JamesAwesome/led-ticker
          path: led-ticker
          ssh-key: ${{ secrets.LED_TICKER_DEPLOY_KEY }}
      - name: Install uv
        uses: astral-sh/setup-uv@v8.2.0
        with:
          python-version: "3.14"
      - name: Sync
        working-directory: led-ticker-arcade
        run: uv sync --extra dev
      - name: Pyright
        working-directory: led-ticker-arcade
        run: uv run pyright src

  test:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout led-ticker-arcade
        uses: actions/checkout@v6.0.3
        with:
          path: led-ticker-arcade
      - name: Checkout led-ticker (sibling dependency)
        uses: actions/checkout@v6.0.3
        with:
          repository: JamesAwesome/led-ticker
          path: led-ticker
          ssh-key: ${{ secrets.LED_TICKER_DEPLOY_KEY }}
      - name: Install uv
        uses: astral-sh/setup-uv@v8.2.0
        with:
          python-version: "3.14"
      - name: Sync
        working-directory: led-ticker-arcade
        run: uv sync --extra dev
      - name: Test
        working-directory: led-ticker-arcade
        run: uv run pytest --cov=src --cov-report=term-missing

  ci-passed:
    needs: [lint, typecheck, test]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - name: Verify all required jobs passed
        run: |
          for r in "${{ needs.lint.result }}" "${{ needs.typecheck.result }}" "${{ needs.test.result }}"; do
            if [ "$r" != "success" ]; then echo "a required job did not succeed: $r"; exit 1; fi
          done
          echo "all required jobs passed"
```

- [ ] **Step 5: Create `.github/dependabot.yml`**

```yaml
# Dependabot — automated dependency-update PRs for this led-ticker plugin.
# GitHub Actions + Python deps (uv-managed pyproject under the `pip` umbrella).
# Weekly; dev tooling grouped to keep PR noise low. led-ticker is a sibling
# path/git dependency (not on PyPI), so Dependabot skips it.

version: 2

updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
    groups:
      actions:
        patterns: ["*"]

  - package-ecosystem: pip
    directory: /
    schedule:
      interval: weekly
    groups:
      dev-tools:
        patterns:
          - "ruff"
          - "pytest*"
```

- [ ] **Step 6: Create `src/led_ticker_arcade/__init__.py`** (register stub — transitions added in Tasks 2-3)

```python
"""led-ticker-arcade: video-game & anime sprite-trail transitions contributed
via the ``led_ticker.plugins`` entry point.

The entry-point name ``arcade`` is the plugin namespace, so transitions are
referenced as ``transition = "arcade.pacman"`` etc. in config.toml.
"""


def register(api):
    pass
```

- [ ] **Step 7: Create a minimal `README.md` and `CLAUDE.md`**

`README.md`: title + one-paragraph intro (sprite-trail transitions for led-ticker; this phase ships `arcade.pacman` and `arcade.sailor_moon`; nyancat/pokeball hi-res coming next), an install snippet (`git+https://github.com/JamesAwesome/led-ticker-arcade.git@main` in `config/requirements-plugins.txt`), and a transitions table (the 6 names with `_reverse`/`_alternating`). Keep it short; expand in later phases.

`CLAUDE.md`: contributor invariants — (a) **import only the public surface**: every `led_ticker` import MUST be from `led_ticker.plugin`, enforced by `tests/test_import_purity.py`; (b) **plugin shape**: entry point `arcade = "led_ticker_arcade:register"`, namespace `arcade`, `register(api)` calls `api.transition("name")(Class)` → config type `arcade.name`; (c) **variant convention**: each family registers three names — `name`, `name_reverse`, `name_alternating`; (d) **Python 3.14 / PEP 649**: no `from __future__ import annotations`; (e) a forward note that the hi-res families (nyancat, pokeball) arrive in Phase 2 using the public `HiresSpec` + `is_scaled` + `render_hires_frame` pattern with plugin-bundled sprites.

- [ ] **Step 8: Verify the scaffold installs + the entry point is discoverable**

```bash
cd /Users/james/projects/github/jamesawesome/led-ticker-arcade
uv sync --extra dev
uv run python -c "import led_ticker_arcade; from unittest import mock; api=mock.Mock(); led_ticker_arcade.register(api); print('register OK, calls:', api.transition.call_args_list)"
```
Expected: sync succeeds; prints `register OK, calls: []` (no transitions yet).

- [ ] **Step 9: Stage** (`git add -A`; controller commits: `feat: scaffold led-ticker-arcade plugin`)

---

### Task 2: Port the pacman transition

**Files:**
- Create: `src/led_ticker_arcade/pacman.py`
- Modify: `src/led_ticker_arcade/__init__.py`
- Create: `tests/test_pacman.py`

Source to copy: `/Users/james/projects/github/jamesawesome/led-ticker/src/led_ticker/transitions/pacman.py` (377 lines). Exported classes: `Pacman`, `PacmanReverse`, `PacmanAlternating` (plus the procedural helpers `draw_pacman_frame`, `draw_pacman_frame_rtl`, sprite builders).

- [ ] **Step 1: Create `src/led_ticker_arcade/pacman.py`** — copy core's file VERBATIM except:
  - Replace the import block (core lines 5-6):
    ```python
    from led_ticker._types import Canvas, PixelData
    from led_ticker.transitions import Transition, register_transition
    ```
    with:
    ```python
    from led_ticker.plugin import Canvas, PixelData, Transition
    ```
    (`Canvas`, `PixelData`, `Transition` are all on `led_ticker.plugin.__all__`; `register_transition` is dropped — registration moves to `register()`.)
  - Delete the three decorator lines `@register_transition("pacman")`, `@register_transition("pacman_reverse")`, `@register_transition("pacman_alternating")` (immediately above the `Pacman` / `PacmanReverse` / `PacmanAlternating` class definitions). Leave the classes and all helper functions byte-for-byte unchanged.

- [ ] **Step 2: Register the three names in `__init__.py`**

```python
"""led-ticker-arcade: video-game & anime sprite-trail transitions contributed
via the ``led_ticker.plugins`` entry point.

The entry-point name ``arcade`` is the plugin namespace, so transitions are
referenced as ``transition = "arcade.pacman"`` etc. in config.toml.
"""

from led_ticker_arcade.pacman import Pacman, PacmanAlternating, PacmanReverse


def register(api):
    api.transition("pacman")(Pacman)
    api.transition("pacman_reverse")(PacmanReverse)
    api.transition("pacman_alternating")(PacmanAlternating)
```

- [ ] **Step 3: Port `tests/test_pacman.py`** — copy core's `tests/test_pacman.py` (306 lines) and repoint ONLY the transition-class import:
  - `from led_ticker.transitions.pacman import (...)` → `from led_ticker_arcade.pacman import (...)`.
  - LEAVE `from rgbmatrix import _StubCanvas` and any `from led_ticker.transitions import (...)` (core test helpers like `run_transition` / `get_transition_class`) unchanged — these are core internals usable from tests and not subject to import-purity.
  - If a test asserts the bare name is in the core registry (e.g. `get_transition_class("pacman")` or `"pacman" in list_transitions()`), that no longer holds for the plugin — DROP or adapt that specific assertion (the plugin registers `arcade.pacman` via the loader, covered by `test_smoke` in Task 4). Report any such adaptation. The behavioral tests (sprite bounds, blackout zones, `frame_at` via the `make_widget` fixture) carry over unchanged.

- [ ] **Step 4: Run pacman tests**

```bash
uv run pytest tests/test_pacman.py -q
```
Expected: PASS. (The `make_widget` fixture is provided by `tests/conftest.py` — created in Task 4. If running Task 2 in isolation before conftest exists, the `frame_at` tests error on the missing fixture; that's fine — they pass once Task 4 lands. Run the full suite green at Task 4.)

- [ ] **Step 5: Stage** (`git add -A`; controller commits: `feat: add arcade.pacman transition (ported from core)`)

---

### Task 3: Port the sailor_moon transition

**Files:**
- Create: `src/led_ticker_arcade/sailor_moon.py`
- Modify: `src/led_ticker_arcade/__init__.py`
- Create: `tests/test_sailor_moon.py`

Source: `/Users/james/projects/github/jamesawesome/led-ticker/src/led_ticker/transitions/sailor_moon.py` (254 lines). Exported classes: `SailorMoon`, `SailorMoonReverse`, `SailorMoonAlternating` (plus `draw_sailor_moon_frame`, `draw_sailor_moon_frame_rtl`, `_sparkle_hash`).

- [ ] **Step 1: Create `src/led_ticker_arcade/sailor_moon.py`** — copy core's file VERBATIM except:
  - Replace the import block (core lines 5-6):
    ```python
    from led_ticker._types import Canvas, PixelData
    from led_ticker.transitions import Transition, register_transition
    ```
    with:
    ```python
    from led_ticker.plugin import Canvas, PixelData, Transition
    ```
    Keep `from typing import Any, ClassVar` (core line 3) as-is.
  - Delete the three `@register_transition("sailor_moon")` / `("sailor_moon_reverse")` / `("sailor_moon_alternating")` decorator lines. Leave classes + helpers unchanged.

- [ ] **Step 2: Add sailor_moon to `register()` in `__init__.py`**

```python
from led_ticker_arcade.pacman import Pacman, PacmanAlternating, PacmanReverse
from led_ticker_arcade.sailor_moon import (
    SailorMoon,
    SailorMoonAlternating,
    SailorMoonReverse,
)


def register(api):
    api.transition("pacman")(Pacman)
    api.transition("pacman_reverse")(PacmanReverse)
    api.transition("pacman_alternating")(PacmanAlternating)
    api.transition("sailor_moon")(SailorMoon)
    api.transition("sailor_moon_reverse")(SailorMoonReverse)
    api.transition("sailor_moon_alternating")(SailorMoonAlternating)
```

- [ ] **Step 3: Port `tests/test_sailor_moon.py`** — copy core's file (292 lines), repoint `from led_ticker.transitions.sailor_moon import (...)` → `from led_ticker_arcade.sailor_moon import (...)`; leave `_StubCanvas` + `from led_ticker.transitions import (...)` helpers; drop/adapt any bare-registry-name assertion (same rule as Task 2 Step 3).

- [ ] **Step 4: Run** `uv run pytest tests/test_sailor_moon.py -q` (same conftest caveat as Task 2 Step 4).

- [ ] **Step 5: Stage** (`git add -A`; controller commits: `feat: add arcade.sailor_moon transition (ported from core)`)

---

### Task 4: Test scaffolding — conftest, import-purity, smoke; full verify

**Files:**
- Create: `tests/conftest.py`
- Create: `tests/test_import_purity.py`
- Create: `tests/test_smoke.py`

- [ ] **Step 1: Create `tests/conftest.py`** (provides the `make_widget` mock factory the `frame_at` transition tests use; copied from led-ticker-feeds' conftest)

```python
"""Shared test fixtures for the led-ticker-arcade test suite.

The rgbmatrix stub is on the pytest path via ``pythonpath`` in
``pyproject.toml`` (``../led-ticker/tests/stubs``).
"""

import unittest.mock as mock

import pytest


@pytest.fixture
def canvas():
    """Mock LED canvas with standard width and height."""
    c = mock.Mock()
    c.width = 160
    c.height = 16
    return c


@pytest.fixture
def make_widget():
    """Factory for mock widgets with a configurable draw width."""

    def _factory(content_width=40):
        widget = mock.Mock()
        widget.hold_time = 0.0
        widget.draw.side_effect = lambda c, cursor_pos=0, **kw: (
            c,
            cursor_pos + content_width,
        )
        return widget

    return _factory
```
(If the ported pacman/sailor_moon tests reference a differently-shaped `make_widget` — e.g. they call `widget.draw` and assert on the returned canvas — adjust this factory to match what the core tests' fixture did. Check core's `tests/conftest.py` `make_widget` and copy its exact behavior if it differs from the above.)

- [ ] **Step 2: Create `tests/test_import_purity.py`** (AST tripwire — public-surface-only imports)

```python
import ast
import pathlib

SRC = pathlib.Path(__file__).resolve().parents[1] / "src" / "led_ticker_arcade"


def _led_ticker_imports(path):
    tree = ast.parse(path.read_text(), filename=str(path))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] == "led_ticker":
                names.append(node.module)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == "led_ticker":
                    names.append(alias.name)
    return names


def test_plugin_imports_only_public_surface():
    offenders = {}
    for py in SRC.rglob("*.py"):
        bad = [m for m in _led_ticker_imports(py) if m != "led_ticker.plugin"]
        if bad:
            offenders[py.name] = bad
    assert not offenders, (
        f"modules import led_ticker internals instead of led_ticker.plugin: {offenders}"
    )
```

- [ ] **Step 3: Create `tests/test_smoke.py`** (loads the plugin through the real loader; asserts both transitions register under the `arcade` namespace and resolve via the transition registry)

```python
from led_ticker import _plugin_loader as L


def test_entry_point_registers_arcade_namespace():
    L.reset_plugins()
    try:
        result = L.load_plugins(None, entry_points_enabled=True)
        loaded = {info.namespace for info in result.loaded}
        assert "arcade" in loaded, f"arcade plugin not discovered: {result}"

        from led_ticker.transitions import get_transition_class

        for name in (
            "arcade.pacman",
            "arcade.pacman_reverse",
            "arcade.pacman_alternating",
            "arcade.sailor_moon",
            "arcade.sailor_moon_reverse",
            "arcade.sailor_moon_alternating",
        ):
            assert get_transition_class(name) is not None
    finally:
        L.reset_plugins()
```
(Verify `get_transition_class` is the correct resolver — it's defined in `led_ticker/transitions/__init__.py`. If the plugin loader merges plugin transitions into a different lookup, use whatever the merged registry exposes; the goal is to prove `arcade.*` names resolve post-load.)

- [ ] **Step 4: Run the full suite + lint + types**

```bash
uv run pytest --cov=src --cov-report=term-missing -q   # all green, coverage >= 90
uv run ruff check src tests                              # clean
uv run ruff format --check src tests                     # clean (run `uv run ruff format src tests` if not)
uv run pyright src                                       # 0 errors
```
Expected: all green; `test_smoke` confirms the six `arcade.*` names resolve; `test_import_purity` confirms `pacman.py` / `sailor_moon.py` import only from `led_ticker.plugin`; coverage ≥ 90%.

- [ ] **Step 5: Stage** (`git add -A`; controller commits: `test: import-purity + smoke + conftest for arcade Phase 1`)

---

### Task 5: Open the Phase 1 PR

- [ ] Controller pushes `feat/scaffold-arcade` and opens a PR to `main` titled `feat: scaffold led-ticker-arcade + pacman/sailor_moon transitions`. Body: summarizes the scaffold (entry-point `arcade`, sibling-checkout CI) + the two no-hires ports (6 registered `arcade.*` names) + notes hi-res nyancat/pokeball come in Phase 2 and core removal in Phase 3. Flag the known transient uv-cache CI flake on the self-hosted runner (re-run `test` if hit — though arcade CI uses GitHub-hosted `ubuntu-latest`, so likely N/A).
- [ ] Confirm CI green (lint + typecheck + test + ci-passed) and MERGEABLE. **Do NOT merge** — report and await explicit per-PR consent.

---

## Notes for the executor
- The transition ports are **near-verbatim copies** — resist "improving" the sprite/draw logic; byte-for-byte fidelity keeps the visual output identical and the ported tests valid.
- The only intended code changes are: the import line, the removed decorators, and the `register()` wiring.
- Any test adaptation (a dropped bare-registry assertion, a `make_widget` shape tweak) is expected and should be reported, not hidden — same discipline as the rss/weather test ports.
