import sqlite3
import re
from datetime import date, datetime, timedelta

import pandas as pd
import streamlit as st
from PIL import Image

DB_PATH = "uchitelski_dnevnik.db"

st.set_page_config(
    page_title="GITI • Учителски дневник",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- Дизайн --------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');
:root { --ink:#172033; --muted:#758097; --line:#e5eaf3; --blue:#536dfe; --bg:#f3f6fc; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:var(--bg); color:var(--ink); }
[data-testid="stSidebar"] {
    background:linear-gradient(180deg,#151c2d 0%,#202c48 100%);
    min-width:300px !important; width:300px !important;
}
[data-testid="stSidebar"] * { color:#edf1ff !important; }
[data-testid="stSidebar"] .stRadio label {
    padding:10px 12px; border-radius:12px; font-size:15px !important;
    font-weight:700; min-height:44px;
}
[data-testid="stSidebar"] .stRadio label:hover { background:#ffffff14; }
.block-container { padding:2rem 2.5rem 3rem; max-width:1600px; }
h1,h2,h3 { font-family:'Manrope',sans-serif !important; letter-spacing:-.03em; }
.hero {
    background:linear-gradient(120deg,#202b49,#536dfe); padding:28px 32px;
    border-radius:22px; color:white; margin-bottom:24px;
    box-shadow:0 14px 34px #26375a25;
}
.hero h1 { color:white; margin:0 0 6px; font-size:30px; }
.hero p { color:#e0e7ff; margin:0; }
.metric-card {
    background:white; border:1px solid var(--line); padding:18px 20px;
    border-radius:17px; box-shadow:0 4px 16px #18284a08; min-height:108px;
}
.metric-label { color:#7b8498; font-size:12px; font-weight:800; }
.metric-value { color:#182238; font-size:28px; font-weight:800; margin-top:6px; }
.metric-note { color:#98a1b2; font-size:12px; margin-top:2px; }
.panel { background:white; border:1px solid var(--line); padding:20px; border-radius:18px; }
.small-muted { color:#7d879a; font-size:13px; }
.stApp input, .stApp textarea, [data-baseweb="select"] > div,
[data-testid="stDateInput"] input, [data-testid="stNumberInput"] input {
    background:#fff !important; color:#1762c4 !important;
    -webkit-text-fill-color:#1762c4 !important;
    border:1.5px solid #9bbce8 !important; border-radius:10px !important;
    opacity:1 !important;
}
.stApp input::placeholder, .stApp textarea::placeholder {
    color:#6f91bd !important; -webkit-text-fill-color:#6f91bd !important;
}
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p, label, legend {
    color:#263653 !important; opacity:1 !important; font-weight:650 !important;
}
.stButton > button, .stFormSubmitButton > button {
    background:#263653 !important; color:white !important; border:0 !important;
    border-radius:11px !important; font-size:14px !important;
    font-weight:800 !important; min-height:46px !important;
}
.stButton > button:hover, .stFormSubmitButton > button:hover { background:#405b91 !important; }
[data-testid="stFileUploader"] section {
    background:#eef3ff !important; border:2px dashed #647fbd !important;
    border-radius:14px !important;
}
[data-testid="stFileUploader"] section *, [data-testid="stFileUploader"] small,
[data-testid="stFileUploader"] span, [data-testid="stFileUploader"] p {
    color:#263653 !important; opacity:1 !important;
}
[data-testid="stAlert"] { background:white !important; border:1px solid #c9dcf5 !important; }
[data-testid="stAlert"] p, [data-testid="stAlert"] span { color:#1762c4 !important; }
[data-testid="stExpander"] { background:white !important; border:1px solid #d8e0ef !important; border-radius:14px !important; }
[data-testid="stExpander"] summary { background:#263653 !important; padding:13px !important; }
[data-testid="stExpander"] summary * { color:white !important; font-weight:800 !important; }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }

hr { border-color:var(--line); }

/* GITI - ТЪМЕН И ЧЕТИМ ЧАТ */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {
    background: linear-gradient(135deg, #172554, #263d68) !important;
    border: 1px solid #405b91 !important;
    border-radius: 18px !important;
    padding: 20px !important;
    margin: 14px 0 !important;
    box-shadow: 0 5px 18px #17255425 !important;
}

/* Бял текст във всички отговори на GITI */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

/* Златисти заглавия */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) h1,
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) h2,
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) h3 {
    color: #ffd166 !important;
    -webkit-text-fill-color: #ffd166 !important;
    font-weight: 800 !important;
}

/* По-четими таблици в отчетите */
[data-testid="stChatMessage"] table {
    width: 100% !important;
    border-collapse: collapse !important;
}

[data-testid="stChatMessage"] th,
[data-testid="stChatMessage"] td {
    color: #ffffff !important;
    border: 1px solid #647da8 !important;
    padding: 10px !important;
}

/* Зала на славата - светъл фон и тъмен текст */
[data-testid="stAlert"] {
    background: #e8efff !important;
    border: 1px solid #a9c4ed !important;
    border-radius: 12px !important;
}

[data-testid="stAlert"] p,
[data-testid="stAlert"] span {
    color: #263653 !important;
    -webkit-text-fill-color: #263653 !important;
}
</style>

""", unsafe_allow_html=True)


# -------------------- База данни --------------------
def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS students(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            class_name TEXT DEFAULT '9.Б',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS subjects(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            min_grades INTEGER NOT NULL DEFAULT 2
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS grades(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject_id INTEGER NOT NULL,
            grade REAL NOT NULL,
            grade_date TEXT NOT NULL,
            note TEXT DEFAULT '',
            FOREIGN KEY(student_id) REFERENCES students(id),
            FOREIGN KEY(subject_id) REFERENCES subjects(id)
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS lessons(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id INTEGER NOT NULL,
            lesson_date TEXT NOT NULL,
            topic TEXT NOT NULL,
            homework TEXT DEFAULT '',
            FOREIGN KEY(subject_id) REFERENCES subjects(id)
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS weekly_awards(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            week_start TEXT NOT NULL UNIQUE,
            week_end TEXT NOT NULL,
            student_id INTEGER,
            student_name TEXT NOT NULL,
            average REAL NOT NULL,
            grade_count INTEGER NOT NULL,
            award TEXT NOT NULL DEFAULT 'Златна звезда на GITI ⭐',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")

        # Прехвърля старите предварително създадени класове към 9.Б.
        c.execute("UPDATE students SET class_name='9.Б' WHERE class_name IN ('5.А','9.А')")

        if c.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
            names = [
                "Александър Петров", "Мария Иванова", "Георги Димитров",
                "Виктория Георгиева", "Никола Стоянов", "Елена Николова",
                "Даниел Христов", "София Тодорова", "Мартин Колев",
                "Анна Василева", "Иван Илиев", "Габриела Ангелова",
                "Борислав Дончев", "Рая Петрова", "Калоян Маринов",
                "Михаела Павлова", "Теодор Костов", "Ива Димова",
                "Кристиан Андреев", "Надежда Христова", "Самуил Василев",
                "Йоана Николова", "Петър Тодоров", "Александра Стоянова",
                "Димитър Киров", "Николета Иванова", "Стефан Георгиев"
            ]
            c.executemany(
                "INSERT INTO students(name,class_name) VALUES(?, '9.Б')",
                [(n,) for n in names]
            )

        if c.execute("SELECT COUNT(*) FROM subjects").fetchone()[0] == 0:
            c.executemany(
                "INSERT INTO subjects(name,min_grades) VALUES(?,?)",
                [
                    ("Български език и литература", 2),
                    ("Математика", 2), ("Английски език", 2),
                    ("История и цивилизации", 2),
                    ("География и икономика", 2),
                    ("Човекът и природата", 2),
                    ("Информационни технологии", 2),
                    ("Изобразително изкуство", 1),
                    ("Музика", 1), ("Физическо възпитание", 1)
                ]
            )


init_db()


def seed_demo_grades():
    """Добавя примерни оценки само ако дневникът все още няма нито една оценка."""
    with db() as c:
        if c.execute("SELECT COUNT(*) FROM grades").fetchone()[0] > 0:
            return

        student_rows = c.execute(
            "SELECT id, name FROM students WHERE class_name='9.Б' ORDER BY id"
        ).fetchall()
        subject_rows = c.execute(
            "SELECT id, name FROM subjects ORDER BY id"
        ).fetchall()

        if not student_rows or not subject_rows:
            return

        today = date.today()
        demo_rows = []

        # За всеки ученик се добавят между 2 и 6 примерни оценки.
        # Стойностите и датите са демонстрационни, не са реални оценки.
        for student_index, student in enumerate(student_rows):
            grade_count = 2 + (student_index % 5)  # 2, 3, 4, 5 или 6
            for grade_index in range(grade_count):
                subject = subject_rows[(student_index + grade_index) % len(subject_rows)]
                grade_value = 3 + ((student_index * 2 + grade_index * 3) % 4)
                grade_date = today - timedelta(days=(student_index + grade_index) % 7)
                note = "Примерна оценка за демонстрация"
                demo_rows.append((
                    int(student["id"]),
                    int(subject["id"]),
                    float(grade_value),
                    grade_date.isoformat(),
                    note,
                ))

        c.executemany(
            """INSERT INTO grades(student_id,subject_id,grade,grade_date,note)
               VALUES(?,?,?,?,?)""",
            demo_rows,
        )


seed_demo_grades()


def read_df(query, params=()):
    with db() as c:
        return pd.read_sql_query(query, c, params=params)


def students():
    return read_df("SELECT * FROM students ORDER BY name")


def subjects():
    return read_df("SELECT * FROM subjects ORDER BY name")


def grade_data():
    return read_df("""
        SELECT g.id, s.id student_id, s.name student, s.class_name,
               sub.id subject_id, sub.name subject, g.grade, g.grade_date, g.note
        FROM grades g
        JOIN students s ON s.id=g.student_id
        JOIN subjects sub ON sub.id=g.subject_id
        ORDER BY g.grade_date DESC, g.id DESC
    """)


def averages_by_student_subject():
    return read_df("""
        SELECT s.id student_id, s.name student, sub.id subject_id,
               sub.name subject, ROUND(AVG(g.grade),2) average,
               COUNT(g.id) grade_count
        FROM students s CROSS JOIN subjects sub
        LEFT JOIN grades g ON g.student_id=s.id AND g.subject_id=sub.id
        GROUP BY s.id, sub.id
    """)


def student_summary():
    st_df = students()
    d = grade_data()
    if d.empty:
        st_df["average"] = None
        st_df["grade_count"] = 0
        return st_df
    agg = d.groupby("student_id", as_index=False).agg(
        average=("grade", "mean"), grade_count=("grade", "count")
    )
    out = st_df.merge(agg, left_on="id", right_on="student_id", how="left")
    out["average"] = out["average"].round(2)
    out["grade_count"] = out["grade_count"].fillna(0).astype(int)
    return out


def add_grade(student_id, subject_id, grade, grade_date, note=""):
    with db() as c:
        c.execute(
            "INSERT INTO grades(student_id,subject_id,grade,grade_date,note) VALUES(?,?,?,?,?)",
            (int(student_id), int(subject_id), float(grade), str(grade_date), note)
        )


def metric(label, value, note=""):
    st.markdown(
        f'<div class="metric-card"><div class="metric-label">{label}</div>'
        f'<div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',
        unsafe_allow_html=True
    )


def header(title, subtitle):
    st.markdown(
        f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True
    )


def avg_text(value):
    return "—" if pd.isna(value) else f"{float(value):.2f}"


def week_range(reference=None):
    """Връща понеделник и неделя за седмицата на избраната дата."""
    reference = reference or date.today()
    monday = reference - timedelta(days=reference.weekday())
    sunday = monday + timedelta(days=6)
    return monday, sunday


def weekly_ranking(reference=None):
    """Класира учениците според оценките, поставени през текущата седмица."""
    start, end = week_range(reference)
    d = grade_data()
    if d.empty:
        return pd.DataFrame(), start, end
    d["grade_date"] = pd.to_datetime(d["grade_date"], errors="coerce").dt.date
    current = d[(d["grade_date"] >= start) & (d["grade_date"] <= end)]
    if current.empty:
        return pd.DataFrame(), start, end
    ranked = current.groupby(["student_id", "student"], as_index=False).agg(
        average=("grade", "mean"), grade_count=("grade", "count")
    )
    ranked["average"] = ranked["average"].round(2)
    ranked = ranked.sort_values(
        ["average", "grade_count", "student"], ascending=[False, False, True]
    ).reset_index(drop=True)
    return ranked, start, end


def save_weekly_award(reference=None):
    ranked, start, end = weekly_ranking(reference)
    if ranked.empty:
        return False, "Няма оценки за тази седмица, затова все още няма победител."
    winner = ranked.iloc[0]
    with db() as c:
        c.execute("""
            INSERT INTO weekly_awards
                (week_start,week_end,student_id,student_name,average,grade_count,award)
            VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(week_start) DO UPDATE SET
                week_end=excluded.week_end,
                student_id=excluded.student_id,
                student_name=excluded.student_name,
                average=excluded.average,
                grade_count=excluded.grade_count,
                award=excluded.award
        """, (
            start.isoformat(), end.isoformat(), int(winner["student_id"]),
            winner["student"], float(winner["average"]),
            int(winner["grade_count"]), "Златна звезда на GITI ⭐"
        ))
    return True, f"Победителят за седмицата е {winner['student']} със среден успех {winner['average']:.2f}."


def weekly_awards():
    return read_df("SELECT * FROM weekly_awards ORDER BY week_start DESC")


def student_report(student_name):
    summary = student_summary()
    match = summary[summary["name"] == student_name]
    if match.empty:
        return None
    sr = match.iloc[0]
    per = averages_by_student_subject()
    per = per[per["student"] == student_name]
    sub_df = subjects()
    lines = []
    for row in per.itertuples():
        minimum_row = sub_df[sub_df["id"] == row.subject_id]
        minimum = int(minimum_row.iloc[0]["min_grades"]) if not minimum_row.empty else 0
        extra = max(0, minimum - int(row.grade_count))
        line = f"- **{row.subject}:** среден успех {avg_text(row.average)}, оценки {row.grade_count}/{minimum}"
        if extra:
            line += f" — нужни са още {extra}"
        lines.append(line)
    return (
        f"### Отчет за {student_name}\n\n"
        f"**Общ среден успех:** {avg_text(sr.average)}  \n"
        f"**Брой оценки:** {int(sr.grade_count)}\n\n"
        f"**Резултати по предмети:**\n\n" + "\n".join(lines)
    )


# -------------------- GITI без API ключ --------------------
def giti_answer(prompt, students_df, subjects_df, grades_df, summary_df, subject_avgs):
    q = prompt.lower().strip()
    if not q:
        return "Напиши въпрос, за да ти помогна."

    # Седмична класация / награда
    if any(k in q for k in ["ученик на седмицата", "седмичен отчет", "отчет за седмицата", "кой се е справил най-добре тази седмица"]):
        ranked, start, end = weekly_ranking()
        if ranked.empty:
            return f"За периода {start:%d.%m.%Y} – {end:%d.%m.%Y} няма въведени оценки. Добави оценки с дати от тази седмица и попитай отново."
        lines = []
        for i, row in ranked.head(5).iterrows():
            medal = ["🥇", "🥈", "🥉"][i] if i < 3 else f"{i+1}."
            lines.append(f"{medal} **{row['student']}** — {row['average']:.2f} ({int(row['grade_count'])} оценки)")
        winner = ranked.iloc[0]
        return (
            f"## 🏆 Седмичен отчет на GITI\n"
            f"**Период:** {start:%d.%m.%Y} – {end:%d.%m.%Y}\n\n"
            + "\n".join(lines)
            + f"\n\n🎉 **Ученик на седмицата: {winner['student']}!**\n\n"
            f"Награда: **Златна звезда на GITI ⭐**\n\n"
            "Класирането използва средния успех от оценките, въведени през тази седмица. При равен успех предимство има ученикът с повече оценки."
        )

    if any(k in q for k in ["първо място", "класац", "най-висок успех", "лидер", "най-добър успех"]):
        if "по " in q:
            subject_query = q.split("по ", 1)[1].strip(" ?.! ")
            matches = subjects_df[subjects_df["name"].str.lower().str.contains(re.escape(subject_query), na=False)]
            if matches.empty:
                return "Не разпознах предмета. Провери името му в страницата „Предмети и уроци“."
            sub = matches.iloc[0]
            tmp = grades_df[grades_df["subject_id"] == sub["id"]]
            if tmp.empty:
                return f"Все още няма оценки по {sub['name']}."
            av = tmp.groupby(["student_id", "student"], as_index=False).grade.mean()
            av = av.sort_values("grade", ascending=False)
            first = av.iloc[0]
            return f"🥇 Най-висок среден успех по **{sub['name']}** има **{first['student']}** — **{first['grade']:.2f}**."
        ranked = summary_df.dropna(subset=["average"]).sort_values(
            ["average", "grade_count"], ascending=[False, False]
        )
        if ranked.empty:
            return "Все още няма оценки за класация."
        first = ranked.iloc[0]
        return f"🥇 На първо място е **{first['name']}** със среден успех **{first['average']:.2f}** от {int(first['grade_count'])} оценки."

    if any(k in q for k in ["още оцен", "минимум", "нужда от оцен", "липсващ"]):
        missing = []
        for row in subject_avgs.itertuples():
            minimum = int(subjects_df.loc[subjects_df.id == row.subject_id, "min_grades"].iloc[0])
            if row.grade_count < minimum:
                missing.append(
                    f"- **{row.student}** — {row.subject}: нужни са още **{minimum-row.grade_count}** (има {row.grade_count} от {minimum})."
                )
        return "### Ученици, които имат нужда от още оценки\n\n" + "\n".join(missing) if missing else "Всички ученици покриват минималния брой оценки по всички предмети."

    if any(k in q for k in ["отчет", "справка", "доклад"]):
        for name in students_df["name"].tolist():
            if name.lower() in q:
                return student_report(name)
        return "За индивидуален отчет напиши името и фамилията, например: „Направи отчет за Мария Иванова“."

    if any(k in q for k in ["колко оцен", "брой оцен"]):
        for subject_name in subjects_df["name"].tolist():
            if subject_name.lower() in q:
                count = int((grades_df["subject"] == subject_name).sum())
                return f"Има **{count}** въведени оценки по **{subject_name}** за целия клас."
        return f"В дневника има общо **{len(grades_df)}** въведени оценки. Посочи предмет, ако искаш справка само за него."

    if any(k in q for k in ["среден успех", "average", "средна оценка"]):
        for name in students_df["name"].tolist():
            if name.lower() in q:
                row = summary_df[summary_df["name"] == name].iloc[0]
                return f"Средният успех на **{name}** от всички въведени оценки е **{avg_text(row.average)}**."
        if grades_df.empty:
            return "Все още няма въведени оценки."
        return f"Средният успех на класа от всички въведени оценки е **{grades_df.grade.mean():.2f}**."

    if any(k in q for k in ["здравей", "здрасти", "привет", "hello"]):
        return "Здравей! Аз съм GITI. 😊 Мога да анализирам дневника, да правя отчети, класации и седмични награди."
    if any(k in q for k in ["помощ", "какво можеш", "команди", "как работиш"]):
        return (
            "Мога да:\n"
            "- показвам класацията на 9.Б и първото място;\n"
            "- намирам лидера по конкретен предмет;\n"
            "- проверявам кой има нужда от още оценки;\n"
            "- правя индивидуален отчет за ученик;\n"
            "- изчислявам среден успех и брой оценки;\n"
            "- правя седмичен отчет и определям ученик на седмицата;\n"
            "- давам златна звезда на седмичния победител.\n\n"
            "Мога да отговарям и на някои общи учебни въпроси, но работя без външен AI модел и не разбирам всяка свободна тема."
        )
    if any(k in q for k in ["фотосинтеза", "хлорофил"]):
        return "Фотосинтезата е процес, при който зелените растения използват светлинна енергия, вода и въглероден диоксид, за да образуват глюкоза и да отделят кислород. Тя протича основно в хлоропластите, където се намира хлорофилът."
    if "питагор" in q:
        return "Питагоровата теорема важи за правоъгълен триъгълник: **a² + b² = c²**, където c е хипотенузата."
    if "нютон" in q:
        return "Вторият закон на Нютон описва връзката между сила, маса и ускорение: **F = m · a**."
    if "столица на българия" in q:
        return "Столицата на България е **София**."
    if any(k in q for k in ["благодаря", "мерси"]):
        return "Моля! Радвам се, че съм полезен. 😊"
    if any(k in q for k in ["как си", "какво правиш"]):
        return "Добре съм и съм готов да помогна! 😊"
    return (
        "Разбирам въпроса ти, но тази версия на GITI работи с вградени правила и данните от дневника, "
        "а не с генеративен AI модел. Затова не мога надеждно да отговоря на всяка свободна тема. "
        "Опитай с „Какво можеш?“ или задай въпрос за оценките и учениците."
    )


# -------------------- Навигация --------------------
with st.sidebar:
    st.markdown("## 📚 GITI дневник")
    st.caption("ТВОЯТА УЧИТЕЛСКА СТАЯ")
    page = st.radio("НАВИГАЦИЯ", [
        "🏠 Начало", "👩‍🎓 Ученици", "📝 Оценки",
        "📖 Предмети и уроци", "🏆 Класация",
        "📊 Статистика", "🤖 GITI асистент"
    ])
    st.markdown("---")
    st.caption("Локално приложение • SQLite")
    st.caption("Клас: 9.Б")

students_df = students()
subjects_df = subjects()
grades_df = grade_data()
summary_df = student_summary()
subject_avgs = averages_by_student_subject()


# -------------------- Начало --------------------
if page == "🏠 Начало":
    header("Здравейте! 👋", "Вашият дигитален дневник — оценки, напредък и организация на едно място.")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric("УЧЕНИЦИ", len(students_df), "В активния клас")
    with c2:
        metric("ПРЕДМЕТИ", len(subjects_df), "В учебната програма")
    with c3:
        metric("ВЪВЕДЕНИ ОЦЕНКИ", len(grades_df), "Общо записани")
    with c4:
        metric("СРЕДЕН УСПЕХ", avg_text(grades_df.grade.mean() if not grades_df.empty else None), "За всички оценки")

    left, right = st.columns([1.25, 1])
    with left:
        st.subheader("Последно въведени оценки")
        if grades_df.empty:
            st.info("Все още няма оценки. Добавете първата от страницата „Оценки“.")
        else:
            recent = grades_df.head(7)[["student", "subject", "grade", "grade_date"]].copy()
            recent.columns = ["Ученик", "Предмет", "Оценка", "Дата"]
            st.dataframe(recent, use_container_width=True, hide_index=True)
    with right:
        st.subheader("Лидери в класа")
        ranked = summary_df.dropna(subset=["average"]).sort_values(
            ["average", "grade_count"], ascending=[False, False]
        ).head(5)
        if ranked.empty:
            st.info("Класацията ще се появи след въвеждане на оценки.")
        else:
            for i, row in enumerate(ranked.itertuples(), 1):
                medal = ["🥇", "🥈", "🥉", "4.", "5."][i - 1]
                st.markdown(f"**{medal} {row.name}**")
                st.progress(min(max(float(row.average) / 6, 0), 1),
                            text=f"Среден успех: {row.average:.2f} • {row.grade_count} оценки")

    st.markdown("---")
    st.subheader("🏆 Ученик на седмицата")
    weekly, week_start, week_end = weekly_ranking()
    if weekly.empty:
        st.info(f"Няма оценки за текущата седмица ({week_start:%d.%m.%Y} – {week_end:%d.%m.%Y}).")
    else:
        winner = weekly.iloc[0]
        st.success(f"Текущ лидер: {winner['student']} — {winner['average']:.2f} от {int(winner['grade_count'])} оценки.")
    if st.button("Запиши седмичния победител в Залата на славата"):
        ok, message = save_weekly_award()
        (st.success if ok else st.warning)(message)
        st.rerun()


# -------------------- Ученици --------------------
elif page == "👩‍🎓 Ученици":
    header("Ученици", "Управлявайте списъка на 9.Б и следете индивидуалния напредък.")
    a, b = st.columns([1, 1.5])
    with a:
        st.subheader("Добави ученик")
        with st.form("add_student", clear_on_submit=True):
            name = st.text_input("Име и фамилия")
            class_name = st.text_input("Клас", value="9.Б")
            submitted = st.form_submit_button("Добави ученик", type="primary")
            if submitted:
                if name.strip():
                    with db() as c:
                        c.execute("INSERT INTO students(name,class_name) VALUES(?,?)",
                                  (name.strip(), class_name.strip() or "9.Б"))
                    st.success("Ученикът е добавен.")
                    st.rerun()
                else:
                    st.warning("Въведете име.")
    with b:
        st.subheader(f"Списък на учениците · {len(students_df)}")
        search = st.text_input("🔎 Търси ученик", placeholder="Започнете да пишете име...")
        view = students_df.copy()
        if search:
            view = view[view.name.str.contains(search, case=False, na=False)]
        view = view.merge(summary_df[["id", "average", "grade_count"]], on="id", how="left")
        view["Среден успех"] = view.average.apply(avg_text)
        view["Брой оценки"] = view.grade_count.fillna(0).astype(int)
        st.dataframe(
            view[["name", "class_name", "Среден успех", "Брой оценки"]].rename(
                columns={"name": "Ученик", "class_name": "Клас"}
            ), use_container_width=True, hide_index=True
        )

    with st.expander("Редактирай или премахни ученик"):
        if not students_df.empty:
            sid = st.selectbox("Избери ученик", students_df.id,
                               format_func=lambda x: students_df.loc[students_df.id == x, "name"].iloc[0])
            selected = students_df[students_df.id == sid].iloc[0]
            new_name = st.text_input("Име", value=selected["name"], key="edit_student_name")
            new_class = st.text_input("Клас", value=selected["class_name"], key="edit_student_class")
            e1, e2 = st.columns(2)
            with e1:
                if st.button("Запази промените"):
                    with db() as c:
                        c.execute("UPDATE students SET name=?,class_name=? WHERE id=?",
                                  (new_name.strip(), new_class.strip(), int(sid)))
                    st.success("Промените са запазени.")
                    st.rerun()
            with e2:
                if st.button("Изтрий ученика"):
                    with db() as c:
                        c.execute("DELETE FROM grades WHERE student_id=?", (int(sid),))
                        c.execute("DELETE FROM weekly_awards WHERE student_id=?", (int(sid),))
                        c.execute("DELETE FROM students WHERE id=?", (int(sid),))
                    st.warning("Ученикът и свързаните му оценки са изтрити.")
                    st.rerun()


# -------------------- Оценки --------------------
elif page == "📝 Оценки":
    header("Оценки", "Въвеждайте оценки и виждайте средния успех по предмет веднага.")
    if students_df.empty or subjects_df.empty:
        st.warning("Добавете поне един ученик и един предмет.")
    else:
        with st.form("add_grade_form", clear_on_submit=True):
            st.subheader("Нова оценка")
            x1, x2, x3 = st.columns(3)
            with x1:
                sid = st.selectbox("Ученик", students_df.id,
                                   format_func=lambda x: students_df.loc[students_df.id == x, "name"].iloc[0])
            with x2:
                subid = st.selectbox("Предмет", subjects_df.id,
                                     format_func=lambda x: subjects_df.loc[subjects_df.id == x, "name"].iloc[0])
            with x3:
                grade = st.selectbox("Оценка", [2, 3, 4, 5, 6], index=3)
            x4, x5 = st.columns(2)
            with x4:
                gdate = st.date_input("Дата", value=date.today())
            with x5:
                note = st.text_input("Бележка (по желание)", placeholder="Контролно, устен отговор...")
            save = st.form_submit_button("💾 Запиши оценката", type="primary")
            if save:
                add_grade(sid, subid, grade, gdate, note.strip())
                st.success("Оценката е записана.")
                st.rerun()

    st.markdown("---")
    st.subheader("Среден успех по предмет")
    if not students_df.empty and not subjects_df.empty:
        chosen_student = st.selectbox(
            "Избери ученик за справка", students_df.id,
            format_func=lambda x: students_df.loc[students_df.id == x, "name"].iloc[0],
            key="grade_student_filter"
        )
        per = subject_avgs[subject_avgs.student_id == chosen_student].copy()
        per = per.merge(subjects_df[["id", "min_grades"]], left_on="subject_id", right_on="id", how="left")
        cols = st.columns(3)
        for i, row in enumerate(per.itertuples()):
            with cols[i % 3]:
                avg = "—" if pd.isna(row.average) else f"{row.average:.2f}"
                st.markdown(
                    f'<div class="metric-card"><div class="metric-label">{row.subject}</div>'
                    f'<div class="metric-value">{avg}</div>'
                    f'<div class="metric-note">{row.grade_count} от минимум {row.min_grades} оценки</div></div>',
                    unsafe_allow_html=True
                )

    st.markdown("---")
    st.subheader("Всички оценки")
    if grades_df.empty:
        st.info("Няма въведени оценки.")
    else:
        filter_subject = st.selectbox("Филтър по предмет", ["Всички"] + subjects_df.name.tolist())
        filter_student = st.selectbox("Филтър по ученик", ["Всички"] + students_df.name.tolist())
        filtered = grades_df.copy()
        if filter_subject != "Всички":
            filtered = filtered[filtered.subject == filter_subject]
        if filter_student != "Всички":
            filtered = filtered[filtered.student == filter_student]
        st.dataframe(
            filtered[["student", "subject", "grade", "grade_date", "note"]].rename(columns={
                "student": "Ученик", "subject": "Предмет", "grade": "Оценка",
                "grade_date": "Дата", "note": "Бележка"
            }), use_container_width=True, hide_index=True
        )
        with st.expander("Изтриване на грешно въведена оценка"):
            gid = st.selectbox(
                "Избери запис", filtered.id.tolist(),
                format_func=lambda x: (lambda r: f"#{r.id} · {r.student} · {r.subject} · {r.grade}")(
                    filtered[filtered.id == x].iloc[0])
            )
            if st.button("Изтрий избраната оценка"):
                with db() as c:
                    c.execute("DELETE FROM grades WHERE id=?", (int(gid),))
                st.success("Оценката е изтрита.")
                st.rerun()


# -------------------- Предмети и уроци --------------------
elif page == "📖 Предмети и уроци":
    header("Предмети и уроци", "Настройте минималния брой оценки и водете дневник на материала.")
    left, right = st.columns([1, 1.3])
    with left:
        st.subheader("Добави предмет")
        with st.form("add_subject", clear_on_submit=True):
            sname = st.text_input("Име на предмет")
            min_count = st.number_input("Минимален брой оценки за срока", 1, 20, 2)
            if st.form_submit_button("Добави предмет", type="primary"):
                if sname.strip():
                    try:
                        with db() as c:
                            c.execute("INSERT INTO subjects(name,min_grades) VALUES(?,?)",
                                      (sname.strip(), int(min_count)))
                        st.success("Предметът е добавен.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Този предмет вече съществува.")
                else:
                    st.warning("Въведете име на предмет.")
        st.subheader("Предмети и минимални оценки")
        for r in subjects_df.itertuples():
            st.markdown(f"**{r.name}** · минимум {r.min_grades}")
        with st.expander("Промени минимум или изтрий предмет"):
            if not subjects_df.empty:
                subid = st.selectbox(
                    "Предмет", subjects_df.id,
                    format_func=lambda x: subjects_df.loc[subjects_df.id == x, "name"].iloc[0],
                    key="subject_edit"
                )
                min_new = st.number_input(
                    "Нов минимален брой", 1, 20,
                    int(subjects_df.loc[subjects_df.id == subid, "min_grades"].iloc[0])
                )
                if st.button("Запази минимума"):
                    with db() as c:
                        c.execute("UPDATE subjects SET min_grades=? WHERE id=?", (int(min_new), int(subid)))
                    st.rerun()
                if st.button("Изтрий предмета"):
                    with db() as c:
                        c.execute("DELETE FROM grades WHERE subject_id=?", (int(subid),))
                        c.execute("DELETE FROM lessons WHERE subject_id=?", (int(subid),))
                        c.execute("DELETE FROM subjects WHERE id=?", (int(subid),))
                    st.warning("Предметът и свързаните записи са изтрити.")
                    st.rerun()

    with right:
        st.subheader("Добави проведен урок")
        if not subjects_df.empty:
            with st.form("add_lesson", clear_on_submit=True):
                lesson_sub = st.selectbox(
                    "Предмет", subjects_df.id,
                    format_func=lambda x: subjects_df.loc[subjects_df.id == x, "name"].iloc[0]
                )
                lesson_date = st.date_input("Дата на урока", value=date.today(), key="lesson_date")
                topic = st.text_input("Тема на урока")
                homework = st.text_area("Домашна работа")
                if st.form_submit_button("Запиши урок", type="primary"):
                    if topic.strip():
                        with db() as c:
                            c.execute(
                                "INSERT INTO lessons(subject_id,lesson_date,topic,homework) VALUES(?,?,?,?)",
                                (int(lesson_sub), str(lesson_date), topic.strip(), homework.strip())
                            )
                        st.success("Урокът е записан.")
                        st.rerun()
                    else:
                        st.warning("Въведете тема.")
        st.subheader("Последни уроци")
        lesson_df = read_df("""
            SELECT l.id,sub.name subject,l.lesson_date,l.topic,l.homework
            FROM lessons l JOIN subjects sub ON sub.id=l.subject_id
            ORDER BY l.lesson_date DESC,l.id DESC
        """)
        if lesson_df.empty:
            st.info("Все още няма записани уроци.")
        else:
            st.dataframe(
                lesson_df[["subject", "lesson_date", "topic", "homework"]].rename(columns={
                    "subject": "Предмет", "lesson_date": "Дата",
                    "topic": "Тема", "homework": "Домашна работа"
                }), use_container_width=True, hide_index=True
            )


# -------------------- Класация --------------------
elif page == "🏆 Класация":
    header("Класация на класа", "Подреждане по среден успех от всички въведени оценки.")
    ranked = summary_df.dropna(subset=["average"]).sort_values(
        ["average", "grade_count"], ascending=[False, False]
    ).reset_index(drop=True)
    if ranked.empty:
        st.info("Класацията ще се попълни автоматично, когато въведете оценки.")
    else:
        top = ranked.iloc[0]
        st.markdown(
            f'<div class="panel"><div class="small-muted">🥇 ПЪРВО МЯСТО В КЛАСА</div>'
            f'<h2>{top["name"]}</h2><div class="metric-value">{top["average"]:.2f} / 6.00</div>'
            f'<div class="small-muted">{int(top["grade_count"])} въведени оценки</div></div>',
            unsafe_allow_html=True
        )
        table = ranked.copy()
        table.insert(0, "Място", range(1, len(table) + 1))
        table["Среден успех"] = table.average.round(2)
        table["Оценки"] = table.grade_count
        st.dataframe(
            table[["Място", "name", "Среден успех", "Оценки"]].rename(columns={"name": "Ученик"}),
            use_container_width=True, hide_index=True
        )
    st.caption("Учениците без оценки не участват. При равен среден успех предимство има ученикът с повече оценки.")


# -------------------- Статистика --------------------
elif page == "📊 Статистика":
    header("Статистика", "Анализ на успеха по ученици и предмети.")
    if grades_df.empty:
        st.info("Добавете оценки, за да се появят статистиките.")
    else:
        a, b, c = st.columns(3)
        with a:
            metric("ОБЩ СРЕДЕН УСПЕХ", f"{grades_df.grade.mean():.2f}", "От всички оценки")
        with b:
            metric("НАЙ-ВИСОКА ОЦЕНКА", f"{grades_df.grade.max():.0f}", "Максимална записана оценка")
        with c:
            metric("НАЙ-НИСКА ОЦЕНКА", f"{grades_df.grade.min():.0f}", "Минимална записана оценка")
        l, r = st.columns(2)
        with l:
            st.subheader("Среден успех по предмет")
            bysub = grades_df.groupby("subject", as_index=False).grade.mean().sort_values("grade", ascending=False)
            bysub["grade"] = bysub.grade.round(2)
            st.bar_chart(bysub.set_index("subject"))
            st.dataframe(
                bysub.rename(columns={"subject": "Предмет", "grade": "Среден успех"}),
                hide_index=True, use_container_width=True
            )
        with r:
            st.subheader("Разпределение на оценките")
            dist = grades_df.grade.value_counts().reindex([2, 3, 4, 5, 6], fill_value=0)
            dist = dist.rename_axis("Оценка").reset_index(name="Брой")
            st.bar_chart(dist.set_index("Оценка"))
            st.dataframe(dist, hide_index=True, use_container_width=True)

        st.subheader("Кой има нужда от още оценки?")
        missing = []
        for row in subject_avgs.itertuples():
            minimum = int(subjects_df.loc[subjects_df.id == row.subject_id, "min_grades"].iloc[0])
            if row.grade_count < minimum:
                missing.append({
                    "Ученик": row.student, "Предмет": row.subject,
                    "Има": row.grade_count, "Минимум": minimum,
                    "Още нужни": minimum - row.grade_count
                })
        if missing:
            st.dataframe(pd.DataFrame(missing), hide_index=True, use_container_width=True)
        else:
            st.success("Всички ученици имат необходимия минимален брой оценки по всички предмети.")

        st.markdown("---")
        st.subheader("Седмична класация")
        weekly, start, end = weekly_ranking()
        st.caption(f"Период: {start:%d.%m.%Y} – {end:%d.%m.%Y}")
        if weekly.empty:
            st.info("Няма оценки за текущата седмица.")
        else:
            st.dataframe(
                weekly.rename(columns={"student": "Ученик", "average": "Среден успех",
                                       "grade_count": "Брой оценки"}),
                hide_index=True, use_container_width=True
            )


# -------------------- GITI асистент --------------------
elif page == "🤖 GITI асистент":
    header("GITI — твоят учителски асистент", "Помощ с дневника, класации, отчети и учебни въпроси.")
    st.markdown("""
    <div class="panel">
      <h3 style="margin-top:0">💬 Попитай GITI</h3>
      <p class="small-muted">Пиши на български с нормални изречения. GITI може да анализира данните в дневника,
      да прави индивидуални и седмични отчети и да проверява нуждата от оценки.</p>
    </div>
    """, unsafe_allow_html=True)
    st.caption("GITI работи без API ключ чрез вградени правила и локалната база данни. Това не е генеративен AI модел и не може да отговори надеждно на всяка свободна тема.")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    st.markdown("**Можеш да попиташ например:**")
    examples = [
        "Кой е на първо място?",
        "Кой има най-висок успех по математика?",
        "Кой има нужда от още оценки?",
        "Направи отчет за Мария Иванова",
        "Кой е ученик на седмицата?",
        "Направи седмичен отчет"
    ]
    excols = st.columns(3)
    for i, example in enumerate(examples):
        with excols[i % 3]:
            if st.button(example, key=f"example_{i}", use_container_width=True):
                st.session_state["giti_prompt"] = example

    with st.expander("📷 Качи снимка на оценки", expanded=True):
        uploaded = st.file_uploader(
            "Избери изображение на таблица, бележник или екранна снимка",
            type=["png", "jpg", "jpeg", "webp"], key="grade_image"
        )
        if uploaded:
            try:
                img = Image.open(uploaded)
                st.image(img, caption="Качено изображение", width=420)
                st.info("Използвай снимката като справка и провери внимателно числата. GITI не записва автоматично оценки от изображение, за да не въведе грешни данни.")
            except Exception:
                st.error("Файлът не може да бъде отворен като изображение.")

        st.markdown("**Добави потвърдена оценка от снимката**")
        if not students_df.empty and not subjects_df.empty:
            with st.form("image_grade_entry"):
                isid = st.selectbox(
                    "Ученик", students_df.id,
                    format_func=lambda x: students_df.loc[students_df.id == x, "name"].iloc[0],
                    key="img_sid"
                )
                isub = st.selectbox(
                    "Предмет", subjects_df.id,
                    format_func=lambda x: subjects_df.loc[subjects_df.id == x, "name"].iloc[0],
                    key="img_sub"
                )
                igrade = st.selectbox("Оценка", [2, 3, 4, 5, 6], key="img_grade")
                idate = st.date_input("Дата", value=date.today(), key="img_date")
                if st.form_submit_button("Запиши потвърдената оценка", type="primary"):
                    add_grade(isid, isub, igrade, idate, "Въведена след проверка на снимка")
                    st.success("Оценката е добавена.")
                    st.rerun()

    st.markdown("---")
    for item in st.session_state.chat_history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])

    prompt = st.chat_input("Напиши въпрос на български — за дневника или друга тема...")
    if "giti_prompt" in st.session_state:
        prompt = st.session_state.pop("giti_prompt")

    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        answer = giti_answer(prompt, students_df, subjects_df, grades_df, summary_df, subject_avgs)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
        st.rerun()

    if st.button("Изчисти разговора"):
        st.session_state.chat_history = []
        st.rerun()

    st.markdown("---")
    st.subheader("🏅 Зала на славата")
    awards = weekly_awards()
    if awards.empty:
        st.info("Все още няма записани седмични победители. Попитай GITI за седмичен отчет и запиши победителя от началната страница.")
    else:
        display_awards = awards[["week_start", "week_end", "student_name", "average", "grade_count", "award"]].copy()
        display_awards.columns = ["Начало на седмицата", "Край на седмицата", "Победител", "Среден успех", "Оценки", "Награда"]
        st.dataframe(display_awards, use_container_width=True, hide_index=True)
        wins = awards.groupby("student_name").size().sort_values(ascending=False).reset_index(name="Брой победи")
        st.markdown("**Най-много седмични награди**")
        st.dataframe(wins, use_container_width=True, hide_index=True)
