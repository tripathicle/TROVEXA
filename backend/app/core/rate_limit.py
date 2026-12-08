from slowapi import Limiter

from app.core.config import get_settings
from app.core.proxy import client_ip

limiter = Limiter(key_func=client_ip, enabled=get_settings().rate_limit_enabled)
