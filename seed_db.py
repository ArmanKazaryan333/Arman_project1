import sqlite3
import uuid
import random
import datetime
from events import EVENTS
from database import init_db 

def seed_fake_tickets():
    # Создаем базу и таблицы, если их нет
    init_db()

    conn = sqlite3.connect("tickets.db")
    cursor = conn.cursor()

    for event in EVENTS:
        for section, count in event["seats"].items():
            # Заполнение 30% мест ботами
            num_fake = int(count * 0.3)
            prefix = section[0].upper()

            # Генерируем список всех мест в секции
            seats = [f"{prefix}{i + 1}" for i in range(count)]
            random.shuffle(seats)

            for seat_number in seats[:num_fake]:
                ticket_id = f"fake_{uuid.uuid4()}"

                try:
                    cursor.execute("""
                    INSERT INTO tickets (
                        event_id, event_name, section, seat_number,
                        price, event_date, event_time, purchase_date, ticket_id, owner_name, user_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        event["id"],
                        event["name"],
                        section,
                        seat_number,
                        event["price"][section],
                        event["date"].isoformat(),
                        event["time"].isoformat(),
                        datetime.datetime.now().isoformat(),
                        ticket_id,
                        "bot",
                        None  
                    ))
                except sqlite3.IntegrityError:
                    
                    continue

    conn.commit()
    conn.close()
    print("База наполнена фейковыми билетами 🤖")

if __name__ == "__main__":
    seed_fake_tickets()