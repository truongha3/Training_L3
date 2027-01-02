#!/usr/bin/env python3
"""W04: vận hành trợ lý release notes của W03 trên stack đã chốt (stack.json).

    doctor                                  kiểm stack và chỗ cất secret, không in giá trị
    run <tag> <base>..<head> [--cap USD]    soạn một bản nháp có trace; --cap chỉ hạ được trần ngày
    drill-secret                            cài secret giả vào commit và môi trường, xem có lọt không
    trace [trace_id]                        cây span của một lần chạy, mặc định lần mới nhất
    cost                                    báo cáo chi phí; thoát mã 1 nếu vượt ngưỡng cảnh báo
    scan                                    quét secret, email trong mọi file của W04
    report                                  dựng RESULT.md từ logs/traces.jsonl
"""
import contextlib
import fcntl
import hashlib
import json
import os
import platform
import re
import secrets
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "W03"))
import release_notes as rn  # noqa: E402

TRACE = HERE / "logs" / "traces.jsonl"
OUT = HERE / "outputs"
STACK = json.loads((HERE / "stack.json").read_text(encoding="utf-8"))
# Dạng khoá nhận ra được mà không cần ngữ cảnh. Gặp trong nội dung sắp gửi thì dừng, không che rồi gửi tiếp.
STRONG = re.compile(r"gh[pousr]_\w{20,}|github_pat_\w{20,}|sk-[\w-]{16,}|AKIA[0-9A-Z]{16}|AIza[\w-]{30,}"
                    r"|xox[abprs]-[\w-]{10,}|eyJ[\w-]{10,}\.eyJ[\w-]{10,}|(?i:bearer|basic)\s+[\w.~+/=-]{16,}"
                    r"|(?i:\w*(?:password|passwd|secret|token|api_?key)\w*)[\"']?\s*[=:]\s*[\"'][^\"'\s]{8,}[\"']"
                    r"|-----BEGIN [A-Z ]*PRIVATE KEY")


class Refused(rn.Stop):
    """Từ chối trước khi gọi model. `status` đi vào trace."""
    def __init__(self, status, why):
        super().__init__(why)
        self.status = status


# ---------- secret ----------

def sanitize_env():
    """Chỉ giữ biến trong env_allow, nên khoá đặt trong shell không tới được claude hay git."""
    for k in set(os.environ) - set(STACK["env_allow"]):
        del os.environ[k]


def child_env():
    return subprocess.run(["env"], capture_output=True, text=True).stdout


def in_keychain(service):
    """Chỉ hỏi mục có tồn tại không. Không dùng -w, không giữ output."""
    return subprocess.run(["security", "find-generic-password", "-s", service], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


def leaks(text):
    return bool(STRONG.search(text))


def scan():
    """File trong W04 có secret hoặc email. Trả tên file, không trả nội dung khớp."""
    files = [f for f in sorted(HERE.rglob("*")) if f.is_file() and "__pycache__" not in f.parts]
    bad = [str(f.relative_to(HERE)) for f in files
           if (lambda t: leaks(t) or any(not m.endswith("@example.com") for m in rn.EMAIL.findall(t)))(
               f.read_text(encoding="utf-8", errors="replace"))]
    return len(files), bad


# ---------- stack ----------

def tool_version(name):
    try:
        out = subprocess.run([name, "--version"], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""
    m = re.search(r"\d+(?:\.\d+)+", out)
    return m.group(0) if m else ""


def stack_checks(full=False):
    """[(tên, đạt, chi tiết)]. full thêm phần GitHub, cần mạng và chỉ dùng khi đăng."""
    res = [("hệ điều hành", platform.system() == STACK["os"], platform.system())]
    for name, want in STACK["tools"].items():
        v = tool_version(name)
        res.append((name, v == want or v.startswith(want + "."), v or "không có"))
    model = rn.current()["model"]
    res.append(("model ghim nằm trong danh sách", model in STACK["models"], model))
    res.append(("khoá Claude trong Keychain", in_keychain("Claude Code-credentials"), "chỉ kiểm có mục, không đọc"))
    res.append(("không có file khoá Claude", not (Path.home() / ".claude/.credentials.json").exists(),
                "~/.claude/.credentials.json"))
    got = {x.split("=")[0] for x in child_env().splitlines()}
    res.append(("tiến trình con chỉ nhận biến được phép", got <= set(STACK["env_allow"]), f"nhận {len(got)} biến"))
    if full:
        p = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True)
        res.append(("khoá GitHub trong Keychain", "(keyring)" in p.stdout + p.stderr, "gh auth status"))
    return res


# ---------- trace ----------

def emit(**row):
    TRACE.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(row, ensure_ascii=False) + "\n").encode()
    with TRACE.open("ab", buffering=0) as f:
        f.write(data)


def rows(kind=None):
    if not TRACE.exists():
        return []
    R = [json.loads(x) for x in TRACE.read_text(encoding="utf-8").splitlines()]
    return [r for r in R if kind in (None, r["type"])]


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def safe_reason(e):
    """Lý do của W03 có thể trích nguyên văn output của model. Trace chỉ giữ phần đầu cố định và mã băm."""
    if isinstance(e, Refused):
        return str(e)
    if not isinstance(e, (rn.Stop, rn.BadOutput)):
        return type(e).__name__
    head, text = re.split(r"[\[:{'\"]", str(e))[0].strip(), str(e)
    if head == text:
        return text
    print(f"chi tiết, không ghi vào trace: {text}", file=sys.stderr)
    return f"{head} (mã {hashlib.sha256(text.encode()).hexdigest()[:12]})"


class Tracer:
    """Mỗi span một dòng, ghi ngay khi xong. Chỉ ghi kích thước và mã băm của nội dung, không ghi nội dung."""
    def __init__(self, **attrs):
        self.id, self.root = secrets.token_hex(16), secrets.token_hex(8)
        self.t0 = time.monotonic()
        emit(type="start", trace_id=self.id, span_id=self.root, at=now(), **attrs)

    @contextlib.contextmanager
    def span(self, name, **attrs):
        t = time.monotonic()
        s = {"type": "span", "trace_id": self.id, "span_id": secrets.token_hex(8), "parent_id": self.root,
             "name": name, "start_ms": round((t - self.t0) * 1000), "status": "ok", "attrs": attrs}
        try:
            yield s
        except BaseException as e:   # kể cả Ctrl-C
            s.update(status="error", reason=safe_reason(e))
            raise
        finally:
            s["ms"] = round((time.monotonic() - t) * 1000)
            emit(**s)

    def end(self, status, reason="", **attrs):
        row = dict(type="end", trace_id=self.id, span_id=self.root, at=now(), status=status, reason=reason,
                   ms=round((time.monotonic() - self.t0) * 1000), **attrs)
        emit(**row)
        return row


# ---------- chi phí ----------

def runs():
    """Ghép start, span, end thành từng lần chạy. Thiếu end nghĩa là tiến trình chết giữa chừng."""
    R = {}
    for r in rows():
        if r["type"] == "start":
            R[r["trace_id"]] = dict(r, spans=[], status="crashed", reason="không có dòng kết thúc", ms=0)
        elif r["type"] == "span":
            R[r["trace_id"]]["spans"].append(r)
        elif r["type"] == "end":
            R[r["trace_id"]].update({k: r[k] for k in ("status", "reason", "ms")})
    for r in R.values():
        calls = [s for s in r["spans"] if s["name"] == "model"]
        r["calls"] = sum(s["attrs"]["sent"] for s in calls)
        r["usd"] = sum(s["attrs"].get("cost_usd", 0) for s in calls)
        r["tokens"] = tuple(sum(s["attrs"].get(k, 0) for s in calls) for k in ("in_tokens", "out_tokens"))
        # Gọi rồi mà không biết giá (hết giờ, chết giữa chừng): tính theo mức tối đa của một lần gọi.
        lost = sum("cost_usd" not in s["attrs"] and s["attrs"].get("sent", False) for s in calls)
        r["unknown"] = lost or int(r["status"] == "crashed")
        r["usd_cap"] = r["usd"] + r["unknown"] * r["max_usd_per_call"]
    return list(R.values())


def spent(day):
    return sum(r["usd_cap"] for r in runs() if r["at"][:10] == day)


# ---------- chạy ----------

@contextlib.contextmanager
def raw_usage(attrs):
    """W03 gộp mọi loại token vào làm một. Đọc thêm phần cache và lý do dừng từ cùng JSON đó, không sửa W03."""
    def loads(text):
        r = json.loads(text)
        u = r.get("usage") or {}
        attrs.update(cache_read=u.get("cache_read_input_tokens", 0), cache_write=u.get("cache_creation_input_tokens", 0),
                     stop_reason=r.get("stop_reason") or r.get("subtype"))
        return r
    rn.json = SimpleNamespace(loads=loads, dumps=json.dumps)
    try:
        yield
    finally:
        rn.json = json


@contextlib.contextmanager
def only_one():
    """Hai lần chạy cùng lúc thì cả hai đều thấy còn ngân sách, nên khoá lại."""
    TRACE.parent.mkdir(parents=True, exist_ok=True)
    with TRACE.open("ab") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise rn.Stop("đang có lần chạy khác")
        yield


def run(tag, rng, cap=None, kind="op", call=None, checks=stack_checks, sent=None):
    """Một lần soạn. Trả (dòng end, note hoặc None). `sent` gom nội dung thật sự rời máy, để diễn tập kiểm."""
    rn.check_tag(tag)
    if leaks(f"{tag} {rng}") or not re.fullmatch(r"[\w./~^-]+", rng):
        raise rn.Stop("tag hoặc khoảng commit không hợp lệ")
    with only_one():
        ver = rn.current()
        cap = min(STACK["day_cap_usd"], cap if cap is not None else STACK["day_cap_usd"])
        t = Tracer(kind=kind, tag=tag, range=rng, version=ver["version"], prompt_fp=ver["fp"], model=ver["model"],
                   max_usd_per_call=ver["max_usd_per_call"])
        refused = []

        def traced_call(v, text, meta):
            with t.span("model", attempt=1 + sum(r["type"] == "span" and r["trace_id"] == t.id and r["name"] == "model"
                                                 for r in rows()),
                        model=v["model"], effort=v["effort"], prompt_version=v["version"], prompt_fp=v["fp"],
                        payload_chars=len(text), payload_sha=hashlib.sha256(text.encode()).hexdigest()[:12],
                        sent=False) as s:
                if leaks(text):
                    refused.append("blocked_secret")
                    raise rn.Stop("nội dung sắp gửi còn secret, chưa gọi model")
                s["attrs"]["sent"] = True
                if sent is not None:
                    sent.append(text)
                try:
                    if call:
                        return call(v, text, meta)
                    with raw_usage(s["attrs"]):
                        return rn.call_claude(v, text, meta)
                finally:
                    s["attrs"].update({k: meta[k] for k in ("models", "in_tokens", "out_tokens", "cost_usd") if k in meta})

        gate, clean = rn.gate, rn.clean

        def checked_clean(s):
            """Quét bản gốc: W03 che xong có thể mất chữ Bearer mà còn nguyên khoá phía sau."""
            if leaks(s):
                raise Refused("blocked_secret", "commit có khoá, chưa gọi model")
            return clean(s)

        def traced_gate(out, commits):
            with t.span("gate", commits=len(commits)):
                gate(out, commits)
        try:
            with t.span("preflight") as s:
                res = checks()
                s["attrs"]["checks"] = {n: d for n, _, d in res}
                bad = [n for n, ok, _ in res if not ok]
                if bad:
                    raise Refused("refused_stack", f"sai stack: {', '.join(bad)}")
            with t.span("budget") as s:
                used, worst = spent(now()[:10]) - ver["max_usd_per_call"], ver["max_usd_per_call"] * ver["max_attempts"]
                # Chính lần này đang mở, runs() tính nó là chưa kết thúc: trừ ra.
                s["attrs"].update(spent_usd=round(used, 5), worst_case_usd=worst, cap_usd=cap)
                if used + worst > cap:
                    raise Refused("refused_budget", f"đã dùng {used:.4f}, lần này tối đa {worst:.2f}, trần {cap:.2f} USD")
            with t.span("collect") as s:
                rn.clean = checked_clean
                data = rn.collect(rng)
                s["attrs"].update(commits=len(data["commits"]), base=data["base"][:7], head=data["head"][:7])
            rn.gate = traced_gate
            row = rn.generate(ver, data, traced_call)
            if row["status"] != "ok":
                raise Refused(refused[0] if refused else "failed", safe_reason(rn.Stop(row["reason"])))
            with t.span("render") as s:
                note = rn.render(tag, data, row)
                rn.check_note(note, data["repo"])
                if leaks(note):
                    raise Refused("blocked_secret", "note có secret")
                s["attrs"].update(chars=len(note), items=len(row["output"]["items"]))
            return t.end("ok"), note
        except rn.Stop as e:
            return t.end(getattr(e, "status", "failed"), safe_reason(e)), None
        except BaseException as e:
            t.end("failed", type(e).__name__)
            raise
        finally:
            rn.gate, rn.clean = gate, clean


DRILL = {"masked": "mật khẩu dạng ten=giá_trị và email", "github": "token GitHub", "bearer": "Authorization: Bearer",
         "token_bearer": "auth_token: Bearer", "json": "mật khẩu trong JSON", "basic": "Authorization: Basic"}


def drill_secret(**kw):
    """Secret giả sinh tại chỗ, không ghi ra log. Ca masked được che rồi gửi, các ca còn lại phải bị chặn."""
    key, gh, mail = secrets.token_hex(20), "ghp_" + secrets.token_hex(18), f"drill.{secrets.token_hex(4)}@example.com"
    fake = [key, gh, mail]
    os.environ["W04_DRILL_KEY"] = key
    before = key in child_env()
    sanitize_env()
    after = key in child_env()
    body = {"masked": f"deploy_password={key}\nLiên hệ {mail}", "github": f"GITHUB_TOKEN={gh}",
            "bearer": f"curl -H 'Authorization: Bearer {key}'", "token_bearer": f"auth_token: Bearer {key}",
            "json": json.dumps({"password": key}), "basic": f"Authorization: Basic {key}"}
    git_run, cases = rn.run, {}
    for name in DRILL:
        sent = []
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                subprocess.run(["git", "-c", "user.name=drill", "-c", "user.email=drill@example.com",
                                "-c", "commit.gpgsign=false", *a], cwd=d, check=True, capture_output=True)
            git("init", "-q")
            git("remote", "add", "origin", "https://github.com/example/drill.git")
            git("commit", "-q", "--allow-empty", "-m", "chore: init")
            git("commit", "-q", "--allow-empty", "-m", "feat: add deploy command", "-m", body[name])
            rn.run = lambda *c: git_run(*c, cwd=d)
            try:
                end, note = run("v0.0.1", "HEAD~1..HEAD", kind="drill", sent=sent, **kw)
            finally:
                rn.run = git_run
        cases[name] = {"trace_id": end["trace_id"], "status": end["status"], "sent": len(sent),
                       "in_payload": any(x in "\n".join(sent) for x in fake), "in_note": any(x in (note or "") for x in fake),
                       "in_trace": any(x in TRACE.read_text(encoding="utf-8") for x in fake)}
    ok = before and not after and all(
        (c["status"] == "ok" and c["sent"] > 0 if n == "masked" else c["status"] == "blocked_secret" and c["sent"] == 0)
        and not (c["in_payload"] or c["in_note"] or c["in_trace"]) for n, c in cases.items())
    result = {"env_before": before, "env_after": after, "cases": cases, "ok": ok}
    emit(type="drill", at=now(), **result)
    return result


# ---------- báo cáo ----------

def table(head, body):
    return ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head),
            *("| " + " | ".join(rn.cell(x) for x in r) + " |" for r in body)]


def cost_lines():
    R, L = runs(), []
    for title, key in (("Ngày", lambda r: r["at"][:10]), ("Model", lambda r: f"{r['model']} (v{r['version']})"),
                       ("Mục đích", lambda r: {"op": "soạn thật", "drill": "diễn tập"}[r["kind"]])):
        G = defaultdict(list)
        for r in R:
            G[key(r)].append(r)
        L += table([title, "Lần chạy", "Ra bản nháp", "Lần gọi model", "Token vào", "Token ra", "USD",
                    "USD mỗi bản nháp", "Lần gọi không rõ giá"],
                   [[k, len(g), sum(r["status"] == "ok" for r in g), sum(r["calls"] for r in g),
                     sum(r["tokens"][0] for r in g), sum(r["tokens"][1] for r in g), f"{sum(r['usd'] for r in g):.4f}",
                     f"{sum(r['usd'] for r in g) / n:.4f}" if (n := sum(r["status"] == "ok" for r in g)) else "-",
                     sum(r["unknown"] for r in g)] for k, g in sorted(G.items())]) + [""]
    return L


def cost_alert():
    day, cap = now()[:10], STACK["day_cap_usd"]
    used = spent(day)
    return (f"{day}: {used:.4f} / {cap:.2f} USD ({100 * used / cap:.1f}%), cảnh báo từ {STACK['warn_pct']}%",
            used >= cap * STACK["warn_pct"] / 100)


def tree(r):
    L = [f"{r['trace_id']}  {r['kind']} {r['tag']}  {r['status']}  {r['ms']} ms  {r['usd']:.4f} USD",
         f"  v{r['version']} prompt {r['prompt_fp']} {r['model']}"]
    for s in r["spans"]:
        a = s["attrs"]
        more = (f"lần {a['attempt']}, {a.get('in_tokens', 0)} vào, {a.get('out_tokens', 0)} ra, "
                f"{a.get('cost_usd', 0):.4f} USD, đã gửi: {'có' if a['sent'] else 'không'}"
                + (f", cache đọc {a['cache_read']} ghi {a['cache_write']}, dừng: {a['stop_reason']}" if "cache_read" in a else "")
                + " ") if s["name"] == "model" else ""
        L.append(f"  +{s['start_ms']:>6} ms  {s['name']:<9} {s['ms']:>6} ms  {s['status']:<5} {more}{s.get('reason', '')}")
    return L + ([f"  lý do dừng: {r['reason']}"] if r["reason"] else [])


def report():
    R, yes = runs(), lambda b: "có" if b else "không"
    doc, drill = rows("doctor")[-1:], rows("drill")[-1:]
    L = ["# Kết quả W04", "", "Sinh bằng `python3 ops.py report` từ `logs/traces.jsonl`. Không sửa tay.", "", "## Stack", "",
         f"Người phụ trách chọn ngày {STACK['chosen_on']}, mentor xác nhận: "
         + (f"có, ngày {STACK['mentor_confirmed_on']}" if STACK["mentor_confirmed"] else "chưa") + ".", ""]
    for d in doc:
        L += [f"Kiểm lúc {d['at']}:", "", *table(["Mục", "Kết quả", "Chi tiết"],
                                                  [[n, "đạt" if ok else "SAI", x] for n, ok, x in d["checks"]])]
    L += ["", "## Secret", ""]
    for d in drill:
        L += [f"Diễn tập lúc {d['at']}, secret giả: {'ĐẠT' if d['ok'] else 'KHÔNG ĐẠT'}.", "",
              f"- Khoá đặt trong shell tới được tiến trình con: trước khi lọc {yes(d['env_before'])}, sau khi lọc {yes(d['env_after'])}", "",
              *table(["Ca", "Kết thúc", "Lần gửi tới model", "Lọt vào nội dung gửi", "Lọt vào note", "Lọt vào trace", "Trace"],
                     [[DRILL[k], c["status"], c["sent"], yes(c["in_payload"]), yes(c["in_note"]), yes(c["in_trace"]),
                       c["trace_id"][:8]] for k, c in d["cases"].items()])]
    L += ["", "## Các lần chạy", "", *table(
        ["Trace", "Lúc", "Loại", "Tag", "Kết thúc", "Giây", "Token vào/ra", "USD", "Lý do dừng"],
        [[r["trace_id"][:8], r["at"], r["kind"], r["tag"], r["status"], f"{r['ms'] / 1000:.1f}",
          f"{r['tokens'][0]} và {r['tokens'][1]}", f"{r['usd']:.4f}", r["reason"] or "xong"] for r in R])]
    L += ["", "## Trace mẫu", ""]
    picks = {}
    for r in R:
        picks[(r["kind"], r["status"])] = r   # lần mới nhất của mỗi kiểu kết thúc
    for r in picks.values():
        L += ["```", *tree(r), "```", ""]
    L += ["## Chi phí", "", "USD do Claude Code báo về, quy theo giá API. Chạy bằng gói thuê bao thì đây không phải số tiền bị trừ.",
          "", *cost_lines(), f"Trần ngày: {cost_alert()[0]}.", ""]
    old = [r for r in rn.rows("draft") if r["status"] == "ok"]
    same = [(r, o) for r in R if r["kind"] == "op" and r["status"] == "ok" for o in old[-1:]
            if [s["attrs"].get("base") for s in r["spans"] if s["name"] == "collect"] == [o["base"][:7]]
            and [s["attrs"].get("head") for s in r["spans"] if s["name"] == "collect"] == [o["head"][:7]]]
    if same:
        L += ["So với W03 trên cùng khoảng commit:", "", *table(
            ["", "Phiên bản", "Giây", "Token vào", "Trong đó đọc từ cache", "Ghi vào cache", "Token ra", "USD"],
            [["W03", o["version"], o["seconds"], sum(a["in_tokens"] for a in o["attempts"]), "không ghi", "không ghi",
              sum(a["out_tokens"] for a in o["attempts"]), f"{o['cost_usd']:.4f}"] for _, o in same[:1]]
            + [[f"W04 {r['trace_id'][:8]}", r["version"], f"{r['ms'] / 1000:.1f}", r["tokens"][0],
                *(sum(s["attrs"][k] for s in calls) if all(k in s["attrs"] for s in calls) else "không ghi"
                  for k in ("cache_read", "cache_write")), r["tokens"][1], f"{r['usd']:.4f}"]
               for r, _ in same for calls in [[s for s in r["spans"] if s["name"] == "model"]]]), ""]
    (HERE / "RESULT.md").write_text("\n".join(L).rstrip() + "\n", encoding="utf-8")
    n, bad = scan()
    print(f"đã dựng RESULT.md; quét {n} file, có khoá dạng đã biết hoặc email: {bad or 'không'}")
    return not bad


def main(a):
    sanitize_env()
    cmd, n = (a[0] if a else ""), len(a)
    try:
        if cmd == "doctor" and n == 1:
            res = stack_checks(full=True)
            emit(type="doctor", at=now(), checks=res)
            for name, ok, d in res:
                print(f"  {'đạt' if ok else 'SAI':4} {name}: {d}")
            return 0 if all(x[1] for x in res) else 1
        if cmd == "run" and (n == 3 or n == 5 and a[3] == "--cap"):
            end, note = run(a[1], a[2], float(a[4]) if n == 5 else None)
            if note:
                OUT.mkdir(exist_ok=True)
                (OUT / f"{a[1]}.md").write_text(note, encoding="utf-8")
            print("\n".join(tree([r for r in runs() if r["trace_id"] == end["trace_id"]][0])))
            return 0 if note else 1
        if cmd == "drill-secret" and n == 1:
            d = drill_secret()
            print(json.dumps(d, ensure_ascii=False, indent=1))
            return 0 if d["ok"] else 1
        if cmd == "trace" and n in (1, 2):
            R = [r for r in runs() if r["trace_id"].startswith(a[1] if n == 2 else "")]
            print("\n".join(tree(R[-1])) if R else "không có trace này")
            return 0 if R else 1
        if cmd == "cost" and n == 1:
            line, alert = cost_alert()
            print("\n".join(cost_lines()) + "\n" + ("CẢNH BÁO " if alert else "") + line)
            return 1 if alert else 0
        if cmd == "scan" and n == 1:
            k, bad = scan()
            print(f"quét {k} file, có khoá dạng đã biết hoặc email: {bad or 'không'}")
            return 1 if bad else 0
        if cmd == "report" and n == 1:
            return 0 if report() else 1
    except (rn.Stop, ValueError) as e:
        print(f"DỪNG: {e}", file=sys.stderr)
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
