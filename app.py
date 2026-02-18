import streamlit as st
import datetime
import uuid
from events import EVENTS
import database as db_module 

from database import TicketDB

if "db" not in st.session_state:
    st.session_state.db = TicketDB()

db = st.session_state.db

# Конфигурация страницы
st.set_page_config(page_title="Accession Tickets", layout="centered", page_icon="🎫")

# Инициализация страницы
if "page" not in st.session_state: st.session_state.page = "buy"
if "current_user" not in st.session_state: st.session_state.current_user = None
if "temp_seats" not in st.session_state: st.session_state.temp_seats = set()
if "show_scheme" not in st.session_state: st.session_state.show_scheme = False

def get_free_seats(event_id, section, total_count):
    prefix = section[0].upper()
    all_possible = [f"{prefix}{i + 1}" for i in range(total_count)]
    # Вызов метода класса load_tickets
    booked = {t["seat_number"] for t in db.load_tickets() if t["event_id"] == event_id and t["section"] == section}
    return [s for s in all_possible if s not in booked]

# Боковая панель (Вход/регестрация)
with st.sidebar:
    st.header("👤 Аккаунт")
    if st.session_state.current_user is None:
        tab1, tab2 = st.tabs(["Вход", "Регистрация"])
        with tab1:
            l_name = st.text_input("Логин", key="l_n").strip()
            l_pass = st.text_input("Пароль", type="password", key="l_p")
            if st.button("Войти", use_container_width=True, type="primary"):
                u = db.verify_user(l_name, l_pass) 
                if u: 
                    st.session_state.current_user = u
                    st.rerun()
                else: st.error("Неверный логин или пароль")
        with tab2:
            r_name = st.text_input("Придумайте логин", key="r_n").strip()
            r_pass = st.text_input("Придумайте пароль", type="password", key="r_p")
            if st.button("Зарегистрироваться", use_container_width=True):
                s, m = db.create_user(r_name, r_pass) 
                if s: st.success(m)
                else: st.error(m)
    else:
        st.success(f"Вы вошли как: {st.session_state.current_user['username']}")
        if st.button("Выйти из аккаунта", type="secondary", use_container_width=True):
            st.session_state.current_user = None
            st.session_state.page = "buy"
            st.rerun()

st.title("Accession - сайт по покупке билетов")

# Страница после авторизации
if st.session_state.current_user:
    with db.get_connection() as conn: 
        res = conn.execute("SELECT balance FROM users WHERE id=?", (st.session_state.current_user['id'],)).fetchone()
        balance = res[0] if res else 0

    col_h1, col_h2 = st.columns([2, 1])
    with col_h1:
        st.subheader(f"💰 Баланс: {balance:,} ₽".replace(",", " "))
    with col_h2:
        if st.session_state.page == "buy":
            if st.button("🎫 Мои билеты", use_container_width=True):
                st.session_state.page = "tickets"; st.rerun()
        else:
            if st.button("Купить билеты", use_container_width=True):
                st.session_state.page = "buy"; st.rerun()
    st.write("---")

# СТРАНИЦА ПОКУПКИ
if st.session_state.page == "buy":
    dates = sorted({e["date"] for e in EVENTS})
    sel_date = st.date_input("📅 Выберите дату", dates[0])
    
    ev_list = [e for e in EVENTS if e["date"] == sel_date]
    if not ev_list:
        st.warning("На эту дату нет мероприятий.")
    else:
        event = st.selectbox("🎭 Выберите мероприятие", ev_list, format_func=lambda x: x["name"])
        st.header(event["name"])
        st.write(f"📍 {event['venue']} | ⏰ {event['time'].strftime('%H:%M')}")
        st.write(f"📝 {event['description']}")
        st.write("---")
        
        section = st.selectbox("🪑 Выберите секцию зала", list(event["seats"].keys()))
        price = event["price"][section]
        
        btn_label = "❌ Скрыть схему" if st.session_state.show_scheme else "🔍 Выбрать места"
        if st.button(btn_label, use_container_width=True):
            st.session_state.show_scheme = not st.session_state.show_scheme
            st.rerun()

        if st.session_state.show_scheme:
            available_seats = get_free_seats(event["id"], section, event["seats"][section])
            st.write(f"Свободно: **{len(available_seats)}** | Цена: **{price} ₽**")
            
            if st.session_state.get("last_key") != f"{event['id']}_{section}":
                st.session_state.temp_seats = set()
                st.session_state.last_key = f"{event['id']}_{section}"

            st.markdown("<div style='text-align:center; background-color:#262730; color:#ff4b4b; padding:10px; border-radius:10px; font-weight:bold; border: 2px solid #ff4b4b; margin: 20px 0;'> СЦЕНА </div>", unsafe_allow_html=True)
            
            cols_count = 8
            total = event["seats"][section]
            for r in range((total // cols_count) + 1):
                cols = st.columns(cols_count)
                for c in range(cols_count):
                    idx = r * cols_count + c
                    if idx < total:
                        s_id = f"{section[0].upper()}{idx + 1}"
                        is_free = s_id in available_seats
                        is_sel = s_id in st.session_state.temp_seats
                        with cols[c]:
                            if not is_free:
                                st.button("✖", key=f"b{s_id}", disabled=True)
                            else:
                                if st.button(s_id, key=f"b{s_id}", type="primary" if is_sel else "secondary"):
                                    if is_sel: st.session_state.temp_seats.remove(s_id)
                                    else: st.session_state.temp_seats.add(s_id)
                                    st.rerun()

            if st.session_state.temp_seats:
                total_sum = len(st.session_state.temp_seats) * price
                st.info(f"Выбрано мест: {len(st.session_state.temp_seats)} | Итого: **{total_sum} ₽**")
                if st.button("💳 Купить билеты", type="primary", use_container_width=True):
                    if not st.session_state.current_user:
                        st.error("Войдите в аккаунт!")
                    elif balance < total_sum:
                        st.error("Недостаточно средств.")
                    else:
                        new_tix = [{
                            "event_id": event["id"], "event": event["name"], "section": section,
                            "seat_number": s, "price": price, "event_date": event["date"],
                            "event_time": event["time"], "purchase_date": datetime.datetime.now(),
                            "ticket_id": str(uuid.uuid4())
                        } for s in st.session_state.temp_seats]
                        
                        if db.save_tickets_batch(new_tix, st.session_state.current_user['id'], total_sum):
                            st.session_state.temp_seats = set()
                            st.session_state.show_scheme = False
                            st.session_state.page = "tickets"
                            st.rerun()

# СТРАНИЦА МОИ БИЛЕТЫ
elif st.session_state.page == "tickets":
    st.subheader("🎫 Ваши билеты")
    
    user_tickets = db.load_tickets(st.session_state.current_user['id'])
    
    if not user_tickets:
        st.info("У вас пока нет билетов.")
    else:
        for t in user_tickets:
            event_data = next((e for e in EVENTS if e["id"] == t["event_id"]), None)
            venue_name = event_data["venue"] if event_data else "Локация не указана"

            with st.container(border=True):
                c_t1, c_t2 = st.columns([3, 1])
                with c_t1:
                    st.markdown(f"### {t['event']}")
                    st.markdown(f"📍 **{venue_name}**")
                    st.write(f"🏠 {t['section']} | Место: **{t['seat_number']}**")
                    st.caption(f"📅 {t['event_date'].strftime('%d.%m.%Y')} | ⏰ {t['event_time'].strftime('%H:%M')}")
                with c_t2:
                    st.write("###")
                    st.write(f"**{t['price']} ₽**")
                    if st.button("Возврат", key=f"ref_{t['ticket_id']}", use_container_width=True):
                        db.update_user_balance(st.session_state.current_user['id'], balance + t['price'])
                        db.delete_ticket(t['ticket_id'])
                        st.success("Возврат оформлен!")
                        st.rerun()