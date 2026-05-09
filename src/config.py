import os
from dataclasses import dataclass


def get_env_value(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None:
        raise RuntimeError(f"Set the {name} environment variable")
    return value


@dataclass(frozen=True)
class ProxyConfig:
    OPENLIGA_BASE_URL: str = get_env_value(
        "OPENLIGA_BASE_URL", "https://api.openligadb.de"
    )
    RATE_LIMIT_CALLS: int = int(get_env_value("RATE_LIMIT_CALLS", "10"))
    RETRY_MAX_ATTEMPTS: int = int(get_env_value("RETRY_MAX_ATTEMPTS", "3"))
    RETRY_BASE_DELAY: float = float(get_env_value("RETRY_BASE_DELAY", "0.5"))
    RETRY_MAX_DELAY: float = float(get_env_value("RETRY_MAX_DELAY", "10.0"))
    LOG_BODY_MAX_BYTES: int = int(get_env_value("LOG_BODY_MAX_BYTES", "2048"))
