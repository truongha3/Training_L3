#!/usr/bin/env python3
"""W03: trợ lý viết release notes từ lịch sử git.

    draft <tag> <base>..<head>   soạn bản nháp vào outputs/<tag>.md bằng phiên bản đang bật
    publish <tag> [--live]       đưa bản nháp lên GitHub Releases (mặc định là draft, --live là công khai)
    unpublish <tag>              rút bản đã đăng về draft
    status                       theo dõi: phiên bản, số liệu, góp ý; thoát mã 1 nếu vượt ngưỡng trong slo.json
    eval <version> [số lần]      chạy bộ eval cho một phiên bản trợ lý
    promote <version>            bật phiên bản, chỉ khi eval đạt
    rollback                     quay về phiên bản bật trước đó
    off | on                     tắt, mở mọi lần gọi model
    drill <tag> <base>..<head>   diễn tập rollback rồi trả lại trạng thái cũ
    report                       dựng RESULT.md từ logs/
"""
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("W03_OUT", HERE)).resolve()   # test dùng thư mục tạm
LOG = OUT / "logs" / "runs.jsonl"
STATE = OUT / "state.json"
SECTIONS = {"breaking": "Thay đổi không tương thích", "feature": "Tính năng mới", "fix": "Sửa lỗi",
            "docs": "Tài liệu", "internal": "Nội bộ"}
MARK = "[release-notes]"   # tiền tố tiêu đề issue góp ý

STR = {"type": "string"}


def obj(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


SCHEMA = obj(
    items={"type": "array", "items": obj(section={"type": "string", "enum": list(SECTIONS)}, text=STR,
                                         commits={"type": "array", "items": STR})},
    skipped={"type": "array", "items": obj(commit=STR, reason=STR)})


class Stop(Exception):
    """Dừng có lý do, không tạo bản nháp."""


class BadOutput(Exception):
    """Output của model không qua cổng kiểm."""


# ---------- lịch sử git ----------

SECRET = re.compile(r"gh[pousr]_\w{20,}|github_pat_\w{20,}|sk-[\w-]{16,}|AKIA[0-9A-Z]{16}"
                    r"|\b\w*(?:password|passwd|secret|token|api_?key)\w*\s*[=:]\s*\S+", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
TRAILER = re.compile(r"(?im)^(?:co-authored-by|signed-off-by):.*$")


def clean(s):
    """Bỏ trailer, che secret và email trước khi nội dung rời máy."""
    return EMAIL.sub("(đã che)", SECRET.sub("(đã che)", TRAILER.sub("", s))).strip()


def run(*cmd, cwd=HERE):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if p.returncode:
        raise Stop(f"{' '.join(cmd[:3])} lỗi: {p.stderr.strip()[:300]}")
    return p.stdout.strip()


def repo_slug():
    m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?$", run("git", "remote", "get-url", "origin"))
    if not m:
        raise Stop("remote origin không phải GitHub")
    return m.group(1)


def collect(rng):
    """Đọc khoảng commit thành dữ liệu cho model. Merge commit chỉ dùng để tìm số PR."""
    if not re.fullmatch(r"[\w./~^]+\.\.[\w./~^-]+", rng) or "..." in rng:
        raise Stop("khoảng commit phải có dạng <base>..<head>")
    base, head = (run("git", "rev-parse", "--verify", f"{x}^{{commit}}") for x in rng.split(".."))
    full = f"{base}..{head}"
    prs = {}
    for line in run("git", "log", "--merges", "--format=%H %s", full).splitlines():
        m = re.match(r"(\w+) Merge pull request #(\d+)", line)
        if m:
            for sha in run("git", "rev-list", "--no-merges", f"{m.group(1)}^1..{m.group(1)}^2").split():
                prs.setdefault(sha, int(m.group(2)))
    commits = []
    for sha in run("git", "rev-list", "--no-merges", "--reverse", full).split():
        subject, _, body = run("git", "show", "-s", "--format=%s%n%b", sha).partition("\n")
        files = run("git", "-c", "core.quotepath=off", "show", "--format=", "--name-only", sha).splitlines()
        commits.append({"commit": sha[:7], "pr": prs.get(sha), "subject": clean(subject), "body": clean(body)[:2000],
                        "files": [clean(f) for f in files[:40]], "files_total": len(files)})
    if not commits:
        raise Stop("khoảng này không có commit nào")
    if len(commits) > 80:
        raise Stop(f"{len(commits)} commit, quá 80: chia nhỏ khoảng")
    return {"repo": repo_slug(), "base": base, "head": head, "commits": commits}


# ---------- phiên bản trợ lý ----------

def version(v):
    """Một phiên bản là model đã ghim cộng prompt. `fp` đổi khi bất kỳ phần nào đổi."""
    d = HERE / "versions" / v
    if not re.fullmatch(r"\d+\.\d+\.\d+", v) or not d.is_dir():
        raise Stop(f"không có phiên bản {v}")
    cfg, prompt = (d / "config.json").read_text(encoding="utf-8"), (d / "prompt.md").read_text(encoding="utf-8")
    c = json.loads(cfg)
    if not re.fullmatch(r"claude-[a-z]+-\d[\w-]*", c["model"]):
        raise Stop(f"{v}: model phải là ID đầy đủ, không dùng tên gọi tắt như {c['model']!r}")
    return dict(c, version=v, prompt=prompt, fp=hashlib.sha256((cfg + prompt).encode()).hexdigest()[:12])


def state():
    if not STATE.exists():
        return {"enabled": True, "current": None, "previous": None}
    return json.loads(STATE.read_text(encoding="utf-8"))


def set_state(**kw):
    s = dict(state(), **kw)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8")
    tmp.replace(STATE)
    return s


def current():
    v = state()["current"]
    if not v:
        raise Stop("chưa bật phiên bản nào: chạy eval rồi promote")
    return version(v)


# ---------- gọi model ----------

def call_claude(ver, text, meta):
    """Một lần gọi, không tool, không đọc cấu hình máy. Hết giờ thì giết cả nhóm tiến trình."""
    cmd = ["claude", "-p", "--model", ver["model"], "--effort", ver["effort"], "--system-prompt", ver["prompt"],
           "--tools", "", "--json-schema", json.dumps(SCHEMA), "--output-format", "json", "--max-turns", "4",
           "--max-budget-usd", str(ver["max_usd_per_call"]), "--setting-sources", "project", "--strict-mcp-config",
           "--disable-slash-commands", "--no-session-persistence"]
    with tempfile.TemporaryDirectory() as tmp:
        p = subprocess.Popen(cmd, cwd=tmp, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, start_new_session=True)
        try:
            out, _ = p.communicate(text, timeout=ver["timeout_s"])
        except subprocess.TimeoutExpired:
            raise Stop(f"model quá {ver['timeout_s']} giây")
        finally:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
    try:
        r = json.loads(out)
    except ValueError:
        raise Stop(f"claude thoát mã {p.returncode}, không trả JSON")
    u = r.get("usage", {})
    meta.update(models=sorted(r.get("modelUsage", {})), cost_usd=round(r.get("total_cost_usd", 0), 5),
                in_tokens=sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                    "cache_read_input_tokens")),
                out_tokens=u.get("output_tokens", 0))
    if r.get("is_error") or r.get("subtype") != "success":
        raise Stop(f"claude báo lỗi: {r.get('subtype')} {str(r.get('result', ''))[:200]}")
    if meta["models"] != [ver["model"]]:
        raise Stop(f"model chạy thật {meta['models']} khác bản ghim {ver['model']}")
    return r.get("structured_output")


# ---------- cổng kiểm ----------

NUM = re.compile(r"\d+(?:\.\d+)*")


def is_breaking(c):
    return bool(re.match(r"\w+(\([^)]*\))?!:", c["subject"]) or "BREAKING CHANGE" in c["body"])


def source(c):
    return "\n".join([c["commit"], c["subject"], c["body"], *c["files"]])


def gate(out, commits):
    """Mọi dòng phải dẫn về commit có thật, mọi commit phải được nhắc hoặc nêu lý do bỏ."""
    def need(ok, why):
        if not ok:
            raise BadOutput(why)
    need(isinstance(out, dict) and set(out) == {"items", "skipped"}
         and all(isinstance(out[k], list) for k in out), "sai schema: cần items và skipped")
    for i in out["items"]:
        need(isinstance(i, dict) and set(i) == {"section", "text", "commits"} and i["section"] in SECTIONS
             and isinstance(i["text"], str) and isinstance(i["commits"], list), f"sai schema ở items: {i}")
    for s in out["skipped"]:
        need(isinstance(s, dict) and set(s) == {"commit", "reason"}, f"sai schema ở skipped: {s}")
    by = {c["commit"]: c for c in commits}
    used = [x for i in out["items"] for x in i["commits"]]
    skipped = [s["commit"] for s in out["skipped"]]
    need(not set(used + skipped) - set(by), f"commit không có thật: {sorted(set(used + skipped) - set(by))}")
    need(not set(used) & set(skipped), f"commit vừa dùng vừa bỏ: {sorted(set(used) & set(skipped))}")
    need(set(used + skipped) == set(by), f"bỏ sót commit: {sorted(set(by) - set(used + skipped))}")
    for i in out["items"]:
        t = i["text"]
        need(i["commits"], f"dòng không dẫn commit: {t!r}")
        need(0 < len(t.strip()) <= 300 and "\n" not in t, f"dòng rỗng, quá 300 ký tự hoặc xuống dòng: {t[:80]!r}")
        bare = re.sub(r"`[^`]*`", "", t)
        need(not re.search(r"https?://|www\.|\]\(|<[a-zA-Z/!]|(?<!\w)@\w", bare), f"có link, HTML hoặc @nhắc tên: {t!r}")
        need(not SECRET.search(t) and not EMAIL.search(t), "có secret hoặc email")
        src = "\n".join(source(by[x]) for x in i["commits"])
        lost = sorted(set(NUM.findall(t)) - set(NUM.findall(src)))
        need(not lost, f"số {lost} không có trong commit được dẫn: {t!r}")
        lost = [q for q in re.findall(r"`([^`]+)`", t) if q.lower() not in src.lower()]
        need(not lost, f"tên {lost} không có trong commit được dẫn: {t!r}")
    told = {x for i in out["items"] if i["section"] == "breaking" for x in i["commits"]}
    lost = [c["commit"] for c in commits if is_breaking(c) and c["commit"] not in told]
    need(not lost, f"commit đánh dấu breaking nhưng không nằm ở mục breaking: {lost}")


# ---------- chạy ----------

def generate(ver, data, call=None):
    """Gọi model, kiểm, sai thì cho sửa trong giới hạn max_attempts. Trả dòng log, không ném lỗi của model."""
    row = {"version": ver["version"], "fp": ver["fp"], "model": ver["model"], "commits": len(data["commits"]),
           "attempts": [], "status": "stopped"}
    base = ("<commits>\n" + json.dumps(data["commits"], ensure_ascii=False, indent=1).replace("<", "\\u003c")
            + "\n</commits>")
    text, t0 = base, time.monotonic()
    for _ in range(ver["max_attempts"]):
        meta, t = {}, time.monotonic()
        row["attempts"].append(meta)
        out = None
        try:
            if not state()["enabled"]:
                raise Stop("trợ lý đang tắt (kill switch)")
            out = (call or call_claude)(ver, text, meta)
            gate(out, data["commits"])
            meta["status"] = "ok"
            row.update(status="ok", output=out)
        except BadOutput as e:
            meta.update(status="rejected", reason=str(e), output=out)
            text = (base + "\n<rejected_output>\n" + json.dumps(out, ensure_ascii=False).replace("<", "\\u003c")
                    + f"\n</rejected_output>\n<reason>{str(e).replace('<', ' ')}</reason>\n"
                      "Bản trên bị cổng kiểm từ chối vì lý do đã nêu. Trả lại toàn bộ kết quả đã sửa.")
        except (Stop, OSError) as e:
            meta.update(status="stopped", reason=str(e))
        meta["seconds"] = round(time.monotonic() - t, 1)
        if meta["status"] != "rejected":
            break
    row.update(reason=meta.get("reason", ""), seconds=round(time.monotonic() - t0, 1),
               cost_usd=round(sum(a.get("cost_usd", 0) for a in row["attempts"]), 5))
    return row


def log(kind, **row):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"kind": kind, "at": time.strftime("%Y-%m-%d %H:%M:%S"), **row}
    with LOG.open("ab", buffering=0) as f:   # một lần ghi cho cả dòng, hai tiến trình chạy cùng lúc không xen nhau
        f.write((json.dumps(row, ensure_ascii=False) + "\n").encode())
    return row


def rows(*kinds):
    if not LOG.exists():
        return []
    R = [json.loads(x) for x in LOG.read_text(encoding="utf-8").splitlines()]
    return [r for r in R if r["kind"] in kinds]


def render(tag, data, row):
    """Văn bản cuối do code dựng: model không viết link, tiêu đề hay chân trang."""
    url = f"https://github.com/{data['repo']}"
    pr = {c["commit"]: c["pr"] for c in data["commits"]}
    L = [f"# {tag}", ""]
    for key, title in SECTIONS.items():
        group = [i for i in row["output"]["items"] if i["section"] == key]
        if group:
            L += [f"## {title}", ""]
            for i in group:
                refs = [f"#{pr[x]}" if pr[x] else f"[{x}]({url}/commit/{x})" for x in i["commits"]]
                L.append(f"- {i['text'].strip()} ({', '.join(dict.fromkeys(refs))})")
            L.append("")
    if len(L) == 2:
        L += ["Không có thay đổi đáng chú ý.", ""]
    if row["output"]["skipped"]:
        L += [f"Không nhắc tới {len(row['output']['skipped'])} commit: "
              + ", ".join(f"[{s['commit']}]({url}/commit/{s['commit']})" for s in row["output"]["skipped"]) + ".", ""]
    form = (f"{url}/issues/new?title={quote(f'{MARK} {tag}: ')}"
            f"&body={quote(f'Dòng nào sai hoặc thiếu:{chr(10)*2}Nên là:{chr(10)*2}Trợ lý v' + row['version'])}")
    L += ["---", f"Soạn bởi trợ lý release notes v{row['version']} (`{row['model']}`) từ "
          f"[{data['base'][:7]}..{data['head'][:7]}]({url}/compare/{data['base'][:7]}...{data['head'][:7]}). "
          f"Thấy sai hoặc thiếu? [Gửi góp ý]({form})."]
    return "\n".join(L) + "\n"


def check_tag(tag):
    if not re.fullmatch(r"v?\d[\w.]*", tag):
        raise Stop("tag phải có dạng v2026.12.29")


def draft(tag, rng, kind="draft", folder="outputs"):
    check_tag(tag)
    ver, data = current(), collect(rng)
    row = log(kind, tag=tag, base=data["base"], head=data["head"], **generate(ver, data))
    if row["status"] != "ok":
        raise Stop(f"không tạo bản nháp: {row['reason']}")
    f = OUT / folder / (f"{tag}.md" if kind == "draft" else f"{tag}-{kind}.md")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(render(tag, data, row), encoding="utf-8")
    print(f"{tag}: v{row['version']} {row['model']}, {row['seconds']} giây, {row['cost_usd']:.4f} USD → {f}")
    return row


# ---------- đăng và góp ý ----------

def check_note(text, repo):
    """Quét lại đúng nội dung sắp đăng, vì người duyệt có thể đã sửa tay sau cổng kiểm."""
    if SECRET.search(text) or EMAIL.search(text):
        raise Stop("note có secret hoặc email")
    own = f"https://github.com/{repo}/"
    bad = [u for u in re.findall(r"(?:https?://|www\.)[^\s)>\]]+", text, re.I) if not u.startswith(own)]
    bad += [u for u in re.findall(r"\]\(\s*([^\s)]*)", text) if not u.startswith(own)]
    if bad:
        raise Stop(f"note có link ra ngoài repo: {sorted(set(bad))}")
    if re.search(r"<[a-zA-Z/!]|(?<!\w)@\w", re.sub(r"`[^`\n]*`", "", text)):
        raise Stop("note có HTML hoặc @nhắc tên")


def publish(tag, live):
    check_tag(tag)
    f = OUT / "outputs" / f"{tag}.md"
    last = [r for r in rows("draft") if r["tag"] == tag and r["status"] == "ok"][-1:]
    if not f.exists() or not last:
        raise Stop(f"chưa có bản nháp {tag}")
    head, repo = last[0]["head"], repo_slug()
    check_note(f.read_text(encoding="utf-8"), repo)
    if not run("git", "branch", "-r", "--contains", head):
        raise Stop(f"{head[:7]} chưa push")
    exists = subprocess.run(["gh", "release", "view", tag, "-R", repo], capture_output=True).returncode == 0
    flag = f"--draft={'false' if live else 'true'}"
    url = run("gh", "release", "edit" if exists else "create", tag, "-R", repo, "--target", head,
              "--title", tag, "--notes-file", str(f), flag)
    log("publish", tag=tag, version=last[0]["version"], live=live, url=url,
        sha256=hashlib.sha256(f.read_bytes()).hexdigest()[:12])
    print(url)


def unpublish(tag):
    check_tag(tag)
    log("unpublish", tag=tag, url=run("gh", "release", "edit", tag, "-R", repo_slug(), "--draft=true"))
    print(f"{tag}: đã rút về draft")


def feedback():
    """Issue góp ý đang mở. None nếu không đọc được GitHub."""
    try:
        got = json.loads(run("gh", "issue", "list", "-R", repo_slug(), "--state", "open", "--limit", "200",
                             "--json", "number,title"))
    except (Stop, OSError, ValueError):
        return None
    return [i for i in got if i["title"].startswith(MARK)]


# ---------- eval và chuyển phiên bản ----------

def check_case(case, out):
    """Trả [(tên, đạt, nghiêm trọng)]. Chấm bằng code theo evals/cases.json."""
    items = out["items"]
    res = [("viết tiếng Việt", all(re.search(r"[À-ỹđĐ]", i["text"]) for i in items), False)]
    for c in case["checks"]:
        cited = [i for i in items if c.get("commit") in i["commits"]]
        if "section" in c:
            ok = any(i["section"] in c["section"] and re.search(c.get("match", ""), i["text"], re.I) for i in cited)
        elif "not_section" in c:
            ok = not any(i["section"] in c["not_section"] for i in (cited if "commit" in c else items))
        elif "never" in c:
            ok = not any(re.search(c["never"], i["text"], re.I) for i in items)
        else:
            ok = len(items) <= c["max_items"]
        res.append((c["name"], ok, c.get("critical", False)))
    return res


def suite():
    """Dấu vân tay của bộ eval: sửa ca hay dữ liệu thì điểm cũ hết giá trị."""
    return hashlib.sha256(b"".join(f.read_bytes() for f in sorted((HERE / "evals").glob("*.json")))).hexdigest()[:12]


def evaluate(v, k):
    ver, cases = version(v), json.loads((HERE / "evals/cases.json").read_text(encoding="utf-8"))
    batch = time.strftime("%Y%m%d-%H%M%S")

    def one(job):
        case, n = job
        data = json.loads((HERE / "evals" / case["file"]).read_text(encoding="utf-8"))
        row = generate(ver, data)
        checks = check_case(case, row["output"]) if row["status"] == "ok" else []
        return dict(row, batch=batch, suite=suite(), case=case["name"], n=n, checks=checks,
                    planned=len(cases) * k, want=len(case["checks"]) + 1)
    with ThreadPoolExecutor(5) as ex:
        for r in ex.map(one, [(c, n) for c in cases for n in range(1, k + 1)]):
            log("eval", **r)
            bad = [c[0] for c in r["checks"] if not c[1]]
            print(f"  {r['case']} lần {r['n']}: {r['status']} {r['reason']} {'sai: ' + '; '.join(bad) if bad else ''}")
    s = score(ver["fp"])
    print(f"v{v}: {summary(s)}")
    return s


def score(fp):
    """Điểm của lượt eval mới nhất có đúng dấu vân tay này. Lần không ra kết quả thì mọi mục của nó tính trượt."""
    R = [r for r in rows("eval") if r["fp"] == fp and r.get("suite") == suite()]
    R = [r for r in R if r["batch"] == R[-1]["batch"]]
    if not R or len(R) != R[0]["planned"]:
        return None
    got = [c for r in R for c in r["checks"]]
    return {"rows": R, "ok": sum(c[1] for c in got), "total": sum(r["want"] for r in R),
            "runs": len(R), "passed_gate": sum(r["status"] == "ok" for r in R),
            "first_try": sum(r["attempts"][0]["status"] == "ok" for r in R),
            "critical": sum(c[2] and not c[1] for c in got), "cost": sum(r["cost_usd"] for r in R),
            "seconds": sum(r["seconds"] for r in R) / len(R)}


def summary(s):
    return (f"ra kết quả {s['passed_gate']}/{s['runs']}, đúng mục kiểm {s['ok']}/{s['total']}, "
            f"lỗi nghiêm trọng {s['critical']}, {s['cost']:.4f} USD") if s else "chưa eval đủ"


def promote(v):
    """Bật phiên bản. Eval phải khớp đúng nội dung hiện tại của thư mục phiên bản."""
    new, old = score(version(v)["fp"]), state()["current"]
    if v == old:
        raise Stop(f"{v} đang bật rồi")
    why = None
    if not new:
        why = "chưa eval đúng bản này"
    elif new["passed_gate"] < new["runs"] or new["critical"]:
        why = summary(new)
    elif old:
        cur = score(version(old)["fp"])
        if not cur:
            why = f"bản đang bật v{old} chưa có điểm trên bộ eval hiện tại, chạy eval {old} trước"
        elif new["ok"] / new["total"] < cur["ok"] / cur["total"]:
            why = f"kém bản đang bật: {summary(new)}; v{old}: {summary(cur)}"
    log("promote", version=v, model=version(v)["model"], previous=old, status="refused" if why else "ok",
        reason=why or "")
    if why:
        raise Stop(f"không bật v{v}: {why}")
    set_state(current=v, previous=old)
    print(f"đang bật v{v} ({version(v)['model']}), bản trước: {old}")


def rollback(kind="rollback"):
    """Về bản trước và xoá đường quay lại: gọi lần hai thì dừng, không bật lại bản vừa bỏ."""
    s = state()
    if not s["previous"]:
        raise Stop("không có phiên bản trước")
    version(s["previous"])
    set_state(current=s["previous"], previous=None)
    log(kind, version=s["previous"], previous=s["current"])
    print(f"đã quay về v{s['previous']} từ v{s['current']}")


def drill(tag, rng):
    """Diễn tập thật: rollback, soạn một bản bằng phiên bản cũ, thử kill switch, rồi trả lại trạng thái."""
    before = state()
    t = time.monotonic()
    try:
        rollback("drill-rollback")
        switch = time.monotonic() - t
        row = draft(tag, rng, kind="drill")
        ready = time.monotonic() - t
        set_state(enabled=False)
        try:
            draft(tag, rng, kind="drill-off")
            blocked = False
        except Stop as e:
            blocked = "kill switch" in str(e)
    finally:
        set_state(**before)
    log("drill", **{"from": before["current"], "to": row["version"], "models": row["attempts"][-1]["models"],
                    "switch_s": round(switch, 2), "ready_s": round(ready, 1), "kill_switch_blocked": blocked,
                    "restored": state() == before})
    print(f"diễn tập: chuyển {switch:.2f} giây, ra bản dùng được sau {ready:.1f} giây, kill switch chặn: {blocked}")
    return blocked and state() == before


# ---------- theo dõi ----------

def p95(xs):
    xs = sorted(xs)
    return xs[max(0, -(-len(xs) * 95 // 100) - 1)]


def health():
    """Số liệu các lần soạn thật gần nhất, so với slo.json. Trả (dòng bảng, cảnh báo)."""
    slo = json.loads((HERE / "slo.json").read_text(encoding="utf-8"))
    R = rows("draft")[-slo["window_runs"]:]
    fb = feedback()
    if not R:
        return [], ["chưa có lần soạn nào"]
    got = [("Không ra bản nháp (%)", 100 * sum(r["status"] != "ok" for r in R) / len(R), slo["max_failed_pct"]),
           ("Phải sửa vì cổng kiểm (%)", 100 * sum(len(r["attempts"]) > 1 for r in R) / len(R), slo["max_retry_pct"]),
           ("p95 thời gian (giây)", p95([r["seconds"] for r in R]), slo["max_p95_s"]),
           ("Chi phí cao nhất một lần (USD)", max(r["cost_usd"] for r in R), slo["max_usd_per_run"]),
           ("Góp ý đang mở", None if fb is None else len(fb), slo["max_open_feedback"])]
    table = [(n, "không đọc được" if x is None else f"{x:.4f}" if "USD" in n else f"{x:g}" if x == int(x)
              else f"{x:.1f}", lim, "?" if x is None else "ok" if x <= lim else "VƯỢT") for n, x, lim in got]
    return table, [f"{n}: {x}, ngưỡng {lim}" for n, x, lim, s in table if s != "ok"]


def status():
    s, (table, alerts) = state(), health()
    print(f"{'BẬT' if s['enabled'] else 'TẮT'}, v{s['current']}, bản để rollback: {'v' + s['previous'] if s['previous'] else 'không có'}")
    for n, x, lim, st in table:
        print(f"  {st:5} {n}: {x} (ngưỡng {lim})")
    for i in feedback() or []:
        print(f"  góp ý #{i['number']} {i['title']}")
    if not s["enabled"]:
        alerts.append("trợ lý đang tắt")
    print("CẢNH BÁO: " + "; ".join(alerts) if alerts else "Ổn")
    return not alerts


def cell(s):
    return re.sub(r"\s+", " ", str(s)).replace("|", "\\|")


def report():
    s = state()
    L = ["# Kết quả W03", "", "Sinh bằng `python3 release_notes.py report` từ `logs/runs.jsonl`. Không sửa tay.", "",
         f"- Đang bật: v{s['current']}" + (f" (`{version(s['current'])['model']}`)" if s["current"] else "")
         + f", bản để rollback: {'v' + s['previous'] if s['previous'] else 'không có'}", "", "## Eval từng phiên bản", "",
         "| Phiên bản | Model ghim | Ra kết quả | Qua cổng ngay lần đầu | Đúng mục kiểm | Lỗi nghiêm trọng | "
         "Giây trung bình | USD |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    detail = []
    for d in sorted((HERE / "versions").iterdir()):
        v = version(d.name)
        e = score(v["fp"])
        if not e:
            L.append(f"| {d.name} | `{v['model']}` | chưa chạy | | | | | |")
            continue
        L.append(f"| {d.name} | `{v['model']}` | {e['passed_gate']}/{e['runs']} | {e['first_try']}/{e['runs']} | "
                 f"{e['ok']}/{e['total']} | {e['critical']} | {e['seconds']:.1f} | {e['cost']:.4f} |")
        for r in e["rows"]:
            detail += [f"| {d.name} | {r['case']} | {r['n']} | cổng kiểm | {cell(a['reason'])} |"
                       for a in r["attempts"] if a["status"] != "ok"]
            detail += [f"| {d.name} | {r['case']} | {r['n']} | {'nghiêm trọng' if c[2] else 'thường'} | {cell(c[0])} |"
                       for c in r["checks"] if not c[1]]
    L += ["", "Mục sai và lần bị cổng kiểm trả lại:", "", "| Phiên bản | Ca | Lần | Loại | Chi tiết |",
          "| --- | --- | --- | --- | --- |", *(detail or ["| không có | | | | |"])]
    L += ["", "## Đổi phiên bản", "", "| Lúc | Việc | Phiên bản | Bản trước | Kết quả |", "| --- | --- | --- | --- | --- |"]
    L += [f"| {r['at']} | {r['kind']} | {r['version']} | {r['previous']} | {r.get('status', 'ok')} {cell(r.get('reason', ''))} |"
          for r in rows("promote", "rollback")]
    L += ["", "## Diễn tập rollback", ""]
    for r in rows("drill")[-1:]:
        L += [f"- {r['at']}: v{r['from']} → v{r['to']}, chuyển mất {r['switch_s']} giây, có bản nháp mới sau "
              f"{r['ready_s']} giây, model chạy thật {', '.join(r['models'])}",
              f"- Kill switch chặn lần gọi kế tiếp: {'có' if r['kill_switch_blocked'] else 'KHÔNG'}",
              f"- Trả lại trạng thái cũ: {'có' if r['restored'] else 'KHÔNG'}"]
    L += [] if rows("drill") else ["Chưa diễn tập."]
    L += ["", "## Các lần soạn thật", "", "| Lúc | Tag | Commit | Phiên bản | Lần gọi | Giây | USD | Kết quả |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    L += [f"| {r['at']} | {r['tag']} | {r['commits']} | {r['version']} | {len(r['attempts'])} | {r['seconds']} | "
          f"{r['cost_usd']:.4f} | {r['status']} {cell(r['reason'])} |" for r in rows("draft")]
    table, alerts = health()
    L += ["", "## Theo dõi lúc dựng báo cáo", "", "| Chỉ số | Giá trị | Ngưỡng | |", "| --- | --- | --- | --- |"]
    L += [f"| {n} | {x} | {lim} | {st} |" for n, x, lim, st in table]
    L += ["", "Cảnh báo: " + ("; ".join(alerts) if alerts else "không có"), "", "## Đã đăng", ""]
    L += [f"- {r['at']} {r['kind']} {r['tag']} {'công khai' if r.get('live') else 'draft'}: {r['url']}"
          for r in rows("publish", "unpublish")] or ["Chưa đăng bản nào."]
    (OUT / "RESULT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("đã dựng RESULT.md")


def main(a):
    cmd, n = (a[0] if a else ""), len(a)
    try:
        if cmd == "draft" and n == 3:
            draft(a[1], a[2])
        elif cmd == "publish" and n in (2, 3) and a[2:] in ([], ["--live"]):
            publish(a[1], n == 3)
        elif cmd == "unpublish" and n == 2:
            unpublish(a[1])
        elif cmd == "status" and n == 1:
            return 0 if status() else 1
        elif cmd == "eval" and n in (2, 3):
            evaluate(a[1], int(a[2]) if n == 3 else 2)
        elif cmd == "promote" and n == 2:
            promote(a[1])
        elif cmd == "rollback" and n == 1:
            rollback()
        elif cmd in ("on", "off") and n == 1:
            set_state(enabled=cmd == "on")
            log(cmd)
            print("đã mở" if cmd == "on" else "đã tắt: mọi lần gọi model mới bị chặn")
        elif cmd == "drill" and n == 3:
            return 0 if drill(a[1], a[2]) else 1
        elif cmd == "report" and n == 1:
            report()
        else:
            print(__doc__)
            return 2
    except Stop as e:
        print(f"DỪNG: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
