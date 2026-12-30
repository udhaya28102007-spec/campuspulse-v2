import sqlite3

def test_sqlite_in_memory_smoke():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE issues (id INTEGER PRIMARY KEY, title TEXT, status TEXT)")
    conn.execute("INSERT INTO issues (title, status) VALUES (?, ?)", ("Broken projector", "open"))
    row = conn.execute("SELECT title, status FROM issues").fetchone()
    assert row == ("Broken projector", "open")
    conn.close()
