from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
import sqlite3

app = FastAPI(title="CampusPulse")
conn = sqlite3.connect("campuspulse.db", check_same_thread=False)
conn.execute("CREATE TABLE IF NOT EXISTS tickets (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, status TEXT DEFAULT 'Open')")

class TicketIn(BaseModel):
    title: str

@app.get("/")
def home():
    return FileResponse("index.html")

@app.get("/tickets")
def get_tickets():
    rows = conn.execute("SELECT id, title, status FROM tickets ORDER BY id DESC").fetchall()
    return [{"id": r[0], "title": r[1], "status": r[2]} for r in rows]

@app.post("/tickets")
def add_ticket(t: TicketIn):
    cur = conn.execute("INSERT INTO tickets (title) VALUES (?)", (t.title,))
    conn.commit()
    return {"id": cur.lastrowid, "title": t.title, "status": "Open"}

@app.patch("/tickets/{ticket_id}")
def resolve_ticket(ticket_id: int):
    conn.execute("UPDATE tickets SET status = 'Resolved' WHERE id = ?", (ticket_id,))
    conn.commit()
    return {"id": ticket_id, "status": "Resolved"}

@app.delete("/tickets/{ticket_id}")
def delete_ticket(ticket_id: int):
    conn.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
    conn.commit()
    return {"deleted": ticket_id}
