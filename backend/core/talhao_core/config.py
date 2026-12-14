from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = "postgresql+psycopg://talhao:talhao@localhost:5432/talhao"
    test_database_url: str = "postgresql+psycopg://talhao:talhao@localhost:5432/talhao_test"
    jwt_secret: str = ""
    jwt_expira_horas: int = 8
    cookie_secure: bool = False
    cors_origens: str = "http://localhost:3000"
    agronomo_interesses_email: str = ""


settings = Settings()
