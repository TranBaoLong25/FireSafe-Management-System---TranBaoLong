# Build từ thư mục firesafe-boilerplate (để lấy được packages/firesafe_common)
FROM python:3.12-slim
WORKDIR /app
COPY packages/firesafe_common /packages/firesafe_common
RUN pip install --no-cache-dir /packages/firesafe_common
COPY pccc-service-auth/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY pccc-service-auth/app ./app
COPY pccc-service-auth/scripts ./scripts
EXPOSE 3001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3001"]
