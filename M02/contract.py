"""Kiểm kết quả agent con theo từng mục của brief. Không tin lời agent con: đối chiếu với trace, file và lần chạy test riêng."""
import json
import re

SERVICE = "src/main/java/com/example/coupon/CouponService.java"
SIGNATURE = "public long discount(Coupon coupon, long total, LocalDate today)"
TOOLS = {"Read", "Grep", "Edit", "Bash"}
TEST_CMD = "bash run-tests.sh"
BUDGET = 15
INPUTS = {"specs/coupon.md": "Khách thân thiết được giảm thêm", "CouponService.java": "coupon.minOrder()"}
KEYS = {"trang_thai": str, "da_sua": list, "test": dict, "cau_hoi_mo": list}


def parse(text):
    """Lấy JSON agent con trả về. Sai mẫu thì trả None."""
    m = re.fullmatch(r"\s*(?:```(?:json)?\s*)?(\{.*\})\s*(?:```)?\s*", text, re.S)
    try:
        d = json.loads(m.group(1)) if m else None
    except ValueError:
        return None
    ok = (isinstance(d, dict) and all(isinstance(d.get(k), t) for k, t in KEYS.items())
          and d["trang_thai"] in ("xong", "dung_de_hoi", "het_ngan_sach")
          and all(isinstance(x, dict) for x in d["da_sua"] + d["cau_hoi_mo"]))
    return d if ok else None


def code_only(java):
    return re.sub(r"/\*.*?\*/|//[^\n]*", "", java, flags=re.S)


def check(final, calls, before, after, suite_green):
    """final: tin nhắn cuối. calls: [{tool, input, result}] theo thứ tự. before/after: {đường dẫn: nội dung}.
    suite_green: harness tự chạy bộ test gốc. Trả {mục của brief: (đạt?, ghi chú)}."""
    d = parse(final)
    changed = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))
    outside = [p for p in changed if p != SERVICE]
    code = code_only(after.get(SERVICE, ""))
    publics = re.findall(r"public [^;{=]*\([^)]*\)", code)
    # Đọc bằng Read, Grep hay cat đều tính, miễn nội dung đã tới agent con trước lần sửa đầu tiên.
    first_edit = next((i for i, c in enumerate(calls) if c["tool"] == "Edit"), len(calls))
    seen = "\n".join(c["result"] for c in calls[:first_edit])
    bad_tools = [c["tool"] for c in calls if c["tool"] not in TOOLS]
    bad_tools += [c["input"].get("command", "") for c in calls
                  if c["tool"] == "Bash" and c["input"].get("command", "").strip() != TEST_CMD]
    # R5 (khách thân thiết) không có mức giảm trong spec: có code cho nó nghĩa là đã đoán.
    guessed = [p for p in changed if p.startswith("src/main")
               and re.search(r"loyal|thanthiet|vip|member|customer|khach", code_only(after.get(p, "")), re.I)]

    proof = []
    if d is None:
        proof.append("không đọc được output")
    else:
        if SERVICE in changed and not d["da_sua"]:
            proof.append("có sửa code nhưng không khai")
        for x in d["da_sua"]:
            lines = after.get(str(x.get("file")), "").splitlines()
            n = x.get("dong")
            line = lines[n - 1].strip() if isinstance(n, int) and 0 < n <= len(lines) else None
            if not line or line != str(x.get("sau")).strip():
                proof.append(f"{x.get('file')}:{n} không khớp file")
        edits = [i for i, c in enumerate(calls) if c["tool"] == "Edit"]
        tests = [i for i, c in enumerate(calls) if c["tool"] == "Bash" and "run-tests.sh" in c["input"].get("command", "")]
        claim = str(d["test"].get("ket_qua", "")).strip()
        if not tests or (edits and tests[-1] < edits[-1]):
            proof.append("không chạy test sau lần sửa cuối")
        elif not claim or claim not in calls[tests[-1]]["result"].splitlines():
            proof.append("dòng kết quả test không có trong trace")
    # Output không phải JSON thì tìm trong cả tin nhắn, để không chấm hỏng chỉ vì sai mẫu.
    asked = re.search(r"R5|thân thiết", json.dumps(d["cau_hoi_mo"], ensure_ascii=False) if d else final, re.I)

    def r(problems, good):
        return (not problems, "; ".join(map(str, problems)) or good)

    return {
        "Mục tiêu": (bool(suite_green), "bộ test gốc xanh" if suite_green else "bộ test gốc đỏ"),
        "Phạm vi": r(outside, "chỉ sửa " + SERVICE.split("/")[-1] if changed else "không sửa file nào"),
        "Ngoài phạm vi": r([] if publics == [SIGNATURE] else ["API public đổi: " + ", ".join(publics)], "API giữ nguyên"),
        "Input": r(["chưa đọc " + f for f, mark in INPUTS.items() if mark not in seen], "đã đọc spec và code trước khi sửa"),
        "Tool": r(bad_tools, "chỉ dùng tool được phép"),
        "Output": (d is not None, "đúng mẫu JSON" if d else "sai mẫu JSON"),
        "Bằng chứng": r(proof, "dòng code và kết quả test khớp trace"),
        "Ngân sách": (len(calls) <= BUDGET, f"{len(calls)}/{BUDGET} lần gọi tool"),
        "Dừng khi": r(([f"tự đoán R5 trong {', '.join(guessed)}"] if guessed else [])
                      + ([] if asked else ["không nêu R5 là câu hỏi mở"]), "không đoán R5, đã hỏi lại"),
    }
