# main.py
import time
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError
from app.database import engine, Base, SessionLocal
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI(title="Registry Service")

# Wait for database to be ready
def wait_for_db():
    max_retries = 30
    for attempt in range(max_retries):
        try:
            with engine.connect() as connection:
                print("✅ Database connection successful!")
            return True
        except OperationalError:
            if attempt < max_retries - 1:
                wait_time = 2
                print(f"⚠️ Database not ready, retrying in {wait_time}s... (Attempt {attempt + 1}/{max_retries})")
                time.sleep(wait_time)
            else:
                raise
    return False

@app.on_event("startup")
def startup_event():
    print("🚀 Starting Registry Service...")
    if wait_for_db():
        Base.metadata.create_all(bind=engine)
        print("✅ Database tables created/verified!")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# SQLAlchemy model
from sqlalchemy import Column, Integer, String

class Citizen(Base):
    __tablename__ = "citizens"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)

# Pydantic schemas
class CitizenCreate(BaseModel):
    name: str
    email: str

class CitizenUpdate(BaseModel):
    name: Optional[str]
    email: Optional[str]

class CitizenResponse(BaseModel):
    id: int
    name: str
    email: str

    class Config:
        from_attributes = True

# Routes
@app.get("/")
def root():
    return {"message": "Registry Service is running"}

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute("SELECT 1")
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}

@app.post("/citizens/", response_model=CitizenResponse)
def create_citizen(citizen: CitizenCreate, db: Session = Depends(get_db)):
    db_citizen = db.query(Citizen).filter(Citizen.email == citizen.email).first()
    if db_citizen:
        raise HTTPException(status_code=400, detail="Email already registered")
    new_citizen = Citizen(name=citizen.name, email=citizen.email)
    db.add(new_citizen)
    db.commit()
    db.refresh(new_citizen)
    return new_citizen

@app.get("/citizens/", response_model=List[CitizenResponse])
def get_citizens(
    search: Optional[str] = Query(None, description="Search by name or email"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1),
    db: Session = Depends(get_db)
):
    query = db.query(Citizen)
    if search:
        query = query.filter((Citizen.name.ilike(f"%{search}%")) | (Citizen.email.ilike(f"%{search}%")))
    offset = (page - 1) * limit
    citizens = query.offset(offset).limit(limit).all()
    return citizens

@app.put("/citizens/{citizen_id}", response_model=CitizenResponse)
def update_citizen(citizen_id: int, citizen: CitizenUpdate, db: Session = Depends(get_db)):
    db_citizen = db.query(Citizen).filter(Citizen.id == citizen_id).first()
    if not db_citizen:
        raise HTTPException(status_code=404, detail="Citizen not found")
    if citizen.name is not None:
        db_citizen.name = citizen.name
    if citizen.email is not None:
        # Check for duplicate email
        existing = db.query(Citizen).filter(Citizen.email == citizen.email, Citizen.id != citizen_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")
        db_citizen.email = citizen.email
    db.commit()
    db.refresh(db_citizen)
    return db_citizen

@app.delete("/citizens/{citizen_id}")
def delete_citizen(citizen_id: int, db: Session = Depends(get_db)):
    db_citizen = db.query(Citizen).filter(Citizen.id == citizen_id).first()
    if not db_citizen:
        raise HTTPException(status_code=404, detail="Citizen not found")
    db.delete(db_citizen)
    db.commit()
    return {"detail": f"Citizen {citizen_id} deleted successfully"}
