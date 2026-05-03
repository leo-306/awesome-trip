from typing import Optional, List
from sqlalchemy.orm import Session
from db.models.trip import Booking


class BookingStore:
    def __init__(self, db: Session):
        self.db = db

    def save(self, trip_id: int, booking_type: str, provider: str,
             detail: dict, price: Optional[float] = None,
             external_id: Optional[str] = None) -> Booking:
        booking = Booking(
            trip_id=trip_id,
            type=booking_type,
            provider=provider,
            detail=detail,
            price=price,
            external_id=external_id,
            status="suggested",
        )
        self.db.add(booking)
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def get_all(self, trip_id: int) -> List[Booking]:
        return (
            self.db.query(Booking)
            .filter(Booking.trip_id == trip_id)
            .order_by(Booking.created_at)
            .all()
        )

    def confirm(self, booking_id: int) -> Booking:
        b = self.db.query(Booking).filter(Booking.id == booking_id).first()
        if not b:
            raise ValueError(f"Booking {booking_id} not found")
        b.status = "confirmed"
        self.db.commit()
        self.db.refresh(b)
        return b
