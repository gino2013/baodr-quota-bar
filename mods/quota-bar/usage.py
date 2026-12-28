# Prints Claude / Codex / Antigravity quota left, and how fast it is going, as JSON. `--zh` for Chinese.
import calendar, glob, json, os, re, shutil, subprocess, sys, tempfile, time

HOME = os.path.expanduser("~")
CACHE = HOME + "/.cache/herdr-quota-bar"
# Language: --lang zh|en (the bar's button) is remembered; otherwise the saved one, else --zh.
try:
    if "--lang" in sys.argv:
        os.makedirs(CACHE, exist_ok=True)
        open(CACHE + "/lang", "w").write(sys.argv[sys.argv.index("--lang") + 1])
    ZH = open(CACHE + "/lang").read() == "zh"
except OSError:
    ZH = "--zh" in sys.argv
WEEK = "週" if ZH else "7d"
AGY = shutil.which("agy") or HOME + "/.local/bin/agy"

# Icons: --toggle-icons shows/hides them, --pick-icon NAME asks for an image, --reset-icon NAME restores ours.
MOD = os.path.dirname(os.path.abspath(__file__))
CUSTOM = MOD + "/icons/custom"

def arg(flag):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else None

def pick_icon(name, source=None):
    source = source or subprocess.run(["osascript", "-e", 'POSIX path of (choose file of type {"public.image"})'],
                                      capture_output=True, text=True).stdout.strip()
    if not source:  # cancelled
        return
    os.makedirs(CUSTOM, exist_ok=True)
    new = f"{CUSTOM}/{name}-{int(time.time())}.png"  # the app caches images by path
    old = glob.glob(f"{CUSTOM}/{name}-*.png")
    if subprocess.run(["sips", "-s", "format", "png", "-Z", "96", source, "--out", new], capture_output=True).returncode == 0:
        for f in old:
            if f != new:
                os.remove(f)

def icons():
    if "--toggle-icons" in sys.argv:
        os.makedirs(CACHE, exist_ok=True)
        hidden = CACHE + "/icons-off"
        os.remove(hidden) if os.path.exists(hidden) else open(hidden, "w").close()
    for flag in ("--pick-icon", "--reset-icon"):
        name = arg(flag)
        if name in ("Claude", "Codex", "Antigravity"):
            if flag == "--pick-icon":
                pick_icon(name, arg("--from"))
            else:
                for f in glob.glob(f"{CUSTOM}/{name}-*.png"):
                    os.remove(f)
    if os.path.exists(CACHE + "/icons-off"):
        return {}
    path = lambda n: (sorted(glob.glob(f"{CUSTOM}/{n}-*.png")) or [f"{MOD}/icons/{n}.png"])[-1]
    return {n: "mods/quota-bar/" + os.path.relpath(path(n), MOD) for n in ("Claude", "Codex", "Antigravity")}

def quota(label, left, reset, seconds):
    if reset <= time.time():
        return {"label": label, "left": 100, "reset": "", "at": 0, "seconds": seconds}
    fmt = "%H:%M" if reset - time.time() < 86400 else "%m/%d"
    return {"label": label, "left": round(left), "reset": time.strftime(fmt, time.localtime(reset)), "at": reset, "seconds": seconds}

def save(name, data):
    os.makedirs(CACHE, exist_ok=True)
    json.dump(data, open(f"{CACHE}/{name}.json", "w"))

def load(name):
    return json.load(open(f"{CACHE}/{name}.json"))

def claude():
    try:
        rl = json.load(open(HOME + "/.claude/statusline_input.json"))["rate_limits"]
        save("claude", rl)
    except Exception:  # a new session has no rate_limits yet: keep the last one
        rl = load("claude")
    return [quota(label, 100 - rl[key]["used_percentage"], rl[key]["resets_at"], seconds)
            for key, label, seconds in (("five_hour", "5h", 18000), ("seven_day", WEEK, 604800)) if rl.get(key)]

def sessions(left, reset):
    """Tokens each Claude Code session used in the current 5h window, and its estimated share of the quota."""
    start, found, seen = reset - 18000, {}, set()
    # ponytail: rereads every transcript touched in the window on each call; cache by mtime if it gets slow.
    for f in glob.glob(HOME + "/.claude/projects/**/*.jsonl", recursive=True):
        try:  # transcripts written under sudo are closed to other users
            if os.path.getmtime(f) < start:
                continue
            lines = open(f, errors="ignore").readlines()
        except OSError:
            return []  # shares worked out from only part of the chats would be too high
        for line in lines:
            if not any(k in line for k in ('"usage"', '-title"', '"lastPrompt"')):
                continue
            try:
                d = json.loads(line)
                sid = d.get("sessionId")
                s = found.setdefault(sid, {"tokens": 0, "weight": 0, "last": "", "title": "", "prompt": "", "about": ""})
                s["title"] = d.get("customTitle") or d.get("aiTitle") or s["title"]
                s["prompt"] = d.get("lastPrompt") or s["prompt"]
                # "ok", "2" or a slash command says nothing about the chat: keep the last real request.
                said = " ".join(re.sub(r"\[Image #\d+\]", "", d.get("lastPrompt") or "").split())
                if len(said) >= 8 and not said.startswith("/"):
                    s["about"] = said
                m = d.get("message")
                u = m.get("usage") if isinstance(m, dict) else None
                at = d.get("timestamp", "")
                # One reply spans several lines, and a branched session copies its parent's: count each once.
                if not u or m.get("id") in seen or calendar.timegm(time.strptime(at[:19], "%Y-%m-%dT%H:%M:%S")) < start:
                    continue
                seen.add(m.get("id"))
                i, o, r, w = (u.get(k) or 0 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                # ponytail: API price ratios stand in for how the plan counts; tune here if the estimate drifts.
                model = next((v for k, v in (("haiku", 0.33), ("opus", 1.67), ("fable", 3.3)) if k in m.get("model", "")), 1)
                s["tokens"] += i + o + r + w
                s["weight"] += model * (i + 5 * o + 0.1 * r + 2 * w)
                s["last"] = max(s["last"], at)
            except (ValueError, KeyError, AttributeError):
                continue
    total = sum(s["weight"] for s in found.values())
    short = lambda n: f"{n / 1e6:.1f}M" if n >= 1e6 else f"{round(n / 1e3)}k"
    hhmm = lambda t: time.strftime("%H:%M", time.localtime(calendar.timegm(time.strptime(t[:19], "%Y-%m-%dT%H:%M:%S"))))
    # The time tells branched sessions apart: they share a title.
    return [{"name": f"{hhmm(s['last'])} " + " ".join((s["title"] or s["prompt"] or str(sid)[:8]).split())[:14], "tokens": short(s["tokens"]),
             "about": s["about"][:22],
             "pct": round(s["weight"] / total * (100 - left), 1), "last": s["last"]}
            for sid, s in sorted(found.items(), key=lambda x: -x[1]["weight"]) if s["tokens"]]

def codex():
    files = sorted(glob.glob(HOME + "/.codex/sessions/*/*/*/*.jsonl"), key=os.path.getmtime, reverse=True)
    for f in files[:5]:
        for line in reversed(open(f, errors="ignore").readlines()):
            if '"rate_limits":{' in line:
                rl = json.loads(line)["payload"]["rate_limits"]
                out = []
                for w in (rl.get("primary"), rl.get("secondary")):
                    if w:
                        minutes = w.get("window_minutes") or 0
                        label = WEEK if minutes == 10080 else f"{round(minutes / 60)}h"
                        out.append(quota(label, 100 - w["used_percent"], w["resets_at"], minutes * 60))
                return out
    raise LookupError

def agy_run(*args):
    with tempfile.TemporaryDirectory() as tmp:
        return subprocess.run([AGY, *args], cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=25, env={**os.environ, "BROWSER": "false"}).stdout

def antigravity():
    path = CACHE + "/agy.json"
    if not os.path.exists(path) or time.time() - os.path.getmtime(path) > 300:  # the call takes seconds
        try:
            # Older versions would send "/usage" to the model as a prompt.
            version = tuple(int(x) for x in agy_run("--version").strip().split()[-1].split("."))
            assert version >= (1, 1, 11)
            out = agy_run("-p", "/usage", "--output-format", "json")
            line = next(l for l in out.splitlines() if l.startswith("{"))
            save("agy", json.loads(line)["command"]["data"]["groups"])
        except Exception:
            save("agy", load("agy") if os.path.exists(path) else [])
    groups = load("agy")
    out = []
    for g in groups:
        for b in g["buckets"]:
            label = WEEK if b["window"] == "weekly" else b["window"]
            if len(groups) > 1:
                label = f"{g['name'].split()[0]} {label}"
            reset = calendar.timegm(time.strptime(b["reset_time"][:19], "%Y-%m-%dT%H:%M:%S"))
            out.append(quota(label, 100 * b["remaining_fraction"], reset, 604800 if b["window"] == "weekly" else 18000))
    return out

def pace(history, key, q):
    """Records a sample, then says whether this window will last until it resets."""
    now = time.time()
    # Samples from before a reset don't count. Stored only on change or every 10 minutes.
    samples = [s for s in history.get(key, []) if now - s[0] < 86400 and abs(s[2] - q["at"]) < 120]
    if not samples or samples[-1][1] != q["left"] or now - samples[-1][0] > 600:
        samples.append([now, q["left"], q["at"]])
    history[key] = samples

    def recent(seconds):  # (percent dropped, seconds actually covered)
        before = [s for s in samples if s[0] <= now - seconds]
        base = before[-1] if before else samples[0]
        return max(0, base[1] - q["left"]), min(seconds, now - base[0])

    q["level"], q["lines"] = "", []
    remain = q["at"] - now
    elapsed = q["seconds"] - remain
    # A window barely begun and barely used says nothing yet: 1% in the first hour of a week.
    if remain <= 0 or elapsed < 600 or (elapsed < q["seconds"] * 0.05 and q["left"] > 90):
        q["lines"] = ["週期剛開始" if ZH else "window just started"]
        return
    used, (drop, span) = 100 - q["left"], recent(3600 if q["seconds"] <= 86400 else 86400)
    # Recent speed once there is enough of it, otherwise the average since the window began.
    rate = drop / span if span >= 1800 else used / elapsed
    end = q["left"] - rate * remain
    unit, per = (3600, "小時" if ZH else "hour") if q["seconds"] <= 86400 else (86400, "天" if ZH else "day")
    if end < 0 or q["left"] == 0:
        empty = now + (q["left"] / rate if rate else 0)
        t = time.strftime("%H:%M" if empty - now < 86400 else "%m/%d %H:%M", time.localtime(empty))
        q["level"], verdict = "fast", f"太快了：約 {t} 就用完" if ZH else f"too fast: empty around {t}"
    elif end < 20:
        q["level"], verdict = "tight", f"剛剛好：重置時約剩 {round(end)}%" if ZH else f"tight: about {round(end)}% left at reset"
    else:
        q["level"], verdict = "ok", f"很充裕：重置時約剩 {round(end)}%" if ZH else f"plenty: about {round(end)}% left at reset"
    lines = [verdict]
    safe = q["left"] * unit / max(remain, unit)
    now_rate = rate * unit
    lines.append(f"目前每{per} {now_rate:.0f}%，可用到每{per} {safe:.0f}%" if ZH else f"now {now_rate:.0f}%/{per}, can afford {safe:.0f}%/{per}")
    left_text = f"{int(remain // 86400)} 天 {int(remain % 86400 // 3600)} 小時" if ZH else f"{int(remain // 86400)}d {int(remain % 86400 // 3600)}h"
    if remain < 86400:
        left_text = f"{int(remain // 3600)} 小時 {int(remain % 3600 // 60)} 分" if ZH else f"{int(remain // 3600)}h {int(remain % 3600 // 60)}m"
    lines.append(f"距離重置 {left_text}" if ZH else f"resets in {left_text}")
    if span >= 60:
        d15 = recent(900)[0]
        since = int(span // 60)
        lines.append(f"最近 15 分掉 {d15}%，{since} 分鐘掉 {drop}%" if ZH else f"down {d15}% in 15m, {drop}% in {since}m")
    q["lines"] = lines

result = []
try:
    history = load("history")
except Exception:
    history = {}
for name, installed, fn in (("Claude", os.path.isdir(HOME + "/.claude"), claude),
                            ("Codex", os.path.isdir(HOME + "/.codex"), codex),
                            ("Antigravity", os.path.exists(AGY), antigravity)):
    if installed:
        try:
            quotas = fn()
        except Exception:
            quotas = []
        for q in quotas:
            pace(history, f"{name} {q['label']}", q)
        result.append({"name": name, "quotas": quotas})
        five = next((q for q in quotas if q["label"] == "5h" and q["at"]), None)
        if name == "Claude" and five:
            rows = sessions(five["left"], five["at"])
            result[-1]["sessions"] = rows[:5]
            result[-1]["current"] = max(rows, key=lambda r: r["last"], default=None)
save("history", history)
print(json.dumps({"zh": ZH, "icons": icons(), "tools": result}, ensure_ascii=False))
