# Quota bar

How much Claude, Codex and Antigravity quota you have left, and when it resets, always on screen.

![Quota bar](preview.png)

## What you see

A thin bar at the bottom: each tool's name in its own color, then each limit window (5h, 7d) with
the percent left and `↻` reset time (time of day within 24h, otherwise month/day).
Green is 70% or more, yellow 40–69, orange 15–39, red below 15. Tools you don't have are hidden.
The `中` / `EN` button at the right end switches between Traditional Chinese and English, and is remembered.

## How it behaves

Click a tool for a popup that says for each window whether you are going too fast, cutting it
close, or have plenty: the current speed, the speed you can afford, time until reset, and recent
drops. A ⚠ on the bar marks a window that will run out before it resets. The speed is the last
hour's (last day's for weekly windows) once recorded, before that the average since the window began.

## Built from

- `main.js` draws the bar and runs `usage.py` with `python3`.
- Claude: `~/.claude/statusline_input.json`, written by your Claude Code statusline.
  In `~/.claude/settings.json` (if you already have a statusline, add the `tee` to it instead):

  `"statusLine": { "type": "command", "command": "tee \"${CLAUDE_CONFIG_DIR:-$HOME/.claude}/statusline_input.json\" >/dev/null" }`

  The numbers appear after Claude Code's next reply.
- Codex: the newest session log in `~/.codex/sessions/`.
- Antigravity: `agy -p /usage --output-format json` (needs agy 1.1.11 or newer).

## Watch out

- Runs `python3` and `agy` on your computer. The script itself makes no network calls; `agy` contacts Google to read your quota.
- Keeps the last Claude and Antigravity numbers, the chosen language and 24 hours of history in `~/.cache/herdr-quota-bar/`.
- Claude and Codex numbers are as fresh as your last session with that tool.
- After switching accounts the old numbers stay until the next reply.
- Tested on macOS only.

## Done when

The bar shows a percent and reset time for every tool you use.
