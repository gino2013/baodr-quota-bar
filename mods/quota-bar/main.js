import { View, div, image } from "gpui-kit";
import { h_flex, v_flex, ScrollHandle } from "gpui-base";
import { exec, appHome, theme, checking, props, openOverlay, focused, agents, panes, shared, setShared, window } from "herdr";

const LEVELS = [5, 10, 20, 30];  // how many chats the popup lists: the "more" button steps through these
const NAME_COLORS = { Claude: "#e8825f", Codex: "#5fb3ff", Antigravity: "#ff7ab8" };
const LEVEL_COLORS = { fast: "#ff4444", tight: "#ff9a2e", ok: "#7ee081" };
// ls•••14@gmail.com: keep the first two and last two characters of the name part.
const mask = a => String(a ?? "").replace(/^([^@]+)@/, (_m, n) => (n.length <= 4 ? n[0] + "•••" : n.slice(0, 2) + "•••" + n.slice(-2)) + "@");
const APPS = { "claude-code": "Claude", codex: "Codex", antigravity: "Antigravity" };
// The tool of the open tab is drawn on white, like the tab itself: the same colours, dark enough to read there.
const ON_WHITE = { "#7ee081": "#0f5c2c", "#ffd84d": "#664a00", "#ff9a2e": "#8f3500", "#ff4444": "#a80f0f", "#e8825f": "#96330f", "#5fb3ff": "#0f4c8f", "#ff7ab8": "#981a59" };
const tier = n => n >= 70 ? "#7ee081" : n >= 40 ? "#ffd84d" : n >= 15 ? "#ff9a2e" : "#ff4444";
// 1234567 -> "1.2M"
const count = n => n >= 999.95e6 ? `${(n / 1e9).toFixed(1)}B` : n >= 999.5e3 ? `${(n / 1e6).toFixed(1)}M` : n >= 1000 ? `${Math.round(n / 1000)}K` : String(n);

export default class QuotaBar extends View {
  init(_props, cx) {
    if (checking()) return;
    if (props()?.data) { this.zh = Boolean(props().zh); this.sort = props().sort; this.icons = props().icons; this.lv = 0; this.scroll = ScrollHandle.new(); this.keep(cx); return; }  // a popup gets the bar's numbers, language and sort order with it: no second slow run
    this.load(cx);
    cx.timer.every(40000, cx => this.load(cx));
    this.keep(cx);
  }

  // The full reading takes a while (it counts every chat), so the numbers themselves are looked up on their own:
  // at once when another terminal gets the focus, and every 3 seconds while the window can be seen.
  keep(cx) {
    this.quick(cx);
    cx.timer.every(3000, cx => { if (window()?.visible !== false) this.quick(cx); });
  }

  quick(cx) {
    const dir = this.dirNow();
    if (!dir) return;
    if (this.asking) { this.again = this.asking !== dir; return; }  // the focus moved on meanwhile: ask again right after
    this.asking = dir;
    cx.spawn(async cx => {
      try {
        const r = await exec("python3", [`${appHome()}/mods/quota-bar/usage.py`, ...(this.zh ?? props()?.zh ? ["--zh"] : []), "--quick", dir], { timeout: 20000 });
        const out = r.code === 0 ? JSON.parse(r.stdout) : null;
        if (out && JSON.stringify(out) !== JSON.stringify(this.fresh?.[dir])) { this.fresh = { ...this.fresh, [dir]: out }; cx.notify(); }
      } catch { /* the next look is 3 seconds away */ }
      this.asking = null;
      if (this.again) { this.again = false; this.quick(cx); }
    });
  }

  dirNow() {
    const dir = props()?.detail ? props().dir : this.terminals?.[focused()?.terminal];
    if (dir) this.dir = dir;
    return this.dir;
  }

  // A tool's entry with its newest numbers in place of those of the last full reading.
  live(p) {
    const quotas = this.fresh?.[this.dir]?.[p?.name === "Claude" ? this.dir : p?.name];
    return quotas?.length ? { ...p, quotas } : p;
  }

  // The numbers to show. Claude can be signed in to several accounts at once (one config dir each): take the
  // account of the focused terminal, or the last one shown while something else has focus.
  tools() {
    this.dirNow();
    return (this.usage ?? []).map(p => this.live(p.name === "Claude" ? this.claudes?.[this.dir] ?? p : p));
  }

  // Other mods can follow the language of the bar (shared.json: lang).
  tellLang() {
    const lang = this.zh ? "zh" : "en";
    if (this.zh !== undefined && shared("lang") !== lang) setShared("lang", lang);
  }

  load(cx, ...args) {
    cx.spawn(async cx => {
      const asked = this.zh;
      const r = await exec("python3", [`${appHome()}/mods/quota-bar/usage.py`, ...(props()?.zh ? ["--zh"] : []), ...args], { timeout: 120000 });
      const out = r.code === 0 ? JSON.parse(r.stdout) : null;
      this.usage = out?.tools;
      this.claudes = out?.claudes;
      this.terminals = out?.terminals ?? this.terminals;  // no answer this time: keep the last map
      // other mods (a tab strip, say) can colour a terminal by its account: {terminal: config dir}
      if (out?.terminals && JSON.stringify(shared("claude.accounts")) !== JSON.stringify(out.terminals)) setShared("claude.accounts", out.terminals);
      if (out?.models && JSON.stringify(shared("claude.models")) !== JSON.stringify(out.models)) setShared("claude.models", out.models);
      // and show what is left (shared.json: quota.left), without e-mail addresses or chat names
      const brief = v => ({ quotas: (v?.quotas ?? []).map(({ label, left, reset, at, level, lines }) => ({ label, left, reset, at, level, lines: lines?.slice(0, 1) })) });
      const left = out?.tools && { claudes: Object.fromEntries(Object.entries(out.claudes ?? {}).map(([dir, v]) => [dir.split(/[\\/]/).pop(), brief(v)])), tools: out.tools.filter(v => v.name !== "Claude").map(v => ({ name: v.name, ...brief(v) })) };
      if (left && JSON.stringify(shared("quota.left")) !== JSON.stringify(left)) setShared("quota.left", left);
      if (this.zh === asked) this.zh = out?.zh ?? this.zh;  // the language was switched meanwhile: keep the new one
      this.tellLang();
      this.icons = out?.icons ?? this.icons;
      this.sort = out?.sort ?? this.sort;
      this.failed = r.code !== 0;
      cx.notify();
    });
  }

  // The tool the open tab runs: the focused pane's, else the first one in that tab. None for a plain shell.
  tabTool() {
    const here = panes().filter(p => p.tab === focused()?.tab && APPS[p.app]);
    return APPS[(here.find(p => p.focused) ?? here[0])?.app];
  }

  quota(q, big, on) {
    const ink = c => on ? ON_WHITE[c] : c;
    return h_flex().gap(4).items_center().text_color(ink(tier(q.left)))
      .child(div().text_size(14).child(q.label))
      .child(div().font_family("Helvetica Neue").font_bold().text_size(big ? 22 : 17).child(`${q.left}%`))
      .when(q.level === "fast", el => el.child(div().text_color(ink(LEVEL_COLORS.fast)).child("⚠")))
      .when(Boolean(q.reset), el => el.child(big ? div().font_bold().text_size(17).child(`↻${q.reset}`) : div().opacity(on ? 1 : 0.8).child(`↻${q.reset}`)));
  }

  // A track with a fill for the share of quota left, same colour as the number.
  qbar(q) {
    const t = theme();
    return div().w(300).h(5).rounded(3).bg(t.border).child(div().w(Math.max(3, Math.round(300 * q.left / 100))).h(5).rounded(3).bg(tier(q.left)));
  }

  // A tool's name, with its icon before it unless icons are hidden.
  title(name, on) {
    const icon = this.icons?.[name];
    return h_flex().gap(5).items_center()
      .when(Boolean(icon), el => el.child(image(icon).size(22)))
      .child(div().font_family("Helvetica Neue").font_bold().text_size(17).text_color(on ? ON_WHITE[NAME_COLORS[name]] : NAME_COLORS[name]).child(name));
  }

  // One chat: who, how much of the quota (with a bar against the heaviest one), and what it was asked.
  session(r, top, color) {
    const t = theme();
    return v_flex().gap(2)
      .child(h_flex().gap(8).justify_between()
        .child(div().font_bold().child(r.name))
        .child(h_flex().gap(6).items_center()
          .when(r.tokens > 0, el => el.child(div().text_color(t.muted).text_size(12).child(count(r.tokens))))
          .child(div().font_family("Helvetica Neue").font_bold().child(`${r.pct}%`))))
      .child(div().w(Math.max(4, Math.round(300 * r.pct / (top || 1)))).h(5).rounded(3).bg(color))
      .child(div().text_color(t.muted).text_size(12)
        .child([r.open ? null : (this.zh ? "已關閉的對話" : "closed"), r.when, r.about].filter(Boolean).join(" · ")));
  }

  // Tokens used (coloured like the quota left) and the estimated limit of the window.
  tokens(p) {
    const t = theme(), zh = this.zh, left = p.quotas.find(q => q.label === p.window)?.left ?? 100;
    const num = (n, color) => div().font_family("Helvetica Neue").font_bold().text_size(15).text_color(color).child(n);
    return h_flex().gap(4).items_center().text_color(t.muted).text_size(12)
      .when(zh, el => el.child("已用"))
      .child(num(count(p.tokens), tier(left)))
      .child(zh ? "／總量約" : "of about")
      .child(num(p.limit > 0 ? count(p.limit) : "?", t.foreground))
      .child(zh ? "tokens（含快取）" : "tokens (cache included)");
  }

  // Move the chat list three rows up or down from what is on screen now (wheel scrolling included).
  // ponytail: rows are taken as equal height; that is close enough for a three-row step.
  step(n, by) {
    const row = this.scroll.content_size().height / n, top = this.scroll.offset().y, view = this.scroll.viewport_size().height;
    const first = Math.floor(top / row), last = Math.max(first, Math.ceil((top + view) / row) - 1);
    this.scroll.scroll_to_item(by < 0 ? Math.max(0, first + by) : Math.min(n - 1, last + by));
  }

  // `now` flips the screen at once; the slow python run then fills in the real numbers.
  button(id, label, args, now) {
    const t = theme();
    return div().id(id).px(6).rounded(4).border(1).border_color(t.border).text_size(12).text_color(t.muted)
      .on_click((_e, cx) => { now?.(); cx.notify(); if (args) this.load(cx, ...args); })
      .child(label);
  }

  // The popup a click on a tool opens: every window of that tool, with its trend.
  detail(t) {
    const p = this.tools().find(p => p.name === props().detail) ?? this.live(props().data);
    const all = [...(p?.sessions ?? [])].sort(this.sort === "time" ? (a, b) => b.last - a.last : (a, b) => b.pct - a.pct);
    const rows = all.slice(0, LEVELS[this.lv]);
    const zh = this.zh;
    const more = all.length > rows.length
      ? this.button("more", zh ? `更多（${Math.min(all.length, LEVELS[this.lv + 1])}）` : `more (${Math.min(all.length, LEVELS[this.lv + 1])})`, null, () => { this.lv += 1; })
      : this.lv > 0 ? this.button("less", zh ? "收起" : "less", null, () => { this.lv = 0; this.scroll.scroll_to_item(0); }) : null;
    const others = p?.others ?? [];
    const head = h_flex().justify_between().items_center()
      .child(this.title(props().detail))
      .when(others.length > 0, el => el.child(this.button("accounts", this.others ? (zh ? "回目前帳號" : "this account") : (zh ? `其他帳號（${others.length}）` : `other accounts (${others.length})`), null, () => { this.others = !this.others; })));
    const box = v_flex().size_full().p(14).gap(10).bg(t.popover).text_size(14).child(head)
      .when(Boolean(p?.account), el => el.child(div().text_color(t.muted).text_size(12).child(this.others ? (zh ? `目前：${mask(p.account)}` : `now: ${mask(p.account)}`) : mask(p.account))));
    // Other accounts: what each showed the last time it was signed in.
    if (this.others) return box.child(v_flex().id("others").gap(14).flex_1().min_h(0).overflow_y_scroll()
      .children(others.map(o => v_flex().gap(4)
        .child(div().font_bold().child(mask(o.account)))
        .child(div().text_color(t.muted).text_size(12).child(zh ? `記錄於 ${o.seen}` : `seen ${o.seen}`))
        .child(v_flex().gap(6).children(o.quotas.map(q => v_flex().gap(2).child(this.quota(q, true)).child(this.qbar(q))))))));
    return box
      .child(h_flex().gap(6)
        .child(this.button("pick", this.zh ? "換成我的圖" : "use my image", ["--pick-icon", props().detail]))
        .child(this.button("reset", this.zh ? "還原頭像" : "default icon", ["--reset-icon", props().detail]))
        .child(this.button("sort", this.sort === "time" ? (this.zh ? "改依用量排序" : "sort by usage") : (this.zh ? "改依時間排序" : "sort by time"), ["--toggle-sort"], () => { this.sort = this.sort === "time" ? "usage" : "time"; })))
      .when(!p?.quotas.length, el => el.child(div().text_color(t.muted).child(p ? (this.zh ? "還沒有資料" : "no data yet") : "…")))
      .children((p?.quotas ?? []).map(q => v_flex().gap(2)
        .child(this.quota(q, true))
        .child(this.qbar(q))
        .children(q.lines.map((line, i) => div().text_color(i === 0 && q.level ? LEVEL_COLORS[q.level] : t.muted).when(i === 0, el => el.font_bold()).child(line)))))
      .when(rows.length > 0, el => el.child(h_flex().gap(8).items_center().justify_between()
        .child(div().font_bold().child(zh ? `誰用掉最多（${p.window}，估算）` : `who used the most (${p.window}, est.)`))
        .child(h_flex().gap(6)
          .when(Boolean(more), e => e.child(more))
          .when(rows.length > 5, e => e
            .child(this.button("up", "▲", null, () => this.step(rows.length, -3)))
            .child(this.button("down", "▼", null, () => this.step(rows.length, 3)))))))
      .when(rows.length > 0 && p.tokens > 0, el => el.child(this.tokens(p)))
      .when(rows.length > 0, el => el.child(v_flex().id("rows").gap(8).flex_1().min_h(0).overflow_y_scroll().track_scroll(this.scroll)
        .children(rows.map(r => this.session(r, Math.max(...rows.map(x => x.pct)), NAME_COLORS[p.name])))));
  }

  render(cx) {
    const t = theme();
    if (props()?.detail) return this.detail(t);
    // Another terminal, or its agent started / finished a reply: the saved numbers show at once, fresh ones follow.
    const at = focused()?.terminal;
    const now = at && `${at} ${agents().find(a => a.address === at)?.status}`;
    if (now && now !== this.seen) { if (this.seen) { this.quick(cx); this.load(cx); } this.seen = now; }
    const zh = this.zh ?? Boolean(props()?.zh);
    const note = this.failed ? (zh ? "額度：python3 執行失敗" : "quota: python3 failed") : !this.usage ? (zh ? "讀取額度…" : "quota…") : !this.usage.length ? (zh ? "額度：沒找到支援的工具" : "quota: no supported tool found") : null;
    const open = this.tabTool(), soft = p => p.name === open ? "#1f2937" : t.muted;
    return h_flex().size_full().px(14).gap(8).items_center().justify_end().bg(t.chrome).border_t(1).border_color(t.border).text_size(15)
      .when(Boolean(note), el => el.child(div().text_color(t.muted).child(note)))
      .children(this.tools().map(p => h_flex().id(p.name).gap(10).items_center().h(25).px(8).rounded(6)
        .when(p.name === open, el => el.bg("#ffffff"))
        .on_click(() => openOverlay({ mod: "quota-bar", props: { detail: p.name, dir: this.dir, zh, sort: this.sort, icons: this.icons, data: p }, kind: "popup", width: 340, height: p.sessions?.length || p.others?.length ? 640 : 360 }))
        .child(this.title(p.name, p.name === open))
        .children(p.quotas.map(q => this.quota(q, false, p.name === open)))
        .when(Boolean(p.current), el => el.child(div().text_color(soft(p)).child(`${this.zh ? "最近對話" : "last chat"} ≈${p.current.pct}%`)))
        .when(!p.quotas.length, el => el.child(div().text_color(soft(p)).child(zh ? "還沒有資料" : "no data yet")))))
      .child(this.button("icons", "Icon", ["--toggle-icons"]))
      .child(this.button("lang", zh ? "EN" : "中", ["--lang", zh ? "en" : "zh"], () => { this.zh = !zh; this.tellLang(); }));
  }
}
