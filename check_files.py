from src.database.database import connect_database

conn = connect_database()
cursor = conn.cursor()

cursor.execute("SELECT * FROM monitored_files")

rows = cursor.fetchall()

print(rows)

conn.close()