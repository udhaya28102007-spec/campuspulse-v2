import os
import sqlite3
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

DB_PATH = Path(os.getenv("DATABASE_PATH", Path(__file__).with_name("campuspulse.db")))
ALLOWED_CATEGORIES = Literal["Infrastructure", "Hostel", "Academics", "IT", "Other"]
ALLOWED_STATUSES = Literal["Open", "In Progress", "Resolved"]

app = FastAPI(title="CampusPulse v2 API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.on_event("startup")
def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'Other',
                status TEXT NOT NULL DEFAULT 'Open'
            )
            """
        )
        conn.commit()


class TicketCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=120)
    description: str = Field(..., min_length=5, max_length=2000)
    category: ALLOWED_CATEGORIES = "Other"


class TicketStatusUpdate(BaseModel):
    status: ALLOWED_STATUSES


@app.get("/")
def serve_ui():
    index_path = Path(__file__).with_name("index.html")
    if index_path.exists():
        return FileResponse(index_path)
    return {"service": "CampusPulse v2", "status": "ok"}


@app.get("/tickets")
def list_tickets(
    status: ALLOWED_STATUSES | None = Query(default=None),
    category: ALLOWED_CATEGORIES | None = Query(default=None),
):
    query = "SELECT id, title, description, category, status FROM tickets WHERE 1=1"
    params: list[str] = []
    if status:
        query += " AND status = ?"
        params.append(status)
    if category:
        query += " AND category = ?"
        params.append(category)
    query += " ORDER BY id DESC"

    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


@app.post("/tickets", status_code=201)
def create_ticket(payload: TicketCreate):
    title = payload.title.strip()
    description = payload.description.strip()
    if not title or not description:
        raise HTTPException(status_code=400, detail="Title and description cannot be blank.")

    try:
        with get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO tickets (title, description, category, status) VALUES (?, ?, ?, 'Open')",
                (title, description, payload.category),
            )
            conn.commit()
            ticket_id = cur.lastrowid
    except sqlite3.Error as exc:
        raise HTTPException(status_code=500, detail="Database error while creating ticket.") from exc

    return {
        "id": ticket_id,
        "title": title,
        "description": description,
        "category": payload.category,
        "status": "Open",
    }


@app.patch("/tickets/{ticket_id}/resolve")
def resolve_ticket(ticket_id: int):
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE tickets SET status = 'Resolved' WHERE id = ?",
            (ticket_id,),
        )
        conn.commit()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found.")
    return {"id": ticket_id, "status": "Resolved"}


@app.delete("/tickets/{ticket_id}")
def delete_ticket(ticket_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
        conn.commit()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found.")
    return {"deleted": ticket_id}
