import streamlit as st
import sqlite3
import pandas as pd
import re
import io
from datetime import date, datetime
from PIL import Image

DB_PATH = "uchitelski_dnevnik.db"

st.set_page_config(
    page_title="GITI • Учителски дневник",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');
:root { --ink:#172033; --muted:#758097; --line:#e9edf4; --blue:#536dfe; --bg:#f5f7fb; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:var(--bg); color:var(--ink); }
[data-testid="stSidebar"] {
    background:linear-gradient(180deg,#151c2d 0%,#202c48 100%);
    border-right:1px solid #303d5c;
    min-width:330px !important;
    width:330px !important;
}
[data-testid="stSidebar"] > div { width:330px !important; }
[data-testid="stSidebar"] * { color:#edf1ff !important; }
[data-testid="stSidebar"] .stRadio label {
    padding:12px 12px; border-radius:12px; font-size:16px !important;
    font-weight:600; min-height:46px;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 {
    font-size:27px !important; font-weight:800 !important; letter-spacing:-.7px;
}
[data-testid="stSidebar"] .stRadio [role="radiogroup"] { gap:8px; }
[data-testid="stSidebar"] .stRadio label:hover { background:#ffffff14; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#aeb8d0 !important; }
.block-container { padding:2.4rem 3rem 3.5rem 3rem; max-width:1600px; }
h1,h2,h3 { font-family:'Manrope',sans-serif !important; letter-spacing:-.03em; }
h1 { font-weight:800 !important; }
.hero { background:linear-gradient(120deg,#202b49,#536dfe); padding:32px 34px; border-radius:24px; color:white; margin-bottom:26px; box-shadow:0 14px 34px #26375a25; }
.hero h1 { color:white; margin:0 0 6px 0; font-size:30px; }
.hero p { color:#d5def7; margin:0; }
.metric-card { background:white; border:1px solid var(--line); padding:18px 20px; border-radius:17px; box-shadow:0 4px 16px #18284a08; min-height:110px; }
.metric-label { color:#7b8498; font-size:13px; font-weight:600; }
.metric-value { color:#182238; font-size:29px; font-weight:800; margin-top:6px; }
.metric-note { color:#98a1b2; font-size:12px; margin-top:2px; }
.panel { background:white; border:1px solid var(--line); padding:20px; border-radius:18px; }
.small-muted { color:#7d879a; font-size:13px; }
.pill { display:inline-block; padding:4px 9px; border-radius:99px; background:#eef1ff; color:#4e62db; font-size:12px; font-weight:700; }
div[data-testid="stForm"] { background:white; border:1px solid var(--line); padding:18px; border-radius:16px; }
.stButton button[kind="primary"], .stFormSubmitButton button { border-radius:10px; background:#536dfe; border:0; font-weight:700; }
.stButton button { border-radius:10px; }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
hr { border-color:var(--line); }

/* Бели полета със син текст — важи за всички форми */
.stApp input,
.stApp textarea,
.stApp [data-baseweb="select"] > div,
.stApp [data-testid="stDateInput"] input,
.stApp [data-testid="stNumberInput"] input {
    background: #ffffff !important;
    color: #1762c4 !important;
    -webkit-text-fill-color: #1762c4 !important;
    border: 1.5px solid #9bbce8 !important;
    border-radius: 10px !important;
    opacity: 1 !important;
}
.stApp [data-baseweb="select"] *,
.stApp [role="option"],
.stApp [role="listbox"] *,
.stApp input,
.stApp textarea {
    color: #1762c4 !important;
    -webkit-text-fill-color: #1762c4 !important;
    opacity: 1 !important;
}
.stApp input::placeholder,
.stApp textarea::placeholder {
    color: #6f91bd !important;
    -webkit-text-fill-color: #6f91bd !important;
    opacity: 1 !important;
}
.stApp [data-testid="stFileUploader"] section {
    background: #ffffff !important;
    border: 2px dashed #8db4e8 !important;
    border-radius: 12px !important;
}
.stApp [data-testid="stFileUploader"] section *,
.stApp [data-testid="stFileUploader"] small,
.stApp [data-testid="stFileUploader"] span,
.stApp [data-testid="stFileUploader"] p {
    color: #1762c4 !important;
    opacity: 1 !important;
}
.stApp [data-testid="stFileUploader"] button {
    background: #eaf2ff !important;
    color: #1762c4 !important;
    border: 1px solid #9bbce8 !important;
}
.stApp [data-testid="stFileUploader"] button * {
    color: #1762c4 !important;
}
.stApp [data-testid="stChatInput"] textarea {
    background: #ffffff !important;
    color: #1762c4 !important;
    -webkit-text-fill-color: #1762c4 !important;
    border: 2px solid #8db4e8 !important;
}
.stApp [data-testid="stChatInput"] textarea::placeholder {
    color: #6f91bd !important;
    -webkit-text-fill-color: #6f91bd !important;
}
.stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stWidgetLabel"] p,
.stApp label {
    color: #263653 !important;
    opacity: 1 !important;
}

</style>

<style>
/* GITI: по-висок контраст и по-големи контроли */
.stApp, [data-testid="stAppViewContainer"] {
    background: #f3f6fc !important;
    color: #172033 !important;
}
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stCaptionContainer"],
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
label, legend {
    color: #26334b !important;
    opacity: 1 !important;
    font-weight: 600 !important;
}
[data-testid="stExpander"] {
    background: #ffffff !important;
    border: 2px solid #d8e0ef !important;
    border-radius: 16px !important;
    overflow: hidden !important;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary span,
[data-testid="stExpander"] summary p {
    color: #ffffff !important;
    background: #263653 !important;
    font-size: 16px !important;
    font-weight: 800 !important;
}
[data-testid="stExpander"] summary {
    padding: 16px 18px !important;
}
[data-testid="stExpander"] [data-testid="stExpanderDetails"] {
    background: #ffffff !important;
    padding: 22px !important;
}
.stButton > button,
.stFormSubmitButton > button {
    background: #263653 !important;
    color: #ffffff !important;
    border: 1px solid #263653 !important;
    border-radius: 12px !important;
    font-size: 15px !important;
    font-weight: 800 !important;
    min-height: 52px !important;
    padding: 12px 16px !important;
    opacity: 1 !important;
}
.stButton > button p,
.stFormSubmitButton > button p,
.stButton > button span,
.stFormSubmitButton > button span {
    color: #ffffff !important;
    opacity: 1 !important;
}
.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: #405b91 !important;
    border-color: #405b91 !important;
}
[data-testid="stFileUploader"] section {
    background: #eef3ff !important;
    border: 2px dashed #647fbd !important;
    border-radius: 14px !important;
    padding: 18px !important;
}
[data-testid="stFileUploader"] section *,
[data-testid="stFileUploader"] small,
[data-testid="stFileUploader"] span,
[data-testid="stFileUploader"] p {
    color: #263653 !important;
    opacity: 1 !important;
    font-weight: 600 !important;
}
[data-testid="stFileUploader"] button {
    background: #536dfe !important;
    color: #ffffff !important;
    border: 0 !important;
    min-height: 44px !important;
    font-weight: 800 !important;
}
[data-testid="stFileUploader"] button * {
    color: #ffffff !important;
}
[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
[data-testid="stDateInput"] input,
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    background: #ffffff !important;
    color: #172033 !important;
    border: 1.5px solid #cbd5e5 !important;
    border-radius: 10px !important;
    font-size: 16px !important;
    min-height: 48px !important;
}
[data-testid="stSelectbox"] *,
[data-testid="stDateInput"] *,
[data-testid="stTextInput"] *,
[data-testid="stTextArea"] * {
    opacity: 1 !important;
}
[data-testid="stChatInput"] textarea {
    background: #ffffff !important;
    color: #172033 !important;
    border: 2px solid #9aabd0 !important;
    border-radius: 14px !important;
    font-size: 17px !important;
    min-height: 58px !important;
}
[data-testid="stChatInput"] textarea::placeholder {
    color: #65728a !important;
    opacity: 1 !important;
}
[data-testid="stChatInput"] button {
    background: #536dfe !important;
    color: #ffffff !important;
}
[data-testid="stAlert"] p {
    color: #26334b !important;
    font-weight: 600 !important;
}
.metric-card, .panel {
    color: #172033 !important;
}

/* Поправка: информационните съобщения да са с бял фон и четлив син текст */
[data-testid="stAlert"],
[data-testid="stAlert"] > div,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] {
    background: #ffffff !important;
    color: #1762c4 !important;
    border: 1px solid #c9dcf5 !important;
    border-radius: 12px !important;
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div {
    color: #1762c4 !important;
    opacity: 1 !important;
}
/* Запазваме белия текст в сините заглавни банери */
.hero p,
.hero [data-testid="stMarkdownContainer"] p {
    color: #eaf0ff !important;
    opacity: 1 !important;
}
/* Текстът в помощните/празните състояния да е четлив */
[data-testid="stAlert"] svg {
    color: #1762c4 !important;
    fill: #1762c4 !important;
}


/* Информационните съобщения: само ЕДНА външна рамка */
[data-testid="stAlert"] {
    background: #ffffff !important;
    border: 1.5px solid #c9dcf5 !important;
    border-radius: 12px !important;
    box-shadow: none !important;
    outline: none !important;
    padding: 10px 14px !important;
}
[data-testid="stAlert"] > div,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"],
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] > div {
    background: transparent !important;
    border: 0 !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    outline: none !important;
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div {
    color: #1762c4 !important;
    opacity: 1 !important;
}

</style>

""", unsafe_allow_html=True)

# ---------- Database ----------
def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS students(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, class_name TEXT DEFAULT '9.Б',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS subjects(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE,
            min_grades INTEGER NOT NULL DEFAULT 2)""")
        c.execute("""CREATE TABLE IF NOT EXISTS grades(
            id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER NOT NULL,
            subject_id INTEGER NOT NULL, grade REAL NOT NULL, grade_date TEXT NOT NULL,
            note TEXT DEFAULT '', FOREIGN KEY(student_id) REFERENCES students(id),
            FOREIGN KEY(subject_id) REFERENCES subjects(id))""")
        c.execute("""CREATE TABLE IF NOT EXISTS lessons(
            id INTEGER PRIMARY KEY AUTOINCREMENT, subject_id INTEGER NOT NULL,
            lesson_date TEXT NOT NULL, topic TEXT NOT NULL, homework TEXT DEFAULT '',
            FOREIGN KEY(subject_id) REFERENCES subjects(id))""")
        # Миграция от предишната версия: премести предварително заредените ученици в 9.Б.
        c.execute("UPDATE students SET class_name='9.Б' WHERE class_name IN ('5.А', '9.А')")
        count = c.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if count == 0:
            names = [
                "Александър Петров","Мария Иванова","Георги Димитров","Виктория Георгиева",
                "Никола Стоянов","Елена Николова","Даниел Христов","София Тодорова",
                "Мартин Колев","Анна Василева","Иван Илиев","Габриела Ангелова",
                "Борислав Дончев","Рая Петрова","Калоян Маринов","Михаела Павлова",
                "Теодор Костов","Ива Димова","Кристиан Андреев","Надежда Христова",
                "Самуил Василев","Йоана Николова","Петър Тодоров","Александра Стоянова",
                "Димитър Киров","Николета Иванова","Стефан Георгиев"
            ]
            c.executemany("INSERT INTO students(name,class_name) VALUES(?, '9.Б')", [(n,) for n in names])
        if c.execute("SELECT COUNT(*) FROM subjects").fetchone()[0] == 0:
            c.executemany("INSERT INTO subjects(name,min_grades) VALUES(?,?)", [
                ("Български език и литература", 2), ("Математика", 2),
                ("Английски език", 2), ("История и цивилизации", 2),
                ("География и икономика", 2), ("Човекът и природата", 2),
                ("Информационни технологии", 2), ("Изобразително изкуство", 1),
                ("Музика", 1), ("Физическо възпитание", 1)
            ])
init_db()

def read_df(query, params=()):
    with db() as c:
        return pd.read_sql_query(query, c, params=params)

def students():
    return read_df("SELECT * FROM students ORDER BY name")

def subjects():
    return read_df("SELECT * FROM subjects ORDER BY name")

def grade_data():
    return read_df("""SELECT g.id, s.id student_id, s.name student, s.class_name,
        sub.id subject_id, sub.name subject, g.grade, g.grade_date, g.note
        FROM grades g JOIN students s ON s.id=g.student_id
        JOIN subjects sub ON sub.id=g.subject_id ORDER BY g.grade_date DESC, g.id DESC""")

def averages_by_student_subject():
    return read_df("""SELECT s.id student_id, s.name student, sub.id subject_id,
        sub.name subject, ROUND(AVG(g.grade),2) average, COUNT(g.id) grade_count
        FROM students s CROSS JOIN subjects sub
        LEFT JOIN grades g ON g.student_id=s.id AND g.subject_id=sub.id
        GROUP BY s.id, sub.id""")

def student_summary():
    d = grade_data()
    st_df = students()
    if d.empty:
        st_df["average"] = None
        st_df["grade_count"] = 0
        return st_df
    agg = d.groupby(["student_id","student"], as_index=False).agg(
        average=("grade","mean"), grade_count=("grade","count"))
    out = st_df.merge(agg[["student_id","average","grade_count"]], left_on="id", right_on="student_id", how="left")
    out["average"] = out["average"].round(2)
    out["grade_count"] = out["grade_count"].fillna(0).astype(int)
    return out

def add_grade(student_id, subject_id, grade, grade_date, note=""):
    with db() as c:
        c.execute("INSERT INTO grades(student_id,subject_id,grade,grade_date,note) VALUES(?,?,?,?,?)",
                  (int(student_id), int(subject_id), float(grade), str(grade_date), note))

def metric(label, value, note=""):
    st.markdown(f"""<div class="metric-card"><div class="metric-label">{label}</div>
    <div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>""", unsafe_allow_html=True)

def header(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def avg_text(value):
    return "—" if pd.isna(value) else f"{float(value):.2f}"

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## 📚 GITI дневник")
    st.caption("ТВОЯТА УЧИТЕЛСКА СТАЯ")
    page = st.radio("НАВИГАЦИЯ", [
        "🏠 Начало", "👩‍🎓 Ученици", "📝 Оценки", "📖 Предмети и уроци",
        "🏆 Класация", "📊 Статистика", "🤖 GITI асистент"
    ], label_visibility="visible")
    st.markdown("---")
    st.caption("Локално приложение • Данните се пазят в SQLite")
    st.caption("Клас: 9.Б • 27 ученици")

students_df = students()
subjects_df = subjects()
grades_df = grade_data()
summary_df = student_summary()
subject_avgs = averages_by_student_subject()

# ---------- Home ----------
if page == "🏠 Начало":
    header("Здравейте! 👋", "Вашият дигитален дневник — оценки, напредък и организация на едно място.")
    c1,c2,c3,c4 = st.columns(4)
    with c1: metric("УЧЕНИЦИ", len(students_df), "В активния клас")
    with c2: metric("ПРЕДМЕТИ", len(subjects_df), "В учебната програма")
    with c3: metric("ВЪВЕДЕНИ ОЦЕНКИ", len(grades_df), "Общо записани")
    with c4:
        overall = grades_df.grade.mean() if not grades_df.empty else None
        metric("СРЕДЕН УСПЕХ", avg_text(overall), "За всички въведени оценки")
    st.write("")
    left,right = st.columns([1.25,1])
    with left:
        st.subheader("Последно въведени оценки")
        if grades_df.empty:
            st.info("Все още няма оценки. Добавете първата от страницата „Оценки“.")
        else:
            recent = grades_df.head(7)[["student","subject","grade","grade_date"]].copy()
            recent.columns = ["Ученик","Предмет","Оценка","Дата"]
            st.dataframe(recent, use_container_width=True, hide_index=True)
    with right:
        st.subheader("Лидери в класа")
        ranked = summary_df.dropna(subset=["average"]).sort_values(["average","grade_count"], ascending=[False,False]).head(5)
        if ranked.empty:
            st.info("Класацията ще се появи след въвеждане на оценки.")
        else:
            for i, row in enumerate(ranked.itertuples(), 1):
                st.markdown(f"**{['🥇','🥈','🥉','4.','5.'][i-1]} {row.name}**")
                st.progress(min(max(float(row.average)/6,0),1), text=f"Среден успех: {row.average:.2f} • {row.grade_count} оценки")
    st.markdown("---")
    st.subheader("Бързи действия")
    q1,q2,q3 = st.columns(3)
    with q1:
        if st.button("➕ Добави оценка", use_container_width=True):
            st.session_state["quick_grade"] = True
            st.rerun()
    with q2:
        if st.button("🏆 Виж класацията", use_container_width=True):
            st.session_state["go_ranking"] = True
            st.rerun()
    with q3:
        if st.button("🤖 Попитай GITI", use_container_width=True):
            st.session_state["go_giti"] = True
            st.rerun()

# ---------- Students ----------
elif page == "👩‍🎓 Ученици":
    header("Ученици", "Управлявайте списъка на класа и следете индивидуалния напредък.")
    a,b = st.columns([1,1.5])
    with a:
        st.subheader("Добави ученик")
        with st.form("add_student", clear_on_submit=True):
            name = st.text_input("Име и фамилия")
            class_name = st.text_input("Клас", value="9.Б")
            submitted = st.form_submit_button("Добави ученик", type="primary")
            if submitted:
                if name.strip():
                    try:
                        with db() as c: c.execute("INSERT INTO students(name,class_name) VALUES(?,?)",(name.strip(),class_name.strip() or "9.Б"))
                        st.success("Ученикът е добавен.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Неуспешно добавяне.")
                else: st.warning("Въведете име.")
    with b:
        st.subheader(f"Списък на учениците · {len(students_df)}")
        search = st.text_input("🔎 Търси ученик", placeholder="Започнете да пишете име...")
        view = students_df.copy()
        if search: view = view[view.name.str.contains(search, case=False, na=False)]
        view = view.merge(summary_df[["id","average","grade_count"]], on="id", how="left")
        view["Среден успех"] = view.average.apply(avg_text)
        view["Брой оценки"] = view.grade_count.fillna(0).astype(int)
        st.dataframe(view[["name","class_name","Среден успех","Брой оценки"]].rename(
            columns={"name":"Ученик","class_name":"Клас"}), use_container_width=True, hide_index=True)
    with st.expander("Редактирай или премахни ученик"):
        if not students_df.empty:
            sid = st.selectbox("Избери ученик", students_df.id, format_func=lambda x: students_df.loc[students_df.id==x,"name"].iloc[0])
            selected = students_df[students_df.id==sid].iloc[0]
            new_name = st.text_input("Име", value=selected["name"], key="edit_student_name")
            new_class = st.text_input("Клас", value=selected["class_name"], key="edit_student_class")
            e1,e2 = st.columns(2)
            with e1:
                if st.button("Запази промените"):
                    with db() as c: c.execute("UPDATE students SET name=?,class_name=? WHERE id=?",(new_name.strip(),new_class.strip(),int(sid)))
                    st.success("Промените са запазени."); st.rerun()
            with e2:
                if st.button("Изтрий ученика", type="secondary"):
                    with db() as c:
                        c.execute("DELETE FROM grades WHERE student_id=?",(int(sid),))
                        c.execute("DELETE FROM students WHERE id=?",(int(sid),))
                    st.warning("Ученикът и неговите оценки са изтрити."); st.rerun()

# ---------- Grades ----------
elif page == "📝 Оценки":
    header("Оценки", "Въвеждайте оценки и виждайте средния успех по предмет веднага.")
    if students_df.empty or subjects_df.empty:
        st.warning("Добавете поне един ученик и един предмет.")
    else:
        with st.form("add_grade_form", clear_on_submit=True):
            st.subheader("Нова оценка")
            x1,x2,x3 = st.columns(3)
            with x1:
                sid = st.selectbox("Ученик", students_df.id, format_func=lambda x: students_df.loc[students_df.id==x,"name"].iloc[0])
            with x2:
                subid = st.selectbox("Предмет", subjects_df.id, format_func=lambda x: subjects_df.loc[subjects_df.id==x,"name"].iloc[0])
            with x3:
                grade = st.selectbox("Оценка", [2,3,4,5,6], index=3)
            x4,x5 = st.columns(2)
            with x4: gdate = st.date_input("Дата", value=date.today())
            with x5: note = st.text_input("Бележка (по желание)", placeholder="Контролно, устен отговор...")
            save = st.form_submit_button("💾 Запиши оценката", type="primary")
            if save:
                add_grade(sid,subid,grade,gdate,note.strip())
                st.success("Оценката е записана.")
                st.rerun()
        st.markdown("---")
        st.subheader("Среден успех по предмет")
        chosen_student = st.selectbox("Избери ученик за справка", students_df.id,
            format_func=lambda x: students_df.loc[students_df.id==x,"name"].iloc[0], key="grade_student_filter")
        per = subject_avgs[subject_avgs.student_id==chosen_student].copy()
        per = per.merge(subjects_df[["id","min_grades"]], left_on="subject_id", right_on="id", how="left")
        cols = st.columns(3)
        for i,row in enumerate(per.itertuples()):
            with cols[i%3]:
                avg = "—" if pd.isna(row.average) else f"{row.average:.2f}"
                st.markdown(f'<div class="metric-card"><div class="metric-label">{row.subject}</div><div class="metric-value">{avg}</div><div class="metric-note">{row.grade_count} от минимум {row.min_grades} оценки</div></div>', unsafe_allow_html=True)
        st.write("")
        st.subheader("Всички оценки")
        if grades_df.empty: st.info("Няма въведени оценки.")
        else:
            filter_subject = st.selectbox("Филтър по предмет", ["Всички"]+subjects_df.name.tolist())
            filter_student = st.selectbox("Филтър по ученик", ["Всички"]+students_df.name.tolist())
            filtered = grades_df.copy()
            if filter_subject!="Всички": filtered=filtered[filtered.subject==filter_subject]
            if filter_student!="Всички": filtered=filtered[filtered.student==filter_student]
            st.dataframe(filtered[["student","subject","grade","grade_date","note"]].rename(columns={
                "student":"Ученик","subject":"Предмет","grade":"Оценка","grade_date":"Дата","note":"Бележка"
            }), use_container_width=True, hide_index=True)
            with st.expander("Изтриване на грешно въведена оценка"):
                gid = st.selectbox("Избери запис (ID · ученик · предмет · оценка)", filtered.id.tolist(),
                    format_func=lambda x: (lambda r:f"#{r.id} · {r.student} · {r.subject} · {r.grade}")(filtered[filtered.id==x].iloc[0]))
                if st.button("Изтрий избраната оценка"):
                    with db() as c: c.execute("DELETE FROM grades WHERE id=?",(int(gid),))
                    st.success("Оценката е изтрита."); st.rerun()

# ---------- Subjects and lessons ----------
elif page == "📖 Предмети и уроци":
    header("Предмети и уроци", "Настройте минималния брой оценки и водете дневник на преподадения материал.")
    left,right = st.columns([1,1.3])
    with left:
        st.subheader("Добави предмет")
        with st.form("add_subject", clear_on_submit=True):
            sname=st.text_input("Име на предмет")
            min_count=st.number_input("Минимален брой оценки за срока", min_value=1,max_value=20,value=2)
            if st.form_submit_button("Добави предмет", type="primary"):
                if sname.strip():
                    try:
                        with db() as c: c.execute("INSERT INTO subjects(name,min_grades) VALUES(?,?)",(sname.strip(),int(min_count)))
                        st.success("Предметът е добавен."); st.rerun()
                    except sqlite3.IntegrityError: st.error("Този предмет вече съществува.")
        st.subheader("Предмети и минимални оценки")
        for r in subjects_df.itertuples():
            st.markdown(f"**{r.name}** <span class='pill'>минимум {r.min_grades}</span>", unsafe_allow_html=True)
        with st.expander("Промени минимум или изтрий предмет"):
            if not subjects_df.empty:
                subid=st.selectbox("Предмет",subjects_df.id,format_func=lambda x:subjects_df.loc[subjects_df.id==x,"name"].iloc[0],key="subject_edit")
                min_new=st.number_input("Нов минимален брой",1,20,int(subjects_df.loc[subjects_df.id==subid,"min_grades"].iloc[0]))
                if st.button("Запази минимума"):
                    with db() as c:c.execute("UPDATE subjects SET min_grades=? WHERE id=?",(int(min_new),int(subid)))
                    st.rerun()
                if st.button("Изтрий предмета"):
                    with db() as c:
                        c.execute("DELETE FROM grades WHERE subject_id=?",(int(subid),))
                        c.execute("DELETE FROM lessons WHERE subject_id=?",(int(subid),))
                        c.execute("DELETE FROM subjects WHERE id=?",(int(subid),))
                    st.warning("Предметът и свързаните записи са изтрити.");st.rerun()
    with right:
        st.subheader("Добави проведен урок")
        if not subjects_df.empty:
            with st.form("add_lesson",clear_on_submit=True):
                lesson_sub=st.selectbox("Предмет",subjects_df.id,format_func=lambda x:subjects_df.loc[subjects_df.id==x,"name"].iloc[0])
                lesson_date=st.date_input("Дата на урока",value=date.today(),key="lesson_date")
                topic=st.text_input("Тема на урока")
                homework=st.text_area("Домашна работа")
                if st.form_submit_button("Запиши урок",type="primary"):
                    if topic.strip():
                        with db() as c:c.execute("INSERT INTO lessons(subject_id,lesson_date,topic,homework) VALUES(?,?,?,?)",(int(lesson_sub),str(lesson_date),topic.strip(),homework.strip()))
                        st.success("Урокът е записан.");st.rerun()
                    else:st.warning("Въведете тема.")
        st.subheader("Последни уроци")
        lesson_df=read_df("SELECT l.id,sub.name subject,l.lesson_date,l.topic,l.homework FROM lessons l JOIN subjects sub ON sub.id=l.subject_id ORDER BY l.lesson_date DESC,l.id DESC")
        if lesson_df.empty:st.info("Все още няма записани уроци.")
        else:st.dataframe(lesson_df[["subject","lesson_date","topic","homework"]].rename(columns={"subject":"Предмет","lesson_date":"Дата","topic":"Тема","homework":"Домашна работа"}),use_container_width=True,hide_index=True)

# ---------- Ranking ----------
elif page == "🏆 Класация":
    header("Класация на класа", "Подреждане по среден успех от всички въведени оценки.")
    ranked=summary_df.dropna(subset=["average"]).sort_values(["average","grade_count"],ascending=[False,False]).reset_index(drop=True)
    if ranked.empty: st.info("Класацията ще се попълни автоматично, когато въведете оценки.")
    else:
        top=ranked.iloc[0]
        st.markdown(f'<div class="panel"><div class="small-muted">🥇 ПЪРВО МЯСТО В КЛАСА</div><h2>{top["name"]}</h2><div class="metric-value">{top["average"]:.2f} / 6.00</div><div class="small-muted">{int(top["grade_count"])} въведени оценки</div></div>',unsafe_allow_html=True)
        st.write("")
        table=ranked.copy()
        table.insert(0,"Място",range(1,len(table)+1))
        table["Среден успех"]=table.average.round(2)
        table["Оценки"]=table.grade_count
        st.dataframe(table[["Място","name","Среден успех","Оценки"]].rename(columns={"name":"Ученик"}),use_container_width=True,hide_index=True)
    st.caption("Учениците без нито една оценка не участват в класацията. При равен среден успех предимство има ученикът с повече оценки.")

# ---------- Statistics ----------
elif page == "📊 Статистика":
    header("Статистика", "Анализ на успеха по ученици и предмети.")
    if grades_df.empty:
        st.info("Добавете оценки, за да се появят статистиките.")
    else:
        a,b,c=st.columns(3)
        with a:metric("ОБЩ СРЕДЕН УСПЕХ",f"{grades_df.grade.mean():.2f}","От всички оценки")
        with b:metric("НАЙ-ВИСОКА ОЦЕНКА",f"{grades_df.grade.max():.0f}","Максимална записана оценка")
        with c:metric("НАЙ-НИСКА ОЦЕНКА",f"{grades_df.grade.min():.0f}","Минимална записана оценка")
        st.write("")
        l,r=st.columns(2)
        with l:
            st.subheader("Среден успех по предмет")
            bysub=grades_df.groupby("subject",as_index=False).grade.mean().sort_values("grade",ascending=False)
            bysub["grade"]=bysub.grade.round(2)
            st.bar_chart(bysub.set_index("subject"))
            st.dataframe(bysub.rename(columns={"subject":"Предмет","grade":"Среден успех"}),hide_index=True,use_container_width=True)
        with r:
            st.subheader("Разпределение на оценките")
            dist=grades_df.grade.value_counts().reindex([2,3,4,5,6],fill_value=0).rename_axis("Оценка").reset_index(name="Брой")
            st.bar_chart(dist.set_index("Оценка"))
            st.dataframe(dist,hide_index=True,use_container_width=True)
        st.subheader("Кой има нужда от още оценки?")
        missing=[]
        for row in subject_avgs.itertuples():
            min_req=int(subjects_df.loc[subjects_df.id==row.subject_id,"min_grades"].iloc[0])
            if row.grade_count<min_req:
                missing.append({"Ученик":row.student,"Предмет":row.subject,"Има":row.grade_count,"Минимум":min_req,"Още нужни":min_req-row.grade_count})
        if missing:st.dataframe(pd.DataFrame(missing),hide_index=True,use_container_width=True)
        else:st.success("Всички ученици имат необходимия минимален брой оценки по всички предмети.")

# ---------- GITI Assistant ----------
elif page == "🤖 GITI асистент":
    header("GITI — твоят учителски асистент", "Работи локално с данните в дневника. Не е необходим API ключ.")
    st.markdown("""
    <div class="panel">
      <h3 style="margin-top:0">💬 Попитай GITI</h3>
      <p class="small-muted">Пиши на български с нормални изречения — не е нужно да използваш специални команди.
      GITI може да анализира дневника, да прави отчети и да помага с често срещани учебни въпроси.</p>
    </div>
    """, unsafe_allow_html=True)
    st.caption("Важно: GITI работи без API ключ чрез вградени правила и локалните данни на дневника. Това не е голям генеративен AI модел и не може надеждно да отговори на абсолютно всеки въпрос.")
    if "chat_history" not in st.session_state: st.session_state.chat_history=[]
    st.markdown("**Можеш да попиташ например:**")
    examples=["Кой е на първо място?","Кой има най-висок успех по математика?","Кой има нужда от още оценки?","Направи отчет за Мария Иванова","Колко оценки има по български език?"]
    excols=st.columns(len(examples))
    for i,ex in enumerate(examples):
        with excols[i]:
            if st.button(ex,key=f"ex{i}",use_container_width=True):
                st.session_state["giti_prompt"]=ex
    with st.expander("📷 Качи снимка на оценки (таблица, бележник или екранна снимка)",expanded=True):
        uploaded=st.file_uploader("Избери изображение",type=["png","jpg","jpeg","webp"],key="grade_image")
        if uploaded:
            img=Image.open(uploaded)
            st.image(img,caption="Качено изображение",width=420)
            st.warning("Снимката е прикачена. За да избегнем грешни оценки, GITI не записва автоматично числа от изображението. Ако OCR е инсталиран на компютъра, опитва да прочете текста; проверете го и въведете потвърдените оценки във формата.")
            try:
                import pytesseract
                extracted=pytesseract.image_to_string(img,lang="bul+eng")
                st.text_area("Разпознат текст — проверете го",value=extracted,height=140)
                nums=re.findall(r'(?<!\\d)[2-6](?:[.,]\\d+)?(?!\\d)',extracted)
                if nums: st.caption("Открити възможни оценки: "+", ".join(nums))
            except Exception:
                st.caption("OCR не е наличен. Можете да използвате снимката като справка и да добавите потвърдените оценки по-долу.")
        st.markdown("**Добави потвърдена оценка от снимката**")
        if not students_df.empty and not subjects_df.empty:
            with st.form("image_grade_entry"):
                isid=st.selectbox("Ученик",students_df.id,format_func=lambda x:students_df.loc[students_df.id==x,"name"].iloc[0],key="img_sid")
                isub=st.selectbox("Предмет",subjects_df.id,format_func=lambda x:subjects_df.loc[subjects_df.id==x,"name"].iloc[0],key="img_sub")
                igrade=st.selectbox("Оценка",[2,3,4,5,6],key="img_grade")
                idate=st.date_input("Дата",value=date.today(),key="img_date")
                if st.form_submit_button("Запиши потвърдената оценка",type="primary"):
                    add_grade(isid,isub,igrade,idate,"Въведена след проверка на снимка")
                    st.success("Оценката е добавена.");st.rerun()
    st.markdown("---")
    for item in st.session_state.chat_history:
        with st.chat_message(item["role"]):st.markdown(item["content"])
    prompt=st.chat_input("Напиши въпрос на български — за дневника или друга тема...")
    if "giti_prompt" in st.session_state:
        prompt=st.session_state.pop("giti_prompt")
    if prompt:
        st.session_state.chat_history.append({"role":"user","content":prompt})
        q=prompt.lower().strip()
        answer=""
        # Ranking queries
        if any(k in q for k in ["първо място","класац","най-висок успех","лидер","най-добър успех"]):
            if "по " in q:
                subject_query=q.split("по ",1)[1].strip(" ?.! ")
                matches=subjects_df[subjects_df.name.str.lower().str.contains(re.escape(subject_query),na=False)]
                if not matches.empty:
                    sub=matches.iloc[0]
                    tmp=grades_df[grades_df.subject_id==sub.id]
                    if tmp.empty:answer=f"Все още няма оценки по {sub['name']}."
                    else:
                        av=tmp.groupby(["student_id","student"],as_index=False).grade.mean().sort_values("grade",ascending=False)
                        first=av.iloc[0]
                        answer=f"🥇 Най-висок среден успех по **{sub['name']}** има **{first['student']}** — **{first['grade']:.2f}**."
                else:answer="Не разпознах предмета. Провери името му в страницата „Предмети и уроци“."
            else:
                r=summary_df.dropna(subset=["average"]).sort_values(["average","grade_count"],ascending=[False,False])
                answer=("Все още няма оценки за класация." if r.empty else f"🥇 На първо място е **{r.iloc[0]['name']}** със среден успех **{r.iloc[0]['average']:.2f}** от {int(r.iloc[0]['grade_count'])} оценки.")
        elif any(k in q for k in ["още оцен","минимум","нужда от оцен","липсващ"]):
            missing=[]
            for row in subject_avgs.itertuples():
                minimum=int(subjects_df.loc[subjects_df.id==row.subject_id,"min_grades"].iloc[0])
                if row.grade_count<minimum:
                    missing.append(f"• **{row.student}** — {row.subject}: нужни са още **{minimum-row.grade_count}** (има {row.grade_count} от {minimum}).")
            answer="Нужда от още оценки:\n\n"+"\n".join(missing) if missing else "Всички ученици покриват минималния брой оценки по всички предмети."
        elif any(k in q for k in ["отчет","справка","доклад"]):
            found=None
            for name in students_df.name.tolist():
                if name.lower() in q:found=name;break
            if not found:answer="За индивидуален отчет напиши името и фамилията, например: „Направи отчет за Мария Иванова“."
            else:
                sr=summary_df[summary_df.name==found].iloc[0]
                lines=[]
                for row in subject_avgs[subject_avgs.student==found].itertuples():
                    minimum=int(subjects_df.loc[subjects_df.id==row.subject_id,"min_grades"].iloc[0])
                    lines.append(f"• {row.subject}: среден успех **{avg_text(row.average)}**, оценки {row.grade_count}/{minimum}"+(f" — нужни още {minimum-row.grade_count}" if row.grade_count<minimum else ""))
                answer=f"### Отчет за {found}\n\n**Общ среден успех:** {avg_text(sr.average)}  \n**Брой оценки:** {sr.grade_count}\n\n**По предмети:**\n\n"+"\n".join(lines)
        elif any(k in q for k in ["колко оцен","брой оцен"]):
            matched=None
            for sname in subjects_df.name.tolist():
                if sname.lower() in q:matched=sname;break
            if matched:
                count=int((grades_df.subject==matched).sum())
                answer=f"Има **{count}** въведени оценки по **{matched}** за целия клас."
            else:answer=f"В дневника има общо **{len(grades_df)}** въведени оценки. Посочи предмет, ако искаш справка само за него."
        elif any(k in q for k in ["среден успех","average","средна оценка"]):
            found=None
            for name in students_df.name.tolist():
                if name.lower() in q:found=name;break
            if found:
                sr=summary_df[summary_df.name==found].iloc[0]
                answer=f"Средният успех на **{found}** от всички въведени оценки е **{avg_text(sr.average)}**."
            else:
                answer=f"Средният успех на класа от всички въведени оценки е **{grades_df.grade.mean():.2f}**." if not grades_df.empty else "Все още няма въведени оценки."
        elif any(k in q for k in ["здравей","здрасти","привет","hello"]):
            answer="Здравей! Аз съм GITI. Мога да направя класация, отчет за ученик, справка за среден успех и проверка кой има нужда от още оценки."
        elif any(k in q for k in ["помощ","какво можеш","команди","как работиш"]):
            answer="Мога да:\n- покажа класацията и първото място;\n- намеря лидера по конкретен предмет;\n- проверя кой има нужда от още оценки според зададения минимум;\n- направя отчет за ученик по всички предмети;\n- изчисля среден успех и брой оценки;\n- отговарям на някои често срещани учебни и общи въпроси на български.\n\nПиши ми въпроса си в полето за чат."
        elif any(k in q for k in ["фотосинтеза","хлорофил"]):
            answer="Фотосинтезата е процес, при който зелените растения използват светлинната енергия, за да превръщат вода и въглероден диоксид в хранителни вещества (глюкоза), като отделят кислород. Процесът протича основно в хлоропластите, където се намира хлорофилът."
        elif any(k in q for k in ["питагор","питагорова теорема"]):
            answer="Питагоровата теорема важи за правоъгълен триъгълник: квадратът на хипотенузата е равен на сбора от квадратите на двата катета. Формулата е **a² + b² = c²**, където **c** е хипотенузата."
        elif any(k in q for k in ["нютон","втори закон на ню"]):
            answer="Вторият закон на Нютон описва връзката между сила, маса и ускорение: **F = m · a**. При една и съща маса по-голямата сила причинява по-голямо ускорение."
        elif "столица на българия" in q:
            answer="Столицата на България е **София**."
        elif any(k in q for k in ["благодаря","мерси"]):
            answer="Моля! Радвам се, че съм полезен. 😊"
        elif any(k in q for k in ["как си","какво правиш"]):
            answer="Добре съм и съм готов да помогна! Мога да проверя дневника или да обсъдим учебен въпрос. 😊"
        else:
            answer="Разбирам въпроса ти. В тази версия нямам свързан генеративен AI модел, затова не мога да отговоря надеждно на всяка свободна тема. Мога да помагам с данните от дневника и с някои учебни въпроси. Опитай да зададеш въпроса по-конкретно или напиши „Какво можеш?“ за примерите."
        st.session_state.chat_history.append({"role":"assistant","content":answer})
        st.rerun()
    if st.button("Изчисти разговора"):
        st.session_state.chat_history=[]
        st.rerun()
