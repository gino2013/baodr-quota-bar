# Quota bar

A 30px bar at the bottom of the window showing how much Claude and Codex quota is left.

## What you see
Right-aligned on the chrome color: `Claude` (#e8825f) and `Codex` (#5fb3ff), each with a `5h` and a `週` (weekly) quota: percent left (bold, 18px) and `↻` reset time (80% opacity). Color by percent left: 70+ #7ee081, 40+ #ffd84d, 15+ #ff9a2e, below #ff4444.

## How it behaves
Refreshes every 30 seconds. After a reset time passes it shows 100%. A provider with no data shows `?`. Nothing is clickable.

## Built from
`main.js` (`exec`, `appHome`, `checking`, `theme`) runs `usage.py` with `python3`; `mod.json` docks it at the bottom.

## Watch out
- Runs a program and reads files outside its folder: `~/.claude/statusline_input.json` and `~/.codex/sessions/`. Writes `~/.cache/herdr-quota-bar.json`. No network.
- Claude numbers need Claude Code's status line to save its input, in `~/.claude/settings.json`:
  `"statusLine": { "type": "command", "command": "tee ~/.claude/statusline_input.json >/dev/null" }`
  If you already have a status line, add the `tee` to it instead of replacing it.
- Numbers update only after a new reply in Claude Code or Codex.

## Done when
`herdr-app check` passes and the percentages match `/usage` in Claude Code and `/status` in Codex.
