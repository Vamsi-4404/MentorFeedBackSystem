import sqlite3

conn = sqlite3.connect("database.db")
cur = conn.cursor()

# Add 'comment' column if it doesn't exist already
cur.execute("PRAGMA table_info(feedback)")
columns = [col[1] for col in cur.fetchall()]

if "comment" not in columns:
    cur.execute("ALTER TABLE feedback ADD COLUMN comment TEXT")
    conn.commit()
    print("✅ 'comment' column added to feedback table.")
else:
    print("ℹ️ 'comment' column already exists.")

conn.close()
