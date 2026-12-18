"""Доменные тесты бронирования без подключения к базе."""

from datetime import datetime

import pytest

from app.models import Booking
from app.service import book_room

pytestmark = pytest.mark.unit


def at(time: str) -> datetime:
    return datetime.fromisoformat(f"2026-01-01T{time}")


def test_book_free_room(room, fake_rooms, fake_bookings):
    start, end = at("09:00"), at("10:00")

    booking = book_room(room.id, "Анна", start, end, fake_rooms, fake_bookings)

    assert fake_bookings.added == [booking]
    assert booking.room_id == room.id
    assert booking.organizer == "Анна"
    assert booking.start_time == start
    assert booking.end_time == end


def test_missing_room(fake_rooms, fake_bookings):
    before = fake_bookings.added.copy()

    with pytest.raises(LookupError):
        book_room(404, "Анна", at("09:00"), at("10:00"), fake_rooms, fake_bookings)

    assert fake_bookings.added == before


@pytest.mark.parametrize("end", ["10:00", "09:00"], ids=["empty", "reversed"])
def test_invalid_interval(end, room, fake_rooms, fake_bookings):
    before = fake_bookings.added.copy()

    with pytest.raises(ValueError):
        book_room(room.id, "Анна", at("10:00"), at(end), fake_rooms, fake_bookings)

    assert fake_bookings.added == before


@pytest.mark.parametrize(
    "start, end, overlaps",
    [
        ("09:00", "10:00", False),
        ("11:00", "12:00", False),
        ("10:30", "11:30", True),
        ("09:30", "10:30", True),
        ("10:00", "11:00", True),
        ("09:00", "12:00", True),
        ("10:15", "10:45", True),
        ("10:00", "10:30", True),
        ("10:00", "11:30", True),
        ("09:30", "11:00", True),
        ("10:30", "11:00", True),
        ("09:00", "10:00:01", True),
        ("10:59:59", "12:00", True),
        ("08:00", "09:00", False),
        ("12:00", "13:00", False),
    ],
)
def test_overlap_boundaries(start, end, overlaps, room, fake_rooms, fake_bookings):
    fake_bookings.add(
        Booking(
            room_id=room.id,
            organizer="Анна",
            start_time=at("10:00"),
            end_time=at("11:00"),
        )
    )
    before = fake_bookings.added.copy()
    start, end = at(start), at(end)

    if overlaps:
        with pytest.raises(ValueError):
            book_room(room.id, "Борис", start, end, fake_rooms, fake_bookings)
        assert fake_bookings.added == before
    else:
        booking = book_room(room.id, "Борис", start, end, fake_rooms, fake_bookings)
        assert fake_bookings.added == [*before, booking]
        assert (booking.start_time, booking.end_time) == (start, end)
