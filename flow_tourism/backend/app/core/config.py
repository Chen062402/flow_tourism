from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "flow-tourism"
    secret_key: str = "change_me"
    access_token_expire_minutes: int = 60

    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "flow_tourism"
    mysql_password: str = "123456"
    mysql_db: str = "flow_tourism"

    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_db: int = 0

    spark_master: str = "local[*]"
    spark_app_name: str = "flow-forecast"

    openweather_api_key: str = ""
    openweather_lat: float = 30.2741
    openweather_lon: float = 120.1551
    openweather_units: str = "metric"

    warning_saturation: int = 70
    cache_ttl: int = 300
    auto_create_tables: bool = True

    @property
    def async_db_url(self) -> str:
        return (
            f"mysql+aiomysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}?charset=utf8mb4"
        )


settings = Settings()
