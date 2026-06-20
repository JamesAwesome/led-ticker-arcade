# led-ticker-arcade — moved & split

The sprite-trail transitions now live in the **[led-ticker-plugins](https://github.com/JamesAwesome/led-ticker-plugins)** monorepo as four separate packages, with new type names:

| was | now | install |
|---|---|---|
| `arcade.nyancat*` | **`nyancat.forward` / `.reverse` / `.alternating`** — [`plugins/nyancat/`](https://github.com/JamesAwesome/led-ticker-plugins/tree/main/plugins/nyancat) | `git+https://github.com/JamesAwesome/led-ticker-plugins.git@nyancat-v0.1.0#subdirectory=plugins/nyancat` |
| `arcade.pokeball*` + `:arcade.pokeball:` | **`pokeball.forward` / `.reverse` / `.alternating`** + **`:pokeball.ball:`** — [`plugins/pokeball/`](https://github.com/JamesAwesome/led-ticker-plugins/tree/main/plugins/pokeball) | `git+https://github.com/JamesAwesome/led-ticker-plugins.git@pokeball-v0.1.0#subdirectory=plugins/pokeball` |
| `arcade.pacman*` | **`pacman.forward` / `.reverse` / `.alternating`** — [`plugins/pacman/`](https://github.com/JamesAwesome/led-ticker-plugins/tree/main/plugins/pacman) | `git+https://github.com/JamesAwesome/led-ticker-plugins.git@pacman-v0.1.0#subdirectory=plugins/pacman` |
| `arcade.sailor_moon*` | **`sailor_moon.forward` / `.reverse` / `.alternating`** — [`plugins/sailor_moon/`](https://github.com/JamesAwesome/led-ticker-plugins/tree/main/plugins/sailor_moon) | `git+https://github.com/JamesAwesome/led-ticker-plugins.git@sailor_moon-v0.1.0#subdirectory=plugins/sailor_moon` |

This repository is archived (read-only); its history is preserved in the monorepo.
