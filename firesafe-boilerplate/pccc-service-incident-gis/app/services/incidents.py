from sqlalchemy import text


def mark_incident_handling(conn, response: dict) -> None:
    """Điều lực lượng đến thì sự cố TIẾP_NHẬN chuyển sang ĐANG_XỬ_LÝ (chỉ 1 lần, không kéo lùi)."""
    conn.execute(text("UPDATE incidents SET status = 'ĐANG_XỬ_LÝ' WHERE incident_id = :id AND status = 'TIẾP_NHẬN'"),
                 {"id": response["incident_id"]})
