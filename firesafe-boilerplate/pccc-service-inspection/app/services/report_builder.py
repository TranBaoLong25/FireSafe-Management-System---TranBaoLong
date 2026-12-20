"""Dựng nội dung dự thảo biên bản từ kết quả cuộc kiểm tra (UC06.06)."""

OVERALL_LABELS = {"PASS": "Đạt", "FAIL": "Không đạt", "CONDITIONAL_PASS": "Đạt có điều kiện"}
TYPE_LABELS = {
    "PERIODIC": "Định kỳ", "UNEXPECTED": "Đột xuất",
    "PLANNED": "Theo kế hoạch", "AFTER_INCIDENT": "Sau sự cố",
}
ROLE_LABELS = {"LEADER": "Trưởng đoàn", "MEMBER": "Thành viên", "SECRETARY": "Thư ký"}


def _dt(value):
    return value.strftime("%d/%m/%Y %H:%M") if value else "chưa ghi"


def _day(value):
    return value.strftime("%d/%m/%Y") if value else "chưa ghi"


def build_report(official, comparison):
    """Trả về (content, conclusion). `comparison` là kết quả của comparison.compare()."""
    parent = official.inspection
    results = sorted(
        parent.result_items, key=lambda r: (r.template_item.order_no, r.result_item_id)
    )
    failed = [r for r in results if r.result == "FAIL"]
    passed = sum(1 for r in results if r.result == "PASS")
    not_applicable = sum(1 for r in results if r.result == "NOT_APPLICABLE")
    overall = OVERALL_LABELS.get(parent.overall_result, "chưa có kết luận")

    lines = ["BIÊN BẢN KIỂM TRA AN TOÀN PHÒNG CHÁY CHỮA CHÁY (DỰ THẢO)", ""]

    lines += [
        "1. Thông tin cuộc kiểm tra",
        f"- Mã cuộc kiểm tra: {official.code}",
        f"- Cơ sở (mã): {parent.facility_id}",
        f"- Loại kiểm tra: {TYPE_LABELS.get(official.inspection_type, official.inspection_type)}",
        f"- Quyết định số: {official.decision_no or 'chưa ghi'} ngày {_day(official.decision_date)}",
        f"- Thời gian: từ {_dt(official.start_time)} đến {_dt(official.end_time)}",
        "",
        "2. Đoàn kiểm tra",
    ]
    if official.team_members:
        order = {"LEADER": 0, "SECRETARY": 1, "MEMBER": 2}
        for m in sorted(official.team_members, key=lambda m: (order.get(m.role, 9), m.team_member_id)):
            lines.append(f"- {ROLE_LABELS.get(m.role, m.role)}: người dùng số {m.user_id}")
    else:
        lines.append("- Chưa ghi nhận thành viên")

    lines += [
        "",
        "3. Kết quả kiểm tra",
        f"Tổng số mục: {len(results)} - Đạt: {passed} - Không đạt: {len(failed)}"
        f" - Không áp dụng: {not_applicable}",
    ]
    if failed:
        lines.append("Các mục không đạt:")
        for index, r in enumerate(failed, start=1):
            lines.append(f"  {index}. {r.template_item.content}")
            lines.append(f"     Phát hiện: {r.finding or 'chưa ghi'}")
            lines.append(f"     Kiến nghị: {r.recommendation or 'chưa ghi'}")
    else:
        lines.append("Không có mục không đạt.")

    lines += ["", "4. Đối chiếu với phiếu tự kiểm tra"]
    selfi = comparison["self_inspection"]
    summary = comparison["summary"]
    over = [i for i in comparison["items"] if i["comparison"] == "SELF_PASS_OFFICIAL_FAIL"]
    under = [i for i in comparison["items"] if i["comparison"] == "SELF_FAIL_OFFICIAL_PASS"]
    if selfi is None:
        lines.append("Cơ sở chưa có phiếu tự kiểm tra đã nộp để đối chiếu.")
    else:
        lines.append(
            f"Phiếu tự kiểm tra {selfi['code']} ngày {_day(selfi['inspection_date'])}: "
            f"khớp {summary['match']}/{summary['total']} mục."
        )
        if over:
            lines.append("Mục cơ sở tự đánh giá Đạt nhưng kiểm tra Không đạt:")
            lines += [f"  - {i['content']}" for i in over]
        if under:
            lines.append("Mục cơ sở tự đánh giá Không đạt nhưng kiểm tra Đạt:")
            lines += [f"  - {i['content']}" for i in under]

    lines += ["", f"5. Kết luận chung: {overall}"]

    conclusion = f"Kết luận chung: {overall}. Có {len(failed)} mục không đạt."
    if over:
        conclusion += f" Có {len(over)} mục cơ sở tự đánh giá chưa đúng thực tế."
    return "\n".join(lines), conclusion
