"""Plain DB access helpers used by both REST routers and LangGraph tools."""
import uuid
from sqlalchemy.orm import Session

from app import models, schemas


# ---------- HCP ----------

def create_hcp(db: Session, data: schemas.HCPCreate) -> models.HCP:
    hcp = models.HCP(**data.model_dump())
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


def get_hcp(db: Session, hcp_id: uuid.UUID) -> models.HCP | None:
    return db.query(models.HCP).filter(models.HCP.id == hcp_id).first()


def find_hcp_by_name(db: Session, name: str) -> models.HCP | None:
    return db.query(models.HCP).filter(models.HCP.name.ilike(f"%{name}%")).first()


def list_hcps(db: Session, search: str | None = None) -> list[models.HCP]:
    q = db.query(models.HCP)
    if search:
        q = q.filter(models.HCP.name.ilike(f"%{search}%"))
    return q.order_by(models.HCP.name).all()


def get_or_create_hcp(db: Session, name: str) -> models.HCP:
    hcp = find_hcp_by_name(db, name)
    if hcp:
        return hcp
    return create_hcp(db, schemas.HCPCreate(name=name))


# ---------- Interaction ----------

def create_interaction(db: Session, data: schemas.InteractionCreate) -> models.Interaction:
    interaction = models.Interaction(**data.model_dump())
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def get_interaction(db: Session, interaction_id: uuid.UUID) -> models.Interaction | None:
    return db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()


def update_interaction(
    db: Session, interaction_id: uuid.UUID, data: schemas.InteractionUpdate
) -> models.Interaction | None:
    interaction = get_interaction(db, interaction_id)
    if not interaction:
        return None
    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(interaction, field, value)
    db.commit()
    db.refresh(interaction)
    return interaction


def list_interactions_for_hcp(db: Session, hcp_id: uuid.UUID, limit: int = 10) -> list[models.Interaction]:
    return (
        db.query(models.Interaction)
        .filter(models.Interaction.hcp_id == hcp_id)
        .order_by(models.Interaction.date.desc(), models.Interaction.time.desc())
        .limit(limit)
        .all()
    )


def list_all_interactions(db: Session, limit: int = 50) -> list[models.Interaction]:
    return db.query(models.Interaction).order_by(models.Interaction.created_at.desc()).limit(limit).all()


def delete_interaction(db: Session, interaction_id: uuid.UUID) -> bool:
    interaction = get_interaction(db, interaction_id)
    if not interaction:
        return False
    db.delete(interaction)
    db.commit()
    return True
