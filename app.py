# -*- coding: utf-8 -*-
"""
GITI Дневник: дигитален училищен дневник на Streamlit.
Клас 10.А · 1000 ученици · 10 предмета · минимум 2 оценки по всеки предмет.
GITI е вграденият асистент на учителя (работи без API ключ, с правила върху базата).

Стартиране:  streamlit run app.py
"""

import random
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# ---------------------------------------------------------------------------
# Настройки
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).with_name("giti_diary_1000.db")
CLASS_NAME = "10.А"
TEACHER = "Класен ръководител"

STUDENTS = [
    "Александър Петров", "Мария Иванова", "Георги Димитров", "Виктория Георгиева",
    "Николай Стоянов", "Елена Николова", "Даниел Христов", "Ивана Тодорова",
    "Кристиан Андреев", "Габриела Ангелова", "Мартин Колев", "Йоана Маринова",
    "Борислав Дончев", "Анна Василева", "Теодор Костов", "Михаела Павлова",
    "Калоян Михайлов", "Надежда Христова", "Симеон Атанасов", "Рая Петрова",
    "Самуил Василев", "Десислава Илиева", "Стефан Георгиев", "Цветелина Русева",
    "Димитър Киров", "Преслава Йорданова", "Васил Лазаров",
]

CLASS_SIZE = 1000  # брой ученици в класа

MALE_FIRST = ["Александър", "Георги", "Николай", "Даниел", "Кристиан", "Мартин", "Борислав", "Теодор",
              "Калоян", "Симеон", "Самуил", "Стефан", "Димитър", "Васил", "Иван", "Петър", "Тодор",
              "Атанас", "Христо", "Емил", "Виктор", "Радослав", "Илиян", "Пламен", "Явор", "Владимир",
              "Любомир", "Цветан", "Красимир", "Станислав", "Ангел", "Йордан", "Филип", "Валентин",
              "Ивайло", "Боян", "Никола", "Румен", "Огнян", "Деян", "Антон", "Матей", "Алекс", "Камен"]
FEMALE_FIRST = ["Мария", "Виктория", "Елена", "Ивана", "Габриела", "Йоана", "Анна", "Михаела", "Надежда",
                "Рая", "Десислава", "Цветелина", "Преслава", "Александра", "Никол", "Симона", "Теодора",
                "Кристина", "Яна", "Ралица", "Гергана", "Петя", "Силвия", "Лора", "Даниела", "Катерина",
                "Борислава", "Вяра", "Емилия", "Златина", "Ивелина", "Калина", "Магдалена", "Нели",
                "Радина", "Стела", "Таня", "Христина", "Божидара", "Дара", "Ева", "Мила", "Сара", "Ния"]
# фамилии в мъжки род; женската форма се получава с „-а“
SURNAMES = ["Петров", "Иванов", "Димитров", "Георгиев", "Стоянов", "Николов", "Христов", "Тодоров",
            "Андреев", "Ангелов", "Колев", "Маринов", "Дончев", "Василев", "Костов", "Павлов",
            "Михайлов", "Атанасов", "Илиев", "Русев", "Киров", "Йорданов", "Лазаров", "Попов",
            "Стефанов", "Добрев", "Ковачев", "Митев", "Симеонов", "Райков", "Цветков", "Каменов",
            "Генов", "Пеев", "Найденов", "Бонев", "Янков", "Славов", "Радев", "Захариев", "Кирилов",
            "Великов", "Минчев", "Желязков", "Борисов", "Евтимов", "Танев", "Филипов"]


def build_student_names(n, rnd):
    """Връща n уникални български имена: първо оригиналните 27, после генерирани."""
    names = list(STUDENTS[:n])
    seen = set(names)
    while len(names) < n:
        if rnd.random() < 0.5:
            name = f"{rnd.choice(MALE_FIRST)} {rnd.choice(SURNAMES)}"
        else:
            name = f"{rnd.choice(FEMALE_FIRST)} {rnd.choice(SURNAMES)}а"
        if name not in seen:
            seen.add(name)
            names.append(name)
    return names

SUBJECTS = [
    ("Български език и литература", "📖"),
    ("Математика", "➗"),
    ("Английски език", "🇬🇧"),
    ("История и цивилизации", "🏛️"),
    ("География и икономика", "🌍"),
    ("Биология", "🧬"),
    ("Физика и астрономия", "🔭"),
    ("Информационни технологии", "💻"),
    ("Изобразително изкуство", "🎨"),
    ("Физическо възпитание", "⚽"),
]
MIN_GRADES = 2

NOTES = ["Контролно", "Устно изпитване", "Тест", "Домашна работа", "Проект",
         "Класна работа", "Активно участие", "Практическа задача"]

GRADE_WORDS = {2: "Слаб", 3: "Среден", 4: "Добър", 5: "Много добър", 6: "Отличен"}
GRADE_COLORS = {2: "#e11d48", 3: "#f97316", 4: "#eab308", 5: "#22c55e", 6: "#059669"}

# ---------------------------------------------------------------------------
# База данни
# ---------------------------------------------------------------------------

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            class_name TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            icon TEXT DEFAULT '📘',
            min_grades INTEGER NOT NULL DEFAULT 2
        );
        CREATE TABLE IF NOT EXISTS grades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
            grade INTEGER NOT NULL CHECK (grade BETWEEN 2 AND 6),
            grade_date TEXT NOT NULL,
            note TEXT
        );
        CREATE TABLE IF NOT EXISTS lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
            lesson_date TEXT NOT NULL,
            topic TEXT NOT NULL,
            homework TEXT
        );
        CREATE TABLE IF NOT EXISTS hall_of_fame (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            week_start TEXT NOT NULL UNIQUE,
            student_name TEXT NOT NULL,
            average REAL NOT NULL
        );
        """
    )
    if c.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        seed(conn)
    conn.commit()
    conn.close()


def seed(conn):
    """Попълва примерен клас: 1000 ученици, 10 предмета, 2 до 4 оценки на предмет."""
    rnd = random.Random(2026)
    c = conn.cursor()
    c.executemany("INSERT INTO students(name, class_name) VALUES (?, ?)",
                  [(n, CLASS_NAME) for n in build_student_names(CLASS_SIZE, rnd)])
    c.executemany("INSERT INTO subjects(name, icon, min_grades) VALUES (?, ?, ?)",
                  [(n, i, MIN_GRADES) for n, i in SUBJECTS])
    student_ids = [r[0] for r in c.execute("SELECT id FROM students")]
    subject_ids = [r[0] for r in c.execute("SELECT id FROM subjects")]
    today = date.today()
    rows = []
    for sid in student_ids:
        level = rnd.choice([3.4, 4.0, 4.5, 5.0, 5.4, 5.7])  # „профил“ на ученика
        for subj in subject_ids:
            for _ in range(rnd.randint(MIN_GRADES, 4)):
                g = round(rnd.gauss(level, 0.8))
                g = max(2, min(6, g))
                d = today - timedelta(days=rnd.randint(0, 60))
                rows.append((sid, subj, g, d.isoformat(), rnd.choice(NOTES)))
    c.executemany(
        "INSERT INTO grades(student_id, subject_id, grade, grade_date, note) VALUES (?,?,?,?,?)",
        rows,
    )
    topics = {
        "Математика": ("Квадратни уравнения", "Задачи 1–6 от стр. 42"),
        "Български език и литература": ("„Под игото“: образът на Бойчо Огнянов", "Есе до 1 страница"),
        "Английски език": ("Present Perfect vs Past Simple", "Workbook p. 18"),
        "Биология": ("Клетъчно делене", "Таблица митоза/мейоза"),
        "Физика и астрономия": ("Закони на Нютон", "Упр. 3 и 4"),
    }
    names = dict(c.execute("SELECT name, id FROM subjects").fetchall())
    for i, (subj, (topic, hw)) in enumerate(topics.items()):
        c.execute("INSERT INTO lessons(subject_id, lesson_date, topic, homework) VALUES (?,?,?,?)",
                  (names[subj], (today - timedelta(days=i)).isoformat(), topic, hw))


def q(sql, params=()):
    conn = get_conn()
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


def run(sql, params=()):
    conn = get_conn()
    conn.execute(sql, params)
    conn.commit()
    conn.close()
    st.cache_data.clear()


@st.cache_data
def load_all():
    students = q("SELECT id, name, class_name FROM students ORDER BY name")
    subjects = q("SELECT id, name, icon, min_grades FROM subjects ORDER BY id")
    grades = q(
        """SELECT g.id, g.student_id, s.name AS student, g.subject_id, sb.name AS subject,
                  g.grade, g.grade_date, g.note
           FROM grades g JOIN students s ON s.id = g.student_id
                         JOIN subjects sb ON sb.id = g.subject_id
           ORDER BY g.grade_date DESC, g.id DESC"""
    )
    return students, subjects, grades


# ---------------------------------------------------------------------------
# Изчисления
# ---------------------------------------------------------------------------

def ranking(grades):
    if grades.empty:
        return pd.DataFrame(columns=["Място", "Ученик", "Среден успех", "Оценки"])
    r = (grades.groupby("student")["grade"].agg(["mean", "count"]).reset_index()
         .sort_values(["mean", "count"], ascending=[False, False]))
    r["Място"] = range(1, len(r) + 1)
    r = r.rename(columns={"student": "Ученик", "mean": "Среден успех", "count": "Оценки"})
    r["Среден успех"] = r["Среден успех"].round(2)
    return r[["Място", "Ученик", "Среден успех", "Оценки"]]


def missing_grades(students, subjects, grades):
    cols = ["Ученик", "Предмет", "Има", "Минимум", "Още нужни"]
    if students.empty or subjects.empty:
        return pd.DataFrame(columns=cols)
    counts = grades.groupby(["student_id", "subject_id"]).size().rename("Има").reset_index()
    pairs = (students[["id", "name"]].rename(columns={"id": "student_id", "name": "Ученик"})
             .merge(subjects[["id", "name", "min_grades"]].rename(
                 columns={"id": "subject_id", "name": "Предмет", "min_grades": "Минимум"}), how="cross")
             .merge(counts, on=["student_id", "subject_id"], how="left"))
    pairs["Има"] = pairs["Има"].fillna(0).astype(int)
    pairs["Още нужни"] = (pairs["Минимум"] - pairs["Има"]).astype(int)
    return pairs[pairs["Още нужни"] > 0][cols].reset_index(drop=True)


def week_bounds(d=None):
    d = d or date.today()
    start = d - timedelta(days=d.weekday())
    return start, start + timedelta(days=6)


def weekly(grades):
    start, end = week_bounds()
    w = grades[(grades.grade_date >= start.isoformat()) & (grades.grade_date <= end.isoformat())]
    return ranking(w), w, start, end


def grade_word(avg):
    if avg is None or pd.isna(avg):
        return "-"
    if avg < 3:
        return "Слаб"
    if avg < 3.5:
        return "Среден"
    if avg < 4.5:
        return "Добър"
    if avg < 5.5:
        return "Много добър"
    return "Отличен"


def chip(g):
    return f"<span class='chip' style='background:{GRADE_COLORS[int(g)]}'>{int(g)}</span>"


# ---------------------------------------------------------------------------
# Дизайн
# ---------------------------------------------------------------------------
st.set_page_config(page_title="GITI Дневник", page_icon="🦉", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select {
    font-family: 'Manrope', sans-serif !important;
}
.stApp { background: #f6f4ee; }
.block-container { padding-top: 2rem; max-width: 1250px; }

/* Странична лента */
section[data-testid="stSidebar"] {
    background: linear-gradient(185deg, #0b3b36 0%, #0f4c45 55%, #12312e 100%);
}
section[data-testid="stSidebar"] * { color: #e8f3ef !important; }
section[data-testid="stSidebar"] div[role="radiogroup"] label {
    padding: .55rem .8rem; border-radius: 12px; margin-bottom: .2rem; width: 100%;
    transition: background .15s ease;
}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover { background: rgba(255,255,255,.08); }
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
    background: #f5b841; box-shadow: 0 6px 16px rgba(245,184,65,.25);
}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) * { color: #2b2006 !important; font-weight: 700; }
section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child { display: none; }
.brand { font-size: 1.55rem; font-weight: 800; letter-spacing: -.5px; }
.brand span { color: #f5b841 !important; }
.brand-sub { font-size: .75rem; opacity: .7; letter-spacing: 2px; text-transform: uppercase; }
.side-card { background: rgba(255,255,255,.07); border-radius: 14px; padding: .8rem 1rem; font-size: .85rem; margin-top: 1rem; }

/* Заглавен банер */
.hero {
    background: radial-gradient(circle at 85% 20%, rgba(245,184,65,.45), transparent 40%),
                linear-gradient(120deg, #0f766e 0%, #115e59 55%, #134e4a 100%);
    color: #fff; border-radius: 22px; padding: 1.8rem 2rem; margin-bottom: 1.4rem;
    position: relative; overflow: hidden;
}
.hero h1 { color: #fff; margin: 0; font-size: 2rem; font-weight: 800; }
.hero p { color: #d7efe9; margin: .35rem 0 0 0; }
.hero .emoji { position: absolute; right: 2rem; top: 50%; transform: translateY(-50%); font-size: 4.2rem; opacity: .9; }

/* Карти */
.kpi { background: #fff; border-radius: 18px; padding: 1.1rem 1.2rem; border: 1px solid #ece7da;
       box-shadow: 0 4px 14px rgba(15,76,69,.06); height: 100%; }
.kpi .label { font-size: .72rem; text-transform: uppercase; letter-spacing: 1.5px; color: #6b7b77; font-weight: 700; }
.kpi .value { font-size: 2rem; font-weight: 800; color: #0f4c45; line-height: 1.2; }
.kpi .hint { font-size: .78rem; color: #8a958f; }
.kpi.accent { border-left: 6px solid #f5b841; }

.card { background: #fff; border-radius: 18px; padding: 1.1rem 1.3rem; border: 1px solid #ece7da; margin-bottom: .8rem; }
.leader { display: flex; align-items: center; gap: .8rem; padding: .55rem 0; border-bottom: 1px dashed #e6e0d1; }
.leader:last-child { border-bottom: none; }
.leader .pos { width: 34px; height: 34px; border-radius: 50%; display: grid; place-items: center;
               font-weight: 800; background: #e7f4f1; color: #0f766e; }
.leader .pos.p1 { background: #f5b841; color: #2b2006; }
.leader .pos.p2 { background: #d9dee3; color: #333; }
.leader .pos.p3 { background: #e7b58a; color: #3d230c; }
.leader .nm { font-weight: 700; flex: 1; }
.bar { height: 7px; background: #eee9dc; border-radius: 6px; overflow: hidden; margin-top: 4px; }
.bar > div { height: 100%; background: linear-gradient(90deg, #14b8a6, #0f766e); }

.chip { display: inline-block; min-width: 26px; text-align: center; color: #fff; font-weight: 800;
        border-radius: 8px; padding: 1px 7px; margin: 1px 2px; font-size: .85rem; }
.subj-card { background: #fff; border-radius: 16px; padding: .9rem 1rem; border: 1px solid #ece7da; margin-bottom: .8rem; min-height: 128px; }
.subj-card .t { font-weight: 700; color: #2d3b38; font-size: .9rem; }
.subj-card .avg { font-size: 1.7rem; font-weight: 800; color: #0f4c45; }
.ok { color: #059669; font-size: .75rem; font-weight: 700; }
.warn { color: #e11d48; font-size: .75rem; font-weight: 700; }

.star { background: linear-gradient(120deg, #fff7e3, #fff); border: 1px solid #f5d891; border-radius: 18px; padding: 1.2rem 1.4rem; }
.star .big { font-size: 1.6rem; font-weight: 800; color: #0f4c45; }

/* Бутони и полета */
.stButton > button, .stFormSubmitButton > button {
    background: #0f766e; color: #fff; border: none; border-radius: 12px; font-weight: 700;
    padding: .5rem 1.1rem;
}
.stButton > button:hover, .stFormSubmitButton > button:hover { background: #f5b841; color: #2b2006; }
div[data-testid="stForm"] { background: #fff; border-radius: 18px; border: 1px solid #ece7da; padding: 1.2rem; }
div[data-testid="stExpander"] { background: #fff; border-radius: 14px; border: 1px solid #ece7da; }
h2, h3 { color: #000000; font-weight: 800 !important; }

/* GITI чат */
.giti-head { display: flex; align-items: center; gap: 1rem; background: #fff; border: 1px solid #ece7da;
             border-radius: 18px; padding: 1rem 1.3rem; margin-bottom: .8rem; }
.giti-ava { width: 62px; height: 62px; border-radius: 50%; display: grid; place-items: center; font-size: 2rem;
            background: radial-gradient(circle at 30% 30%, #fde7b0, #f5b841); box-shadow: 0 0 0 4px #e7f4f1; }
.giti-head .name { font-weight: 800; font-size: 1.25rem; color: #0f4c45; }
.giti-head .status { font-size: .8rem; color: #059669; font-weight: 700; }
div[data-testid="stChatMessage"] { background: #fff; border-radius: 16px; border: 1px solid #ece7da; }

/* ===== Винаги тъмен текст върху светъл фон (и при тъмна тема на браузъра) ===== */
:root { color-scheme: light; }
.stApp, [data-testid="stMain"], [data-testid="stBottom"],
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: #f6f4ee !important; color: #000000 !important; }
[data-testid="stMain"] [data-testid="stMarkdownContainer"],
[data-testid="stMain"] [data-testid="stMarkdownContainer"] :is(p, li, ol, ul, strong, b, em, td, th, h1, h2, h3, h4, h5, a),
[data-testid="stMain"] [data-testid="stHeading"] :is(h1, h2, h3, h4),
[data-testid="stMain"] [data-testid="stWidgetLabel"], [data-testid="stMain"] [data-testid="stWidgetLabel"] *,
[data-testid="stMain"] [data-testid="stCaptionContainer"], [data-testid="stMain"] label,
[data-testid="stMain"] [data-testid="stExpander"] summary, [data-testid="stMain"] [data-testid="stExpander"] summary *,
[data-testid="stChatMessage"] *, [data-testid="stFileUploaderDropzone"] *, [data-testid="stFileUploader"] * {
    color: #000000 !important;
}
[data-testid="stMain"] [data-testid="stCaptionContainer"] { color: #5f6f6b !important; }
[data-testid="stMain"] [data-testid="stMarkdownContainer"] :is(h1, h2, h3, h4),
[data-testid="stMain"] [data-testid="stHeading"] :is(h1, h2, h3, h4) { color: #000000 !important; }

/* Полета, падащи менюта, дати, числа, чат: бял фон и тъмен текст */
[data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"], [data-testid="stTextAreaRootElement"],
[data-testid="stDateInputField"], .react-aria-ComboBox > div, [data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] .react-aria-ComboBox > div, [data-testid="stChatInput"], [data-testid="stChatInput"] > div,
[data-testid="stFileUploaderDropzone"], [data-baseweb="input"], [data-baseweb="textarea"] {
    background: #ffffff !important; color: #000000 !important; border: 1px solid #d9d3c3 !important;
}
[data-testid="stMain"] input, [data-testid="stMain"] textarea, [data-testid="stBottom"] textarea,
[data-testid="stMain"] .react-aria-DateField, [data-testid="stMain"] .react-aria-DateField *,
[data-testid="stMain"] [data-baseweb="select"] * {
    color: #000000 !important; -webkit-text-fill-color: #000000 !important; background-color: transparent !important;
}
[data-testid="stMain"] input::placeholder, [data-testid="stMain"] textarea::placeholder, [data-testid="stBottom"] textarea::placeholder {
    color: #8a958f !important; -webkit-text-fill-color: #8a958f !important;
}
[data-testid="stMain"] .react-aria-ComboBox button, [data-testid="stDateInputCalendarButton"],
[data-testid="stChatInputSubmitButton"] { color: #0f4c45 !important; }
[data-testid="stNumberInput"] button { background: #e7f4f1 !important; color: #0f4c45 !important; }
[data-testid="stFileUploaderDropzone"] button { background: #0f766e !important; }
[data-testid="stMain"] [data-testid="stFileUploaderDropzone"] button, [data-testid="stMain"] [data-testid="stFileUploaderDropzone"] button * { color: #ffffff !important; }
/* Списъци при отваряне и календар */
[role="listbox"], [role="listbox"] *, [role="option"], [role="dialog"], [role="dialog"] *,
[data-baseweb="popover"] ul, [data-baseweb="popover"] li, [data-baseweb="menu"], [data-baseweb="calendar"], [data-baseweb="calendar"] * {
    background-color: #ffffff !important; color: #000000 !important;
}
[role="option"]:hover, [role="option"][data-focused="true"], [role="option"][aria-selected="true"],
[data-baseweb="popover"] li:hover { background-color: #e7f4f1 !important; }
[data-testid="stExpander"] details, [data-testid="stExpander"] summary { background: #ffffff !important; }
[data-testid="stAlert"] * { color: #000000 !important; }

/* Елементи, които трябва да останат със своя цвят */
[data-testid="stMain"] .hero h1, [data-testid="stMain"] .hero h1 * { color: #ffffff !important; }
[data-testid="stMain"] .hero p, [data-testid="stMain"] .hero [data-testid="stMarkdownContainer"] p { color: #e6f4f0 !important; }
.chip { color: #ffffff !important; }
.kpi .label { color: #6b7b77 !important; } .kpi .value { color: #0f4c45 !important; } .kpi .hint { color: #8a958f !important; }
.subj-card .avg, .star .big, .giti-head .name { color: #0f4c45 !important; }
.ok { color: #059669 !important; } .warn { color: #e11d48 !important; }
.giti-head .status { color: #059669 !important; }
[data-testid="stMain"] :is(.stButton, .stFormSubmitButton) button, [data-testid="stMain"] :is(.stButton, .stFormSubmitButton) button * { color: #ffffff !important; }
[data-testid="stMain"] :is(.stButton, .stFormSubmitButton) button:hover, [data-testid="stMain"] :is(.stButton, .stFormSubmitButton) button:hover * { color: #2b2006 !important; }
/* Светли съобщения (успех/инфо) и формата за снимка */
[data-testid="stAlert"], [data-testid="stAlert"] > div, [data-testid="stAlertContainer"] {
    background: #e3f4ee !important; border: 1px solid #b9e2d5 !important; border-radius: 12px !important;
}
[data-testid="stAlert"] *, [data-testid="stAlertContainer"] * { color: #000000 !important; background: transparent !important; }
.st-key-photo_form { background: #eef8f5 !important; border-radius: 14px; padding: .6rem; }
.st-key-photo_form, .st-key-photo_form * { opacity: 1 !important; }
.st-key-photo_form label, .st-key-photo_form label *, .st-key-photo_form p, .st-key-photo_form input,
.st-key-photo_form [data-testid="stMarkdownContainer"] * {
    color: #000000 !important; -webkit-text-fill-color: #000000 !important;
}
.st-key-photo_form [data-testid="stDateInputField"], .st-key-photo_form .react-aria-ComboBox > div {
    background: #ffffff !important; border: 1px solid #9fcfc2 !important;
}
.st-key-photo_form .react-aria-DateField * { color: #000000 !important; -webkit-text-fill-color: #000000 !important; }
.st-key-photo_form :is(.stButton, .stFormSubmitButton) button, .st-key-photo_form :is(.stButton, .stFormSubmitButton) button * {
    color: #ffffff !important; -webkit-text-fill-color: #ffffff !important;
}
/* Горна лента (Share, звезда, молив, GitHub, меню) */
[data-testid="stHeader"] { background: linear-gradient(90deg, #0b3b36 0%, #0f766e 100%) !important; }
[data-testid="stHeader"] *, [data-testid="stToolbar"] *, [data-testid="stHeader"] button, [data-testid="stHeader"] a {
    color: #ffffff !important;
}
[data-testid="stHeader"] button:hover { background: rgba(255,255,255,.15) !important; }
[data-testid="stHeader"] [data-testid="stExpandSidebarButton"], [data-testid="stHeader"] [data-testid="stExpandSidebarButton"] * { color: #ffffff !important; }
</style>
""",
    unsafe_allow_html=True,
)


def hero(title, subtitle, emoji="🦉"):
    st.markdown(
        f"<div class='hero'><h1>{title}</h1><p>{subtitle}</p><div class='emoji'>{emoji}</div></div>",
        unsafe_allow_html=True,
    )


def kpi(col, label, value, hint, accent=False):
    col.markdown(
        f"<div class='kpi {'accent' if accent else ''}'><div class='label'>{label}</div>"
        f"<div class='value'>{value}</div><div class='hint'>{hint}</div></div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# GITI: асистентът на учителя
# ---------------------------------------------------------------------------
SUBJECT_KEYS = {
    "Български език и литература": ["българск", "литератур", "бел"],
    "Математика": ["математ", "мат"],
    "Английски език": ["английск", "англ"],
    "История и цивилизации": ["истори"],
    "География и икономика": ["географ"],
    "Биология": ["биолог"],
    "Физика и астрономия": ["физика", "физиката", "астроном"],
    "Информационни технологии": ["информац", "ит", "компют"],
    "Изобразително изкуство": ["изобразит", "рисуван", "изкуств"],
    "Физическо възпитание": ["физическо", "физкултур", "спорт"],
}


def find_subject(text):
    words = re.findall(r"[\wа-я-]+", text.lower())
    for subj, keys in SUBJECT_KEYS.items():
        for k in keys:
            # кратките съкращения (мат, ит, бел, англ) трябва да са цяла дума
            if len(k) <= 4 and k in words:
                return subj
            if len(k) > 4 and any(w.startswith(k) for w in words):
                return subj
    return None


def find_student(text, students):
    """Търси ученик по цели думи (име и/или фамилия), за да не се бърка „математика“ с „Матей“."""
    words = re.findall(r"[а-яa-z-]+", text.lower())
    wset = set(words)
    best = None
    for name in students["name"]:
        first, last = name.lower().split(maxsplit=1)
        has_first = first in wset
        has_last = last in wset or any(w.startswith(last[:-1]) and len(w) <= len(last) + 1 for w in words)
        if has_first and has_last:
            return name
        if best is None and has_first:
            best = name
    return best


def student_report(name, grades, subjects):
    g = grades[grades.student == name]
    if g.empty:
        return f"**{name}** все още няма оценки."
    avg = g.grade.mean()
    rk = ranking(grades)
    place = int(rk[rk["Ученик"] == name]["Място"].iloc[0])
    lines = [f"### 📋 Отчет за {name}",
             f"Общ среден успех: **{avg:.2f}** ({grade_word(avg)}), **{place}. място** от {len(rk)} в класа.",
             "", "| Предмет | Оценки | Среден |", "|---|---|---|"]
    weak, strong, missing = [], [], []
    for _, sb in subjects.iterrows():
        sg = g[g.subject == sb["name"]]
        vals = " ".join(str(v) for v in sg.grade.tolist()) or "-"
        a = sg.grade.mean() if not sg.empty else None
        lines.append(f"| {sb['icon']} {sb['name']} | {vals} | {a:.2f} |" if a else f"| {sb['icon']} {sb['name']} | - | - |")
        if a is not None and a < 3.5:
            weak.append(sb["name"])
        if a is not None and a >= 5.5:
            strong.append(sb["name"])
        if len(sg) < sb.min_grades:
            missing.append(f"{sb['name']} (още {int(sb.min_grades - len(sg))})")
    lines.append("")
    extra = []
    if strong:
        extra.append("🌟 **Силни страни:** " + ", ".join(strong))
    if weak:
        extra.append("⚠️ **Нужда от подкрепа:** " + ", ".join(weak) + ". Предлагам допълнителна консултация.")
    extra.append("✅ Има минимума оценки по всички предмети." if not missing
                 else "📌 **Липсващи оценки:** " + ", ".join(missing))
    return "\n".join(lines) + "\n\n" + "\n\n".join(extra)


def giti_answer(text, students, subjects, grades):
    t = text.lower().strip()
    rk = ranking(grades)

    if not t:
        return "Напиши ми въпрос и ще погледна в дневника. 🙂"

    if re.search(r"\b(здравей|здрасти|хей|добър ден|добро утро|добър вечер|привет|hi|hello)\b", t):
        return (f"Здравейте! Аз съм **GITI**, вашият асистент за {CLASS_NAME}. 🦉\n\n"
                "Мога да ви кажа кой е първи в класа, кой има нужда от още оценки, да направя отчет "
                "за ученик или седмичен отчет. Просто питайте.")

    if any(w in t for w in ["помощ", "какво можеш", "какво умееш", "help"]):
        return ("Ето какво мога:\n"
                "- 🏆 **Класация**: *Кой е на първо място?*, *Топ 5*\n"
                "- 📚 **Предмети**: *Кой има най-висок успех по математика?*, *Среден успех по история*\n"
                "- 📋 **Отчет за ученик**: *Направи отчет за Мария Иванова*\n"
                "- 📌 **Липсващи оценки**: *Кой има нужда от още оценки?*\n"
                "- ⚠️ **Риск**: *Кои ученици имат слаби оценки?*\n"
                "- 📅 **Седмица**: *Кой е ученик на седмицата?*, *Направи седмичен отчет*\n"
                "- 📊 **Общо**: *Какъв е средният успех на класа?*")

    # Седмични въпроси
    if "седмиц" in t or "седмич" in t:
        wr, w, start, end = weekly(grades)
        period = f"{start:%d.%m} – {end:%d.%m.%Y}"
        if "отчет" in t or "доклад" in t:
            if w.empty:
                return f"За седмицата {period} още няма въведени оценки."
            top3 = "\n".join(f"{i}. **{r['Ученик']}** · {r['Среден успех']:.2f} ({r['Оценки']} оц.)"
                             for i, (_, r) in enumerate(wr.head(3).iterrows(), 1))
            by_subj = w.groupby("subject").grade.agg(["mean", "count"]).sort_values("mean", ascending=False)
            low = w[w.grade == 2]
            return (f"### 📅 Седмичен отчет · {period}\n"
                    f"- Въведени оценки: **{len(w)}**\n- Среден успех за седмицата: **{w.grade.mean():.2f}**\n"
                    f"- Най-силен предмет: **{by_subj.index[0]}** ({by_subj['mean'].iloc[0]:.2f})\n"
                    f"- Най-слаб предмет: **{by_subj.index[-1]}** ({by_subj['mean'].iloc[-1]:.2f})\n"
                    f"- Слаби оценки (2): **{len(low)}**\n\n**Топ 3 на седмицата:**\n{top3}")
        if wr.empty:
            return f"За седмицата {period} още няма оценки, затова няма ученик на седмицата."
        r = wr.iloc[0]
        return (f"🏅 Ученик на седмицата ({period}) е **{r['Ученик']}** със среден успех "
                f"**{r['Среден успех']:.2f}** от {r['Оценки']} оценки. Браво!")

    # Липсващи оценки
    if any(w in t for w in ["нужда", "липсва", "още оценки", "минимум", "недостиг"]):
        m = missing_grades(students, subjects, grades)
        if m.empty:
            return (f"✅ Всички {len(students)} ученици имат минимума от оценки по всеки предмет. "
                    "Няма нужда от допълнително изпитване.")
        lines = "\n".join(f"- **{r['Ученик']}**: {r['Предмет']} (още {r['Още нужни']})" for _, r in m.head(30).iterrows())
        more = f"\n\n…и още {len(m) - 30} записа. Вижте страница „Статистика“." if len(m) > 30 else ""
        return f"📌 Тези ученици имат нужда от още оценки:\n{lines}{more}"

    # Отчет за конкретен ученик
    name = find_student(t, students)
    if name and ("отчет" in t or "как е" in t or "как се справя" in t or "оценки" in t or "успех" in t or len(t.split()) <= 3):
        return student_report(name, grades, subjects)

    subj = find_subject(t)

    # Слаби оценки / риск
    if any(w in t for w in ["слаб", "двойк", "риск", "проблем", "изостава"]):
        if subj:
            g = grades[(grades.subject == subj) & (grades.grade == 2)]
            if g.empty:
                return f"По **{subj}** няма слаби оценки. 👍"
            return f"Слаби оценки по **{subj}**: " + ", ".join(sorted(set(g.student)))
        avg = grades.groupby("student").grade.mean()
        risky = avg[avg < 3.5].sort_values()
        twos = grades[grades.grade == 2].groupby("student").size().sort_values(ascending=False)
        out = []
        if not risky.empty:
            more = f"\n- …и още {len(risky) - 20} ученици" if len(risky) > 20 else ""
            out.append(f"⚠️ **Общ успех под 3.50 ({len(risky)} ученици):**\n"
                       + "\n".join(f"- {n}: {v:.2f}" for n, v in risky.head(20).items()) + more)
        if not twos.empty:
            out.append("🔴 **Ученици с двойки:**\n" + "\n".join(f"- {n}: {c} бр." for n, c in twos.head(10).items()))
        return "\n\n".join(out) or "Няма ученици в риск. Класът се справя добре! 🎉"

    # Най-висок успех по предмет
    if subj and any(w in t for w in ["най-висок", "най висок", "най-добър", "най добър", "първ", "отличн", "кой е най"]):
        s = (grades[grades.subject == subj].groupby("student").grade.agg(["mean", "count"])
             .sort_values(["mean", "count"], ascending=False).head(5))
        lines = "\n".join(f"{i}. **{n}** · {r['mean']:.2f} ({int(r['count'])} оц.)"
                          for i, (n, r) in enumerate(s.iterrows(), 1))
        return f"🏆 Най-висок успех по **{subj}**:\n{lines}"

    # Среден успех по предмет
    if subj:
        g = grades[grades.subject == subj]
        dist = g.grade.value_counts().sort_index()
        d = ", ".join(f"{GRADE_WORDS[k]} {k}: {v}" for k, v in dist.items())
        return (f"📚 **{subj}**: среден успех **{g.grade.mean():.2f}** ({grade_word(g.grade.mean())}) "
                f"от {len(g)} оценки.\n\nРазпределение: {d}.")

    # Класация
    if any(w in t for w in ["първо място", "първи", "първа", "лидер", "най-добър", "най добър", "отличник", "най-висок", "класац", "топ"]):
        n = 5
        mnum = re.search(r"топ\s*(\d+)", t)
        if mnum:
            n = min(len(rk), 50, int(mnum.group(1)))
        r = rk.iloc[0]
        lines = "\n".join(f"{x['Място']}. **{x['Ученик']}** · {x['Среден успех']:.2f}"
                          for _, x in rk.head(n).iterrows())
        return (f"🥇 На първо място е **{r['Ученик']}** със среден успех **{r['Среден успех']:.2f}**.\n\n"
                f"**Топ {n}:**\n{lines}")

    if any(w in t for w in ["последн", "най-нис", "най нис"]):
        r = rk.iloc[-1]
        return f"Най-нисък общ успех в момента има **{r['Ученик']}** ({r['Среден успех']:.2f}). Може да помислим за консултации."

    if "среден успех" in t or "успех на класа" in t or "средн" in t:
        return (f"📊 Средният успех на {CLASS_NAME} е **{grades.grade.mean():.2f}** "
                f"({grade_word(grades.grade.mean())}) от общо {len(grades)} оценки.")

    if "колко" in t and ("учени" in t or "деца" in t):
        return f"В {CLASS_NAME} има **{len(students)} ученици**."
    if "колко" in t and "предмет" in t:
        return f"В програмата има **{len(subjects)} предмета**: " + ", ".join(subjects["name"]) + "."
    if "колко" in t and "оценк" in t:
        return f"В дневника има **{len(grades)} въведени оценки**."

    if name:
        return student_report(name, grades, subjects)

    if any(w in t for w in ["благодар", "мерси", "thanks"]):
        return "Винаги за вас! 🦉"

    return ("Хм, не съм сигурен, че разбрах. 🤔 Опитайте например:\n"
            "- *Кой е на първо място?*\n- *Направи отчет за Мария Иванова*\n"
            "- *Кой има нужда от още оценки?*\n- *Среден успех по математика*\n\n"
            "Напишете **помощ**, за да видите всичко, което мога.")


# ---------------------------------------------------------------------------
# Страници
# ---------------------------------------------------------------------------

def page_home(students, subjects, grades):
    hero("Добре дошли! 👋", f"Дигиталният дневник на {CLASS_NAME}: оценки, класации и GITI на едно място.", "🏫")
    c = st.columns(4)
    kpi(c[0], "Ученици", len(students), "в класа")
    kpi(c[1], "Предмети", len(subjects), "в учебната програма")
    kpi(c[2], "Оценки", len(grades), "общо въведени")
    kpi(c[3], "Среден успех", f"{grades.grade.mean():.2f}" if len(grades) else "-",
        grade_word(grades.grade.mean()) if len(grades) else "", accent=True)
    st.write("")

    left, right = st.columns([1.35, 1])
    with left:
        st.subheader("🕒 Последни оценки")
        html = "<div class='card'>"
        for _, r in grades.head(8).iterrows():
            html += (f"<div class='leader'>{chip(r.grade)}<div class='nm'>{r.student}"
                     f"<div style='font-weight:400;color:#6b7b77;font-size:.8rem'>{r.subject} · {r.note or ''}</div></div>"
                     f"<div style='color:#8a958f;font-size:.8rem'>{r.grade_date}</div></div>")
        st.markdown(html + "</div>", unsafe_allow_html=True)
    with right:
        st.subheader("🏆 Лидери в класа")
        rk = ranking(grades).head(5)
        html = "<div class='card'>"
        for _, r in rk.iterrows():
            p = r["Място"]
            pct = (r["Среден успех"] - 2) / 4 * 100
            html += (f"<div class='leader'><div class='pos p{p}'>{p}</div><div class='nm'>{r['Ученик']}"
                     f"<div class='bar'><div style='width:{pct:.0f}%'></div></div></div>"
                     f"<b style='color:#0f4c45'>{r['Среден успех']:.2f}</b></div>")
        st.markdown(html + "</div>", unsafe_allow_html=True)

    st.subheader("⭐ Ученик на седмицата")
    wr, w, start, end = weekly(grades)
    if wr.empty:
        st.info("Тази седмица още няма въведени оценки.")
    else:
        r = wr.iloc[0]
        st.markdown(
            f"<div class='star'><div style='color:#a07514;font-weight:700;font-size:.8rem;letter-spacing:1.5px'>"
            f"СЕДМИЦА {start:%d.%m} – {end:%d.%m.%Y}</div><div class='big'>🏅 {r['Ученик']}</div>"
            f"Среден успех <b>{r['Среден успех']:.2f}</b> от {r['Оценки']} оценки тази седмица.</div>",
            unsafe_allow_html=True,
        )
        st.write("")
        if st.button("Запиши в Залата на славата"):
            run("INSERT OR REPLACE INTO hall_of_fame(week_start, student_name, average) VALUES (?,?,?)",
                (start.isoformat(), r["Ученик"], float(r["Среден успех"])))
            st.success(f"{r['Ученик']} е записан(а) в Залата на славата!")
        hof = q("SELECT week_start AS 'Седмица от', student_name AS 'Ученик', average AS 'Успех' "
                "FROM hall_of_fame ORDER BY week_start DESC")
        if not hof.empty:
            with st.expander("🏛️ Зала на славата"):
                st.dataframe(hof, hide_index=True, width="stretch")


def page_students(students, subjects, grades):
    hero("Ученици", f"Списъкът на {CLASS_NAME} и индивидуалният напредък на всеки ученик.", "🎒")
    left, right = st.columns([1, 1.6])
    with left:
        st.subheader("➕ Добави ученик")
        with st.form("add_student", clear_on_submit=True):
            name = st.text_input("Име и фамилия")
            cls = st.text_input("Клас", value=CLASS_NAME)
            if st.form_submit_button("Добави ученик"):
                if len(name.strip().split()) >= 2:
                    run("INSERT INTO students(name, class_name) VALUES (?,?)", (name.strip(), cls.strip()))
                    st.success(f"{name} е добавен(а).")
                    st.rerun()
                else:
                    st.error("Въведете име и фамилия.")
        with st.expander("✏️ Редактирай или премахни ученик"):
            sel = st.selectbox("Ученик", students["name"], key="edit_st")
            sid = int(students[students.name == sel].id.iloc[0])
            new = st.text_input("Ново име", value=sel)
            a, b = st.columns(2)
            if a.button("Запази"):
                run("UPDATE students SET name=? WHERE id=?", (new.strip(), sid))
                st.rerun()
            if b.button("Премахни"):
                run("DELETE FROM students WHERE id=?", (sid,))
                st.rerun()
    with right:
        st.subheader(f"👥 Списък · {len(students)}")
        search = st.text_input("🔎 Търси ученик", placeholder="Започнете да пишете име…")
        agg = grades.groupby("student").grade.agg(["mean", "count"])
        df = students.copy()
        df["Среден успех"] = df.name.map(agg["mean"]).round(2)
        df["Брой оценки"] = df.name.map(agg["count"]).fillna(0).astype(int)
        df["Оценка"] = df["Среден успех"].map(grade_word)
        df = df.rename(columns={"name": "Ученик", "class_name": "Клас"})
        if search:
            df = df[df["Ученик"].str.contains(search, case=False)]
        df.insert(0, "№", range(1, len(df) + 1))
        st.dataframe(df[["№", "Ученик", "Клас", "Среден успех", "Оценка", "Брой оценки"]], hide_index=True,
                     width="stretch", height=420,
                     column_config={"Среден успех": st.column_config.ProgressColumn(
                         "Среден успех", min_value=2, max_value=6, format="%.2f")})

    st.subheader("🔍 Профил на ученик")
    who = st.selectbox("Избери ученик", students["name"], key="profile")
    g = grades[grades.student == who]
    c = st.columns(3)
    kpi(c[0], "Среден успех", f"{g.grade.mean():.2f}" if len(g) else "-", grade_word(g.grade.mean()) if len(g) else "", True)
    kpi(c[1], "Брой оценки", len(g), "във всички предмети")
    kpi(c[2], "Шестици", int((g.grade == 6).sum()), "отлични оценки")
    st.write("")
    cols = st.columns(2)
    for i, (_, sb) in enumerate(subjects.iterrows()):
        sg = g[g.subject == sb["name"]]
        chips = "".join(chip(x) for x in sg.grade.tolist()) or "<span style='color:#8a958f'>няма оценки</span>"
        avg = f"{sg.grade.mean():.2f}" if len(sg) else "-"
        cols[i % 2].markdown(
            f"<div class='card' style='display:flex;justify-content:space-between;align-items:center'>"
            f"<div><b>{sb['icon']} {sb['name']}</b><br>{chips}</div>"
            f"<div style='font-size:1.4rem;font-weight:800;color:#0f4c45'>{avg}</div></div>",
            unsafe_allow_html=True,
        )


def page_grades(students, subjects, grades):
    hero("Оценки", "Въвеждайте оценки и следете минимума по всеки предмет.", "📝")
    st.subheader("Нова оценка")
    with st.form("new_grade", clear_on_submit=True):
        a, b, c = st.columns(3)
        s = a.selectbox("Ученик", students["name"])
        sb = b.selectbox("Предмет", subjects["name"])
        g = c.selectbox("Оценка", [6, 5, 4, 3, 2], format_func=lambda x: f"{x} · {GRADE_WORDS[x]}")
        d, n = st.columns([1, 2])
        dt = d.date_input("Дата", value=date.today())
        note = n.text_input("Бележка (по желание)", placeholder="Контролно, устно изпитване…")
        if st.form_submit_button("💾 Запиши оценката"):
            run("INSERT INTO grades(student_id, subject_id, grade, grade_date, note) VALUES (?,?,?,?,?)",
                (int(students[students.name == s].id.iloc[0]), int(subjects[subjects.name == sb].id.iloc[0]),
                 int(g), dt.isoformat(), note))
            st.success(f"Записано: {s} · {sb} · {g}")
            st.rerun()

    st.divider()
    st.subheader("📚 Успех по предмет за ученик")
    who = st.selectbox("Избери ученик", students["name"], key="grades_who")
    gg = grades[grades.student == who]
    cols = st.columns(5)
    for i, (_, sb) in enumerate(subjects.iterrows()):
        sg = gg[gg.subject == sb["name"]]
        ok = len(sg) >= sb.min_grades
        avg = f"{sg.grade.mean():.2f}" if len(sg) else "-"
        status = (f"<span class='ok'>✔ {len(sg)} от мин. {sb.min_grades}</span>" if ok
                  else f"<span class='warn'>✖ {len(sg)} от мин. {sb.min_grades}</span>")
        cols[i % 5].markdown(
            f"<div class='subj-card'><div class='t'>{sb['icon']} {sb['name']}</div>"
            f"<div class='avg'>{avg}</div>{''.join(chip(x) for x in sg.grade)}<br>{status}</div>",
            unsafe_allow_html=True,
        )

    st.divider()
    st.subheader("🗂️ Всички оценки")
    f1, f2 = st.columns(2)
    fs = f1.selectbox("Филтър по предмет", ["Всички"] + subjects["name"].tolist())
    fw = f2.selectbox("Филтър по ученик", ["Всички"] + students["name"].tolist())
    view = grades
    if fs != "Всички":
        view = view[view.subject == fs]
    if fw != "Всички":
        view = view[view.student == fw]
    st.dataframe(
        view.rename(columns={"student": "Ученик", "subject": "Предмет", "grade": "Оценка",
                             "grade_date": "Дата", "note": "Бележка"})[["Ученик", "Предмет", "Оценка", "Дата", "Бележка"]],
        hide_index=True, width="stretch", height=380,
    )
    with st.expander("🗑️ Изтриване на грешно въведена оценка"):
        if view.empty:
            st.write("Няма оценки.")
        else:
            opts = {f"#{r.id} · {r.student} · {r.subject} · {r.grade} · {r.grade_date}": int(r.id)
                    for r in view.head(200).itertuples()}
            pick = st.selectbox("Оценка", list(opts))
            if st.button("Изтрий оценката"):
                run("DELETE FROM grades WHERE id=?", (opts[pick],))
                st.rerun()


def page_subjects(students, subjects, grades):
    hero("Предмети и уроци", "Минимален брой оценки за срока и дневник на преподадения материал.", "📚")
    left, right = st.columns(2)
    with left:
        st.subheader("➕ Добави предмет")
        with st.form("add_subj", clear_on_submit=True):
            n = st.text_input("Име на предмет")
            ic = st.text_input("Иконка (емоджи)", value="📘")
            m = st.number_input("Минимален брой оценки за срока", min_value=1, max_value=10, value=2)
            if st.form_submit_button("Добави предмет") and n.strip():
                try:
                    run("INSERT INTO subjects(name, icon, min_grades) VALUES (?,?,?)", (n.strip(), ic, int(m)))
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Такъв предмет вече съществува.")
        st.subheader("Предмети и минимум оценки")
        avg = grades.groupby("subject").grade.mean()
        html = "<div class='card'>"
        for _, sb in subjects.iterrows():
            a = avg.get(sb["name"])
            a_txt = f"{a:.2f}" if a is not None and not pd.isna(a) else "-"
            html += (f"<div class='leader'><div class='pos'>{sb['icon']}</div><div class='nm'>{sb['name']}"
                     f"<div style='font-weight:400;color:#6b7b77;font-size:.8rem'>минимум {sb.min_grades} оценки</div></div>"
                     f"<b style='color:#0f4c45'>{a_txt}</b></div>")
        st.markdown(html + "</div>", unsafe_allow_html=True)
        with st.expander("⚙️ Промени минимум или изтрий предмет"):
            sel = st.selectbox("Предмет", subjects["name"], key="subj_edit")
            row = subjects[subjects.name == sel].iloc[0]
            nm = st.number_input("Нов минимум", 1, 10, int(row.min_grades))
            a, b = st.columns(2)
            if a.button("Запази минимума"):
                run("UPDATE subjects SET min_grades=? WHERE id=?", (int(nm), int(row.id)))
                st.rerun()
            if b.button("Изтрий предмета"):
                run("DELETE FROM subjects WHERE id=?", (int(row.id),))
                st.rerun()
    with right:
        st.subheader("🧑‍🏫 Добави проведен урок")
        with st.form("lesson", clear_on_submit=True):
            sb = st.selectbox("Предмет", subjects["name"])
            dt = st.date_input("Дата на урока", value=date.today())
            topic = st.text_input("Тема на урока")
            hw = st.text_area("Домашна работа")
            if st.form_submit_button("Запиши урок") and topic.strip():
                run("INSERT INTO lessons(subject_id, lesson_date, topic, homework) VALUES (?,?,?,?)",
                    (int(subjects[subjects.name == sb].id.iloc[0]), dt.isoformat(), topic.strip(), hw.strip()))
                st.rerun()
        st.subheader("Последни уроци")
        les = q("""SELECT l.lesson_date, s.name AS subject, s.icon, l.topic, l.homework
                   FROM lessons l JOIN subjects s ON s.id=l.subject_id ORDER BY l.lesson_date DESC, l.id DESC LIMIT 10""")
        if les.empty:
            st.info("Все още няма записани уроци.")
        for r in les.itertuples():
            st.markdown(
                f"<div class='card'><div style='color:#8a958f;font-size:.8rem'>{r.lesson_date} · {r.icon} {r.subject}</div>"
                f"<b>{r.topic}</b><br><span style='font-size:.9rem'>🏠 {r.homework or 'няма'}</span></div>",
                unsafe_allow_html=True,
            )


def page_ranking(students, subjects, grades):
    hero("Класация на класа", "Подреждане по среден успех от всички въведени оценки.", "🏆")
    rk = ranking(grades)
    if rk.empty:
        st.info("Няма оценки.")
        return
    podium = st.columns(3)
    medals = ["🥇", "🥈", "🥉"]
    for i, col in enumerate(podium):
        if i < len(rk):
            r = rk.iloc[i]
            col.markdown(
                f"<div class='kpi {'accent' if i == 0 else ''}' style='text-align:center'>"
                f"<div style='font-size:2.6rem'>{medals[i]}</div><div class='label'>{i + 1}. място</div>"
                f"<div style='font-size:1.25rem;font-weight:800;color:#000000'>{r['Ученик']}</div>"
                f"<div class='value'>{r['Среден успех']:.2f}</div><div class='hint'>{r['Оценки']} оценки</div></div>",
                unsafe_allow_html=True,
            )
    st.write("")
    rk["Оценка"] = rk["Среден успех"].map(grade_word)
    st.dataframe(rk, hide_index=True, width="stretch", height=600,
                 column_config={"Среден успех": st.column_config.ProgressColumn(
                     "Среден успех", min_value=2, max_value=6, format="%.2f")})
    st.caption("Учениците без оценки не участват. При равен успех по-напред е ученикът с повече оценки.")

    st.subheader("📚 Класация по предмет")
    sb = st.selectbox("Предмет", subjects["name"], key="rank_subj")
    st.dataframe(ranking(grades[grades.subject == sb]), hide_index=True, width="stretch")


def style_fig(fig):
    """Светла графика с тъмен текст, независимо от темата на браузъра."""
    fig.update_layout(template="plotly_white", paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
                      font=dict(family="Manrope", color="#000000", size=13),
                      legend=dict(font=dict(color="#000000")))
    fig.update_xaxes(tickfont=dict(color="#000000"), title_font=dict(color="#000000"), gridcolor="#eee9dc")
    fig.update_yaxes(tickfont=dict(color="#000000"), title_font=dict(color="#000000"), gridcolor="#eee9dc")
    return fig


def page_stats(students, subjects, grades):
    hero("Статистика", "Анализ на успеха по ученици и предмети.", "📊")
    c = st.columns(4)
    kpi(c[0], "Общ среден успех", f"{grades.grade.mean():.2f}", "от всички оценки", True)
    kpi(c[1], "Шестици", int((grades.grade == 6).sum()), "отлични оценки")
    kpi(c[2], "Двойки", int((grades.grade == 2).sum()), "слаби оценки")
    m = missing_grades(students, subjects, grades)
    kpi(c[3], "Липсващи оценки", int(m["Още нужни"].sum()) if not m.empty else 0, "до минимума")
    st.write("")

    l, r = st.columns(2)
    by_s = grades.groupby("subject").grade.mean().round(2).sort_values().reset_index()
    fig = px.bar(by_s, x="grade", y="subject", orientation="h", text="grade",
                 color="grade", color_continuous_scale=["#f97316", "#eab308", "#14b8a6", "#0f766e"],
                 range_color=[3, 6], labels={"grade": "Среден успех", "subject": ""})
    fig.update_layout(height=430, coloraxis_showscale=False, plot_bgcolor="#fff", paper_bgcolor="#fff",
                      margin=dict(l=10, r=10, t=10, b=10), xaxis_range=[2, 6], font_family="Manrope")
    with l:
        st.subheader("Среден успех по предмет")
        st.plotly_chart(style_fig(fig), width="stretch", theme=None)
    dist = grades.grade.value_counts().reindex([6, 5, 4, 3, 2], fill_value=0).reset_index()
    dist.columns = ["Оценка", "Брой"]
    dist["Име"] = dist["Оценка"].map(lambda x: f"{x} · {GRADE_WORDS[x]}")
    fig2 = px.pie(dist, names="Име", values="Брой", hole=.55, color="Име",
                  color_discrete_map={f"{k} · {GRADE_WORDS[k]}": GRADE_COLORS[k] for k in GRADE_COLORS})
    fig2.update_traces(sort=False, direction="clockwise")  # легенда отгоре надолу: 6, 5, 4, 3, 2
    fig2.update_layout(legend=dict(traceorder="normal"), height=430, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="#fff", font_family="Manrope")
    with r:
        st.subheader("Разпределение на оценките")
        st.plotly_chart(style_fig(fig2), width="stretch", theme=None)

    st.subheader("🗺️ Карта на успеха (ученик × предмет)")
    rk_all = ranking(grades)
    view = st.radio("Покажи", ["Топ 30", "Последните 30", "Избрани ученици"], horizontal=True, key="heat_view")
    if view == "Топ 30":
        chosen = rk_all["Ученик"].head(30).tolist()
    elif view == "Последните 30":
        chosen = rk_all["Ученик"].tail(30).tolist()
    else:
        chosen = st.multiselect("Ученици", students["name"].tolist(),
                                default=rk_all["Ученик"].head(5).tolist(), key="heat_pick")
    if not chosen:
        st.info("Изберете поне един ученик.")
        chosen = rk_all["Ученик"].head(1).tolist()
    pv = (grades[grades.student.isin(chosen)]
          .pivot_table(index="student", columns="subject", values="grade", aggfunc="mean").round(2)
          .reindex(chosen))
    fig3 = px.imshow(pv, color_continuous_scale=["#e11d48", "#f97316", "#eab308", "#22c55e", "#059669"],
                     zmin=2, zmax=6, aspect="auto", text_auto=".1f")
    fig3.update_layout(height=max(260, 26 * len(pv) + 160), margin=dict(l=10, r=10, t=10, b=10), font_family="Manrope",
                       xaxis_title="", yaxis_title="")
    style_fig(fig3)
    fig3.update_yaxes(ticksuffix="\u00a0" * 5)  # разстояние между имената и квадратчетата
    st.plotly_chart(fig3, width="stretch", theme=None)

    st.subheader("📌 Кой има нужда от още оценки?")
    if m.empty:
        st.success("Всички ученици имат минимума оценки по всички предмети.")
    else:
        st.dataframe(m, hide_index=True, width="stretch")

    st.subheader("📅 Седмична класация")
    wr, _, start, end = weekly(grades)
    st.caption(f"Период: {start:%d.%m.%Y} – {end:%d.%m.%Y}")
    if wr.empty:
        st.info("Тази седмица още няма оценки.")
    else:
        st.dataframe(wr, hide_index=True, width="stretch")


def page_giti(students, subjects, grades):
    hero("GITI · твоят учителски асистент", "Помощ с дневника, класации, отчети и липсващи оценки.", "🦉")
    st.markdown(
        "<div class='giti-head'><div class='giti-ava'>🦉</div><div><div class='name'>GITI</div>"
        "<div class='status'>● на линия · асистент на учителя</div>"
        "<div style='font-size:.85rem;color:#6b7b77'>Пиши на български с нормални изречения. "
        "GITI чете данните в дневника и отговаря веднага.</div></div></div>",
        unsafe_allow_html=True,
    )
    st.caption("GITI работи без API ключ, с вградени правила върху базата с оценки. "
               "Не е генеративен AI модел и отговаря на въпроси, свързани с дневника.")

    if "giti_msgs" not in st.session_state:
        st.session_state.giti_msgs = [{"role": "assistant", "content":
            f"Здравейте! Аз съм **GITI** 🦉. Следя дневника на {CLASS_NAME}: {len(students)} ученици, "
            f"{len(subjects)} предмета и {len(grades)} оценки. С какво да помогна?"}]

    st.markdown("**Можеш да попиташ например:**")
    sugg = ["Кой е на първо място?", "Кой има най-висок успех по математика?", "Кой има нужда от още оценки?",
            f"Направи отчет за {students['name'].iloc[0]}", "Кой е ученик на седмицата?", "Направи седмичен отчет",
            "Кои ученици имат слаби оценки?", "Какъв е средният успех на класа?", "Помощ"]
    asked = None
    cols = st.columns(3)
    for i, s in enumerate(sugg):
        if cols[i % 3].button(s, key=f"sg{i}", width="stretch"):
            asked = s

    with st.expander("🖼️ Качи снимка на оценки"):
        up = st.file_uploader("Изображение на таблица, бележник или екранна снимка", type=["png", "jpg", "jpeg", "webp"])
        if up:
            st.image(up, width="stretch")
        with st.container(key="photo_form"):
            st.markdown("**Добави потвърдена оценка от снимката**")
            with st.form("img_grade", clear_on_submit=True):
                a, b, c, d = st.columns(4)
                s = a.selectbox("Ученик", students["name"], key="ig_s")
                sb = b.selectbox("Предмет", subjects["name"], key="ig_sb")
                g = c.selectbox("Оценка", [6, 5, 4, 3, 2], key="ig_g")
                dt = d.date_input("Дата", value=date.today(), key="ig_d")
                if st.form_submit_button("Добави оценката"):
                    run("INSERT INTO grades(student_id, subject_id, grade, grade_date, note) VALUES (?,?,?,?,?)",
                        (int(students[students.name == s].id.iloc[0]), int(subjects[subjects.name == sb].id.iloc[0]),
                         int(g), dt.isoformat(), "Добавена от снимка"))
                    st.session_state.giti_msgs.append({"role": "assistant",
                        "content": f"✅ Записах **{g}** по **{sb}** на **{s}** ({dt:%d.%m.%Y})."})
                    st.rerun()

    if st.button("🧹 Изчисти разговора"):
        del st.session_state.giti_msgs
        st.rerun()

    typed = st.chat_input("Напиши въпрос към GITI…")
    question = typed or asked
    if question:
        st.session_state.giti_msgs.append({"role": "user", "content": question})
        st.session_state.giti_msgs.append({"role": "assistant",
                                           "content": giti_answer(question, students, subjects, grades)})

    for m in st.session_state.giti_msgs:
        with st.chat_message(m["role"], avatar="🦉" if m["role"] == "assistant" else "🧑‍🏫"):
            st.markdown(m["content"])


# ---------------------------------------------------------------------------
# Главна част
# ---------------------------------------------------------------------------
init_db()
students, subjects, grades = load_all()

PAGES = {
    "🏠  Начало": page_home,
    "🎒  Ученици": page_students,
    "📝  Оценки": page_grades,
    "📚  Предмети и уроци": page_subjects,
    "🏆  Класация": page_ranking,
    "📊  Статистика": page_stats,
    "🦉  GITI асистент": page_giti,
}

with st.sidebar:
    st.markdown("<div class='brand'>GITI <span>Дневник</span></div>"
                "<div class='brand-sub'>учителската стая онлайн</div>", unsafe_allow_html=True)
    st.write("")
    choice = st.radio("Навигация", list(PAGES), label_visibility="collapsed")
    st.markdown(
        f"<div class='side-card'>🏫 Клас: <b>{CLASS_NAME}</b><br>👥 Ученици: <b>{len(students)}</b><br>"
        f"📚 Предмети: <b>{len(subjects)}</b><br>📅 {date.today():%d.%m.%Y}</div>"
        "<div class='side-card'>🦉 <b>Съвет от GITI:</b><br>Питай ме „Кой има нужда от още оценки?“ "
        "преди края на срока.</div>",
        unsafe_allow_html=True,
    )
    st.caption("Локално приложение · SQLite")

PAGES[choice](students, subjects, grades)
