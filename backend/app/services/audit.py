"""Audit logging helper."""
from sqlalchemy.orm import Session

from app.models import AuditLog


def log_action(db: Session, *, user_id: int | None, action: str, resource: str,
               detail: str | None = None, ip: str | None = None, meta: dict | None = None) -> None:
    db.add(AuditLog(user_id=user_id, action=action, resource=resource, detail=detail, ip=ip, meta_json=meta))
    db.commit()
