from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import SessionLocal, engine
from app.models.parcel import Parcel
from app.schemas.parcel import ParcelCreate, ParcelResponse
from app.db.database import Base

Base.metadata.create_all(bind=engine)

router = APIRouter(prefix="/parcels", tags=["Parcels"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/", response_model=ParcelResponse)
def create_parcel(parcel: ParcelCreate, db: Session = Depends(get_db)):
    db_parcel = Parcel(**parcel.dict())
    db.add(db_parcel)
    db.commit()
    db.refresh(db_parcel)
    return db_parcel
