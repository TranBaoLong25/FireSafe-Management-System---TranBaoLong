from firesafe_common import ServiceSettings


class Settings(ServiceSettings):
    """DATABASE_URL, JWT_SECRET đọc từ biến môi trường (Docker) hoặc file .env của service."""


settings = Settings()
