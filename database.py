import sqlite3
import datetime
import hashlib
import os

class TicketDB:
    def __init__(self):
        self.BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        self.DB_NAME = os.path.join(self.BASE_DIR, "tickets.db")
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.DB_NAME, check_same_thread=False)

    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                password_hash TEXT,
                balance INTEGER DEFAULT 100000
            )""")
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER, event_name TEXT, section TEXT,
                seat_number TEXT, price INTEGER, event_date TEXT,
                event_time TEXT, purchase_date TEXT, ticket_id TEXT UNIQUE,
                owner_name TEXT, user_id INTEGER,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )""")
            conn.commit()

    def create_user(self, username, password):
        if not username or not password:
            return False, "❌ Логин и пароль не могут быть пустыми"
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                               (username, self.hash_password(password)))
                conn.commit()
                return True, "✅ Аккаунт создан!"
        except sqlite3.IntegrityError:
            return False, "❌ Такой логин занят"

    def verify_user(self, username, password):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, username, balance FROM users WHERE username = ? AND password_hash = ?",
                           (username, self.hash_password(password)))
            user = cursor.fetchone()
            return {"id": user[0], "username": user[1], "balance": user[2]} if user else None

    def update_user_balance(self, user_id, new_balance):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE users SET balance = ? WHERE id = ?', (new_balance, user_id))
            conn.commit()

    def save_tickets_batch(self, tickets, user_id, total_price, owner_name="user"):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT balance FROM users WHERE id = ?", (user_id,))
            res = cursor.fetchone()
            if not res or res[0] < total_price: return False

            cursor.execute("UPDATE users SET balance = balance - ? WHERE id = ?", (total_price, user_id))
            for t in tickets:
                cursor.execute("""
                INSERT INTO tickets (event_id, event_name, section, seat_number, price, 
                                   event_date, event_time, purchase_date, ticket_id, owner_name, user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", 
                (t["event_id"], t["event"], t["section"], t["seat_number"], t["price"],
                 t["event_date"].isoformat(), t["event_time"].isoformat(), 
                 t["purchase_date"].isoformat(), t["ticket_id"], owner_name, user_id))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            return False
        finally:
            conn.close()

    def load_tickets(self, user_id=None):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if user_id:
                cursor.execute("SELECT * FROM tickets WHERE user_id = ?", (user_id,))
            else:
                cursor.execute("SELECT * FROM tickets")
            rows = cursor.fetchall()
            
        return [{
            "event_id": r[1], "event": r[2], "section": r[3], "seat_number": r[4],
            "price": r[5], "event_date": datetime.date.fromisoformat(r[6]),
            "event_time": datetime.time.fromisoformat(r[7]),
            "purchase_date": datetime.datetime.fromisoformat(r[8]),
            "ticket_id": r[9], "owner_name": r[10], "user_id": r[11]
        } for r in rows]

    def delete_ticket(self, ticket_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tickets WHERE ticket_id = ?", (ticket_id,))
            conn.commit()