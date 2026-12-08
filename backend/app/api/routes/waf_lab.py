import html

from fastapi import APIRouter, Depends, Request

from app.api.deps import require_waf_lab_enabled
from app.core.proxy import client_ip
from app.core.rate_limit import limiter
from app.middleware.request_id import request_id_ctx
from app.schemas.lab import WAF_CATEGORIES, WafPayloadRequest

router = APIRouter(
    prefix="/waf-lab",
    tags=["waf-lab"],
    dependencies=[Depends(require_waf_lab_enabled)],
)

_RULES = {
    "sqli": (
        "' OR '1'='1' --",
        "Managed SQLi rule blocks or logs the request before it reaches the app.",
    ),
    "xss": (
        "<script>alert(1)</script>",
        "XSS rule blocks the request body or reflected response.",
    ),
    "protocol": (
        "HTTP request with duplicate Content-Length headers",
        "Protocol enforcement rejects malformed requests.",
    ),
    "body": (
        "JSON body with an oversized padding field",
        "Body-size rule rejects the request before the backend handles it.",
    ),
    "custom": (
        "X-TROVEXA-Block: true",
        "Custom header rule blocks the request only when the rule is deployed.",
    ),
    "rate": (
        "Ten rapid requests from one client IP",
        "Rate-limit rule returns 429 for excess requests.",
    ),
}

_ECHO_HEADERS = (
    "user-agent",
    "accept",
    "content-type",
    "x-request-id",
    "x-trovexa-block",
    "x-forwarded-for",
)
_MAX_ECHO = 120


def _safe(value: str) -> str:
    return html.escape(value[:_MAX_ECHO])


@router.get("/rules")
def rules() -> dict:
    return {
        "cases": [
            {"category": category, "payload": payload, "expected": expected}
            for category in WAF_CATEGORIES
            for payload, expected in [_RULES[category]]
        ],
        "note": (
            "Canned test cases, not results. Observed behaviour depends on the deployed WAF."
        ),
    }


@router.post("/payload")
def payload(request: Request, body: WafPayloadRequest) -> dict:
    return {
        "category": body.category,
        "value_escaped": html.escape(body.value),
        "executed": False,
        "client_ip": client_ip(request),
        "request_id": request_id_ctx.get(),
    }


@router.api_route("/echo", methods=["GET", "POST"])
async def echo(request: Request) -> dict:
    data = await request.body()
    return {
        "method": request.method,
        "path": request.url.path,
        "query": {key: _safe(value) for key, value in request.query_params.items()},
        "body_length": len(data),
        "headers": {
            name: _safe(request.headers[name])
            for name in _ECHO_HEADERS
            if name in request.headers
        },
        "client_ip": client_ip(request),
        "note": "Escaped request metadata only. Nothing is executed.",
    }


@router.post("/rate-limit")
@limiter.limit("5/minute")
def rate_limit(request: Request) -> dict:
    return {"status": "ok"}
