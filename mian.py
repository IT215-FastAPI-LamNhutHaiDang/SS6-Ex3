from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

app = FastAPI()

class RoomStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    IN_USE = "IN_USE"
    MAINTENANCE = "MAINTENANCE"

class Slot(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    EVENING = "EVENING"

class Room(BaseModel):
    id: Optional[int] = None
    code: str
    name: str
    capacity: int
    status: RoomStatus


class RoomBooking(BaseModel):
    id: Optional[int] = None
    room_id: int
    class_name: str
    student_count: int
    date: str
    slot: Slot

rooms = [
    {"id": 1, "code": "R101", "name": "Room 101", "capacity": 30, "status": "AVAILABLE"},
    {"id": 2, "code": "R102", "name": "Room 102", "capacity": 20, "status": "AVAILABLE"},
    {"id": 3, "code": "R103", "name": "Room 103", "capacity": 40, "status": "MAINTENANCE"}
]

room_bookings = [
    {
        "id": 1,
        "room_id": 1,
        "class_name": "Python Basic",
        "student_count": 25,
        "date": "2026-07-01",
        "slot": "MORNING"
    }
]

def get_room(room_id: int):
    return next((r for r in rooms if r["id"] == room_id), None)


def is_room_booked(room_id: int, date: str, slot: str):
    return any(
        b["room_id"] == room_id and b["date"] == date and b["slot"] == slot
        for b in room_bookings
    )

@app.post("/rooms")
def create_room(room: Room):
    # code unique
    for r in rooms:
        if r["code"] == room.code:
            raise HTTPException(status_code=400, detail="Room code already exists")

    if not room.name.strip():
        raise HTTPException(status_code=400, detail="Name cannot be empty")

    if room.capacity <= 0:
        raise HTTPException(status_code=400, detail="Capacity must be > 0")

    new_id = max(r["id"] for r in rooms) + 1 if rooms else 1

    new_room = room.model_dump()
    new_room["id"] = new_id

    rooms.append(new_room)
    return new_room


@app.get("/rooms")
def get_rooms(
    keyword: Optional[str] = None,
    status: Optional[RoomStatus] = None,
    min_capacity: Optional[int] = None
):
    result = rooms

    if keyword:
        result = [
            r for r in result
            if keyword.lower() in r["code"].lower()
            or keyword.lower() in r["name"].lower()
        ]

    if status:
        result = [r for r in result if r["status"] == status]

    if min_capacity is not None:
        result = [r for r in result if r["capacity"] >= min_capacity]

    return result


@app.get("/rooms/{room_id}")
def get_room_detail(room_id: int):
    room = get_room(room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return room


@app.put("/rooms/{room_id}")
def update_room(room_id: int, room: Room):
    existing = get_room(room_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Room not found")

    for r in rooms:
        if r["code"] == room.code and r["id"] != room_id:
            raise HTTPException(status_code=400, detail="Room code already exists")

    existing.update(room.model_dump())
    return existing


@app.delete("/rooms/{room_id}")
def delete_room(room_id: int):
    global rooms
    room = get_room(room_id)

    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    rooms = [r for r in rooms if r["id"] != room_id]
    return {"message": "Deleted successfully"}

@app.post("/room-bookings")
def create_booking(booking: RoomBooking):
    room = get_room(booking.room_id)

    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    if room["status"] != "AVAILABLE":
        raise HTTPException(status_code=400, detail="Room is not available")

    if booking.student_count <= 0:
        raise HTTPException(status_code=400, detail="Invalid student count")

    if booking.student_count > room["capacity"]:
        raise HTTPException(status_code=400, detail="Exceeds room capacity")

    if is_room_booked(booking.room_id, booking.date, booking.slot):
        raise HTTPException(status_code=400, detail="Room already booked for this slot")

    new_id = max([b["id"] for b in room_bookings], default=0) + 1

    new_booking = booking.model_dump()
    new_booking["id"] = new_id

    room_bookings.append(new_booking)
    return new_booking


@app.get("/room-bookings")
def get_bookings():
    return room_bookings