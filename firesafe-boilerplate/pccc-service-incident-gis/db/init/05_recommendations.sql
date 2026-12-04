-- ============================================================
-- UC07.01–07.03: Kiến nghị khắc phục cho 1 tồn tại PCCC
-- 6 trạng thái: MỚI_GHI_NHẬN → CHỜ_KHẮC_PHỤC → CHỜ_XÁC_MINH → ĐÃ_KHẮC_PHỤC
--               (quá thời hạn: QUÁ_HẠN; không khắc phục: CHUYỂN_XỬ_LÝ_VI_PHẠM)
-- ============================================================
CREATE TABLE IF NOT EXISTS recommendations (
  recommendation_id  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  finding_id         UUID NOT NULL REFERENCES findings(finding_id) ON DELETE CASCADE,
  content            TEXT NOT NULL CHECK (length(trim(content)) > 0),
  deadline           DATE NOT NULL,
  status             VARCHAR(30) NOT NULL DEFAULT 'MỚI_GHI_NHẬN',
  result_note        TEXT,
  evidence_urls      JSONB NOT NULL DEFAULT '[]'::jsonb,
  verified_by        UUID,                               -- Ref: auth-service
  verified_at        TIMESTAMPTZ,
  violation_id       UUID REFERENCES violations(violation_id) ON DELETE SET NULL,
  created_by         UUID,                               -- Ref: auth-service
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (status IN ('MỚI_GHI_NHẬN', 'CHỜ_KHẮC_PHỤC', 'CHỜ_XÁC_MINH', 'ĐÃ_KHẮC_PHỤC', 'QUÁ_HẠN', 'CHUYỂN_XỬ_LÝ_VI_PHẠM'))
);
CREATE INDEX IF NOT EXISTS idx_recommendations_finding ON recommendations(finding_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_status_deadline ON recommendations(status, deadline);

-- Lịch sử gia hạn: mỗi lần gia hạn lưu hạn cũ, hạn mới, lý do
CREATE TABLE IF NOT EXISTS recommendation_extensions (
  extension_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  recommendation_id  UUID NOT NULL REFERENCES recommendations(recommendation_id) ON DELETE CASCADE,
  old_deadline       DATE NOT NULL,
  new_deadline       DATE NOT NULL,
  reason             TEXT NOT NULL CHECK (length(trim(reason)) > 0),
  extended_by        UUID,                               -- Ref: auth-service
  extended_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (new_deadline > old_deadline)
);
CREATE INDEX IF NOT EXISTS idx_recommendation_extensions_rec ON recommendation_extensions(recommendation_id);

DROP TRIGGER IF EXISTS trg_recommendations_updated ON recommendations;
CREATE TRIGGER trg_recommendations_updated BEFORE UPDATE ON recommendations
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();
