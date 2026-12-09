"""Streamlit интерфейсі (Presentation Layer). FastAPI-мен HTTP арқылы сөйлеседі."""
import datetime as dt
import os

import pandas as pd
import requests
import streamlit as st

# Docker-де BACKEND_URL=http://backend:8000 болады, жергілікті жұмыста — localhost
BASE_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Инструктаж журналы", page_icon="🦺", layout="wide")


# ------------------------------------------------------------------
# Көмекші функциялар
# ------------------------------------------------------------------
def api(method: str, path: str, **kwargs) -> requests.Response:
    """Серверге сұраныс жібереді. Сервер өшіп тұрса, түсінікті қате көрсетеді."""
    try:
        return requests.request(method, f"{BASE_URL}{path}", timeout=10, **kwargs)
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Серверге қосылу мүмкін емес. FastAPI (uvicorn) іске қосылғанын тексеріңіз.")
        st.stop()


def error_text(resp: requests.Response) -> str:
    """Сервер қатесін оқуға ыңғайлы мәтінге айналдырады."""
    try:
        detail = resp.json().get("detail", resp.text)
    except ValueError:
        return resp.text
    if isinstance(detail, list):  # 422 валидация қателері
        return "; ".join(f"{'.'.join(str(x) for x in e['loc'][1:])}: {e['msg']}" for e in detail)
    return str(detail)


def flash(message: str):
    """Қайта жүктелгеннен кейін көрсетілетін хабарлама."""
    st.session_state["flash"] = message
    st.rerun()


def show_flash():
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))


# ------------------------------------------------------------------
# Кіру беті
# ------------------------------------------------------------------
def show_login():
    st.title("🦺 Инструктаж журналы")
    st.caption("Зертхана меңгерушісінің автоматтандырылған жұмыс орны")
    with st.form("login_form"):
        username = st.text_input("Логин")
        password = st.text_input("Пароль", type="password")
        submitted = st.form_submit_button("Кіру")
    if submitted:
        resp = api("POST", "/auth/login", json={"username": username, "password": password})
        if resp.status_code == 200:
            st.session_state["user"] = resp.json()
            st.rerun()
        else:
            st.error(error_text(resp))
    st.info("Тест аккаунттары: admin / admin123 (меңгеруші), teacher / teacher123 (оқытушы)")


# ------------------------------------------------------------------
# Журнал беті
# ------------------------------------------------------------------
def page_journal(user: dict):
    st.header("📒 Инструктаж журналы")
    show_flash()

    types = api("GET", "/instruction-types").json()
    students = api("GET", "/students").json()
    users = api("GET", "/users").json()
    type_by_name = {t["name"]: t["id"] for t in types}

    tab_list, tab_add, tab_edit = st.tabs(["📋 Журнал", "➕ Жазба қосу", "✏️ Өзгерту / жою"])

    # ---- 1) Тізім, іздеу, сүзгілер ----
    with tab_list:
        c1, c2, c3, c4 = st.columns(4)
        search = c1.text_input("🔍 Студент аты-жөні бойынша іздеу")
        type_name = c2.selectbox("Инструктаж түрі", ["Барлығы"] + list(type_by_name))
        semester = c3.text_input("Семестр (мысалы: 2026-2027 күз)")
        result = c4.selectbox("Нәтиже", ["Барлығы", "Өтті", "Өтпеді"])
        c5, c6 = st.columns(2)
        date_from = c5.date_input("Күннен бастап", value=None)
        date_to = c6.date_input("Күнге дейін", value=None)

        params = {}
        if search:
            params["search"] = search
        if type_name != "Барлығы":
            params["type_id"] = type_by_name[type_name]
        if semester:
            params["semester"] = semester
        if result != "Барлығы":
            params["passed"] = result == "Өтті"
        if date_from:
            params["date_from"] = date_from.isoformat()
        if date_to:
            params["date_to"] = date_to.isoformat()

        rows = api("GET", "/instructions", params=params).json()
        if rows:
            df = pd.DataFrame(rows)[["id", "student_name", "group_name", "type_name", "held_on",
                                     "semester", "passed", "responsible_name", "note"]]
            df["passed"] = df["passed"].map({True: "Өтті", False: "Өтпеді"})
            df.columns = ["№", "Студент", "Топ", "Инструктаж түрі", "Күні", "Семестр",
                          "Нәтиже", "Жауапты", "Ескерту"]
            st.dataframe(df, hide_index=True)
            st.caption(f"Табылған жазба саны: {len(rows)}")
        else:
            st.info("Жазбалар табылмады.")

    # ---- 2) Жаңа жазба қосу (POST) ----
    with tab_add:
        if not students:
            st.warning("Алдымен «Студенттер» бөлімінде студент қосыңыз.")
        else:
            student_map = {f"{s['full_name']} ({s['group_name']})": s["id"] for s in students}
            user_map = {u["full_name"]: u["id"] for u in users}
            names = list(user_map)
            default_idx = names.index(user["full_name"]) if user["full_name"] in names else 0
            with st.form("add_instruction", clear_on_submit=True):
                student_label = st.selectbox("Студент", list(student_map))
                type_label = st.selectbox("Инструктаж түрі", list(type_by_name))
                held_on = st.date_input("Өткен күні", value=dt.date.today(), max_value=dt.date.today())
                responsible = st.selectbox("Жауапты адам", names, index=default_idx)
                passed = st.checkbox("Инструктаждан өтті", value=True)
                note = st.text_area("Ескерту", max_chars=300)
                if st.form_submit_button("Сақтау"):
                    resp = api("POST", "/instructions", json={
                        "student_id": student_map[student_label],
                        "type_id": type_by_name[type_label],
                        "responsible_id": user_map[responsible],
                        "held_on": held_on.isoformat(),
                        "passed": passed,
                        "note": note.strip() or None,
                    })
                    if resp.status_code == 201:
                        flash("✅ Жазба журналға сақталды")
                    else:
                        st.error(error_text(resp))

    # ---- 3) Өзгерту (PATCH) және жою (DELETE) ----
    with tab_edit:
        all_rows = api("GET", "/instructions").json()
        if not all_rows:
            st.info("Өзгертуге жазба жоқ.")
        else:
            label_map = {
                f"№{r['id']} — {r['student_name']} — {r['type_name']} — {r['held_on']}": r
                for r in all_rows
            }
            chosen = label_map[st.selectbox("Жазбаны таңдаңыз", list(label_map))]
            with st.form("edit_instruction"):
                new_passed = st.checkbox("Инструктаждан өтті", value=chosen["passed"])
                new_note = st.text_area("Ескерту", value=chosen["note"] or "", max_chars=300)
                if st.form_submit_button("Өзгерістерді сақтау"):
                    resp = api("PATCH", f"/instructions/{chosen['id']}",
                               json={"passed": new_passed, "note": new_note.strip() or None})
                    if resp.status_code == 200:
                        flash("✅ Жазба жаңартылды")
                    else:
                        st.error(error_text(resp))

            st.divider()
            if user["role"] == "manager":
                confirm = st.checkbox("Жоюды растаймын", key="confirm_delete_instruction")
                if st.button("🗑️ Жазбаны жою", disabled=not confirm):
                    resp = api("DELETE", f"/instructions/{chosen['id']}")
                    if resp.status_code == 200:
                        flash("🗑️ Жазба жойылды")
                    else:
                        st.error(error_text(resp))
            else:
                st.info("Жазбаларды жоюға тек зертхана меңгерушісінің құқығы бар.")


# ------------------------------------------------------------------
# Студенттер беті
# ------------------------------------------------------------------
def page_students(user: dict):
    st.header("🎓 Студенттер")
    show_flash()

    search = st.text_input("🔍 Аты-жөні бойынша іздеу", key="student_search")
    students = api("GET", "/students", params={"search": search} if search else None).json()
    if students:
        df = pd.DataFrame(students)[["id", "full_name", "student_code", "group_name"]]
        df.columns = ["№", "Аты-жөні", "Студенттік код", "Топ"]
        st.dataframe(df, hide_index=True)
    else:
        st.info("Студенттер табылмады.")

    st.subheader("➕ Жаңа студент қосу")
    with st.form("add_student", clear_on_submit=True):
        full_name = st.text_input("Аты-жөні")
        code = st.text_input("Студенттік код")
        group = st.text_input("Топ (мысалы: ИС-21)")
        if st.form_submit_button("Сақтау"):
            resp = api("POST", "/students", json={"full_name": full_name, "student_code": code, "group_name": group})
            if resp.status_code == 201:
                flash("✅ Студент қосылды")
            else:
                st.error(error_text(resp))

    st.subheader("🗑️ Студентті жою")
    if user["role"] != "manager":
        st.info("Студентті жоюға тек зертхана меңгерушісінің құқығы бар.")
    elif students:
        label_map = {f"{s['full_name']} ({s['group_name']})": s["id"] for s in students}
        label = st.selectbox("Студент", list(label_map), key="delete_student_select")
        st.warning("Студент жойылса, оның барлық инструктаж жазбалары да жойылады.")
        confirm = st.checkbox("Жоюды растаймын", key="confirm_delete_student")
        if st.button("Студентті жою", disabled=not confirm):
            resp = api("DELETE", f"/students/{label_map[label]}")
            if resp.status_code == 200:
                flash("🗑️ Студент жойылды")
            else:
                st.error(error_text(resp))


# ------------------------------------------------------------------
# Қолжетімділікті тексеру беті
# ------------------------------------------------------------------
def page_access():
    st.header("🔐 Жабдыққа рұқсатты тексеру")
    st.write("Студент ағымдағы семестрде инструктаждан өткен бе — соны тексереді.")
    students = api("GET", "/students").json()
    if not students:
        st.info("Студенттер жоқ.")
        return
    label_map = {f"{s['full_name']} ({s['group_name']})": s["id"] for s in students}
    label = st.selectbox("Студентті таңдаңыз", list(label_map))
    if st.button("Тексеру"):
        resp = api("GET", f"/students/{label_map[label]}/access")
        if resp.status_code != 200:
            st.error(error_text(resp))
            return
        data = resp.json()
        if data["allowed"]:
            st.success(f"✅ {data['message']} — зертханалық жабдықты пайдалануға болады.")
        else:
            st.error(f"⛔ {data['message']} — жабдыққа қолжетімділік блокталады.")
        c1, c2, c3 = st.columns(3)
        c1.metric("Семестр", data["semester"])
        c2.metric("Соңғы инструктаж", data["last_instruction_date"] or "—")
        c3.metric("Түрі", data["instruction_type"] or "—")


# ------------------------------------------------------------------
# Жоба туралы
# ------------------------------------------------------------------
def page_about():
    st.header("ℹ️ Жоба туралы")
    st.write(
        "Жүйе зертхана меңгерушісіне студенттерді тіркеуге, техника қауіпсіздігі бойынша "
        "инструктаждарды журналға жазуға, оларды іздеуге және студенттің жабдықты пайдалануға "
        "рұқсатын тексеруге мүмкіндік береді."
    )
    st.markdown(
        "**Архитектура (көпқабатты):**\n\n"
        "Пайдаланушы → Streamlit (Presentation) → FastAPI routers және Safety Checker (Business Logic) "
        "→ SQLModel (Data Access) → SQLite (Database)"
    )
    st.markdown(f"API құжаттамасы (Swagger): {BASE_URL}/docs")


# ------------------------------------------------------------------
# Негізгі бағдарлама: Streamlit әр әрекетте файлды жоғарыдан төменге қайта орындайды
# ------------------------------------------------------------------
if "user" not in st.session_state:
    show_login()
    st.stop()

current_user = st.session_state["user"]
st.sidebar.title("🦺 Инструктаж журналы")
st.sidebar.caption("Зертхана меңгерушісінің АЖО")
st.sidebar.write(f"👤 {current_user['full_name']}")
st.sidebar.caption("Рөлі: " + ("меңгеруші" if current_user["role"] == "manager" else "оқытушы"))
page = st.sidebar.radio("Бөлім", ["Журнал", "Студенттер", "Рұқсатты тексеру", "Жоба туралы"])
if st.sidebar.button("Шығу"):
    del st.session_state["user"]
    st.rerun()

if page == "Журнал":
    page_journal(current_user)
elif page == "Студенттер":
    page_students(current_user)
elif page == "Рұқсатты тексеру":
    page_access()
else:
    page_about()
