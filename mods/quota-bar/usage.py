# Prints Claude / Codex / Antigravity quota left, and how fast it is going, as JSON. `--zh` for Chinese.
import calendar, glob, json, os, shutil, subprocess, sys, tempfile, time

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
save("history", history)
print(json.dumps({"zh": ZH, "tools": result}, ensure_ascii=False))
