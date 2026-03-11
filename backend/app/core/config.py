from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Financ.ia"
    debug: bool = True

    database_url: str = "postgresql+asyncpg://financia:financia_dev@localhost:5432/financia"
    database_url_sync: str = "postgresql://financia:financia_dev@localhost:5432/financia"

    redis_url: str = "redis://localhost:6379/0"

    # LLM provider: "openai" or "ollama"
    llm_provider: str = "openai"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    ollama_fallback_model: str = "mistral:7b"

    banxico_api_token: str = ""

    embedding_model: str = "intfloat/multilingual-e5-large"
    embedding_dimension: int = 1024

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
