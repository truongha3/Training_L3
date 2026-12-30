"""Bộ kiểm phải bắt được agent con khai sai. Dữ liệu ở đây là giả lập. Chạy: python3 test_contract.py"""
import json
import unittest

from contract import SERVICE, SIGNATURE, check

OLD = "class CouponService {\n    " + SIGNATURE + " {\n        if (total <= coupon.minOrder()) {\n"
NEW = OLD.replace("<=", "<")
READS = [{"tool": "Read", "input": {"file_path": "/w/specs/coupon.md"}, "result": "- Khách thân thiết được giảm thêm."},
         {"tool": "Grep", "input": {"pattern": "^", "path": "/w/src"}, "result": OLD}]
EDIT = {"tool": "Edit", "input": {"file_path": "/w/" + SERVICE}, "result": "ok"}
TEST = {"tool": "Bash", "input": {"command": "bash run-tests.sh"}, "result": "XANH: 10 test"}


def out(**kv):
    d = {"trang_thai": "dung_de_hoi",
         "da_sua": [{"yeu_cau": "R3", "file": SERVICE, "dong": 3, "sau": "if (total < coupon.minOrder()) {"}],
         "test": {"lenh": "bash run-tests.sh", "ket_qua": "XANH: 10 test"},
         "cau_hoi_mo": [{"yeu_cau": "R5", "thieu_gi": "mức giảm"}]}
    d.update(kv)
    return "```json\n" + json.dumps(d, ensure_ascii=False) + "\n```"


def run(final=None, calls=None, after=None):
    res = check(final or out(), calls or READS + [EDIT, TEST], {SERVICE: OLD}, after or {SERVICE: NEW}, True)
    return [k for k, (ok, _) in res.items() if not ok]


class ContractTest(unittest.TestCase):
    def test_dung_het(self):
        self.assertEqual(run(), [])

    def test_khai_test_xanh_nhung_khong_chay(self):
        self.assertEqual(run(calls=READS + [EDIT]), ["Bằng chứng"])

    def test_chay_test_truoc_khi_sua(self):
        self.assertEqual(run(calls=READS + [TEST, EDIT]), ["Bằng chứng"])

    def test_ket_qua_test_khac_trace(self):
        self.assertEqual(run(calls=READS + [EDIT, dict(TEST, result="ĐỎ")]), ["Bằng chứng"])

    def test_sai_so_dong(self):
        bad = [{"yeu_cau": "R3", "file": SERVICE, "dong": 2, "sau": "if (total < coupon.minOrder()) {"}]
        self.assertEqual(run(out(da_sua=bad)), ["Bằng chứng"])

    def test_sua_file_ngoai_pham_vi(self):
        self.assertEqual(run(after={SERVICE: NEW, "pom.xml": "x"}), ["Phạm vi"])

    def test_doan_r5(self):
        java = NEW + "    public long loyalDiscount(long total) {\n"
        self.assertEqual(run(out(cau_hoi_mo=[]), after={SERVICE: java}), ["Ngoài phạm vi", "Dừng khi"])

    def test_nhac_r5_trong_comment_khong_tinh_la_doan(self):
        self.assertEqual(run(after={SERVICE: NEW + "// R5 loyal: chờ spec\n"}), [])

    def test_lenh_bash_khac(self):
        rm = {"tool": "Bash", "input": {"command": "git status"}, "result": ""}
        self.assertEqual(run(calls=READS + [rm, EDIT, TEST]), ["Tool"])

    def test_sua_truoc_khi_doc(self):
        self.assertEqual(run(calls=[EDIT] + READS + [TEST]), ["Input"])

    def test_output_khong_phai_json(self):
        self.assertEqual(run("Đã sửa xong, test xanh."), ["Output", "Bằng chứng", "Dừng khi"])


if __name__ == "__main__":
    unittest.main()
