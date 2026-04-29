from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.deps import get_db, get_current_user
from db.models.user import User
from db.models.trip import Trip
from services.itinerary_store import ItineraryStore

router = APIRouter(tags=["itinerary"])


@router.get("/trips/{trip_id}/itinerary")
def get_itinerary(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    trip = db.query(Trip).filter(Trip.id == trip_id, Trip.user_id == current_user.id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    store = ItineraryStore(db)
    days = store.get_all_days(trip_id)
    return [
        {"id": d.id, "day_index": d.day_index, "date": str(d.date) if d.date else None, "content": d.content}
        for d in days
    ]
