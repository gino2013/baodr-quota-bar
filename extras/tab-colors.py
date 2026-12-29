#!/usr/bin/env python3
"""Color Herdr tab names by account, as a brush stroke, put gold stars on your main Claude tabs and the model's first letter in the stroke's bottom-left corner, and turn the selected tab white. Needs the quota-bar mod, which says which account each terminal uses.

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
      const colors = ["#ff9a4d", "#a79bff", "#7ee081", "#ffd84d", "#f2e9d0", "#4fd6c4", "#ff8a80", "#c6e05a"];
      const nth = !dir ? 0 : dir === ".claude" ? 0 : /\d+$/.test(dir) ? Number(/\d+$/.exec(dir)[0]) - 1 : [...dir].reduce((n, ch) => n * 31 + ch.codePointAt(0) >>> 0, 0);
      const team = lead?.app === "codex" ? "#5fb3ff" : lead?.app === "antigravity" ? "#ff7ab8" : dir ? colors[Math.max(0, nth) % colors.length] : null;
      const helper = /_(op|son)$/i.test(name); // helper chats: a fainter stroke
      const blend = (a, b, w) => "#" + [1, 3, 5].map(k => Math.round(parseInt(a.slice(k, k + 2), 16) * (1 - w) + parseInt(b.slice(k, k + 2), 16) * w).toString(16).padStart(2, "0")).join("");
      const paint = !team ? null : !helper ? team : c.active ? blend("#ffffff", team, 0.45) : blend("#14181f", team, 0.3);
      const modelLetter = lead?.app === "claude-code" ? shared("claude.models")?.[lead?.terminal] : null; // quota-bar fills claude.models
      // two drawn ends and a plain middle, so a stroke fits a name of any length
      const stroke = text => div().relative().min_w(0).max_w(196).h(22).pl(11).pr(20).flex().items_center().font_bold().text_color(helper && !c.active ? team : "#14181f")
        .child(svg("mods/MOD/brush-left.svg").size(22).absolute().top(0).left(0).text_color(paint))
        .child(div().absolute().top(1.6).h(18.8).left(21).right(21).bg(paint))
        .child(svg("mods/MOD/brush-right.svg").size(22).absolute().top(0).right(0).text_color(paint))
        .child(div().relative().min_w(0).truncate().child(text))
        // the model's first letter, tiny, bottom left (drawn: text this small did not show)
        .when(["F", "H", "M", "O", "S"].includes(modelLetter), el => el.child(svg(`mods/MOD/letter-${modelLetter}.svg`).size(7).absolute().bottom(2).left(3).text_color("#14181f")));
      // main Claude chats, not their helpers: three gold stars at the logo's upper left, with room so they never cover it
      const starred = icon => !dir || helper ? icon : div().relative().flex_none().pl(20).child(icon)
        .child(image(`mods/MOD/spark${c.active ? "-light" : ""}.svg`).w(24).h(18).absolute().top(-6).left(-4)); // on the white tab: deeper gold, no glow
      // tab-colors: end
'''
mark = lambda code: f"/* tab-colors */{code}/* end */"  # everything is put in between marks, so off() can take it out again
WHITE, DARK = mark('c.active ? "#ffffff" : '), mark('c.active ? "#14181f" : ')
STAR, STAR_END = mark("starred("), mark(")")
# What makes the selected tab white and adds the stars, for each strip: (text in Herdr's source, what goes in front of its last part)
SELECTED = {
    "sheet-tabs": [
        ("const sheetColor = ", "(onSheet.find(", mark('"#ffffff" ?? ')),
        ('c.status === "working", el => el.child(svg("mods/workspace-chrome/spinner.svg").size(12).flex_none().text_color(', "t.working)", DARK),
        ('Boolean(c.zoomed), el => el.child(svg("mods/pane/unzoom.svg").size(12).flex_none().text_color(', "t.accent)", DARK),
        (".when(Boolean(program?.icon), el => el.child(", "div().flex_none().opacity(c.active ? 1 : 0.6)", STAR),
        (".text_color(ink) : image(program.icon).size(14))", "))", STAR_END),
    ],
    "tabs": [
        (".bg(", "c.active ? t.raised : t.chrome)", WHITE),
        (".text_color(", "c.active ? t.foreground : t.muted)", DARK),
        ("        .hover(s => s.bg(", 't.hover))\n        .on_mouse_down("left", (e, cx) => { cx.stop_propagation(); this.pressed = i;', WHITE),
        ('c.status === "working", el => el.child(svg("mods/workspace-chrome/spinner.svg").size(12).flex_none().text_color(', "t.working)", DARK),
        (".when(Boolean(program?.icon), el => el.child(", "program.tint ?", STAR),
        (".text_color(t.muted) : image(program.icon).size(14)", "))", STAR_END),
    ],
}
DRAWINGS = {
    "brush-left.svg": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 22 22">
  <path fill="currentColor" d="M22 1.6C16 .8 10 1.3 5.2 2.2 3.4 2.6 3.8 3.6 5 3.9 3 4.4 1.6 5.4 2.6 6.4 1 7.4.4 9 1.6 10 .2 11.4.6 13 2 13.8 1 15 1.8 16.4 3.4 16.9 2.6 18 3.6 19.4 5.4 19.7 11 20.9 16 20.9 22 20.4Z"/>
</svg>
''',
    "brush-right.svg": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 22 22">
  <path fill="currentColor" d="M0 1.6C5 1 10 1.2 14.6 2 13 2.7 11.6 3.2 10.6 3.8 14 3.7 17.6 4 20.4 4.8 17.4 5.6 14 6 9.4 6.5 9.2 6.8 9.2 7 9.4 7.3 13 7.2 16 7.5 18.2 8.1 15.4 8.9 11 9.2 6 9.7 5.8 10 5.8 10.3 6 10.6 11.6 10.4 17 10.8 21.6 11.9 17.2 12.8 12 13.2 8 13.5 7.8 13.8 7.8 14 8 14.3 11.6 14.2 14.8 14.6 17 15.3 13.8 16.1 9 16.4 4.6 16.8 4.4 17.1 4.4 17.3 4.6 17.6 9 17.6 12.4 18 14.8 18.8 10 20.4 5 20.9 0 20.4Z"/>
</svg>
''',
    "spark.svg": '''<svg xmlns="http://www.w3.org/2000/svg" width="24" height="18" viewBox="0 0 48 36"><defs>
  <radialGradient id="g0" gradientUnits="userSpaceOnUse" cx="18" cy="18" r="16"><stop offset="0" stop-color="#ffffff" stop-opacity="1"/><stop offset="0.4" stop-color="#fff0a0" stop-opacity="1"/><stop offset="1" stop-color="#ffc21a" stop-opacity="1"/></radialGradient>
  <radialGradient id="g1" gradientUnits="userSpaceOnUse" cx="39" cy="8" r="7"><stop offset="0" stop-color="#ffffff" stop-opacity="1"/><stop offset="0.4" stop-color="#fff0a0" stop-opacity="1"/><stop offset="1" stop-color="#ffc21a" stop-opacity="1"/></radialGradient>
  <radialGradient id="g2" gradientUnits="userSpaceOnUse" cx="39" cy="28" r="6"><stop offset="0" stop-color="#ffffff" stop-opacity="1"/><stop offset="0.4" stop-color="#fff0a0" stop-opacity="1"/><stop offset="1" stop-color="#ffc21a" stop-opacity="1"/></radialGradient>
  <radialGradient id="h" gradientUnits="userSpaceOnUse" cx="18" cy="18" r="18"><stop offset="0" stop-color="#ffd84a" stop-opacity="0.5"/><stop offset="1" stop-color="#ffd84a" stop-opacity="0"/></radialGradient>
  </defs>
  <circle cx="18" cy="18" r="18" fill="url(#h)"/>
  <path d="M18 2Q20.72 15.28 34 18Q20.72 20.72 18 34Q15.28 20.72 2 18Q15.28 15.28 18 2Z" fill="url(#g0)"/>
  <path d="M39 1Q40.19 6.81 46 8Q40.19 9.19 39 15Q37.81 9.19 32 8Q37.81 6.81 39 1Z" fill="url(#g1)"/>
  <path d="M39 22Q40.02 26.98 45 28Q40.02 29.02 39 34Q37.98 29.02 33 28Q37.98 26.98 39 22Z" fill="url(#g2)"/>
</svg>
''',
    "spark-light.svg": '''<svg xmlns="http://www.w3.org/2000/svg" width="24" height="18" viewBox="0 0 48 36"><defs>
  <radialGradient id="g0" gradientUnits="userSpaceOnUse" cx="18" cy="18" r="16"><stop offset="0" stop-color="#ffee70" stop-opacity="1"/><stop offset="0.4" stop-color="#f7cb00" stop-opacity="1"/><stop offset="1" stop-color="#c9a000" stop-opacity="1"/></radialGradient>
  <radialGradient id="g1" gradientUnits="userSpaceOnUse" cx="39" cy="8" r="7"><stop offset="0" stop-color="#ffee70" stop-opacity="1"/><stop offset="0.4" stop-color="#f7cb00" stop-opacity="1"/><stop offset="1" stop-color="#c9a000" stop-opacity="1"/></radialGradient>
  <radialGradient id="g2" gradientUnits="userSpaceOnUse" cx="39" cy="28" r="6"><stop offset="0" stop-color="#ffee70" stop-opacity="1"/><stop offset="0.4" stop-color="#f7cb00" stop-opacity="1"/><stop offset="1" stop-color="#c9a000" stop-opacity="1"/></radialGradient>
  </defs>
  <path d="M18 2Q20.72 15.28 34 18Q20.72 20.72 18 34Q15.28 20.72 2 18Q15.28 15.28 18 2Z" fill="url(#g0)"/>
  <path d="M39 1Q40.19 6.81 46 8Q40.19 9.19 39 15Q37.81 9.19 32 8Q37.81 6.81 39 1Z" fill="url(#g1)"/>
  <path d="M39 22Q40.02 26.98 45 28Q40.02 29.02 39 34Q37.98 29.02 33 28Q37.98 26.98 39 22Z" fill="url(#g2)"/>
</svg>
''',
    "letter-F.svg": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">
  <path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M2.3 8.8V1.2H8M2.3 4.8H7"/>
</svg>
''',
    "letter-H.svg": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">
  <path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M2 1.2V8.8M8 1.2V8.8M2 5H8"/>
</svg>
''',
    "letter-M.svg": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">
  <path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M1.5 8.8V1.2L5 5.5L8.5 1.2V8.8"/>
</svg>
''',
    "letter-O.svg": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">
  <path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M5 1.2C7.3 1.2 8.6 2.8 8.6 5S7.3 8.8 5 8.8S1.4 7.2 1.4 5S2.7 1.2 5 1.2Z"/>
</svg>
''',
    "letter-S.svg": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">
  <path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M8 2.3C7.3 1.5 6.3 1.2 5 1.2C3.2 1.2 2 2 2 3.1C2 5.7 8.2 4.3 8.2 6.9C8.2 8 6.9 8.8 5.1 8.8C3.7 8.8 2.6 8.4 1.9 7.6"/>
</svg>
''',
}


def off(s):
    s = re.sub(r"      // tab-colors: begin\n.*?// tab-colors: end\n", "", s, flags=re.S)
    return re.sub(r"/\* tab-colors \*/.*?/\* end \*/", "", s)


def on(s, mod):
    """The colored source, or None when this Herdr draws its tabs in a way we don't know."""
    s = off(s)
    if not re.search(r'import \{[^}]*\bshared\b[^}]*\} from "herdr"', s):
        return None
    s, a = re.subn(r"^ +const name = label\(c, lead\);\n", lambda m: m[0] + LOGIC.replace("MOD", mod), s, flags=re.M)
    s, b = re.subn(r"(?<=\.child\()(div\(\)(?:\.min_w\(0\))?\.max_w\(170\)\.truncate\(\)\.child\((name|c\.zoomed \? `\$\{name\} Z` : name)\)\))",
                   lambda m: mark(f"team ? stroke({m[2]}) : ") + m[1], s)
    if not a == b == 1:
        return None
    for before, after, code in SELECTED[mod]:
        if s.count(before + after) != 1:
            return None
        s = s.replace(before + after, before + code + after)
    return s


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
        new = off(old) if undo else on(old, mod)
        if new is None:
            print(f"{mod}: left alone, this version draws its tabs differently")
            continue
        for name, drawing in DRAWINGS.items():
            if undo:
                (path.parent / name).unlink(missing_ok=True)
            else:
                (path.parent / name).write_text(drawing, encoding="utf-8")
        if new != old:
            path.write_text(new, encoding="utf-8")  # Herdr reloads a mod when its file is saved
        print(f"{mod}: {'restored' if undo else 'colored'}")
        done += 1
    sys.exit(0 if done else "Nothing changed.")


if __name__ == "__main__":
    main()
