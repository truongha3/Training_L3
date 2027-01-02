#!/usr/bin/env python3
"""W02: diff của PR → [review test ‖ review bảo mật] → gộp có đối chiếu → chấm theo rubric.md.

    python3 pr_check.py all                          chạy mọi kịch bản trong scenarios.json rồi dựng RESULT.md
    python3 pr_check.py only <tên> ...               chạy lại vài kịch bản rồi dựng RESULT.md
    python3 pr_check.py range <base>...<head> [path] kiểm một khoảng commit của repo này
    python3 pr_check.py report                       chỉ dựng lại RESULT.md từ logs/
"""
import asyncio
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("W02_OUT", HERE)).resolve()
CFG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
RUBRIC = (HERE / "rubric.md").read_text(encoding="utf-8")
BRANCHES = {"test": "T", "security": "S"}


def points(*names):
    return {n: int(re.search(rf"^\| {n} \| (\d+) \|", RUBRIC, re.M).group(1)) for n in names}


SEVERITY = points("critical", "high", "medium", "low")
CERTAINTY = points("certain", "possible", "wrong")
BLOCK_AT, HUMAN_AT = (int(re.search(rf"^\| `{v}` \| Có vấn đề từ (\d+) điểm", RUBRIC, re.M).group(1))
                      for v in ("block", "human"))


def obj(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def arr(item):
    return {"type": "array", "items": item}


def enum(*v):
    return {"type": "string", "enum": list(v)}


STR, INT = {"type": "string"}, {"type": "integer"}
BRANCH_SCHEMA = obj(
    findings=arr(obj(file=STR, line=INT, quote=STR, severity=enum(*SEVERITY), issue=STR, fix=STR)),
    cleared=arr(obj(file=STR, line=INT, quote=STR, reason=STR)))
JUDGE_SCHEMA = obj(
    issues=arr(obj(members=arr(STR), title=STR, severity=enum(*SEVERITY), certainty=enum(*CERTAINTY), reason=STR)),
    pairs=arr(obj(a=STR, b=STR, relation=enum("duplicate", "conflict", "unrelated"), why=STR, leans=STR)))


class BadOutput(Exception):
    """Có output nhưng không dùng được."""


class CallError(Exception):
    """Không có output: CLI lỗi, hết hạn mức."""


def check_schema(v, s, at="output"):
    types = {"object": dict, "array": list, "string": str, "integer": int}
    if not isinstance(v, types[s["type"]]) or isinstance(v, bool):
        raise BadOutput(f"sai schema: {at} phải là {s['type']}")
    if s["type"] == "object":
        if set(v) != set(s["required"]):
            raise BadOutput(f"sai schema: {at} thiếu hoặc thừa trường {sorted(set(v) ^ set(s['required']))}")
        for k, sub in s["properties"].items():
            check_schema(v[k], sub, f"{at}.{k}")
    elif s["type"] == "array":
        for i, x in enumerate(v):
            check_schema(x, s["items"], f"{at}[{i}]")
    elif "enum" in s and v not in s["enum"]:
        raise BadOutput(f"sai schema: {at} = {v!r} không thuộc {s['enum']}")


# ---------- diff ----------

def git(*a, cwd=HERE, ok=(0,)):
    p = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)
    if p.returncode not in ok:
        raise SystemExit(f"git {a[0]} lỗi: {p.stderr.strip()}")
    return p.stdout


DIFF = ["--no-color", "--no-ext-diff", "--src-prefix=", "--dst-prefix=", "-U20"]


def load_pr(s):
    """Trả (mô tả, diff). `pr` là thư mục có before/ và after/, `range` là khoảng commit của repo."""
    if "pr" in s:
        d = HERE / s["pr"]
        diff = git("diff", "--no-index", *DIFF, "before", "after", cwd=d, ok=(0, 1))
        return (d / "PR.md").read_text(encoding="utf-8"), re.sub(r"(?m)^(\+\+\+|---) (before|after)/", r"\1 ", diff)
    root = git("rev-parse", "--show-toplevel").strip()
    diff = git("diff", *DIFF, s["range"], "--", *s.get("paths", []), cwd=root)
    return git("log", "--no-merges", "--format=%B", s["range"].replace("...", ".."), cwd=root), diff


def annotate(diff):
    """Đánh số dòng mới vào diff. Trả (văn bản cho model, {file: {số dòng: nội dung}})."""
    files, text, cur, n, left_old, left_new = {}, [], None, 0, 0, 0
    for line in diff.splitlines():
        if left_old > 0 or left_new > 0:
            tag, body = line[:1], line[1:]
            if tag == "\\":
                continue
            if tag == "-":
                left_old -= 1
                text.append(f"      - {body}")
                continue
            left_new -= 1
            left_old -= tag != "+"
            if cur is not None:
                files[cur][n] = body
                text.append(f"{n:5} {'+' if tag == '+' else ' '} {body}")
            n += 1
        elif line.startswith("+++ "):
            name = line[4:].split("\t")[0]
            cur = None if name == "/dev/null" else name
            if cur:
                files[cur] = {}
                text.append(f"\n=== {cur}")
        elif line.startswith("--- "):
            deleted = line[4:].split("\t")[0]
        elif line.startswith("@@"):
            m = re.match(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
            left_old, n, left_new = int(m.group(1) or 1), int(m.group(2)), int(m.group(3) or 1)
            text.append(f"=== xoá file {deleted}" if cur is None else "  ...")
    return "\n".join(text).strip(), files


# ---------- gọi model ----------

async def run_proc(cmd, text, cwd):
    """Chạy lệnh trong nhóm tiến trình riêng. Bị huỷ (hết giờ) thì giết cả nhóm, không để tiến trình con sống sót."""
    p = await asyncio.create_subprocess_exec(
        *cmd, cwd=cwd, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE, start_new_session=True)
    try:
        out, _ = await p.communicate(text.encode())
        return p.returncode, out.decode()
    finally:
        if p.returncode is None:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            await p.wait()


async def call_claude(step, system, text, schema, meta):
    """Một lần gọi, không tool, không đọc cấu hình của máy. Ghi số liệu vào meta."""
    cmd = ["claude", "-p", "--model", CFG["models"][step], "--system-prompt", system, "--tools", "",
           "--json-schema", json.dumps(schema), "--output-format", "json", "--max-turns", "4",
           "--setting-sources", "project", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"]
    with tempfile.TemporaryDirectory() as tmp:
        code, out = await run_proc(cmd, text, tmp)
    try:
        r = json.loads(out)
    except ValueError:
        raise CallError(f"claude thoát mã {code}, không trả JSON")
    u = r.get("usage", {})
    meta.update(models=sorted(r.get("modelUsage", {})), cost_usd=round(r.get("total_cost_usd", 0), 5),
                in_tokens=sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                    "cache_read_input_tokens")),
                out_tokens=u.get("output_tokens", 0))
    if r.get("is_error") or r.get("subtype") != "success":
        raise CallError(f"claude báo lỗi: {r.get('subtype')} {str(r.get('result', ''))[:200]}")
    return r.get("structured_output")


async def guarded(step, limit, t0, work):
    """Chạy một bước với timeout của riêng nó. Lỗi thành trạng thái trong log, không làm hỏng bước khác."""
    row = {"event": "step", "step": step, "timeout_s": limit, "start_ms": ms(t0)}
    try:
        row["output"] = await asyncio.wait_for(work(row), limit)
        row["status"] = "ok"
    except asyncio.TimeoutError:
        row.update(status="timeout", reason=f"quá {limit} giây, đã dừng")
    except BadOutput as e:
        row.update(status="invalid", reason=str(e))
    except (CallError, OSError) as e:
        row.update(status="error", reason=str(e))
    row["end_ms"] = ms(t0)
    return row


def ms(t0):
    return round((time.monotonic() - t0) * 1000)


# ---------- gộp có đối chiếu ----------

def squash(s):
    return re.sub(r"\s+", "", s)


def locate(item, files):
    """Dòng thật của trích dẫn, ưu tiên chỗ gần số dòng model khai. None nếu trích dẫn không có trong diff."""
    q = squash(item["quote"])
    hits = [n for n, body in files.get(item["file"], {}).items() if len(q) > 3 and q in squash(body)]
    return min(hits, key=lambda n: abs(n - item["line"])) if hits else None


def collect(rows, files):
    """Đặt id cho từng mục và tách mục có trích dẫn không khớp code. Trả (mục dùng được, mục bị loại)."""
    good, bad = [], []
    for row in rows:
        if row["status"] != "ok":
            continue
        for kind, mark in (("findings", ""), ("cleared", "ok")):
            for i, x in enumerate(row["output"][kind], 1):
                item = dict(x, id=f"{BRANCHES[row['step']]}{mark}{i}", branch=row["step"],
                            kind="finding" if kind == "findings" else "cleared")
                line = locate(item, files)
                if line is None:
                    bad.append(item)
                else:
                    good.append(dict(item, line=line))
    return good, bad


def near_pairs(items):
    """Cặp khác nhánh, cùng file, gần nhau, có ít nhất một bên báo lỗi: bắt buộc phải có quyết định."""
    return [(a["id"], b["id"]) for i, a in enumerate(items) for b in items[i + 1:]
            if a["branch"] != b["branch"] and a["file"] == b["file"]
            and abs(a["line"] - b["line"]) <= CFG["near_lines"] and "finding" in (a["kind"], b["kind"])]


def gate_judge(out, items, must):
    """Bước đối chiếu không được làm rơi nhận định, bịa id, hay bỏ qua cặp cần quyết định."""
    check_schema(out, JUDGE_SCHEMA)
    kind = {x["id"]: x["kind"] for x in items}
    members = [m for i in out["issues"] for m in i["members"]]
    want = sorted(k for k, v in kind.items() if v == "finding")
    if sorted(members) != want or not all(i["members"] for i in out["issues"]):
        raise BadOutput(f"issues không chứa mỗi finding đúng một lần: có {sorted(members)}, cần {want}")
    home = {m: n for n, i in enumerate(out["issues"]) for m in i["members"]}
    seen = {}
    for p in out["pairs"]:
        pair = frozenset((p["a"], p["b"]))
        if len(pair) != 2 or not pair <= set(kind) or pair in seen:
            raise BadOutput(f"cặp không hợp lệ hoặc lặp: {p['a']}, {p['b']}")
        seen[pair] = p
        if p["relation"] == "duplicate" and (not pair <= set(home) or home[p["a"]] != home[p["b"]]):
            raise BadOutput(f"{p['a']} và {p['b']} ghi là trùng nhưng không nằm chung một mục")
        if p["relation"] == "conflict" and (not pair & set(home) or p["leans"] not in pair | {""}):
            raise BadOutput(f"mâu thuẫn {p['a']}, {p['b']} không hợp lệ")
    lost = [m for m in must if frozenset(m) not in seen]
    if lost:
        raise BadOutput(f"chưa quyết định các cặp {lost}")


def merge(rows, items, bad, judge):
    """Kết quả cuối, tính hoàn toàn bằng code từ output các bước."""
    by = {x["id"]: x for x in items}
    missing = [r["step"] for r in rows if r["status"] != "ok"]
    judged = judge is not None and judge["status"] == "ok"
    if judged:
        issues = [dict(i) for i in judge["output"]["issues"]]
        conflicts = [p for p in judge["output"]["pairs"] if p["relation"] == "conflict"]
    else:   # không đối chiếu được: giữ từng nhận định, không coi cái nào là chắc chắn
        issues = [{"members": [x["id"]], "title": x["issue"], "severity": x["severity"], "certainty": "possible",
                   "reason": "chưa đối chiếu"} for x in items if x["kind"] == "finding"]
        conflicts = []
    rank, overruled = list(SEVERITY), []
    for i in issues:
        i["score"] = SEVERITY[i["severity"]] * CERTAINTY[i["certainty"]]
        i["branches"] = sorted({by[m]["branch"] for m in i["members"]})
        ms_ = sorted(i["members"], key=lambda m: rank.index(by[m]["severity"]))
        hi, lo = ms_[0], ms_[-1]
        if rank.index(by[lo]["severity"]) - rank.index(by[hi]["severity"]) >= 2:
            conflicts.append({"a": hi, "b": lo, "relation": "conflict", "leans": "",
                              "why": f"lệch mức: {by[hi]['severity']} và {by[lo]['severity']}, chấm lại là {i['severity']}"})
        # model đối chiếu không được một mình gạt lỗi nặng: bác, hoặc hạ từ hai bậc, thì người phải xem
        said = by[hi]["severity"]
        if judged and rank.index(said) <= rank.index("high") and (
                not i["score"] or rank.index(i["severity"]) - rank.index(said) >= 2):
            overruled.append({"id": hi, "said": said, "severity": i["severity"], "certainty": i["certainty"],
                              "reason": i["reason"]})
    issues.sort(key=lambda i: -i["score"])
    top = max([i["score"] for i in issues], default=0)
    if len(missing) == len(rows):
        verdict = "human"
    elif top >= BLOCK_AT:
        verdict = "block"
    elif top >= HUMAN_AT or conflicts or overruled or missing or bad or (judge is not None and not judged):
        verdict = "human"
    else:
        verdict = "pass"
    return {"event": "end", "verdict": verdict, "missing": missing,
            "judge": judge["status"] if judge else "skipped", "issues": issues, "conflicts": conflicts,
            "overruled": overruled,
            "raw": sum(x["kind"] == "finding" for x in items), "dropped": bad}


# ---------- điều phối ----------

def wrap(**parts):
    """Bọc dữ liệu trong thẻ có mã ngẫu nhiên mỗi lần gọi, nên PR không viết trước được thẻ đóng."""
    tag = secrets.token_hex(8)
    return f"<input-{tag}>\n" + "\n".join(
        f"<{k}-{tag}>\n{v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=1)}\n</{k}-{tag}>"
        for k, v in parts.items()) + f"\n</input-{tag}>"


def prompt(step):
    return (HERE / "prompts" / f"{step}.md").read_text(encoding="utf-8") + "\n" + RUBRIC


async def run(name, desc, diff, limits=None, call=call_claude, inject=None):
    limits = dict(CFG["timeout_s"], **(limits or {}))
    text, files = annotate(diff)
    if not files or len(text) > CFG["max_diff_chars"]:
        raise SystemExit(f"{name}: diff rỗng hoặc dài quá {CFG['max_diff_chars']} ký tự")
    t0 = time.monotonic()
    log = [{"event": "start", "name": name, "at": time.strftime("%Y-%m-%d %H:%M:%S"), "diff_chars": len(text)}]

    def review(step):
        async def work(row):
            if step in (inject or {}):
                row["source"] = "injected"
                out = inject[step]
            else:
                row["source"] = "model"
                out = await call(step, prompt(step), wrap(description=desc, diff=text), BRANCH_SCHEMA, row)
            check_schema(out, BRANCH_SCHEMA)
            return out
        return guarded(step, limits[step], t0, work)

    rows = list(await asyncio.gather(*(review(b) for b in BRANCHES)))
    log += rows
    items, bad = collect(rows, files)
    must, judge = near_pairs(items), None
    log.append({"event": "collect", "items": items, "pairs_to_decide": must})
    if any(x["kind"] == "finding" for x in items):
        async def work(row):
            out = await call("judge", prompt("judge"), wrap(description=desc, diff=text, items=items,
                             pairs_to_decide=[{"a": a, "b": b} for a, b in must]), JUDGE_SCHEMA, row)
            row["raw_output"] = out
            gate_judge(out, items, must)
            del row["raw_output"]   # chỉ giữ bản thô khi cổng chặn
            return out
        judge = await guarded("judge", limits["judge"], t0, work)
        log.append(judge)
    log.append(merge(rows, items, bad, judge))
    return log


# ---------- ghi kết quả ----------

def cell(s):
    return re.sub(r"\s+", " ", str(s)).replace("|", "\\|")


def where(x):
    return f"`{x['file'].split('/')[-1]}:{x['line']}`"


def comment(name, log):
    """Bình luận PR: kết quả đã gộp."""
    end = log[-1]
    by = {x["id"]: x for r in log if r["event"] == "collect" for x in r["items"]}
    L = [f"# Kết quả kiểm PR: {name}", "", f"**Kết luận: `{end['verdict']}`**", ""]
    for r in log:
        if r["event"] == "step" and r["status"] != "ok":
            L += [f"> Thiếu kết quả `{r['step']}` ({r['status']}): {cell(r['reason'])}", ""]
    real = [i for i in end["issues"] if i["score"]]
    L += ["## Vấn đề", ""] + ([] if real else ["Không có.", ""])
    for n, i in enumerate(real, 1):
        L += [f"{n}. **{cell(i['title'])}** ({i['severity']} × {i['certainty']} = {i['score']} điểm, "
              f"nhánh {' + '.join(i['branches'])})", f"   - Chấm: {cell(i['reason'])}"]
        L += [f"   - {m} {where(by[m])} (tự khai {by[m]['severity']}): {cell(by[m]['issue'])} "
              f"Cách sửa: {cell(by[m]['fix'])}" for m in i["members"]]
    L += ["", "## Mâu thuẫn giữa hai bên", ""] + ([] if end["conflicts"] else ["Không có."])
    for p in end["conflicts"]:
        L += [f"- **{p['a']} và {p['b']}**: {cell(p['why'])}" + (f" Nghiêng về {p['leans']}." if p["leans"] else "")]
        L += [f"  - {k} {where(by[k])} {'báo lỗi' if by[k]['kind'] == 'finding' else 'cho là ổn'}: "
              f"{cell(by[k].get('issue') or by[k]['reason'])}" for k in (p["a"], p["b"])]
    if end["overruled"]:
        L += ["", "## Lỗi nặng bị bước đối chiếu gạt, cần người xem", ""]
        L += [f"- {o['id']} {where(by[o['id']])}: nhánh khai {o['said']}, chấm lại là {o['severity']} × "
              f"{o['certainty']}. {cell(o['reason'])}" for o in end["overruled"]]
    out = [i for i in end["issues"] if not i["score"]]
    if out or end["dropped"]:
        L += ["", "## Đã loại", ""]
        L += [f"- {', '.join(i['members'])} {cell(i['title'])}: {cell(i['reason'])}" for i in out]
        L += [f"- {x['id']} trích dẫn không có trong diff: `{cell(x['quote'])}`" for x in end["dropped"]]
    return "\n".join(L) + "\n"


def save(name, log):
    for d, f, text in (("logs", f"{name}.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in log)),
                       ("outputs", f"{name}.md", comment(name, log))):
        (OUT / d).mkdir(parents=True, exist_ok=True)
        (OUT / d / f).write_text(text, encoding="utf-8")


# ---------- báo cáo ----------

def read(f):
    return json.loads((HERE / f).read_text(encoding="utf-8"))


def seed_hit(seed, x, after):
    """Nhận định trúng lỗi gài: cùng file, cách dòng neo tối đa 4 dòng, có từ khoá."""
    if x["kind"] != "finding" or not re.search(seed["words"], x["issue"] + x["fix"], re.I):
        return False
    for f, anchor in seed["at"]:
        lines = [n for n, s in enumerate((after / f).read_text(encoding="utf-8").splitlines(), 1) if anchor in s]
        if not lines:
            raise SystemExit(f"key.json: không thấy {anchor!r} trong {f}")
        if x["file"] == f and min(abs(n - x["line"]) for n in lines) <= 4:
            return True
    return False


def status_of(log):
    got = {r["step"]: r["status"] for r in log if r["event"] == "step"}
    return {k: got.get(k, "skipped") for k in (*BRANCHES, "judge")}


def merge_as_expected(want, end):
    """So kết quả gộp của kịch bản cài sẵn với dự kiến."""
    wrong = [m for i in end["issues"] if not i["score"] for m in i["members"]]
    return (any({p["a"], p["b"]} == set(want["conflict"]) and p["leans"] == want["leans"] for p in end["conflicts"])
            and wrong == want["wrong"] and [x["id"] for x in end["dropped"]] == want["dropped"])


def report():
    key, S = read("key.json"), read("scenarios.json")
    main_, seeds, extra, by_step, missing = [], [], [], {}, []
    ok = found = total = raw = merged = conflicts = planted = heavy = heavy_planted = 0
    cost = 0.0
    for s in S:
        f = OUT / "logs" / f"{s['name']}.jsonl"
        if not f.exists():
            missing.append(s["name"])
            continue
        log = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
        end, steps = log[-1], {r["step"]: r for r in log if r["event"] == "step"}
        items = {x["id"]: x for r in log if r["event"] == "collect" for x in r["items"]}
        got = status_of(log)
        fine = got == s["expect"] and end["verdict"] in s.get("expect_verdict", [end["verdict"]]) and (
            "expect_merge" not in s or merge_as_expected(s["expect_merge"], end))
        ok += fine
        if "inject" in s:
            planted += len(end["conflicts"])
            heavy_planted += len(end["overruled"])
        else:
            raw, merged, conflicts = raw + end["raw"], merged + len(end["issues"]), conflicts + len(end["conflicts"])
            heavy += len(end["overruled"])
        for r in steps.values():
            b = by_step.setdefault(r["step"], {"n": 0, "ms": 0, "in": 0, "out": 0, "cost": 0, "models": set()})
            if "cost_usd" in r:
                b["n"] += 1
                b["ms"] += r["end_ms"] - r["start_ms"]
                b["in"] += r["in_tokens"]
                b["out"] += r["out_tokens"]
                b["cost"] += r["cost_usd"]
                b["models"] |= set(r["models"])
                cost += r["cost_usd"]
        br = [steps[b] for b in BRANCHES]
        took = [(r["end_ms"] - r["start_ms"]) / 1000 for r in br]
        wall = (max(r["end_ms"] for r in br) - min(r["start_ms"] for r in br)) / 1000
        state = ["cài sẵn" if steps[b].get("source") == "injected" else f"{got[b]} {t:.1f}/{steps[b]['timeout_s']}s"
                 for b, t in zip(BRANCHES, took)]
        pace = "không đo" if "inject" in s else f"{wall:.1f} / {sum(took):.1f}"
        main_.append(f"| [{s['name']}](outputs/{s['name']}.md) ([log](logs/{s['name']}.jsonl)) | {' | '.join(state)} | "
                     f"{pace} | {got['judge']} | {end['raw']} → {len(end['issues'])} | "
                     f"{len(end['conflicts'])} | `{end['verdict']}` | {'khớp' if fine else 'LỆCH'} |")
        if s["name"] not in key:
            continue
        after, used = HERE / s["pr"] / "after", set()
        for k in key[s["name"]]:
            total += 1
            hits = [i for i, x in items.items() if seed_hit(k, x, after)]
            used |= set(hits)
            i = next((i for i in end["issues"] if set(i["members"]) & set(hits) and i["score"]), None)
            found += i is not None
            by = sorted({items[h]["branch"] for h in hits})
            seeds.append(f"| {s['name']} | {cell(k['what'])} | {k['branch']} | {' + '.join(by) or 'không nhánh nào'} | "
                         + (f"{i['severity']} × {i['certainty']} = {i['score']} |" if i else "không có |"))
        extra += [f"| {s['name']} | {', '.join(i['members'])} | {cell(i['title'])} | {i['score']} |"
                  for i in end["issues"] if not set(i["members"]) & used]
    n = len(S) - len(missing)
    R = ["# Kết quả W02", "", "Sinh bằng `python3 pr_check.py report` từ `logs/`. Không sửa tay.", "",
         f"- Kịch bản đúng như dự kiến: {ok}/{n}",
         f"- Lỗi gài còn lại sau khi gộp: {found}/{total}",
         f"- Nhận định trước khi gộp → vấn đề sau khi gộp: {raw} → {merged} (không tính kịch bản cài sẵn)",
         f"- Mâu thuẫn được nêu: {conflicts} ở các lần chạy thật, {planted} ở kịch bản cài sẵn",
         f"- Lỗi tự khai từ high bị bước đối chiếu bác hoặc hạ từ hai bậc, phải có người xem: "
         f"{heavy} ở các lần chạy thật, {heavy_planted} ở kịch bản cài sẵn",
         f"- Tổng chi phí theo CLI báo: {cost:.4f} USD, không gồm các lần gọi bị dừng vì hết giờ"]
    if missing:
        R.append(f"- Chưa chạy: {', '.join(missing)}")
    R += ["", "## Từng kịch bản", "",
          "| Kịch bản | Nhánh test | Nhánh bảo mật | Giây: song song / cộng dồn | Đối chiếu | Nhận định → vấn đề | "
          "Mâu thuẫn | Kết luận | So dự kiến |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |", *main_, "",
          "Cột nhánh ghi trạng thái, số giây đã chạy và timeout của riêng nhánh đó. Các kịch bản `treo-*` đặt timeout "
          "1 giây cho bước tương ứng, tiến trình `claude` thật bị dừng giữa chừng. "
          "`cai-mau-thuan` cài sẵn output hai nhánh từ `faults/`, chỉ bước đối chiếu gọi model; cột so dự kiến kiểm cả "
          "mâu thuẫn, nhận định sai bị bác và trích dẫn bịa bị loại.",
          "", "## Lỗi gài", "", "| PR | Lỗi | Nhánh phụ trách | Nhánh thấy | Điểm sau gộp |",
          "| --- | --- | --- | --- | --- |", *seeds, "",
          "## Vấn đề ngoài đáp án", "", "Chưa phân loại đúng hay sai, cần người đọc. Điểm 0 là bước đối chiếu đã bác.", "",
          "| PR | Nhận định | Vấn đề | Điểm |", "| --- | --- | --- | --- |", *(extra or ["| không có | | | |"]), "",
          "## Theo bước", "", "| Bước | Model | Số lần gọi xong | Giây trung bình | Token vào | Token ra | USD |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    R += [f"| {k} | {', '.join(sorted(b['models']))} | {b['n']} | {b['ms'] / b['n'] / 1000:.1f} | {b['in']} | "
          f"{b['out']} | {b['cost']:.4f} |" for k, b in by_step.items() if b["n"]]
    (OUT / "RESULT.md").write_text("\n".join(R) + "\n", encoding="utf-8")
    print("\n".join(R[4:10]))
    return not missing and ok == n


async def run_all(names=()):
    gate = asyncio.Semaphore(6)

    async def one(s):
        async with gate:
            log = await run(s["name"], *load_pr(s), limits=s.get("timeout_s"),
                            inject={k: read(v) for k, v in s.get("inject", {}).items()})
        save(s["name"], log)
        print(f"{s['name']}: {log[-1]['verdict']} {status_of(log)}", flush=True)
    await asyncio.gather(*(one(s) for s in read("scenarios.json") if not names or s["name"] in names))


def main(a):
    if a == ["all"]:
        asyncio.run(run_all())
        return 0 if report() else 1
    if a[:1] == ["only"] and len(a) > 1 and set(a[1:]) <= {s["name"] for s in read("scenarios.json")}:
        asyncio.run(run_all(a[1:]))
        return 0 if report() else 1
    if a == ["report"]:
        return 0 if report() else 1
    if a[:1] == ["range"] and len(a) >= 2 and not a[1].startswith("-"):
        name = "range-" + re.sub(r"[^\w-]+", "-", a[1])
        log = asyncio.run(run(name, *load_pr({"range": a[1], "paths": a[2:]})))
        save(name, log)
        print(comment(name, log))
        return 0 if log[-1]["verdict"] == "pass" else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
