from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from .common import SignatureDecision, SignerRole


class InspectionReportSignatureOut(BaseModel):
    signature_id: int
    report_id: int
    signer_role: SignerRole
    decision: SignatureDecision
    signer_user_id: Optional[int] = None
    signer_name: Optional[str] = None
    signer_position: Optional[str] = None
    signed_at: datetime
    signed_file_url: Optional[str] = None
    note: Optional[str] = None
    refusal_reason: Optional[str] = None
    evidence_urls: Optional[list[str]] = None
