from src.database.database import connect_database

conn = connect_database()
cursor = conn.cursor()

cursor.execute("SELECT * FROM scan_logs")

rows = cursor.fetchall()

print(f"Total Logs: {len(rows)}\n")

for row in rows:
    print(row)

conn.close()