from app.errors import ValidationError
from app.models import WaterSource

from .base_service import BaseService


class WaterSourceService(BaseService):
    """CRUD nguồn nước chữa cháy. facility_id trống = nguồn công cộng."""
    model = WaterSource
    filter_fields = ("facility_id", "source_type", "status")

    @classmethod
    def _base_query(cls, db, filters):
        query = db.query(WaterSource)
        is_public = filters.get("is_public")
        if is_public is True:
            query = query.filter(WaterSource.facility_id.is_(None))
        elif is_public is False:
            query = query.filter(WaterSource.facility_id.isnot(None))
        return query

    @classmethod
    def validate(cls, db, merged, instance=None):
        lat, lon = merged.get("latitude"), merged.get("longitude")
        if (lat is None) != (lon is None):
            raise ValidationError(
                "Dữ liệu không hợp lệ",
                {"latitude" if lat is None else "longitude": "Phải nhập đủ cả vĩ độ và kinh độ"},
            )
