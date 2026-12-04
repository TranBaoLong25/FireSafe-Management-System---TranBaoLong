from sqlalchemy import text


def mark_violation_processing(conn, penalty: dict) -> None:
    """Có quyết định xử phạt thì vi phạm MỚI chuyển sang ĐANG_XỬ_LÝ (không kéo lùi trạng thái đã xa hơn)."""
    conn.execute(text("UPDATE violations SET status = 'ĐANG_XỬ_LÝ' WHERE violation_id = :id AND status = 'MỚI'"),
                 {"id": penalty["violation_id"]})
