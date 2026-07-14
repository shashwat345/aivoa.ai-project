from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/api/hcps", tags=["hcps"])


@router.get("", response_model=list[schemas.HCPOut])
def list_hcps(search: str | None = None, db: Session = Depends(get_db)):
    return crud.list_hcps(db, search)


@router.post("", response_model=schemas.HCPOut)
def create_hcp(data: schemas.HCPCreate, db: Session = Depends(get_db)):
    return crud.create_hcp(db, data)
