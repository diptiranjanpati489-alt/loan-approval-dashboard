import sqlite3

conn = sqlite3.connect("database/loan.db")
cursor = conn.cursor()

cursor.execute("UPDATE users SET username='admin@gmail.com' WHERE role='admin'")

conn.commit()
conn.close()
