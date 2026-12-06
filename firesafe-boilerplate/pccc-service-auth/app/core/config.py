from firesafe_common import ServiceSettings


class Settings(ServiceSettings):
    """DATABASE_URL, JWT_SECRET đọc từ biến môi trường (Docker) hoặc file .env của service."""

    access_token_minutes: int = 15
    refresh_token_days: int = 7
    max_failed_logins: int = 5   # sai quá số lần này thì khóa
    lock_minutes: int = 15


settings = Settings()
