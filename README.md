**English** | [繁體中文](README.zh-TW.md)

# herdr-quota-bar

![Quota bar](mods/quota-bar/preview.png)

**Claude Code, Codex and Antigravity** quota left and reset times, always visible at the bottom of [Herdr](https://herdr.dev).

## Install

Paste this to your agent inside Herdr (Claude Code or Codex):

```
Install the Herdr mod at https://github.com/gino2013/herdr-quota-bar (mods/quota-bar).
Read its RECIPE.md and code first, then set up the Claude statusline if I use Claude Code.
```

Or by hand:

```sh
git clone https://github.com/gino2013/herdr-quota-bar
cp -R herdr-quota-bar/mods/quota-bar ~/.config/herdr-app/mods/
```

Needs `python3`; Claude needs one statusline setting (see [RECIPE.md](mods/quota-bar/RECIPE.md)).
Tools you don't have are hidden. Tested on macOS only.

## Using it

- Colors by percent left: green 70% or more, yellow 40–69, orange 15–39, red below 15.
- Click a tool to see whether you are going too fast or have plenty, and when it runs out at this speed.
- ⚠ means that window will run out before it resets.
- The `中` / `EN` button switches language.

Optional icons: put `Claude.png`, `Codex.png`, `Antigravity.png` in `icons/` and add `"icons": true` to the block props.

Themes and backgrounds: [herdr-themes](https://github.com/gino2013/herdr-themes)
