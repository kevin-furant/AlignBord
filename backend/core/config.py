from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ---- 数据库 ----
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "fuxiangke"
    DB_PASSWORD: str = "fuxiangke"
    DB_NAME: str = "vardetect"

    # ---- 认证（可在 .env 中覆盖） ----
    JWT_SECRET: str = "dev-secret-change-in-production"
    JWT_EXPIRE_MINUTES: int = 480
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin123"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
