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

**Claude per chat:** click Claude to see the five chats that used the most in this 5 h window, each with its title, your last request, tokens and an estimated share. It reads `~/.claude/projects` on this machine only. If you run Claude Code with `sudo`, those logs are closed to the app; on macOS you can grant your account read access:

```sh
sudo find ~/.claude/projects -type d -exec chmod +a "user:$USER allow list,search,readattr,readextattr,readsecurity,file_inherit,directory_inherit" {} +
sudo find ~/.claude/projects -type f -exec chmod +a "user:$USER allow read,readattr,readextattr,readsecurity" {} +
```
