from sqlalchemy import Column, Integer, String, Float
from app.db.database import Base

class Parcel(Base):
    __tablename__ = "parcels"

    id = Column(Integer, primary_key=True, index=True)
    parcel_id = Column(String, unique=True, index=True)
    owner_name = Column(String)
    region = Column(String)
    area_sq_m = Column(Float)
