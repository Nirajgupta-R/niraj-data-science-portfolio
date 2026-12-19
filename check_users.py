
import sqlite3

db = sqlite3.connect("instance/portfolio.db")
db.row_factory = sqlite3.Row

users = db.execute(
    "SELECT id, name, email, role FROM users"
).fetchall()

for user in users:
    print(dict(user))

db.close()
