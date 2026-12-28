import { View, div } from "gpui-kit";
import { h_flex } from "gpui-base";
import { exec, appHome, theme, checking } from "herdr";

const tier = n => n >= 70 ? "#7ee081" : n >= 40 ? "#ffd84d" : n >= 15 ? "#ff9a2e" : "#ff4444";

export default class QuotaBar extends View {
  init(props, cx) {
    if (checking()) return;
    this.load(cx);
    cx.timer.every(30000, cx => this.load(cx));
  }

  load(cx) {
    cx.spawn(async cx => {
      const r = await exec("python3", [`${appHome()}/mods/quota-bar/usage.py`]);
      this.usage = r.code === 0 ? r.stdout.trim() : null;
      cx.notify();
    });
  }

  quota(q) {
    return h_flex().gap(4).text_color(tier(Number(q.match(/(\d+)%/)?.[1])))
      .children(q.split(/(\d+%)/).map(x => x.trim()).filter(Boolean).map(x => x.endsWith("%")
        ? div().font_bold().text_size(18).child(x)
        : div().when(x === "週", el => el.text_size(13.5)).when(x.startsWith("↻"), el => el.opacity(0.8)).child(x)));
  }

  render() {
    const t = theme();
    const parts = this.usage ? this.usage.replace(/^剩 /, "").split("  |  ") : [];
    return h_flex().size_full().px(14).gap(18).items_center().justify_end().bg(t.chrome).border_t(1).border_color(t.border).text_size(16)
      .when(!this.usage, el => el.child(div().text_color(t.muted).child("quota ?")))
      .children(parts.map(part => {
        const [, name, rest] = part.match(/^(\S+) (.*)$/);
        return h_flex().gap(8)
          .child(div().font_bold().text_color(name === "Claude" ? "#e8825f" : "#5fb3ff").child(name))
          .children(rest.split(" · ").map(q => this.quota(q)));
      }));
  }
}
