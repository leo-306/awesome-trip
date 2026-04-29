from __future__ import annotations
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from sqlalchemy import BigInteger, String, Date, Enum, TIMESTAMP, ForeignKey, JSON, INT, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db.base import Base
from db.types import BigInt


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    origin: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    destination: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    depart_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    return_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    people_count: Mapped[Optional[int]] = mapped_column(INT, nullable=True)
    budget: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("planning", "confirmed", "completed"), default="planning"
    )
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)

    user: Mapped[User] = relationship(back_populates="trips")
    sessions: Mapped[List[TripSession]] = relationship(back_populates="trip")
    itineraries: Mapped[List[Itinerary]] = relationship(back_populates="trip")
    bookings: Mapped[List[Booking]] = relationship(back_populates="trip")


class TripSession(Base):
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    trip_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("trips.id"), nullable=True)
    agent_state: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    current_node: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    trip: Mapped[Optional[Trip]] = relationship(back_populates="sessions")


class Itinerary(Base):
    __tablename__ = "itineraries"

    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    trip_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("trips.id"), nullable=False)
    day_index: Mapped[int] = mapped_column(INT, nullable=False)
    date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    content: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)

    trip: Mapped[Trip] = relationship(back_populates="itineraries")


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    trip_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("trips.id"), nullable=False)
    type: Mapped[str] = mapped_column(Enum("flight", "train", "hotel", "attraction"))
    provider: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    external_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    detail: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("suggested", "confirmed", "cancelled"), default="suggested"
    )
    price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)

    trip: Mapped[Trip] = relationship(back_populates="bookings")
