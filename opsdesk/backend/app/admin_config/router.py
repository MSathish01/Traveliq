"""System Configuration API for Phase 7 (OT20/OT21).

Manages active ConfigVersion rows (routing weights, SLA hours, retention period).
Only leads and admins can inspect or mutate configuration.
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import require_roles
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.models import AuditEvent, ConfigVersion, User

router = APIRouter(prefix="/config", tags=["Configuration"])

DEFAULT_CONFIG: Dict[str, Any] = {
    "routing_weights": {
        "region": 40,
        "availability": 25,
        "capacity": 20,
        "intent_skill": 15,
    },
    "sla_hours": {
        "urgent": 4,
        "high": 8,
        "normal": 24,
        "low": 48,
    },
    "check_in_multipliers": {
        "under_24h": 0.25,
        "under_72h": 0.50,
        "under_7d": 0.75,
        "standard": 1.0,
    },
    "retention_days": 90,
    "max_export_chunk_size": 1000,
}


class ConfigUpdateRequest(BaseModel):
    routing_weights: Optional[Dict[str, int]] = None
    sla_hours: Optional[Dict[str, int]] = None
    check_in_multipliers: Optional[Dict[str, float]] = None
    retention_days: Optional[int] = Field(None, ge=1, le=365)


@router.get("")
def get_active_config(
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("lead", "admin")),
) -> Dict[str, Any]:
    """Returns currently active system configuration version."""
    active = (
        db.query(ConfigVersion)
        .filter(ConfigVersion.active.is_(True))
        .order_by(ConfigVersion.version.desc())
        .first()
    )
    if not active:
        return {
            "version": 0,
            "active": True,
            "config": DEFAULT_CONFIG,
            "updated_at": None,
        }

    return {
        "id": active.id,
        "version": active.version,
        "active": active.active,
        "config": active.config,
        "created_by": active.created_by,
        "updated_at": active.created_at.isoformat() if active.created_at else None,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def update_config(
    payload: ConfigUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin")),
) -> Dict[str, Any]:
    """
    Creates a new ConfigVersion, sets it as active, and deactivates prior versions.
    Records an append-only audit event.
    """
    latest = (
        db.query(ConfigVersion)
        .order_by(ConfigVersion.version.desc())
        .first()
    )
    current_cfg = dict(latest.config if latest else DEFAULT_CONFIG)
    new_version_num = (latest.version + 1) if latest else 1

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No configuration updates provided.")

    # Deep merge top-level sections
    for key, val in updates.items():
        if isinstance(val, dict) and key in current_cfg and isinstance(current_cfg[key], dict):
            current_cfg[key].update(val)
        else:
            current_cfg[key] = val

    # Deactivate existing active versions
    db.query(ConfigVersion).filter(ConfigVersion.active.is_(True)).update(
        {"active": False}, synchronize_session=False
    )

    new_cfg = ConfigVersion(
        version=new_version_num,
        config=current_cfg,
        active=True,
        created_by=user.id,
    )
    db.add(new_cfg)
    db.flush()

    db.add(
        AuditEvent(
            actor_id=user.id,
            action="config.updated",
            object_type="config_version",
            object_id=new_cfg.id,
            metadata_json={
                "version": new_version_num,
                "updated_sections": list(updates.keys()),
            },
        )
    )
    db.commit()
    db.refresh(new_cfg)

    return {
        "status": "updated",
        "id": new_cfg.id,
        "version": new_cfg.version,
        "config": new_cfg.config,
        "created_at": new_cfg.created_at.isoformat() if new_cfg.created_at else None,
    }


@router.get("/history")
def get_config_history(
    limit: int = 10,
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("lead", "admin")),
) -> List[Dict[str, Any]]:
    """Returns past configuration revision history."""
    versions = (
        db.query(ConfigVersion)
        .order_by(ConfigVersion.version.desc())
        .limit(limit)
        .all()
    )
    user_ids = {v.created_by for v in versions if v.created_by}
    user_names = {u.id: u.name for u in db.query(User).filter(User.id.in_(user_ids)).all()} if user_ids else {}

    return [
        {
            "id": v.id,
            "version": v.version,
            "active": v.active,
            "created_by": user_names.get(v.created_by, "System"),
            "created_at": v.created_at.isoformat() if v.created_at else None,
            "config_summary": {
                "routing_weights": v.config.get("routing_weights"),
                "retention_days": v.config.get("retention_days"),
            },
        }
        for v in versions
    ]
