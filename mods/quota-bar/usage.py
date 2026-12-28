# Prints one line of Claude / Codex quota left, for the Herdr tab bar.
import glob, json, os, time

HOME = os.path.expanduser("~")
CACHE = HOME + "/.cache/herdr-quota-bar.json"

def part(label, win, used_key, fmt):
    used, reset = win[used_key], win["resets_at"]
    if reset <= time.time():
        return f"{label} 100%"
    return f"{label} {round(100 - used)}% ↻{time.strftime(fmt, time.localtime(reset))}"

def claude():
    try:
        src = HOME + "/.claude/statusline_input.json"
        rl = json.load(open(src))["rate_limits"]
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        json.dump(rl, open(CACHE, "w"))
    except Exception:  # new session with no rate_limits yet: keep the last one
        rl = json.load(open(CACHE))
    return "Claude " + " · ".join([part("5h", rl["five_hour"], "used_percentage", "%H:%M"),
                                   part("週", rl["seven_day"], "used_percentage", "%m/%d")])

def codex():
    files = sorted(glob.glob(HOME + "/.codex/sessions/*/*/*/*.jsonl"), key=os.path.getmtime, reverse=True)
    for f in files[:5]:
        for line in reversed(open(f, errors="ignore").readlines()):
            if '"rate_limits":{' in line:
                rl = json.loads(line)["payload"]["rate_limits"]
                return "Codex " + " · ".join([part("5h", rl["primary"], "used_percent", "%H:%M"),
                                              part("週", rl["secondary"], "used_percent", "%m/%d")])
    raise LookupError

out = []
for name, fn in (("Claude", claude), ("Codex", codex)):
    try:
        out.append(fn())
    except Exception:
        out.append(name + " ?")
print("剩 " + "  |  ".join(out))
