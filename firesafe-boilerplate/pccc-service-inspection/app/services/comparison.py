"""Đối chiếu kết quả cuộc kiểm tra của Công an với phiếu tự kiểm tra của cơ sở (UC06.05).

Phiếu tự kiểm tra được chọn: phiếu đã nộp (SUBMITTED hoặc RECEIVED) của cùng cơ sở, mới nhất,
có ngày không muộn hơn ngày kiểm tra. Có thể chỉ định phiếu khác bằng `self_inspection_id`.

Ghép tiêu chí giữa hai mẫu: theo `item_code` nếu có, không có thì theo nội dung tiêu chí
(không phân biệt hoa thường, khoảng trắng thừa).
"""
from app.errors import ValidationError
from app.models import Inspection, SelfInspection

SELF_STATUSES = ("SUBMITTED", "RECEIVED")


def _norm(text):
    return " ".join((text or "").lower().split())


def find_self_inspection(db, official, self_inspection_id=None):
    parent = official.inspection

    if self_inspection_id is not None:
        selfi = db.get(SelfInspection, self_inspection_id)
        if selfi is None:
            raise ValidationError(
                "Dữ liệu không hợp lệ", {"self_inspection_id": "Phiếu tự kiểm tra không tồn tại"}
            )
        if selfi.inspection.facility_id != parent.facility_id:
            raise ValidationError(
                "Dữ liệu không hợp lệ", {"self_inspection_id": "Phiếu thuộc cơ sở khác"}
            )
        if selfi.inspection.status not in SELF_STATUSES:
            raise ValidationError(
                "Dữ liệu không hợp lệ", {"self_inspection_id": "Phiếu chưa được nộp"}
            )
        return selfi

    return (
        db.query(SelfInspection)
        .join(Inspection, Inspection.inspection_id == SelfInspection.inspection_id)
        .filter(
            Inspection.facility_id == parent.facility_id,
            Inspection.status.in_(SELF_STATUSES),
            Inspection.inspection_date <= parent.inspection_date,
        )
        .order_by(Inspection.inspection_date.desc(), SelfInspection.inspection_id.desc())
        .first()
    )


def classify(self_result, official_result):
    if self_result is None:
        return "NO_SELF_RESULT"
    if self_result == official_result:
        return "MATCH"
    if self_result == "PASS" and official_result == "FAIL":
        return "SELF_PASS_OFFICIAL_FAIL"
    if self_result == "FAIL" and official_result == "PASS":
        return "SELF_FAIL_OFFICIAL_PASS"
    return "OTHER_DIFFERENCE"


def compare(db, official, self_inspection_id=None):
    """Trả về dict khớp với schemas.comparison.ComparisonOut."""
    parent = official.inspection
    selfi = find_self_inspection(db, official, self_inspection_id)

    by_code, by_text = {}, {}
    if selfi is not None:
        for result in selfi.inspection.result_items:
            item = result.template_item
            if item.item_code:
                by_code.setdefault(item.item_code, result)
            by_text.setdefault(_norm(item.content), result)

    items = []
    results = sorted(
        parent.result_items, key=lambda r: (r.template_item.order_no, r.result_item_id)
    )
    for official_result in results:
        item = official_result.template_item
        matched = by_code.get(item.item_code) if item.item_code else None
        if matched is None:
            matched = by_text.get(_norm(item.content))

        items.append({
            "template_item_id": item.template_item_id,
            "item_code": item.item_code,
            "content": item.content,
            "group_name": item.group_name,
            "is_critical": item.is_critical,
            "official_result": official_result.result,
            "official_finding": official_result.finding,
            "self_template_item_id": matched.template_item_id if matched else None,
            "self_result": matched.result if matched else None,
            "self_finding": matched.finding if matched else None,
            "comparison": classify(matched.result if matched else None, official_result.result),
        })

    summary = {
        "total": len(items),
        "match": 0,
        "self_pass_official_fail": 0,
        "self_fail_official_pass": 0,
        "other_difference": 0,
        "no_self_result": 0,
    }
    for entry in items:
        summary[entry["comparison"].lower()] += 1

    self_info = None
    if selfi is not None:
        self_info = {
            "inspection_id": selfi.inspection_id,
            "code": selfi.code,
            "inspection_date": selfi.inspection.inspection_date,
            "status": selfi.inspection.status,
            "overall_result": selfi.inspection.overall_result,
            "submitted_at": selfi.submitted_at,
        }

    return {
        "official_inspection_id": official.inspection_id,
        "facility_id": parent.facility_id,
        "self_inspection": self_info,
        "items": items,
        "summary": summary,
    }
