from src.adapters.sports.openliga_adapter import OpenLigaAdapter
from src.config import ProxyConfig
from src.shared.rate_limiter import RateLimiter


def create_adapter(config: ProxyConfig | None = None) -> OpenLigaAdapter:
    if config is None:
        config = ProxyConfig()
    limiter = RateLimiter(max_calls=config.RATE_LIMIT_CALLS)
    return OpenLigaAdapter(config=config, rate_limiter=limiter)
