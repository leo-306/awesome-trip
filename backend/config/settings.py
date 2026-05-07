from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # LLM
    anthropic_api_key: str = ""
    # LangSmith
    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "awesome-trip"
    # 地图
    amap_api_key: str = ""
    amap_js_key: str = ""
    # 搜索
    serper_api_key: str = ""
    # 旅游内容（可选）
    mafengwo_api_key: str = ""
    qiongyou_api_key: str = ""
    dianping_api_key: str = ""
    # 交通
    flightmaster_api_key: str = ""
    variflight_api_key: str = ""
    # 酒店
    ctrip_app_key: str = ""
    ctrip_app_secret: str = ""
    fliggy_app_key: str = ""
    fliggy_app_secret: str = ""
    # 数据库
    db_host: str = "localhost"
    db_port: int = 3306
    db_name: str = "awesome_trip"
    db_user: str = "root"
    db_password: str = ""
    # 应用
    secret_key: str = "dev-secret-change-in-production"
    debug: bool = False

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
