from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://expense:expense@localhost:5433/expense_claims"
    test_database_url: str = "postgresql+asyncpg://expense:expense@localhost:5433/expense_claims_test"
    secret_key: str = "dev-only-change-me-dev-only-change-me"
    token_expire_minutes: int = 60 * 8
    jwt_algorithm: str = "HS256"
    bcrypt_rounds: int = 12


settings = Settings()
