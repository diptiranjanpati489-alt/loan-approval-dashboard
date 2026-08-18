import sqlite3
from werkzeug.security import generate_password_hash

conn = sqlite3.connect("database/loan.db")
cursor = conn.cursor()

# ======================================================
# 🔹 ADD USERNAME COLUMN (if not exists)
# ======================================================

try:
    cursor.execute("ALTER TABLE applications ADD COLUMN username TEXT")
    print("✅ 'username' column added successfully")
except Exception as e:
    print("⚠️ Column may already exist:", e)

# ======================================================
# 🔹 ADD ACTIVE COLUMN (SAFE)
# ======================================================

try:
    cursor.execute("ALTER TABLE users ADD COLUMN active INTEGER DEFAULT 1")
    print("✅ 'active' column added successfully")
except Exception as e:
    print("⚠️ Active column may already exist:", e)

# ======================================================
# 🔹 RESET ADMIN USER (CLEAN WAY)
# ======================================================

admin_username = "admin@gmail.com"
admin_password = generate_password_hash("admin123")

# 🔥 Delete old admin (if exists)
cursor.execute("DELETE FROM users WHERE username=?", (admin_username,))

# 🔥 Create fresh admin
cursor.execute(
    "INSERT INTO users (username, password, role, active) VALUES (?, ?, ?, ?)",
    (admin_username, admin_password, "admin", 1)
)

print("✅ Admin reset successfully")

# ======================================================

conn.commit()
conn.close()

print("🎉 Database setup complete!")