import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/api/interactions", tags=["interactions"])


@router.post("", response_model=schemas.InteractionOut)
def create_interaction(data: schemas.InteractionCreate, db: Session = Depends(get_db)):
    """Used by the structured form (and internally by the log_interaction agent tool)."""
    return crud.create_interaction(db, data)


@router.get("", response_model=list[schemas.InteractionOut])
def list_interactions(hcp_id: uuid.UUID | None = None, db: Session = Depends(get_db)):
    if hcp_id:
        return crud.list_interactions_for_hcp(db, hcp_id, limit=50)
    return crud.list_all_interactions(db)


@router.get("/{interaction_id}", response_model=schemas.InteractionOut)
def get_interaction(interaction_id: uuid.UUID, db: Session = Depends(get_db)):
    interaction = crud.get_interaction(db, interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@router.patch("/{interaction_id}", response_model=schemas.InteractionOut)
def update_interaction(interaction_id: uuid.UUID, data: schemas.InteractionUpdate, db: Session = Depends(get_db)):
    """Used by the structured form's edit flow (and internally by the edit_interaction agent tool)."""
    interaction = crud.update_interaction(db, interaction_id, data)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@router.delete("/{interaction_id}")
def delete_interaction(interaction_id: uuid.UUID, db: Session = Depends(get_db)):
    ok = crud.delete_interaction(db, interaction_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return {"ok": True}
