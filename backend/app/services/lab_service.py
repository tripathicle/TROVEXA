from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import LabItem, LabNote, Order, Product

FIXTURES = [
    ("sqli", "Parameterized product search; injection payloads match nothing."),
    ("xss-reflect", "HTML-escaped echo returned as JSON."),
    ("xss-notes", "Store a note and read it back; rendered as text, never HTML."),
    ("csrf", "Double-submit token required on a cookie-based endpoint."),
    ("idor", "Lab items are visible only to their owner."),
    ("bola", "Orders are visible only to their owner."),
    ("jwt", "Decode a JWT and report validity; tampered or expired tokens fail."),
    ("rate-limit", "Per-IP limit of 5 requests/minute."),
    ("upload", "Extension, size, and magic-byte validation; bytes are discarded."),
    ("files", "Fixture reads resolve inside a fixed directory only."),
    ("cors", "Show the configured CORS allowlist and the request origin."),
    ("headers", "Show the security headers enforced on every response."),
    ("validate", "Pydantic-bound demo with format and range constraints."),
]


def sqli_matches(db: Session, query: str) -> list[str]:
    pattern = f"%{query}%"
    stmt = (
        select(Product.name)
        .where(or_(Product.name.ilike(pattern), Product.description.ilike(pattern)))
        .order_by(Product.name)
        .limit(20)
    )
    return list(db.scalars(stmt))


def create_note(db: Session, author_id: int, content: str) -> LabNote:
    note = LabNote(author_id=author_id, content=content)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


def list_notes(db: Session, author_id: int) -> list[LabNote]:
    stmt = (
        select(LabNote)
        .where(LabNote.author_id == author_id)
        .order_by(LabNote.created_at.desc(), LabNote.id.desc())
        .limit(50)
    )
    return list(db.scalars(stmt))


def list_items(db: Session, owner_id: int) -> list[LabItem]:
    stmt = select(LabItem).where(LabItem.owner_id == owner_id).order_by(LabItem.id)
    return list(db.scalars(stmt))


def get_item(db: Session, owner_id: int, item_id: int) -> LabItem | None:
    return db.scalar(
        select(LabItem).where(LabItem.id == item_id, LabItem.owner_id == owner_id)
    )


def get_order(db: Session, owner_id: int, order_id: int) -> Order | None:
    return db.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == owner_id)
    )
