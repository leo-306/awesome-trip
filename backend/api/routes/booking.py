from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.deps import get_db, get_current_user
from db.models.user import User
from db.models.trip import Trip, Booking
from services.booking_store import BookingStore

router = APIRouter(tags=["booking"])


@router.get("/trips/{trip_id}/bookings")
def get_bookings(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    trip = db.query(Trip).filter(Trip.id == trip_id, Trip.user_id == current_user.id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    store = BookingStore(db)
    bookings = store.get_all(trip_id)
    return [
        {
            "id": b.id,
            "type": b.type,
            "provider": b.provider,
            "detail": b.detail,
            "status": b.status,
            "price": float(b.price) if b.price else None,
        }
        for b in bookings
    ]


@router.patch("/bookings/{booking_id}/confirm")
def confirm_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    trip = db.query(Trip).filter(Trip.id == booking.trip_id, Trip.user_id == current_user.id).first()
    if not trip:
        raise HTTPException(status_code=403, detail="Not your booking")
    confirmed = BookingStore(db).confirm(booking_id)
    return {"id": confirmed.id, "status": confirmed.status}
