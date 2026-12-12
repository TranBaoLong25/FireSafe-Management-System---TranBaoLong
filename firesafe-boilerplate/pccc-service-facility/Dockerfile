FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=3001 \
    UPLOAD_DIR=/srv/uploads

WORKDIR /srv

# Cài thư viện trước để tận dụng cache của Docker
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Chạy bằng người dùng không phải root
# /srv/uploads chứa file tài liệu: nên mount volume vào đây để không mất khi container chạy lại
RUN useradd --create-home --uid 10001 appuser && mkdir -p /srv/uploads && chown -R appuser /srv
VOLUME ["/srv/uploads"]
USER appuser

EXPOSE 3001

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','3001'))"]

# FastAPI chạy bằng uvicorn (app factory)
CMD ["sh", "-c", "exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port ${PORT}"]
