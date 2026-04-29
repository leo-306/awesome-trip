from datetime import date
from typing import List, Optional
from sqlalchemy.orm import Session
from db.models.trip import Itinerary


class ItineraryStore:
    def __init__(self, db: Session):
        self.db = db

    def save_day(
        self,
        trip_id: int,
        day_index: int,
        date_str: Optional[str],
        content: dict,
    ) -> Itinerary:
        parsed_date: Optional[date] = None
        if date_str:
            try:
                parsed_date = date.fromisoformat(date_str)
            except ValueError:
                parsed_date = None

        itin = Itinerary(
            trip_id=trip_id,
            day_index=day_index,
            date=parsed_date,
            content=content,
        )
        self.db.add(itin)
        self.db.commit()
        self.db.refresh(itin)
        return itin

    def get_all_days(self, trip_id: int) -> List[Itinerary]:
        return (
            self.db.query(Itinerary)
            .filter(Itinerary.trip_id == trip_id)
            .order_by(Itinerary.day_index)
            .all()
        )

    def update_day(self, itinerary_id: int, content: dict) -> Itinerary:
        itin = self.db.query(Itinerary).filter(Itinerary.id == itinerary_id).first()
        if itin is None:
            raise ValueError(f"Itinerary {itinerary_id} not found")
        itin.content = content
        self.db.commit()
        self.db.refresh(itin)
        return itin
