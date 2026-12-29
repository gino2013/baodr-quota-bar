# Prints Claude / Codex / Antigravity quota left, and how fast it is going, as JSON. `--zh` for Chinese.
import base64, calendar, datetime, fcntl, functools, glob, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, time

sys.dont_write_bytecode = True  # a run as root must not leave files the app user cannot replace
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
# --quick ~/.claude2: only the numbers of that account and of Codex, in a fraction of a second. The bar asks for it every few seconds.
QUICK = sys.argv[sys.argv.index("--quick") + 1] if "--quick" in sys.argv else ""
# Herdr runs one copy per bar, all on the same timer: the first one reads everything, the rest wait for it and reuse its answer.
if not set(sys.argv[1:]) - {"--zh"}:
    try:
        os.makedirs(CACHE, exist_ok=True)
        LOCK = open(CACHE + "/lock", "w")  # held until this process ends
        fcntl.flock(LOCK, fcntl.LOCK_EX)
        if 0 <= time.time() - os.path.getmtime(CACHE + "/last.json") < 30:
            last = open(CACHE + "/last.json").read()
            d = json.loads(last)
            if d["zh"] == ZH and "models" in d:  # another copy sharing this cache may not write the letters
                print(last)
                sys.exit()
    except (OSError, ValueError, KeyError):  # no answer yet, or not ours to open: read it ourselves
        pass
# One config dir per signed-in account (CLAUDE_CONFIG_DIR=~/.claude2 claude). CLAUDE is the one being read; the main loop sets it.
CLAUDE_DIRS = sorted(d for d in glob.glob(HOME + "/.claude*") if os.path.isdir(d + "/sessions") or os.path.isdir(d + "/projects"))
CLAUDE = HOME + "/.claude"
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

def sort_mode():
    flag = CACHE + "/sort-time"
    if "--toggle-sort" in sys.argv:
        os.makedirs(CACHE, exist_ok=True)
        os.remove(flag) if os.path.exists(flag) else open(flag, "w").close()

def saved_sort():
    return "time" if os.path.exists(CACHE + "/sort-time") else "usage"

sort_mode()

def change_icons():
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

def icons():
    if os.path.exists(CACHE + "/icons-off"):
        return {}
    path = lambda n: (sorted(glob.glob(f"{CUSTOM}/{n}-*.png")) or [f"{MOD}/icons/{n}.png"])[-1]
    return {n: "mods/quota-bar/" + os.path.relpath(path(n), MOD) for n in ("Claude", "Codex", "Antigravity")}

change_icons()
# A click on icons or sort order changes no numbers: answer with the last ones at once. A full reading takes many seconds,
# and a few clicks in a row would use up the programs Herdr runs at a time, so that every other mod waits.
if {"--lang", "--toggle-icons", "--pick-icon", "--reset-icon", "--toggle-sort"} & set(sys.argv):
    try:
        read_at = os.stat(CACHE + "/last.json")
        last = json.load(open(CACHE + "/last.json"))
        last.update(icons=icons(), sort=saved_sort())
        with open(f"{CACHE}/last.{os.getpid()}", "w") as f:
            json.dump(last, f, ensure_ascii=False)
        os.utime(f.name, ns=(read_at.st_atime_ns, read_at.st_mtime_ns))  # the numbers are as old as they were
        os.replace(f.name, CACHE + "/last.json")
        print(json.dumps({**last, "zh": ZH}, ensure_ascii=False))
        sys.exit()
    except (OSError, ValueError, KeyError):  # no answer yet: read everything
        pass

def quota(label, left, reset, seconds):
    if reset <= time.time():
        return {"label": label, "left": 100, "reset": "", "at": 0, "seconds": seconds}
    fmt = "%H:%M" if reset - time.time() < 86400 else "%m/%d"
    return {"label": label, "left": round(left), "reset": time.strftime(fmt, time.localtime(reset)), "at": reset, "seconds": seconds}

def save(name, data):
    os.makedirs(CACHE, exist_ok=True)
    tmp = f"{CACHE}/{name}.{os.getpid()}"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, f"{CACHE}/{name}.json")  # the quick look and the full one can run at the same time

def load(name):
    return json.load(open(f"{CACHE}/{name}.json"))

# Optional ~/.config/herdr-quota-bar.json: {"spend_accounts": ["me@company.com"], "spend_cap_usd": 100, "spend_already_used_usd": 0}
# Accounts listed there show "month N%" (budget left, resets 1st 00:00 UTC) instead of 5h / weekly.
try:
    _cfg = json.load(open(HOME + "/.config/herdr-quota-bar.json"))
except Exception:
    _cfg = {}
SPEND_ACCOUNTS = _cfg.get("spend_accounts", [])
CAP_USD, SEEN_USD = _cfg.get("spend_cap_usd", 100), _cfg.get("spend_already_used_usd", 0)

def per_dir(name):
    """Cache name for the current config dir: "claude" for ~/.claude, "claude.claude2" for ~/.claude2."""
    return name if CLAUDE == HOME + "/.claude" else name + os.path.basename(CLAUDE)

def claude_acct():
    """Email of the current config dir's account, written by its statusline command (.claude.json is private to the user who runs Claude Code)."""
    for f in [CLAUDE + "/statusline_acct"] + ([CACHE + "/acct"] if CLAUDE == HOME + "/.claude" else []):  # the second is where older setups wrote it
        try:
            return open(f).read().strip()
        except OSError:
            pass
    return ""

def transcripts(me):
    """Every chat file that may belong to `me`: an account can have been signed in under several config dirs."""
    return [f for d in (CLAUDE_DIRS if me else [CLAUDE]) for f in glob.glob(d + "/projects/**/*.jsonl", recursive=True)]

def spend():
    """Accounts billed by usage (enterprise) have no % limits: show what is left of CAP_USD this month, from ccusage, cached 5 min.
    ccusage can't tell accounts apart, so we count only the growth since the first call this month."""
    import calendar, subprocess
    u = time.gmtime()
    start = calendar.timegm((u.tm_year, u.tm_mon, 1, 0, 0, 0))
    end = calendar.timegm((u.tm_year + (u.tm_mon == 12), u.tm_mon % 12 + 1, 1, 0, 0, 0))
    f = CACHE + "/spend.json"
    try:
        c = json.load(open(f))
        if c["start"] != start:
            raise ValueError
    except Exception:
        c = {"start": start, "base": None, "total": 0, "at": 0}
    try:
        me = load(per_dir("acct_uuid"))["uuid"] if QUICK else account_id()
    except Exception:
        me = account_id()
    if c.get("me") != me:
        c = {"start": start, "base": None, "total": 0, "at": 0, "me": me}
    cal = arg("--calibrate")  # --calibrate 96.15: the amount the billing page says is used; the gap to our count is kept for this month
    if cal:
        c["at"] = 0
    if time.time() - c["at"] > 300 and not (QUICK and c["base"] is not None):
        # Herdr starts us with a short PATH: add where npm / nvm / Homebrew put ccusage and node
        dirs = sorted(glob.glob(HOME + "/.nvm/versions/node/*/bin")) + ["/opt/homebrew/bin", "/usr/local/bin"]
        env = dict(os.environ, PATH=os.pathsep.join(dirs + [os.environ.get("PATH", "")]))
        try:
            tmp = tempfile.mkdtemp()
            if me:  # ccusage cannot tell accounts apart, but it reads what is in CLAUDE_CONFIG_DIR: give it only this account's chats
                for t in transcripts(me):
                    try:
                        if os.path.getmtime(t) < start or me not in file_accounts(open(t, errors="ignore").readlines()):
                            continue
                    except OSError:  # a transcript closed to this user cannot be told apart: leave it out
                        continue
                    dst = tmp + "/projects/" + t.split("/projects/", 1)[1]
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    os.symlink(t, dst)
                env["CLAUDE_CONFIG_DIR"] = tmp
            out = subprocess.run(["nice", "-n", "19", "ccusage", "daily", "--since", time.strftime("%Y%m%d", time.localtime(start)), "--json"],
                             capture_output=True, text=True, timeout=120, env=env).stdout
            shutil.rmtree(tmp, ignore_errors=True)
            c["total"] = sum(d["totalCost"] for d in json.loads(out)["daily"])
        except Exception:  # ccusage missing / slow: show the last known number, retry soon
            c["at"] = time.time() - 240
            if c["base"] is None:
                raise
        else:
            seen = SEEN_USD
            try:
                k = load("calibration")
                if k["start"] == start and k["me"] == me:
                    seen = k["seen"]
            except Exception:  # none yet: fall back to the config value
                pass
            if cal:
                seen = round(float(cal) - c["total"], 2)
                save("calibration", {"start": start, "me": me, "seen": seen, "at": time.time()})
            if me:
                c["base"] = -seen  # this account's own spend, plus what was already used before we looked
            elif c["base"] is None:
                c["base"] = c["total"] - seen
            c["at"] = time.time()
        json.dump(c, open(f, "w"))
    used = c["total"] - c["base"]
    q = quota("月" if ZH else "mo", 0 if limit_hit(transcripts(me), me, start) else max(0, 100 - used / CAP_USD * 100), end, end - start)
    q["spent"] = round(used, 2)
    return [q]

def limit_hit(files, me, start):
    """True when the account's newest answer since `start` is "You've hit your individual spend limit": our own count is only an estimate, that is a fact.
    An ordinary answer after it means the limit was raised. Reads only what was added to each chat since the last time."""
    try:
        known = load("limit")
    except Exception:
        known = {}
    now = {}
    for f in files:
        try:
            st = os.stat(f)
            if st.st_mtime < start:
                continue
            k = known.get(f)
            if not k or k["size"] > st.st_size:
                k = {"size": 0, "who": "", "said": {}}  # said: {account: [last limit message, last ordinary answer]}
            if k["size"] < st.st_size:
                with open(f, "rb") as h:
                    h.seek(k["size"])
                    new = h.read()
                new = new[:new.rfind(b"\n") + 1]  # a line still being written waits for the next time
                k["size"] += len(new)
                for l in new.splitlines():
                    if b'"accountUuid"' not in l and (b'"type":"assistant"' not in l.replace(b": ", b":", 9) or b'"timestamp"' not in l):
                        continue
                    try:
                        d = json.loads(l)
                    except ValueError:
                        continue
                    if d.get("accountUuid"):
                        if not k["who"] and "" in k["said"]:  # what was said before the first name belongs to that name
                            k["said"][d["accountUuid"]] = k["said"].pop("")
                        k["who"] = d["accountUuid"]
                    if d.get("type") == "assistant" and d.get("timestamp"):
                        bad = bool(d.get("isApiErrorMessage"))
                        if not bad or "spend limit" in json.dumps(d.get("message")):  # another error says nothing about the budget
                            k["said"].setdefault(k["who"], ["", ""])[0 if bad else 1] = d["timestamp"]
            now[f] = k
        except OSError:
            continue
    if now != known:
        save("limit", {**known, **now} if QUICK else now)
    said = [v for k in now.values() for who, v in k["said"].items() if not me or who == me]
    hit, ok = (max((v[n] for v in said), default="") for n in (0, 1))
    return hit > ok and hit >= time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(start))

def account_id():
    """accountUuid of the signed-in Claude account, or "" when unknown. Transcripts name the account; ~/.claude.json is private to whoever runs Claude Code."""
    acct = claude_acct()
    try:
        for line in reversed(open(json.load(open(CLAUDE + "/statusline_input.json"))["transcript_path"], errors="ignore").readlines()[-300:]):
            if '"accountUuid"' in line:
                uid = json.loads(line).get("accountUuid")
                if uid:
                    save(per_dir("acct_uuid"), {"acct": acct, "uuid": uid})
                    return uid
    except Exception:
        pass
    try:
        c = load(per_dir("acct_uuid"))
        return c["uuid"] if c["acct"] == acct else ""
    except Exception:
        return ""

def file_accounts(lines):
    found = set()
    for l in lines:
        if '"accountUuid"' in l:
            try:
                found.add(json.loads(l).get("accountUuid"))
            except ValueError:
                pass
    return found

def claude():
    acct = claude_acct()
    if acct and acct in SPEND_ACCOUNTS:
        return spend()
    try:
        rl = json.load(open(CLAUDE + "/statusline_input.json"))["rate_limits"]
        try:  # an older chat of the same account writes its old numbers now and then: within one window, use only goes up
            # ponytail: a limit given back early without a new reset time shows only in the next window
            old = load(per_dir("claude"))
            for k in ("five_hour", "seven_day"):
                if old.get("acct") == acct and rl.get(k) and old.get(k) and abs(old[k]["resets_at"] - rl[k]["resets_at"]) < 120:
                    rl[k]["used_percentage"] = max(rl[k]["used_percentage"], old[k]["used_percentage"])
        except (OSError, ValueError, KeyError):
            pass
        save(per_dir("claude"), dict(rl, acct=acct))
    except Exception:  # a new session has no rate_limits yet: keep the last one, but never another account's
        rl = load(per_dir("claude"))
        if rl.get("acct", acct) != acct:
            return spend()
    return [quota(label, 100 - rl[key]["used_percentage"], rl[key]["resets_at"], seconds)
            for key, label, seconds in (("five_hour", "5h", 18000), ("seven_day", WEEK, 604800)) if rl.get(key)]

def claude_chats(start):
    """Tokens each Claude Code session used since `start`, for the signed-in account only (chats of other accounts are left out)."""
    found, seen = {}, set()
    me = account_id()
    # ponytail: rereads every transcript touched in the window on each call; cache by mtime if it gets slow.
    for f in transcripts(me):
        try:  # transcripts written under sudo are closed to other users
            if os.path.getmtime(f) < start:
                continue
            lines = open(f, errors="ignore").readlines()
        except OSError:
            return {}  # shares worked out from only part of the chats would be too high
        if me and me not in file_accounts(lines):
            continue
        for line in lines:
            if not any(k in line for k in ('"usage"', '-title"', '"lastPrompt"')):
                continue
            try:
                d = json.loads(line)
                sid = d.get("sessionId")
                s = found.setdefault(sid, {"tokens": 0, "weight": 0, "last": "", "title": "", "prompt": "", "about": ""})
                # A branch's auto title is its first message, often "/clear (Branch 5)": a slash title names nothing.
                ct = d.get("customTitle") or ""
                s["custom"] = ct if ct and not ct.startswith("/") else s.get("custom", "")
                s["ai"] = d.get("aiTitle") or s.get("ai", "")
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
    tabs = claude_tabs()[0]
    for sid, s in found.items():
        s["title"] = s.get("custom") or s.get("ai") or s["about"] or s["prompt"]
        s["id"] = str(sid)[:8]
        s["tab"] = tabs.get(sid)
        s["last"] = calendar.timegm(time.strptime(s["last"][:19], "%Y-%m-%dT%H:%M:%S")) if s["last"] else 0
    return found

def model_letter(cfg, sid):
    """First letter of the model that last answered in this chat ("O" for claude-opus-…), or "" before the first answer."""
    for f in glob.glob(f"{cfg}/projects/*/{sid}.jsonl"):
        with open(f, "rb") as h:
            h.seek(max(0, os.path.getsize(f) - 262144))  # the tail is enough: the newest answer is near the end
            found = re.findall(rb'"model":"claude-([a-z])', h.read())
        if found:
            return found[-1].decode().upper()
    return ""

@functools.lru_cache(None)
def claude_tabs():
    """({session id: Herdr tab name}, {terminal address: config dir}, {terminal address: model letter}) for the chats open right now; empty without Herdr.
    The second is None when Herdr did not answer, so the bar keeps the map it had."""
    hc = shutil.which("hc") or HOME + "/.local/bin/herdr-core"
    if not os.path.exists(hc):
        return {}, {}, {}
    try:
        run = lambda *a: subprocess.run(a, capture_output=True, text=True, timeout=10).stdout
        where = {}
        for t in json.loads(run(hc, "ls"))["terminals"]:
            try:
                where[json.loads(run(hc, "get", t["address"]))["pid"]] = (t["where"].split(" / ")[-1], t["address"])
            except (ValueError, KeyError):  # closed since the list was made: leave out this one only
                continue
        parent = dict(map(int, line.split()) for line in run("ps", "-axo", "pid=,ppid=").splitlines())
        out, terms, models, keep = {}, {}, {}, {}
        try:  # "terminal pid" -> letter, so a chat just cleared keeps the last one; a restarted Claude may use another model
            last = load("letters")
        except (OSError, ValueError):
            last = {}
        for f in glob.glob(HOME + "/.claude*/sessions/*.json"):
            try:
                d = json.load(open(f))
            except (OSError, ValueError):
                continue
            pid = d["pid"]
            while pid > 1 and pid not in where:  # claude runs under the terminal's shell, sometimes via sudo
                pid = parent.get(pid, 0)
            if pid in where:
                out[d["sessionId"]], address = where[pid]
                terms[address] = os.path.dirname(os.path.dirname(f))
                key = f"{address} {d['pid']}"
                models[address] = model_letter(terms[address], d["sessionId"]) or last.get(key, "")
                if models[address]:
                    keep[key] = models[address]
        save("letters", keep)  # only what is open now, so closed tabs drop out
        return out, terms, models
    except Exception:
        return {}, None, None

def codex_chats(start):
    names = {}
    try:
        for line in open(HOME + "/.codex/session_index.jsonl", errors="ignore"):
            d = json.loads(line)
            names[d["id"]] = d.get("thread_name")
    except (OSError, ValueError):
        pass
    found, seen = {}, set()
    for f in glob.glob(HOME + "/.codex/sessions/*/*/*/*.jsonl"):
        if os.path.getmtime(f) < start:
            continue
        sid = f[-42:-6]  # the file name ends in the thread id
        review = names.get(sid) == "Guardian review"  # Codex checking its own commands: one row for all of them
        if review:
            sid = "review"
        s = found.get(sid) or {"tokens": 0, "weight": 0, "last": 0, "title": names.get(sid) or sid[:8], "about": ""}
        if review:
            s["title"] = "自動審查 auto review"
        for line in open(f, errors="ignore"):
            if '"token_usage_record"' not in line and '"user.text"' not in line:
                continue
            try:
                d = json.loads(line)
                p, at = d["payload"], calendar.timegm(time.strptime(d["timestamp"][:19], "%Y-%m-%dT%H:%M:%S"))
                if d["type"] == "token_usage_record":
                    if at < start or p["response_id"] in seen:
                        continue
                    seen.add(p["response_id"])
                    u = p["usage"]
                    cached = u.get("cached_input_tokens", 0)
                    s["tokens"] += u["total_tokens"]
                    s["weight"] += u["input_tokens"] - cached + 0.1 * cached + 5 * u["output_tokens"]
                    s["last"] = max(s["last"], at)
                elif p.get("role") == "user" and not review:
                    said = " ".join(" ".join(c.get("text", "") for c in p["content"]).split())
                    if len(said) >= 8 and not said.startswith(("/", "<")):
                        s["about"] = said
            except (ValueError, KeyError, TypeError):
                continue
        found[sid] = s
    return found

def fields(data):
    """A protobuf message as {field number: [values]}: enough to read token counts without its schema."""
    out, i = {}, 0
    def varint():
        nonlocal i
        n = shift = 0
        while True:
            byte = data[i]
            i += 1
            n |= (byte & 127) << shift
            shift += 7
            if byte < 128:
                return n
    while i < len(data):
        key = varint()
        wire = key & 7
        if wire == 0:
            value = varint()
        elif wire == 2:
            size = varint()
            value, i = data[i:i + size], i + size
        elif wire in (1, 5):
            value, i = None, i + (8 if wire == 1 else 4)
        else:
            raise ValueError("not protobuf")
        out.setdefault(key >> 3, []).append(value)
    return out

def antigravity_chats(start):
    # ponytail: unpublished format (usage = field 1.4: 2 input, 3 output, 5 cached) and no time per reply,
    # so a chat touched in the window counts whole. Unreadable replies are skipped.
    found = {}
    for root in glob.glob(HOME + "/.gemini/antigravity*/"):
        titles = {}
        try:
            db = sqlite3.connect(f"file:{root}conversation_summaries.db?mode=ro", uri=True)
            titles = {r[0]: r[1:] for r in db.execute("select conversation_id, title, preview from conversation_summaries")}
        except sqlite3.Error:
            pass
        for f in glob.glob(root + "conversations/*.db"):
            # Only the database and unflushed writes: merely reading it touches the -shm and empty -wal files.
            last = max(os.path.getmtime(p) for p in (f, f + "-wal") if os.path.exists(p) and os.path.getsize(p))
            if last < start:
                continue
            sid = os.path.basename(f)[:-3]
            title, preview = titles.get(sid, ("", ""))
            s = found[sid] = {"tokens": 0, "weight": 0, "last": last, "title": title or preview or sid[:8], "about": " ".join(preview.split()) if title else ""}
            try:
                rows = sqlite3.connect(f"file:{f}?mode=ro", uri=True).execute("select data from gen_metadata").fetchall()
            except sqlite3.Error:
                continue
            for (data,) in rows:
                try:
                    u = fields(fields(fields(data)[1][0])[4][0])
                    i, o, c = (u.get(n, [0])[0] for n in (2, 3, 5))
                    s["tokens"] += i + o + c
                    s["weight"] += i + 5 * o + 0.1 * c
                except (ValueError, KeyError, IndexError, TypeError):
                    continue
    return found

def breakdown(found, used):
    """The thirty heaviest chats (the popup sorts them and shows five) and each one's estimated share of the quota used, plus the latest one."""
    total = sum(s["weight"] for s in found.values())
    hhmm = lambda t: time.strftime("%H:%M" if time.time() - t < 86400 else "%m/%d", time.localtime(t))
    rows = []
    for s in sorted(found.values(), key=lambda s: -s["weight"]):
        if s["tokens"]:
            title = " ".join(s["title"].split())[:18] or s.get("id", "")
            # An open chat goes by its tab's name; a closed one by its title.
            rows.append({"name": s.get("tab") or title, "when": hhmm(s["last"]), "open": bool(s.get("tab")),
                         "about": (("" if s["about"].startswith(title) else s["about"]) or (" ".join(s["title"].split()) if s.get("tab") else ""))[:26],
                         "pct": round(s["weight"] / total * used, 1), "tokens": s["tokens"], "last": s["last"]})
    return rows[:30], max(rows, key=lambda r: r["last"], default=None)

def codex():
    files = sorted(glob.glob(HOME + "/.codex/sessions/*/*/*/*.jsonl"), key=os.path.getmtime, reverse=True)
    stamp, windows, hit = "", [], ""  # newest record with numbers, and newest usage-limit error, by timestamp
    for f in files[:5]:
        for line in reversed(open(f, errors="ignore").readlines()):
            if '"codex_error_info":"usage_limit_exceeded"' in line:
                r = json.loads(line)
                p = r.get("payload") or {}
                if p.get("type") == "task_complete" and (p.get("error") or {}).get("codex_error_info") == "usage_limit_exceeded":
                    hit = max(hit, r["timestamp"])
            elif '"rate_limits":{' in line:
                r = json.loads(line)
                rl = r["payload"]["rate_limits"]
                found = [w for w in (rl.get("primary"), rl.get("secondary")) if w]
                if found:  # a record with no windows (primary and secondary both null) says nothing: keep looking
                    if r.get("timestamp", "") >= stamp:
                        stamp, windows = r.get("timestamp", ""), found
                    break
    if not windows:
        raise LookupError
    # A newer usage-limit error means the window with the least left is used up, until that window resets
    full = max(windows, key=lambda w: w["used_percent"])
    blocked = hit > stamp and datetime.datetime.fromisoformat(hit.replace("Z", "+00:00")).timestamp() < full["resets_at"]
    out = []
    for w in windows:
        minutes = w.get("window_minutes") or 0
        label = WEEK if minutes == 10080 else f"{round(minutes / 60)}h"
        used = 100 if blocked and w is full else w["used_percent"]
        out.append(quota(label, 100 - used, w["resets_at"], minutes * 60))
    return out

def agy_run(*args):
    with tempfile.TemporaryDirectory() as tmp:
        return subprocess.run([AGY, *args], cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=25, env={**os.environ, "BROWSER": "false"}).stdout

def utc(text):
    return calendar.timegm(time.strptime(text[:19], "%Y-%m-%dT%H:%M:%S"))

def agy_resets():
    """When the used-up quotas Antigravity ran into will reset, from its "Individual quota reached ... Resets in 142h34m10s" log lines."""
    out = []
    for f in glob.glob(HOME + "/.gemini/antigravity-cli/log/cli-*.log"):
        written = os.path.getmtime(f)
        if time.time() - written > 7 * 86400:
            continue
        for month, day, clock, wait in set(re.findall(r"^E(\d\d)(\d\d) (\d\d:\d\d:\d\d).*?Individual quota reached.*?Resets in ((?:\d+[dhms])+)", open(f, errors="ignore").read(), re.M)):
            # The log has local time and no year: the year the file was last written, or the one before
            for year in (time.localtime(written).tm_year, time.localtime(written).tm_year - 1):
                at = time.mktime(time.strptime(f"{year}-{month}-{day} {clock}", "%Y-%m-%d %H:%M:%S"))
                if at <= written + 60:
                    out.append(at + sum(int(n) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u] for n, u in re.findall(r"(\d+)([dhms])", wait)))
                    break
    return out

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
    # At its limit Antigravity still reports a percent or two left. A bucket with more than 5% was topped up since.
    # Corrected on reading: another installed copy of this script, maybe an older one, shares the saved file.
    low = [b for g in groups for b in g["buckets"] if 0 < b["remaining_fraction"] < 0.05]
    try:
        resets = agy_resets() if low else []
    except Exception:
        resets = []
    for b in low:
        if any(abs(r - utc(b["reset_time"])) < 300 for r in resets):
            b["remaining_fraction"] = 0
    out = []
    for g in groups:
        for b in g["buckets"]:
            label = WEEK if b["window"] == "weekly" else b["window"]
            if len(groups) > 1:
                label = f"{g['name'].split()[0]} {label}"
            out.append(quota(label, 100 * b["remaining_fraction"], utc(b["reset_time"]), 604800 if b["window"] == "weekly" else 18000))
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
        days = (datetime.date.fromtimestamp(empty) - datetime.date.fromtimestamp(now)).days
        t = time.strftime("%H:%M" if days == 0 else ("明天 %H:%M" if ZH else "tomorrow %H:%M") if days == 1 else "%m/%d %H:%M", time.localtime(empty))
        q["level"], verdict = "fast", f"太快了：約 {t} 就用完" if ZH else f"too fast: empty around {t}"
    elif end < 20:
        q["level"], verdict = "tight", f"剛剛好：重置時約剩 {round(end)}%" if ZH else f"tight: about {round(end)}% left at reset"
    else:
        q["level"], verdict = "ok", f"很充裕：重置時約剩 {round(end)}%" if ZH else f"plenty: about {round(end)}% left at reset"
    lines = [verdict]
    safe = q["left"] * unit / max(remain, unit)
    now_rate = rate * unit
    # Both are percent of this window's whole quota per hour (per day for windows longer than a day):
    # how fast it goes now, and the most that still lasts until the reset.
    label = q["label"]
    quota_name = f"{label}額度" if label in ("月", "週") else f" {label} 額度"
    a = "an" if per == "hour" else "a"
    lines.append(f"照現在速度：每{per}用掉{quota_name}的 {now_rate:.0f}%" if ZH else f"at this pace: {now_rate:.0f}% of the quota {a} {per}")
    lines.append(f"要撐到重置：每{per}最多用 {safe:.0f}%" if ZH else f"to last until reset: at most {safe:.0f}% {a} {per}")
    left_text = f"{int(remain // 86400)} 天 {int(remain % 86400 // 3600)} 小時" if ZH else f"{int(remain // 86400)}d {int(remain % 86400 // 3600)}h"
    if remain < 86400:
        left_text = f"{int(remain // 3600)} 小時 {int(remain % 3600 // 60)} 分" if ZH else f"{int(remain // 3600)}h {int(remain % 3600 // 60)}m"
    lines.append(f"距離重置 {left_text}" if ZH else f"resets in {left_text}")
    if span >= 60:
        d15 = recent(900)[0]
        since = int(span // 60)
        lines.append(f"最近 15 分掉 {d15}%，{since} 分鐘掉 {drop}%" if ZH else f"down {d15}% in 15m, {drop}% in {since}m")
    if q["left"] == 0:
        lines = ["用完了" if ZH else "used up", lines[3]]
    q["lines"] = lines

def who(name):
    """The account each tool is signed in with, or "" when unknown."""
    try:
        if name == "Claude":
            return claude_acct()
        if name == "Codex":
            t = json.load(open(HOME + "/.codex/auth.json"))["tokens"]["id_token"].split(".")[1]
            return json.loads(base64.urlsafe_b64decode(t + "=" * (-len(t) % 4))).get("email", "")
        for f in sorted(glob.glob(HOME + "/.gemini/antigravity-cli/log/cli-*.log"), reverse=True)[:20]:
            found = re.findall(r"applyAuthResult: email=([^,\s]+)", open(f, errors="ignore").read())
            if found:
                return found[-1]
    except Exception:
        pass
    return ""

result = []
try:
    history = load("history")
except Exception:
    history = {}
try:
    accounts = load("accounts")  # {tool: {account: {"at": when seen, "quotas": [[label, left, reset, seconds], ...]}}}
except Exception:
    accounts = {}
def last_used(d):
    try:
        return os.path.getmtime(d + "/statusline_input.json")
    except OSError:
        return 0

if QUICK:
    answer = {}
    for name, fn, key in (("Claude", claude, QUICK), ("Codex", codex, "Codex")):
        CLAUDE = QUICK
        try:
            quotas = fn()
            for q in quotas:
                pace(history, f"Claude {who(name)} {q['label']}" if name == "Claude" else f"Codex {q['label']}", q)
            answer[key] = quotas
        except Exception:
            pass
    print(json.dumps(answer, ensure_ascii=False))
    sys.exit()

claudes = {}  # {config dir: its Claude entry}, last used first: the bar shows the one the focused terminal runs
for name, installed, fn, where in [("Claude", True, claude, d) for d in sorted(CLAUDE_DIRS, key=last_used, reverse=True)] + [
        ("Codex", os.path.isdir(HOME + "/.codex"), codex, None), ("Antigravity", os.path.exists(AGY), antigravity, None)]:
    if installed:
        CLAUDE = where or CLAUDE
        try:
            quotas = fn()
        except Exception:
            quotas = []
        me = who(name)
        for q in quotas:
            pace(history, f"{name} {me} {q['label']}" if where else f"{name} {q['label']}", q)
        # Other accounts: the last numbers seen while each was signed in (a window that has reset since shows 100%).
        seen = accounts.setdefault(name, {})
        if me and quotas and (not where or last_used(where) >= seen.get(me, {}).get("at", 0)):
            seen[me] = {"at": last_used(where) if where else time.time(), "quotas": [[q["label"], q["left"], q["at"], q["seconds"]] for q in quotas]}
        others = lambda me=me, seen=seen: [{"account": a, "seen": time.strftime("%m/%d %H:%M", time.localtime(s["at"])), "quotas": [quota(*q) for q in s["quotas"]]}
                  for a, s in sorted(seen.items(), key=lambda x: -x[1]["at"]) if a != me]
        result.append({"name": name, "quotas": quotas, "account": me, "others": others})
        if where:
            claudes[where] = result[-1]
        # Per chat, over the tool's shortest window.
        timed = sorted((q for q in quotas if q["at"]), key=lambda q: q["seconds"])
        if timed:
            q = timed[0]
            try:
                chats = {"Claude": claude_chats, "Codex": codex_chats, "Antigravity": antigravity_chats}[name]
                found = chats(q["at"] - q["seconds"])
                rows, current = breakdown(found, 100 - q["left"])
                tokens, used = sum(s["tokens"] for s in found.values()), 100 - q["left"]
                # ponytail: no tool publishes its limit in tokens; used / used% is rough while only a few whole percent are gone
                result[-1].update(sessions=rows, window=q["label"], tokens=tokens, limit=round(tokens / used * 100) if used > 0 else 0)
                if name == "Claude":
                    result[-1]["current"] = current
            except Exception:
                pass
for r in result:  # only now has every signed-in account been read
    r["others"] = r["others"]()
result = [r for r in result if r["name"] != "Claude" or r is next(iter(claudes.values()))]
save("history", history)
save("accounts", accounts)
answer = json.dumps({"zh": ZH, "sort": saved_sort(), "icons": icons(), "tools": result, "claudes": claudes, "terminals": claude_tabs()[1], "models": claude_tabs()[2]}, ensure_ascii=False)
try:
    with open(f"{CACHE}/last.{os.getpid()}", "w") as f:
        f.write(answer)
    os.replace(f.name, CACHE + "/last.json")
except OSError:
    pass
print(answer)
