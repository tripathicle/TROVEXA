from fastapi import Request

from app.core.config import get_settings

# Deployed shape: Application Gateway is the only trusted hop in front of the app.
# It appends the address it observed to the right of any client-supplied values,
# so only the rightmost X-Forwarded-For entry is trustworthy. Left-hand entries
# are attacker-controlled and must not be used for rate limiting or audit.
_TRUSTED_PROXY_HOPS = 1


def client_ip(request: Request) -> str:
    """Return the caller IP, honouring X-Forwarded-For only when configured."""
    settings = getattr(request.app.state, "settings", None) or get_settings()
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            hops = [hop.strip() for hop in forwarded.split(",") if hop.strip()]
            if len(hops) >= _TRUSTED_PROXY_HOPS:
                return hops[-_TRUSTED_PROXY_HOPS]
    return request.client.host if request.client else "unknown"
