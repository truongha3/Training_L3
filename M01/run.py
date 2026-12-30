#!/usr/bin/env python3
"""M01: các phiên Claude chạy song song, mỗi phiên một worktree và một branch, rồi gộp và chạy test chung.

    python3 run.py          chạy thật, tạo branch m01/*, ghi outputs/
    python3 run.py report   dựng RESULT.md từ outputs/
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"
APP = "M01/app"
MERGED = "m01/gop"
MODEL = os.environ.get("LAB_MODEL", "sonnet")
TIMEOUT = 900
TEST = "src/test/java/com/example/coupon/CouponServiceTest.java"
T0 = time.monotonic()


def git_run(*a, cwd=HERE):
    return subprocess.run(["git", *a], cwd=str(cwd), capture_output=True, text=True)


def git(*a, cwd=HERE):
    p = git_run(*a, cwd=cwd)
    if p.returncode:
        sys.exit(f"git {' '.join(a)} hỏng: {p.stderr.strip()}")
    return p.stdout


def table(text, header):
    """Các dòng của bảng markdown có đúng hàng tiêu đề này."""
    rows, inside = [], False
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.strip().startswith("|") else None
        if cells == header:
            inside = True
        elif cells is None:
            inside = False
        elif inside and not set("".join(cells)) <= set("-: "):
            rows.append(cells)
    return rows


def read_plan(text):
    rows = table(text, ["Phiên", "Branch", "File được sửa", "Xong khi"])
    plan = {r[0]: {"branch": r[1], "files": re.findall(r"`([^`]+)`", r[2])} for r in rows}
    if not 2 <= len(plan) <= 4:
        sys.exit("PLAN.md phải có 2 đến 4 phiên.")
    for a, b in combinations(plan, 2):
        both = set(plan[a]["files"]) & set(plan[b]["files"])
        if both:
            sys.exit(f"PLAN.md giao cùng file cho {a} và {b}: {', '.join(sorted(both))}")
    return plan


# ---------- Cổng kiểm ----------

def mvn_test(app):
    p = subprocess.run(["mvn", "-q", "clean", "test"], cwd=str(app), capture_output=True, text=True)
    total = bad = 0
    for x in (app / "target/surefire-reports").glob("TEST-*.xml"):
        s = ET.parse(str(x)).getroot()
        total += int(s.get("tests"))
        bad += int(s.get("failures")) + int(s.get("errors")) + int(s.get("skipped"))
    return {"ok": p.returncode == 0 and total > 0 and bad == 0, "passed": total - bad, "total": total}


def original_test(app, base_test):
    """Bộ test gốc chạy trên code của branch, nên phiên test không thể đạt bằng cách xoá hay nới test."""
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp) / "app"
        shutil.copytree(app, c, ignore=shutil.ignore_patterns("target", "test"))
        (c / TEST).parent.mkdir(parents=True)
        (c / TEST).write_text(base_test, encoding="utf-8")
        return mvn_test(c)


def doc_examples(app):
    """Chạy từng dòng ví dụ trong docs/API.md trên code của branch đó. Cần target/classes, nên gọi sau mvn_test."""
    f = app / "docs/API.md"
    if not f.exists():
        return None
    rows = table(f.read_text(encoding="utf-8"),
                 ["Loại", "Giá trị", "Mức tối thiểu", "Tổng tiền", "Hết hạn", "Ngày dùng", "Kết quả"])
    rows = [[c.strip("`") for c in r] for r in rows]
    good = [r for r in rows if len(r) == 7 and r[0] in ("PERCENT", "FIXED") and all(x.isdigit() for x in r[1:4])
            and all(re.fullmatch(r"\d{4}-\d\d-\d\d", x) for x in r[4:6])]
    shape = (len(good) == len(rows) >= 6 and any(r[2] == r[3] != "0" for r in good) and any(r[4] == r[5] for r in good))
    p = subprocess.run(["java", "-cp", str(app / "target/classes"), str(HERE / "CallDiscount.java"),
                        *[",".join(r[:6]) for r in good]], capture_output=True, text=True)
    got = p.stdout.split()
    wrong = [{"example": r[:6], "docs": r[6], "code": g} for r, g in zip(good, got) if r[6] != g]
    return {"ok": shape and len(got) == len(good) and not wrong, "shape": shape,
            "passed": len(got) - len(wrong), "total": len(rows), "wrong": wrong}


def review_table(app, base_app):
    """Bảng đúng mẫu và mỗi vị trí trỏ tới dòng có thật trong code gốc. Không chấm phát hiện đúng hay sai."""
    f = app / "docs/REVIEW-API.md"
    if not f.exists():
        return None
    rows = table(f.read_text(encoding="utf-8"), ["Mức", "Vị trí", "Vấn đề", "Đề xuất"])
    lines = {p.name: len(p.read_text(encoding="utf-8").splitlines()) for p in (base_app / "src").rglob("*.java")}
    levels, good = {}, 0
    for r in rows:
        m = re.search(r"(\w+\.java):(\d+)", r[1]) if len(r) == 4 else None
        good += bool(m and r[0] in ("Cao", "Vừa", "Thấp") and 1 <= int(m[2]) <= lines.get(m[1], 0))
        levels[r[0]] = levels.get(r[0], 0) + 1
    return {"ok": 0 < len(rows) == good, "passed": good, "total": len(rows), "levels": levels}


def check(app, base_app, base_test):
    return {"mvn": mvn_test(app), "original": original_test(app, base_test), "docs": doc_examples(app),
            "review": review_table(app, base_app)}


# ---------- Chạy phiên ----------

def session(name, job, wt):
    """Một tiến trình claude riêng, cwd là app trong worktree riêng, chỉ được sửa file của mình."""
    tools, allow = ["Read", "Grep", "Glob", "Edit", "Write"], [f"Edit({f})" for f in job["files"]]
    if name == "test":
        tools, allow = tools + ["Bash"], allow + ["Bash(mvn -q test)"]
    brief = (HERE / f"briefs/{name}.md").read_text(encoding="utf-8")

    def clean(v):
        s = json.dumps(v, ensure_ascii=False)
        for path in (os.path.realpath(wt), str(wt)):
            s = s.replace(path, f"<wt-{name}>")
        return s.replace(str(Path.home()), "~")

    res = {"start": round(time.monotonic() - T0, 1), "subtype": "không có kết quả", "denied": 0}
    p = subprocess.Popen(
        ["claude", "-p", brief, "--model", MODEL, "--output-format", "stream-json", "--verbose", "--max-turns", "40",
         "--max-budget-usd", "2", "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
         "--permission-mode", "dontAsk", "--tools", ",".join(tools), "--allowedTools", *allow],
        cwd=str(wt / APP), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
        start_new_session=True)
    timer = threading.Timer(TIMEOUT, lambda: os.killpg(p.pid, signal.SIGKILL))
    timer.start()
    with open(OUT / f"{name}.jsonl", "w", encoding="utf-8") as f:
        def put(**kv):
            f.write(clean(dict({"t": round(time.monotonic() - T0, 1)}, **kv)) + "\n")
        put(event="start", brief=f"briefs/{name}.md", model=MODEL, allowed=allow)
        for line in p.stdout:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "system" and e.get("subtype") == "init":
                res.update(session=e["session_id"], model=e.get("model"))
                put(event="init", session=e["session_id"], cwd=e["cwd"], model=e.get("model"))
            elif e.get("type") in ("assistant", "user") and isinstance(e["message"]["content"], list):
                for c in e["message"]["content"]:
                    if c["type"] == "text":
                        put(event="text", text=c["text"])
                    elif c["type"] == "tool_use":
                        put(event="tool", tool=c["name"], input=c["input"])
                    elif c["type"] == "tool_result":
                        t = c["content"] if isinstance(c["content"], str) else json.dumps(c["content"], ensure_ascii=False)
                        put(event="tool_result", is_error=bool(c.get("is_error")), text=t[:1500])
            elif e.get("type") == "result":
                u = e["usage"]
                res.update(subtype=e["subtype"], turns=e["num_turns"], cost_usd=round(e["total_cost_usd"], 4),
                           tokens_in=sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                                                 "cache_read_input_tokens")),
                           tokens_out=u["output_tokens"], denied=len(e.get("permission_denials", [])))
                put(event="result", **{k: v for k, v in res.items() if k != "start"})
    p.wait()
    timer.cancel()
    res["end"] = round(time.monotonic() - T0, 1)
    print(f"  {name}: {res['subtype']}, {res['end'] - res['start']:.0f} giây", flush=True)
    return res


def commit(name, job, wt):
    """Harness commit, không phải agent. Có file ngoài phạm vi thì không commit gì."""
    changed = [x[3:] for x in git("status", "--porcelain", "-uall", cwd=wt).splitlines()]
    outside = [x for x in changed if x not in [f"{APP}/{f}" for f in job["files"]]]
    done = bool(changed and not outside)
    if done:
        git("add", "--", *changed, cwd=wt)
        git("commit", "-qm", f"feat(m01): add {name} session result\n\nCo-Authored-By: Claude <noreply@anthropic.com>", cwd=wt)
    return {"outside": outside, "committed": done}


def main():
    plan = read_plan((HERE / "PLAN.md").read_text(encoding="utf-8"))
    if git("status", "--porcelain", "--", "app", "PLAN.md", "briefs").strip():
        sys.exit("M01/app, PLAN.md và briefs/ phải được commit trước, vì các branch tách ra từ HEAD.")
    branches = [j["branch"] for j in plan.values()] + [MERGED]
    old = [b for b in branches if git_run("rev-parse", "-q", "--verify", f"refs/heads/{b}").returncode == 0]
    if old:
        sys.exit(f"Đã có branch của lần chạy trước: {' '.join(old)}\nMuốn chạy lại thì tự xoá: git branch -D {' '.join(old)}")
    base = git("rev-parse", "HEAD").strip()
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    tmp, trees = Path(tempfile.mkdtemp(prefix="m01-")), []

    def tree(name, *args):
        git("worktree", "add", "-q", *args[:-1], str(tmp / name), args[-1])
        trees.append(tmp / name)
        return tmp / name

    try:
        base_app = tree("base", "--detach", base) / APP
        wts = {n: tree(n, "-b", j["branch"], base) for n, j in plan.items()}
        listing = git("worktree", "list")
        for path, name in ((os.path.realpath(tmp), "<tmp>"), (str(tmp), "<tmp>"), (str(HERE.parent), "<repo>"),
                           (str(Path.home()), "~")):
            listing = listing.replace(path, name)
        (OUT / "worktrees.txt").write_text(listing, encoding="utf-8")

        print(f"Chạy {len(plan)} phiên song song, model {MODEL}", flush=True)
        with ThreadPoolExecutor(len(plan)) as ex:
            jobs = {n: ex.submit(session, n, plan[n], wts[n]) for n in plan}
            run = {n: f.result() for n, f in jobs.items()}
        for n, job in plan.items():
            run[n].update(commit(n, job, wts[n]), branch=job["branch"])
            run[n]["sha"] = git("rev-parse", "--short", job["branch"]).strip()
            run[n]["files"] = git("diff", "--name-only", base, job["branch"]).split()

        print("Gộp và chạy test chung", flush=True)
        gop, merges = tree("gop", "-b", MERGED, base), []
        for job in plan.values():
            p = git_run("merge", "--no-ff", "-m", f"Merge {job['branch']} into {MERGED}", job["branch"], cwd=gop)
            merges.append({"branch": job["branch"], "ok": p.returncode == 0})
            if p.returncode:
                git_run("merge", "--abort", cwd=gop)
        base_test = (base_app / TEST).read_text(encoding="utf-8")
        apps = {"gốc": base_app, **{n: w / APP for n, w in wts.items()}, "gộp": gop / APP}
        checks = {n: check(a, base_app, base_test) for n, a in apps.items()}
        (OUT / "merge-log.txt").write_text(git("log", "--graph", "--format=%h %s", f"{base}..{MERGED}"), encoding="utf-8")
        (OUT / "merged.diff").write_text(git("diff", base, MERGED), encoding="utf-8")
        (OUT / "run.json").write_text(json.dumps(
            {"model": MODEL, "base": base[:7], "sessions": run, "merges": merges,
             "merged_sha": git("rev-parse", "--short", MERGED).strip(), "checks": checks},
            ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    finally:
        for t in trees:     # chỉ gỡ worktree do lần chạy này tạo, branch giữ lại để nộp
            git_run("worktree", "remove", "--force", str(t))
        shutil.rmtree(tmp, ignore_errors=True)


# ---------- Báo cáo ----------

def report():
    d = json.loads((OUT / "run.json").read_text(encoding="utf-8"))
    s, ck, m = d["sessions"], d["checks"], d["checks"]["gộp"]

    def mark(ok):
        return "ĐẠT" if ok else "HỎNG"

    def cell(c):
        return "không có" if c is None else f"{c['passed']}/{c['total']} {mark(c['ok'])}"

    first, last = min(x["start"] for x in s.values()), max(x["end"] for x in s.values())
    overlap = min(x["end"] for x in s.values()) - max(x["start"] for x in s.values())
    total = sum(x["end"] - x["start"] for x in s.values())
    shared = [(a, b, sorted(set(s[a]["files"]) & set(s[b]["files"]))) for a, b in combinations(s, 2)]
    own = all(len({x.get(k) for x in s.values()} - {None}) == len(s) for k in ("branch", "session"))
    verdict = {
        "Mỗi phiên có worktree, branch và session riêng": own,
        "Các phiên chạy chồng thời gian": overlap > 0,
        "Phiên nào cũng kết thúc bình thường và có commit": all(x["subtype"] == "success" and x["committed"] for x in s.values()),
        "Không phiên nào sửa ngoài phạm vi": not any(x["outside"] for x in s.values()),
        "Không có file nào bị hai phiên cùng sửa": not any(f for _, _, f in shared),
        "Gộp đủ các branch, không xung đột": all(x["ok"] for x in d["merges"]),
        "Test chung trên bản gộp": all(m[k] and m[k]["ok"] for k in ("mvn", "original", "docs", "review")),
    }
    md = ["# M01 · Chạy nhiều phiên agent song song", "",
          f"Sinh bằng `run.py report` từ `outputs/`. Model: {d['model']}. Mọi branch tách từ commit `{d['base']}`.", "",
          "## Kết luận", "", "| Điều kiện | Kết quả |", "| --- | --- |",
          *[f"| {k} | {mark(v)} |" for k, v in verdict.items()], "",
          "## Từng phiên", "",
          "| Phiên | Branch | Commit | File đã sửa | Bắt đầu, giây | Xong, giây | Lượt | Token vào | Token ra | USD | Tool bị từ chối | Log |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for n, x in s.items():
        files = "<br>".join(f"`{f[len(APP) + 1:]}`" for f in x["files"]) or "không có"
        nums = " | ".join(str(x.get(k, "-")) for k in ("turns", "tokens_in", "tokens_out", "cost_usd", "denied"))
        md.append(f"| {n} | `{x['branch']}` | `{x['sha']}` | {files} | {x['start']} | {x['end']} | {nums} | "
                  f"[{n}.jsonl](outputs/{n}.jsonl) |")
    md += ["", f"Cả {len(s)} phiên cùng chạy trong {max(overlap, 0):.1f} giây. Xong hết sau {last - first:.1f} giây, cộng dồn "
           f"từng phiên là {total:.1f} giây. Tổng chi phí {sum(x.get('cost_usd', 0) for x in s.values()):.4f} USD.", "",
           "Token vào tính cả phần đọc từ cache.", "",
           "## File chung giữa các branch", "", "| Cặp branch | File chung |", "| --- | --- |",
           *[f"| `{s[a]['branch']}` và `{s[b]['branch']}` | {', '.join(f) or 'rỗng'} |" for a, b, f in shared], "",
           f"## Kiểm trước và sau khi gộp vào `{MERGED}` (`{d['merged_sha']}`)", "",
           "| Bản | mvn test | Bộ test gốc | Ví dụ trong API.md chạy trên code | Phát hiện review đúng mẫu |",
           "| --- | --- | --- | --- | --- |",
           *[f"| {n} | {cell(c['mvn'])} | {cell(c['original'])} | {cell(c['docs'])} | {cell(c['review'])} |" for n, c in ck.items()], ""]
    for n, c in ck.items():
        for w in (c["docs"] or {}).get("wrong", []):
            md.append(f"- Bản {n}: ví dụ `{', '.join(w['example'])}` tài liệu ghi {w['docs']}, code trả {w['code']}.")
    if m["review"]:
        md += ["", "Phát hiện của phiên review theo mức: " + ", ".join(f"{k} {v}" for k, v in m["review"]["levels"].items()) + "."]
    md += ["", "Lịch sử gộp: [merge-log.txt](outputs/merge-log.txt). Thay đổi sau khi gộp: [merged.diff](outputs/merged.diff). "
           "Worktree lúc chạy: [worktrees.txt](outputs/worktrees.txt).", ""]
    (HERE / "RESULT.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(f"{mark(v):5} {k}" for k, v in verdict.items()))
    return all(verdict.values())


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["report"]):
        sys.exit(__doc__)
    if not sys.argv[1:]:
        main()
    sys.exit(0 if report() else 1)
