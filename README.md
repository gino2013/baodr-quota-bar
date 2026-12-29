**English** | [繁體中文](README.zh-TW.md)

# baodr-quota-bar

![Quota bar](mods/quota-bar/preview.png)

**Claude Code, Codex and Antigravity** quota left and reset times, always visible at the bottom of [Herdr](https://herdr.dev).

## Install

Paste this to your agent inside Herdr (Claude Code or Codex):

```
Install the Herdr mod at https://github.com/gino2013/baodr-quota-bar (mods/quota-bar).
Read its RECIPE.md and code first, then set up the Claude statusline if I use Claude Code.
```

Or by hand:

```sh
git clone https://github.com/gino2013/baodr-quota-bar
cp -R baodr-quota-bar/mods/quota-bar ~/.config/herdr-app/mods/
```

Claude Code users need one more step (the bar gets its numbers from the status line): add this to `~/.claude/settings.json`, at the top level:

```json
"statusLine": { "type": "command", "command": "tee \"${CLAUDE_CONFIG_DIR:-$HOME/.claude}/statusline_input.json\" >/dev/null" }
```

Already have a `statusLine`? Don't replace it: put the `tee` in front of your command (swap `your-statusline-command` for yours, keeping the `\"` escapes):

```json
"statusLine": { "type": "command", "command": "tee \"${CLAUDE_CONFIG_DIR:-$HOME/.claude}/statusline_input.json\" | your-statusline-command" }
```

Then restart Claude Code; numbers appear after it has answered once. Still "no data yet"? Run `grep -c rate_limits ~/.claude/statusline_input.json`: no such file means the setting did not take effect; `0` means no answer yet, or your account has no 5-hour / weekly limits (API key, usage-based billing).

Needs `python3`. Tools you don't have are hidden. Tested on macOS only.

## Using it

![demo, English](mods/quota-bar/demo.en.gif)

- Colors by percent left: green 70% or more, yellow 40–69, orange 15–39, red below 15.
- Click a tool to see whether you are going too fast or have plenty, and when it runs out at this speed.
- ⚠ means that window will run out before it resets.
- The `中` / `EN` button switches language.

**Icons:** the "Icon" button on the bar shows or hides them. Click a tool, then "use my image" to pick your own (kept on your machine) or "default icon" to restore. The three bundled icons are all rights reserved, not covered by the MIT license.

Themes and backgrounds: [baodr-theme-switcher](https://github.com/gino2013/baodr-theme-switcher)

**Who used the most:** click Claude, Codex or Antigravity to see up to five chats that used the most in the current window (the shortest one that tool reports), each with its name, when it last ran, what you last asked, its tokens and an estimated share; the line under the heading is the tokens used in that window and the estimated limit (cache included; tokens used ÷ percent used, so it is rough early in a window, and too low if you also use the plan on other machines or the web). The bar also shows the share of your latest Claude chat. Everything is read on this machine only: `~/.claude/projects`, `~/.codex` and `~/.gemini`. If you run Claude Code with `sudo`, those logs are closed to the app; on macOS you can grant your account read access:

```sh
sudo find ~/.claude/projects -type d -exec chmod +a "user:$USER allow list,search,readattr,readextattr,readsecurity,file_inherit,directory_inherit" {} +
sudo find ~/.claude/projects -type f -exec chmod +a "user:$USER allow read,readattr,readextattr,readsecurity" {} +
```

The numbers of the focused terminal are looked up as soon as you click into it, then every 3 seconds while the window can be seen. The chat lists and Antigravity follow more slowly. When Claude says the monthly spend limit is reached, the bar shows 0% whatever the estimate says.

## Switching Claude accounts (or an enterprise account with a $ budget)

The bar needs to know which Claude account is logged in, or after you switch it keeps showing the old account's numbers. `~/.claude.json` often can't be read by Herdr (it is private to whoever runs Claude Code), so have Claude Code's status line write the email to a file Herdr can read. In `~/.claude/settings.json`, put this before the `tee` in your `statusLine` command:

```sh
d=${CLAUDE_CONFIG_DIR:-$HOME/.claude}; jq -r '.oauthAccount.emailAddress // empty' \"${CLAUDE_CONFIG_DIR:-$HOME}/.claude.json\" > \"$d/statusline_acct\"; tee \"$d/statusline_input.json\"
```

The bar also reads the rate limits from `~/.claude/statusline_input.json`, so `tee` must write it (add `| your-statusline-command` after it if you use one).

Several accounts open at once (`CLAUDE_CONFIG_DIR=~/.claude2 claude`, any `~/.claude*` folder): the bar shows the account of the terminal you are in, and changes the moment you switch.

Accounts billed by usage (enterprise, no 5h / weekly limits) show "month N%" left of a monthly budget. Create `~/.config/herdr-quota-bar.json`, e.g. `{"spend_accounts": ["me@company.com"], "spend_cap_usd": 100, "spend_already_used_usd": 0}`: accounts listed in `spend_accounts` always show the monthly budget (the e-mail is the one in `~/.claude.json`), `spend_cap_usd` is the budget, and `spend_already_used_usd` is `SEEN_USD` below. The spend comes from [ccusage](https://github.com/ryoppippi/ccusage), so install it (`npm i -g ccusage`); it cannot tell accounts apart, so it counts only what was spent since the first run each month, starting from `spend_already_used_usd` (what the admin page already showed). It is recalculated every 5 minutes at the lowest priority.

**Making the monthly number match your billing page.** Local transcripts miss what other machines, claude.ai, etc. spent. Open your org's usage page, then run once (any time, e.g. each month):

`python3 ~/.config/herdr-app/mods/quota-bar/usage.py --calibrate 96.15`

(`96.15` = dollars the page says are used.) The gap to our own count is remembered for this month; later spend is added on top. It resets on the 1st, so calibrate again then. Nothing reads your login credentials.

## Tab colors by account (optional)

![Tab colors](extras/tab-colors.png)

[extras/tab-colors.py](extras/tab-colors.py) colors the names in Herdr's tab strip: one color per Claude account (`~/.claude`, `~/.claude2`, …), plus one each for Codex and Antigravity. Each name sits on a brush stroke in its color, fainter for tabs named `…_Op` or `…_Son` (helper sessions). The small letter at the bottom left is the first letter of the current model (O = Opus, S = Sonnet, H = Haiku, F = Fable, M = Mythos); it shows up after the chat's first answer. Your main Claude tabs (the ones that aren't helpers) get three gold stars beside the logo. The selected tab turns white. It needs the quota-bar mod running, which tells it the account of each terminal.

```sh
python3 extras/tab-colors.py   # in this repo's folder
```

Works with both of Herdr's tab strips (`sheet-tabs` and `tabs`). Run it again if a Herdr update removes the colors. `python3 extras/tab-colors.py --off` puts the strip back.

## Clear reminder (optional)

Long chats use more of your quota: every message sends the whole chat again. [extras/clear-reminder.py](extras/clear-reminder.py) tells you when to start fresh, and works in any terminal, with or without Herdr.

```bash
python3 extras/clear-reminder.py   # in this repo's folder
```

- After a Claude Code chat has been compacted twice, the status line shows a red reminder. Claude finishes its step, saves where it is, and stops.
- Type `/clear`, then `/c`: the new chat goes on where the old one stopped.
- Going to sleep? `/night` lets Claude carry on without stopping. Decisions that need you wait until morning. `/night off` ends it, or it ends by itself after 12 hours.

It covers every account folder (`~/.claude`, `~/.claude2`, …), keeps the status line you have, and backs up `settings.json` first. `python3 extras/clear-reminder.py --off` puts everything back. macOS and Linux.

## Chats are listed per account, and can be sorted

"Who used the most" only lists chats of the Claude account that is signed in now (transcripts carry an `accountUuid`; chats without one are left out because their owner is unknown). The monthly budget is counted the same way: `ccusage` is given only this account's transcripts. The popup has a button to sort the list by usage or by time. It lists 5 chats; "more" shows 10, 20, then up to 30, and the list scrolls with the wheel or with the ▲ / ▼ buttons.
