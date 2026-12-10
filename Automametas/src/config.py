import keyring
from pydantic import SecretStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    gemini_api_key: SecretStr | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    max_concurrency: int = Field(default=4, ge=1, le=10, alias="MAX_CONCURRENCY")

    def obter_api_key(self) -> str:
        # 1. Prioriza o cofre criptografado do SO (Windows Credential Manager / Linux SecretService)
        chave_cofre = keyring.get_password("automametas", "gemini_api_key")
        if chave_cofre:
            return chave_cofre.strip()

        # 2. Fallback para variável de ambiente / .env usando SecretStr (não vaza em print/logs)
        if self.gemini_api_key:
            return self.gemini_api_key.get_secret_value().strip()

        raise RuntimeError(
            "GEMINI_API_KEY não encontrada. Configure no cofre (keyring) ou no arquivo .env."
        )


settings = Settings()
