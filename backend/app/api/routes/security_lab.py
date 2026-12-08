import html
import secrets
from pathlib import Path
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_lab_enabled
from app.core.rate_limit import limiter
from app.core.security import TokenError, decode_token
from app.db.base import get_db
from app.middleware.security_headers import SECURITY_HEADERS
from app.models import User
from app.schemas.lab import (
    BolaOrderResponse,
    CorsInfoResponse,
    CsrfTokenResponse,
    FileResponse,
    IdorItemListResponse,
    IdorItemResponse,
    JwtInspectRequest,
    JwtInspectResponse,
    LabNoteListResponse,
    LabNoteResponse,
    SqliResponse,
    UploadResponse,
    ValidateDemoRequest,
    ValidateDemoResponse,
    XssNoteRequest,
    XssReflectResponse,
)
from app.services import lab_service
from app.services.upload_validation import safe_fixture_path, validate_upload

router = APIRouter(
    prefix="/security-lab",
    tags=["security-lab"],
    dependencies=[Depends(require_lab_enabled)],
)

CSRF_COOKIE = "csrf_token"
FIXTURE_ROOT = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "lab_files"
MAX_FIXTURE_BYTES = 10 * 1024


@router.get("/info")
def info() -> dict:
    return {
        "fixtures": [
            {"name": name, "description": description}
            for name, description in lab_service.FIXTURES
        ]
    }


@router.get("/sqli", response_model=SqliResponse)
def sqli(
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str, Query(max_length=200)] = "",
) -> SqliResponse:
    return SqliResponse(
        matches=lab_service.sqli_matches(db, q),
        parameterized=True,
        input=q,
        note="Input is bound as a query parameter; no SQL string is concatenated.",
    )


@router.get("/xss/reflect", response_model=XssReflectResponse)
def xss_reflect(q: Annotated[str, Query(max_length=500)] = "") -> XssReflectResponse:
    return XssReflectResponse(input=q, encoded=html.escape(q))


@router.post(
    "/xss/notes", response_model=LabNoteResponse, status_code=status.HTTP_201_CREATED
)
def create_xss_note(
    payload: XssNoteRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> LabNoteResponse:
    note = lab_service.create_note(db, user.id, payload.content)
    return LabNoteResponse(id=note.id, content=note.content, created_at=note.created_at)


@router.get("/xss/notes", response_model=LabNoteListResponse)
def list_xss_notes(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> LabNoteListResponse:
    return LabNoteListResponse(
        items=[
            LabNoteResponse(id=note.id, content=note.content, created_at=note.created_at)
            for note in lab_service.list_notes(db, user.id)
        ]
    )


@router.get("/csrf/token", response_model=CsrfTokenResponse)
def csrf_token(request: Request, response: Response) -> CsrfTokenResponse:
    settings = request.app.state.settings
    token = secrets.token_urlsafe(32)
    response.set_cookie(
        CSRF_COOKIE,
        token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    return CsrfTokenResponse(csrf_token=token)


@router.post("/csrf/protected")
def csrf_protected(request: Request) -> dict:
    cookie = request.cookies.get(CSRF_COOKIE)
    header = request.headers.get("x-csrf-token")
    if not cookie or not header or not secrets.compare_digest(cookie, header):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token missing or invalid",
        )
    return {"status": "ok", "detail": "CSRF token validated"}


@router.get("/idor/items", response_model=IdorItemListResponse)
def idor_items(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> IdorItemListResponse:
    return IdorItemListResponse(
        items=[
            IdorItemResponse(id=item.id, name=item.name, secret_note=item.secret_note)
            for item in lab_service.list_items(db, user.id)
        ]
    )


@router.get("/idor/items/{item_id}", response_model=IdorItemResponse)
def idor_item(
    item_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> IdorItemResponse:
    item = lab_service.get_item(db, user.id, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return IdorItemResponse(id=item.id, name=item.name, secret_note=item.secret_note)


@router.get("/bola/orders/{order_id}", response_model=BolaOrderResponse)
def bola_order(
    order_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> BolaOrderResponse:
    order = lab_service.get_order(db, user.id, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return BolaOrderResponse(
        id=order.id,
        status=order.status,
        total=str(order.total),
        created_at=order.created_at,
    )


@router.post("/jwt/inspect", response_model=JwtInspectResponse)
def jwt_inspect(payload: JwtInspectRequest) -> JwtInspectResponse:
    try:
        claims = decode_token(payload.token)
    except TokenError:
        return JwtInspectResponse(valid=False)
    return JwtInspectResponse(valid=True, claims=claims)


@router.post("/rate-limit/ping")
@limiter.limit("5/minute")
def rate_limit_ping(request: Request) -> dict:
    return {"status": "ok"}


@router.post("/upload", response_model=UploadResponse)
async def upload(
    request: Request, file: Annotated[UploadFile, File()]
) -> UploadResponse:
    settings = request.app.state.settings
    content = await file.read(settings.upload_max_bytes + 1)
    try:
        filename = validate_upload(file.filename or "", content, settings.upload_max_bytes)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from None
    return UploadResponse(
        filename=filename,
        content_type=file.content_type,
        size=len(content),
        validated=True,
    )


@router.get("/files", response_model=FileResponse)
def files(name: Annotated[str, Query(max_length=200)]) -> FileResponse:
    try:
        path = safe_fixture_path(FIXTURE_ROOT, name)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from None
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    data = path.read_bytes()
    return FileResponse(
        name=path.name,
        content=data[:MAX_FIXTURE_BYTES].decode("utf-8", errors="replace"),
        truncated=len(data) > MAX_FIXTURE_BYTES,
    )


@router.get("/cors", response_model=CorsInfoResponse)
def cors_info(request: Request) -> CorsInfoResponse:
    return CorsInfoResponse(
        allowed_origins=request.app.state.settings.cors_origin_list,
        request_origin=request.headers.get("origin"),
    )


@router.get("/headers")
def headers_info() -> dict[str, str]:
    return dict(SECURITY_HEADERS)


@router.post("/validate", response_model=ValidateDemoResponse)
def validate_demo(payload: ValidateDemoRequest) -> ValidateDemoResponse:
    return ValidateDemoResponse(
        email=str(payload.email),
        quantity=payload.quantity,
        username=payload.username,
        url=str(payload.url),
    )
