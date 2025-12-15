from pydantic import BaseModel

class ParcelCreate(BaseModel):
    parcel_id: str
    owner_name: str
    region: str
    area_sq_m: float

class ParcelResponse(ParcelCreate):
    id: int

    class Config:
        from_attributes = True
