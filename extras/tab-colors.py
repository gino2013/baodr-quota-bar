#!/usr/bin/env python3
"""Color Herdr tab names by account. Needs the quota-bar mod, which says which account each terminal uses.

python3 tab-colors.py         turn on (safe to run again, e.g. after a Herdr update)
python3 tab-colors.py --off   put the tab strip back
"""
import os, re, sys
from pathlib import Path

HOME = Path(os.environ.get("HERDR_APP_HOME") or Path.home() / ".config/herdr-app")
STRIPS = ("sheet-tabs", "tabs")  # Herdr's own tab strips; which one you see depends on your layout

# ~/.claude is color 1, ~/.claude2 color 2, and so on; a folder without a number (~/.claude-work) gets one from its name.
LOGIC = r'''      // tab-colors: begin
      const dir = lead?.app === "claude-code" ? shared("claude.accounts")?.[lead?.terminal]?.split(/[\\/]/).pop() : null;
      const colors = ["#ff9a4d", "#5cc8ff", "#7ee081", "#ff7fb5", "#f2e9d0", "#4fd6c4", "#ff8a80", "#c6e05a"];
      const nth = !dir ? 0 : dir === ".claude" ? 0 : /\d+$/.test(dir) ? Number(/\d+$/.exec(dir)[0]) - 1 : [...dir].reduce((n, ch) => n * 31 + ch.codePointAt(0) >>> 0, 0);
      const team = lead?.app === "codex" ? "#a79bff" : lead?.app === "antigravity" ? "#ffd84d" : dir ? colors[Math.max(0, nth) % colors.length] : null;
      const helper = /_(op|son)$/i.test(name); // helper chats: open frame instead of a filled one
      // tab-colors: end
'''
FRAME = '/* tab-colors */.when(Boolean(team), el => el.px(6).py(1).rounded(5).border(1).border_color(team).when(helper, e => e.text_color(team)).when(!helper, e => e.bg(team).text_color("#14181f")))/* end */'


def off(s):
    s = re.sub(r"      // tab-colors: begin\n.*?// tab-colors: end\n", "", s, flags=re.S)
    return re.sub(r"/\* tab-colors \*/.*?/\* end \*/", "", s)


def on(s):
    """The colored source, or None when this Herdr draws its tabs in a way we don't know."""
    s = off(s)
    if not re.search(r'import \{[^}]*\bshared\b[^}]*\} from "herdr"', s):
        return None
    s, a = re.subn(r"^ +const name = label\(c, lead\);\n", lambda m: m[0] + LOGIC, s, flags=re.M)
    s, b = re.subn(r"\.max_w\(170\)\.truncate\(\)(?=\.child\((?:name|c\.zoomed)\b)", lambda m: m[0] + FRAME, s)
    return s if a == b == 1 else None


def main():
    if not (HOME / "mods").is_dir():
        sys.exit(f"No Herdr mods folder at {HOME}")
    undo, done = "--off" in sys.argv[1:], 0
    if not undo and not (HOME / "mods/quota-bar/main.js").is_file():
        sys.exit("Install the quota-bar mod first: it says which account each terminal uses.")
    for mod in STRIPS:
        path = HOME / "mods" / mod / "main.js"
        if not path.is_file():
            continue
        old = path.read_text(encoding="utf-8")
        new = off(old) if undo else on(old)
        if new is None:
            print(f"{mod}: left alone, this version draws its tabs differently")
            continue
        if new != old:
            path.write_text(new, encoding="utf-8")  # Herdr reloads a mod when its file is saved
        print(f"{mod}: {'restored' if undo else 'colored'}")
        done += 1
    sys.exit(0 if done else "Nothing changed.")


if __name__ == "__main__":
    main()
