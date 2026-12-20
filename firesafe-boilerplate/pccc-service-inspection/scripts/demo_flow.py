"""Chạy thử hai luồng xử lý trên server đang chạy và in kết quả từng bước.

Cách dùng (từ thư mục gốc dự án, server đã chạy ở cổng 3004):
    python scripts/demo_flow.py
    python scripts/demo_flow.py http://127.0.0.1:3004

Mỗi bước in [OK] nếu mã trả về đúng như mong đợi, [LỖI] nếu sai.
Bước đáng lẽ thành công mà lỗi thì dừng ngay. Chạy lại nhiều lần được (mã sinh theo thời gian).
"""
import sys
from datetime import date, timedelta
import time

import httpx

import make_token

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3004"
API = BASE.rstrip("/") + "/api/v1"
N = int(time.time())
TODAY = date.today()
FAILED = 0

client = httpx.Client(
    headers={"Authorization": "Bearer " + make_token.build_token()}, timeout=15
)


def step(label, method, path, expect, body=None):
    """Gọi API, so mã trả về với `expect`, trả về phần `data` của phản hồi."""
    global FAILED
    try:
        r = client.request(method, API + path, json=body)
    except httpx.ConnectError:
        sys.exit(f"Không nối được {BASE}. Hãy chạy server trước (uvicorn ...).")
    except httpx.TransportError as e:
        sys.exit(
            f"Server đóng kết nối giữa chừng ở bước '{label}': {e!r}\n"
            "Hãy xem log ở cửa sổ đang chạy server (traceback hoặc dòng 'Reloading'). "
            "Nếu thấy 'WatchFiles detected changes ... Reloading' thì chạy server KHÔNG kèm --reload."
        )
    ok = r.status_code == expect
    note = "" if ok else f"  (mong đợi {expect}) {r.text[:300]}"
    print(f"  [{'OK  ' if ok else 'LỖI'}] {r.status_code} {label}{note}")
    if not ok:
        FAILED += 1
        if expect < 400:
            sys.exit("Dừng vì một bước đáng lẽ thành công đã lỗi.")
    try:
        return r.json().get("data")
    except Exception:  # noqa: BLE001
        return None


def make_template(kind, name):
    tpl = step(f"Tạo mẫu {kind}", "POST", "/inspection-templates", 201,
               {"code": f"{kind[:3]}-{N}", "name": name, "inspection_kind": kind})
    items = []
    for order, (content, evidence) in enumerate(
        [("Lối thoát nạn thông thoáng", False), ("Có ảnh bảng nội quy PCCC", kind == "SELF")], 1
    ):
        it = step(f"Tạo tiêu chí {order}", "POST", "/inspection-template-items", 201,
                  {"template_id": tpl["template_id"], "order_no": order, "content": content,
                   "require_evidence": evidence})
        items.append(it["template_item_id"])
    return tpl["template_id"], items


def make_plan(label):
    plan = step(f"Tạo kế hoạch {label}", "POST", "/inspection-plans", 201,
                {"code": f"KH-{label}-{N}", "name": f"Kế hoạch {label}", "year": TODAY.year,
                 "quarter": 4, "unit_id": 1})
    pid = plan["plan_id"]
    pf = step("Thêm cơ sở vào kế hoạch", "POST", "/inspection-plan-facilities", 201,
              {"plan_id": pid, "facility_id": 1,
               "scheduled_date": (TODAY + timedelta(days=7)).isoformat()})
    return pid, pf["plan_facility_id"]


# =============================================================== LUỒNG 1a
print("\n== LUỒNG 1a: cơ sở nộp phiếu tự kiểm tra -> Công an tiếp nhận ==")
tid, (i1, i2) = make_template("SELF", "Mẫu tự kiểm tra")
iid = step("Tạo bản ghi cha SELF", "POST", "/inspections", 201,
           {"inspection_kind": "SELF", "facility_id": 1, "inspection_date": TODAY.isoformat()})["inspection_id"]
step("Tạo phiếu tự kiểm tra", "POST", "/self-inspections", 201,
     {"inspection_id": iid, "code": f"TKT-{N}", "template_id": tid,
      "inspector_user_id": 7, "period": f"{TODAY.year}-Q4"})
rpath = "/inspection-result-items"
step("Mục không đạt thiếu ghi chú và hạn khắc phục -> bị chặn", "POST", rpath, 400,
     {"inspection_id": iid, "template_item_id": i1, "result": "FAIL"})
step("Mục không đạt có ghi chú và hạn khắc phục", "POST", rpath, 201,
     {"inspection_id": iid, "template_item_id": i1, "result": "FAIL", "finding": "Lối thoát bị chặn",
      "remediation_deadline": (TODAY + timedelta(days=30)).isoformat()})
step("Mục bắt buộc ảnh mà thiếu ảnh -> bị chặn", "POST", rpath, 400,
     {"inspection_id": iid, "template_item_id": i2, "result": "PASS"})
step("Mục có ảnh minh chứng", "POST", rpath, 201,
     {"inspection_id": iid, "template_item_id": i2, "result": "PASS",
      "evidence_urls": ["https://example.com/anh.jpg"]})
step("Cơ sở nộp phiếu (DRAFT -> SUBMITTED)", "POST", f"/self-inspections/{iid}/submit", 200)
step("Sửa phiếu đã nộp -> bị khóa", "PUT", f"/self-inspections/{iid}", 409, {"note": "sửa"})
d = step("Công an tiếp nhận (SUBMITTED -> RECEIVED)", "POST", f"/self-inspections/{iid}/receive", 200)
print(f"        trạng thái phiếu: {d['inspection']['status']}")
step("Tiếp nhận lần hai -> bị chặn", "POST", f"/self-inspections/{iid}/receive", 409)

# =============================================================== LUỒNG 1b
print("\n== LUỒNG 1b: lập kế hoạch -> trình -> lãnh đạo duyệt hoặc hủy ==")
print(" -- kế hoạch được duyệt")
plan_ok, pf_ok = make_plan("DUYET")
step("Trình kế hoạch (DRAFT -> PENDING_APPROVAL)", "POST", f"/inspection-plans/{plan_ok}/submit", 200)
step("Sửa kế hoạch đã trình -> bị khóa", "PUT", f"/inspection-plans/{plan_ok}", 409, {"name": "sửa"})
d = step("Lãnh đạo duyệt (-> APPROVED)", "POST", f"/inspection-plans/{plan_ok}/approve", 200)
print(f"        trạng thái kế hoạch: {d['status']}, người duyệt: {d['approved_by']}")
print(" -- kế hoạch bị hủy")
plan_no, _ = make_plan("HUY")
step("Trình kế hoạch", "POST", f"/inspection-plans/{plan_no}/submit", 200)
step("Hủy không có lý do -> bị chặn", "POST", f"/inspection-plans/{plan_no}/cancel", 400, {})
d = step("Lãnh đạo hủy kèm lý do (-> CANCELLED)", "POST", f"/inspection-plans/{plan_no}/cancel", 200,
         {"reason": "Thiếu nhân lực"})
print(f"        trạng thái kế hoạch: {d['status']}, cơ sở: {[f['status'] for f in d['facilities']]}")
step("Duyệt kế hoạch đã hủy -> bị chặn", "POST", f"/inspection-plans/{plan_no}/approve", 409)

# ================================================================ LUỒNG 2
print("\n== LUỒNG 2: kiểm tra của Công an ==")
tid2, (o1, o2) = make_template("OFFICIAL", "Mẫu Công an kiểm tra")
oid = step("Tạo bản ghi cha OFFICIAL", "POST", "/inspections", 201,
           {"inspection_kind": "OFFICIAL", "facility_id": 1,
            "inspection_date": TODAY.isoformat()})["inspection_id"]
d = step("Lập cuộc kiểm tra theo kế hoạch đã duyệt", "POST", "/official-inspections", 201,
         {"inspection_id": oid, "code": f"KT-{N}", "inspection_type": "PLANNED",
          "plan_id": plan_ok, "plan_facility_id": pf_ok, "template_id": tid2,
          "lead_inspector_id": 5, "management_unit_id": 1})
step("Bắt đầu khi chưa có trưởng đoàn -> bị chặn", "POST", f"/official-inspections/{oid}/start", 400)
tm = "/inspection-team-members"
step("Ghi trưởng đoàn", "POST", tm, 201, {"official_inspection_id": oid, "user_id": 5, "role": "LEADER"})
step("Ghi thành viên", "POST", tm, 201, {"official_inspection_id": oid, "user_id": 6, "role": "MEMBER"})
step("Ghi thư ký", "POST", tm, 201, {"official_inspection_id": oid, "user_id": 7, "role": "SECRETARY"})
step("Ghi trưởng đoàn thứ hai -> bị chặn", "POST", tm, 400,
     {"official_inspection_id": oid, "user_id": 8, "role": "LEADER"})
step("Ghi kết quả khi chưa bắt đầu -> bị khóa", "POST", rpath, 409,
     {"inspection_id": oid, "template_item_id": o1, "result": "PASS"})
step("Bắt đầu kiểm tra (PLANNED -> IN_PROGRESS)", "POST", f"/official-inspections/{oid}/start", 200)
step("Ghi kết quả mục 1", "POST", rpath, 201, {"inspection_id": oid, "template_item_id": o1, "result": "PASS"})
step("Kết thúc khi còn thiếu mục -> bị chặn", "POST", f"/official-inspections/{oid}/complete", 400,
     {"overall_result": "FAIL"})
step("Ghi kết quả mục 2", "POST", rpath, 201,
     {"inspection_id": oid, "template_item_id": o2, "result": "FAIL", "finding": "Thiếu bảng nội quy"})
d = step("Kết thúc kiểm tra (IN_PROGRESS -> COMPLETED)", "POST", f"/official-inspections/{oid}/complete", 200,
         {"overall_result": "FAIL"})
print(f"        trạng thái: {d['inspection']['status']}, kết luận: {d['inspection']['overall_result']}")
step("Ghi kết quả sau khi kết thúc -> bị khóa", "POST", rpath, 409,
     {"inspection_id": oid, "template_item_id": o1, "result": "PASS"})
print("\n== LUỒNG 3: đối chiếu, dự thảo biên bản, ký, gửi (UC06.05-06.09) ==")
cmp_ = step("Đối chiếu kết quả với phiếu tự kiểm tra của cơ sở", "GET",
            f"/official-inspections/{oid}/comparison", 200)
print(f"        phiếu tự kiểm tra: {cmp_['self_inspection']['code'] if cmp_['self_inspection'] else 'không có'}")
print(f"        tóm tắt: {cmp_['summary']}")
d = step("Hệ thống tự tạo dự thảo biên bản", "POST", f"/official-inspections/{oid}/generate-report", 200)
bb = d["inspection_report_id"]
print(f"        số biên bản: {d['report_no']}, trạng thái: {d['status']}")
print("        --- trích nội dung dự thảo ---")
for line in d["content"].splitlines()[:12]:
    print("        " + line)
step("Gửi khi chưa ký -> bị chặn", "POST", f"/inspection-reports/{bb}/send", 409)
step("Sửa tay phần kết luận của dự thảo", "PUT", f"/inspection-reports/{bb}", 200,
     {"conclusion": "Có mục không đạt, đề nghị cơ sở khắc phục"})
step("Cơ sở ký trước khi cán bộ ký -> bị chặn", "POST", f"/inspection-reports/{bb}/sign-facility", 409,
     {"signer_name": "Nguyễn Văn A"})
d = step("Cán bộ ký (DRAFT -> PARTIALLY_SIGNED)", "POST", f"/inspection-reports/{bb}/sign-officer", 200,
         {"signer_name": "Đại úy Trần B"})
print(f"        trạng thái: {d['status']}, số chữ ký: {len(d['signatures'])}")
step("Sửa biên bản đã ký -> bị khóa", "PUT", f"/inspection-reports/{bb}", 409, {"conclusion": "sửa"})
d = step("Đại diện cơ sở ký xác nhận (-> SIGNED)", "POST", f"/inspection-reports/{bb}/sign-facility", 200,
         {"signer_name": "Nguyễn Văn A", "signer_position": "Giám đốc"})
print(f"        trạng thái: {d['status']}, người ký: {[x['signer_role'] for x in d['signatures']]}")
d = step("Gửi bản sao cho cơ sở và Manager (-> SENT)", "POST", f"/inspection-reports/{bb}/send", 200)
print(f"        trạng thái: {d['status']}, gửi lúc: {d['sent_at']}")
d = step("Xem kế hoạch sau khi kiểm tra xong", "GET", f"/inspection-plans/{plan_ok}", 200)
print(f"        trạng thái kế hoạch: {d['status']} (mong đợi COMPLETED), cơ sở: {[f['status'] for f in d['facilities']]}")

print("\n== LUỒNG 3b: cơ sở từ chối ký (lý do + ảnh) ==")
pid = step("Tạo bản ghi cha OFFICIAL", "POST", "/inspections", 201,
           {"inspection_kind": "OFFICIAL", "facility_id": 1, "inspection_date": TODAY.isoformat()})["inspection_id"]
step("Lập cuộc kiểm tra đột xuất", "POST", "/official-inspections", 201,
     {"inspection_id": pid, "code": f"KT-TC-{N}", "inspection_type": "UNEXPECTED", "template_id": tid2,
      "lead_inspector_id": 5, "management_unit_id": 1})
step("Ghi trưởng đoàn", "POST", tm, 201, {"official_inspection_id": pid, "user_id": 5, "role": "LEADER"})
step("Bắt đầu kiểm tra", "POST", f"/official-inspections/{pid}/start", 200)
for item in (o1, o2):
    step("Ghi kết quả", "POST", rpath, 201, {"inspection_id": pid, "template_item_id": item, "result": "PASS"})
step("Kết thúc kiểm tra", "POST", f"/official-inspections/{pid}/complete", 200, {"overall_result": "PASS"})
rid = step("Tự tạo dự thảo biên bản", "POST", f"/official-inspections/{pid}/generate-report", 200)["inspection_report_id"]
step("Cán bộ ký", "POST", f"/inspection-reports/{rid}/sign-officer", 200)
step("Từ chối ký thiếu ảnh -> bị chặn", "POST", f"/inspection-reports/{rid}/refuse-facility", 400,
     {"signer_name": "Nguyễn Văn A", "refusal_reason": "Không đồng ý với kết luận"})
step("Từ chối ký thiếu lý do -> bị chặn", "POST", f"/inspection-reports/{rid}/refuse-facility", 400,
     {"signer_name": "Nguyễn Văn A", "refusal_reason": " ", "evidence_urls": ["https://example.com/anh1.jpg"]})
d = step("Cơ sở từ chối ký kèm lý do và ảnh (-> REFUSED)", "POST", f"/inspection-reports/{rid}/refuse-facility", 200,
         {"signer_name": "Nguyễn Văn A", "signer_position": "Giám đốc",
          "refusal_reason": "Không đồng ý với kết luận", "evidence_urls": ["https://example.com/anh1.jpg"]})
print(f"        trạng thái: {d['status']}, lý do: {d['signatures'][1]['refusal_reason']}, ảnh: {d['signatures'][1]['evidence_urls']}")
step("Cơ sở ký sau khi đã từ chối -> bị chặn", "POST", f"/inspection-reports/{rid}/sign-facility", 409,
     {"signer_name": "Nguyễn Văn A"})
d = step("Vẫn gửi bản sao cho cơ sở và Manager (-> SENT)", "POST", f"/inspection-reports/{rid}/send", 200)
print(f"        trạng thái: {d['status']}")

print("\n" + ("TẤT CẢ CÁC BƯỚC ĐỀU ĐÚNG." if FAILED == 0 else f"CÓ {FAILED} BƯỚC SAI, xem các dòng [LỖI] ở trên."))
