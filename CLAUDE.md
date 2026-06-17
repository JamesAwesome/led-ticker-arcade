# CLAUDE.md

Guidance for Claude Code when working in **led-ticker-arcade**, an external plugin for
[led-ticker](https://github.com/JamesAwesome/led-ticker).

`README.md` is the source of truth for the user-facing surface (transition options, install).
This file keeps the **load-bearing invariants** a contributor must respect, plus navigation aids.
When a fact here and the README disagree about *how a feature works*, the README wins; this file
is the source of truth for *how to keep it working*.

## Overview

This plugin contributes, via the `led_ticker.plugins` entry point, sprite-trail transitions:

- Phase 1 (`arcade.pacman`, `arcade.sailor_moon`): no sprite assets, no hires variant.
- Phase 2 (`arcade.nyancat`, `arcade.pokeball`): plugin-bundled hires sprites, automatic
  bigsign scaling via `HiresSpec` + `is_scaled` + `render_hires_frame`.

The entry-point name `arcade` is the plugin namespace, so the config types are `arcade.pacman`,
`arcade.sailor_moon`, etc. (see `register()` in `__init__.py`).

## Commands

led-ticker is **not on PyPI**; it resolves from a sibling checkout via
`[tool.uv.sources] led-ticker = { path = "../led-ticker", editable = true }`. CI checks out
`led-ticker` next to this repo using a read-only deploy key (`LED_TICKER_DEPLOY_KEY`). The
sibling checkout matters at test time too: `pyproject.toml` puts `../led-ticker/tests/stubs`
on the pytest path so the rgbmatrix stub is importable headless.

```bash
uv sync --extra dev          # install deps (needs ../led-ticker checked out)
uv run pytest -q             # full suite (asyncio_mode = "auto")
uv run ruff check src tests  # lint — run before pushing
uv run ruff format src tests # format
uv run pyright src           # type-check
```

Python **3.14+** only.

## Package layout

```
src/led_ticker_arcade/
  __init__.py   # register(api) entry point — the only place names are registered
```

`register()` in `__init__.py` calls `api.transition("name")(Class)` for each transition.

## Load-bearing invariants

Each rule must hold when modifying the named area.

**Import only the public surface** — every `led_ticker` import MUST come from `led_ticker.plugin`,
never `led_ticker.<internal>`. Enforced by `tests/test_import_purity.py`, which AST-walks every
source file (catches `from`-imports *and* `import led_ticker.x` forms, not just a text grep).
Intra-package imports (`from led_ticker_arcade.pacman import …`) are fine. If you need a core
symbol that isn't on `led_ticker.plugin.__all__`, that's a core API change — raise it upstream,
don't reach around the surface.

**Plugin shape** — entry point `arcade = "led_ticker_arcade:register"` (in `pyproject.toml`);
namespace `arcade`; `register(api)` calls `api.transition("pacman")(PacmanTransition)` which
makes the config type `arcade.pacman`.

**Variant convention** — each transition family registers THREE names: `name`, `name_reverse`,
`name_alternating`. All three must be registered in `register()` even if the reverse/alternating
classes delegate to the base.

**Python 3.14 / PEP 649** — no `from __future__ import annotations` anywhere (same rule as core).
Bare `tuple[int, int, int]` annotations are fine.

**Phase note** — the hi-res families (nyancat, pokeball) arrive in Phase 2 using the public
`HiresSpec` + `is_scaled` + `render_hires_frame` pattern with plugin-bundled sprites and a Pillow
dep. Phase 1 (pacman, sailor_moon) is no-hires and has no sprite assets.
