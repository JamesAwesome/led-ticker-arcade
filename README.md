# led-ticker-arcade

Video-game and anime sprite-trail transitions for [led-ticker](https://github.com/JamesAwesome/led-ticker). Phase 1 ships `arcade.pacman` and `arcade.sailor_moon`, each with `_reverse` and `_alternating` variants. The hi-res nyancat and pokeball families are coming in Phase 2 with plugin-bundled sprites and automatic bigsign scaling.

## Prerequisites

A working [led-ticker](https://github.com/JamesAwesome/led-ticker) install.

## Install

This plugin auto-registers via the `led_ticker.plugins` entry point — once the package is installed, no `[plugins]` config change is needed.

**Into a containerized led-ticker (recommended):** add the plugin to `config/requirements-plugins.txt` and rebuild:

```text
git+https://github.com/JamesAwesome/led-ticker-arcade.git@main
```

```bash
docker compose up -d --build
```

For production use, pin to a tag or SHA rather than `@main`:

```text
git+https://github.com/JamesAwesome/led-ticker-arcade.git@v0.1.0
```

**Standalone (a venv that already has led-ticker):**

```bash
pip install "git+https://github.com/JamesAwesome/led-ticker-arcade.git@main"
```

led-ticker isn't on PyPI, so this path only works where led-ticker is already installed. See the led-ticker [Plugins docs](https://docs.ledticker.dev/plugins/) for the constraint-based install the Docker image uses.

## What it provides

Six transitions in Phase 1:

| Transition | Description |
|---|---|
| `arcade.pacman` | Pac-Man chomps left-to-right across the panel, eating the outgoing widget as the incoming slides in. |
| `arcade.pacman_reverse` | Same as `arcade.pacman` but travelling right-to-left. |
| `arcade.pacman_alternating` | Alternates direction on successive transitions. |
| `arcade.sailor_moon` | Sailor Moon transformation wipe across the panel. |
| `arcade.sailor_moon_reverse` | Same as `arcade.sailor_moon` but in reverse direction. |
| `arcade.sailor_moon_alternating` | Alternates direction on successive transitions. |

Use them in your `config.toml` like any other transition:

```toml
[[playlist.section]]
transition = "arcade.pacman"
```

Or as the default between sections:

```toml
[transitions]
between_sections = "arcade.pacman_alternating"
```

## Development

led-ticker isn't on PyPI, so this plugin resolves it from a sibling checkout. Clone both side by side:

```
~/projects/.../led-ticker
~/projects/.../led-ticker-arcade
```

```bash
uv sync --extra dev      # resolves led-ticker from ../led-ticker
uv run pytest -q
uv run ruff check src tests
uv run pyright src
```

The test suite needs the rgbmatrix stub on the path — `pyproject.toml` wires this automatically via `pythonpath = ["../led-ticker/tests/stubs"]`.

## Links

- [led-ticker](https://github.com/JamesAwesome/led-ticker) — the core project
- [Docs site](https://docs.ledticker.dev) · [Transitions reference](https://docs.ledticker.dev/transitions/)
