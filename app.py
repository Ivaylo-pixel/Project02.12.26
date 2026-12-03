
import streamlit as st
import pandas as pd
import json
import os

# ---------------- CONFIG ----------------

st.set_page_config(
    page_title="Учителски дневник",
    page_icon="📚",
    layout="wide"
)

st.title("📚 Учителски дневник")
st.caption("Система за управление на ученици, уроци и оценки")

DATA_FILE = "school_data.json"


# ---------------- DATA ----------------

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    return {
        "students": [],
        "lessons": [],
        "grades": []
    }


def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


data = load_data()


# ---------------- SIDEBAR ----------------

st.sidebar.title("📚 Меню")

page = st.sidebar.radio(
    "Избери страница:",
    [
        "🏠 Начало",
        "👨‍🎓 Ученици",
        "📖 Уроци",
        "📝 Оценки",
        "🏆 Класация",
        "📊 Статистика"
    ]
)


# ---------------- HELPERS ----------------

def get_average(student_id):
    grades = [
        g["grade"] for g in data["grades"]
        if g["student_id"] == student_id
    ]

    return round(sum(grades) / len(grades), 2) if grades else 0


def get_student_name(student_id):
    for student in data["students"]:
        if student["id"] == student_id:
            return student["name"]

    return "Неизвестен ученик"


# ---------------- HOME ----------------

if page == "🏠 Начало":

    st.header("Добре дошли в учителския дневник!")

    col1, col2, col3 = st.columns(3)

    col1.metric("👨‍🎓 Ученици", len(data["students"]))
    col2.metric("📖 Уроци", len(data["lessons"]))
    col3.metric("📝 Оценки", len(data["grades"]))

    if data["students"]:
        averages = [
            get_average(s["id"])
            for s in data["students"]
            if get_average(s["id"]) > 0
        ]

        if averages:
            st.metric(
                "Среден успех на класа",
                round(sum(averages) / len(averages), 2)
            )

    st.subheader("Последни оценки")

    if data["grades"]:
        recent = data["grades"][-5:][::-1]

        for g in recent:
            st.write(
                f"👤 {get_student_name(g['student_id'])} "
                f"— {g['subject']} — оценка: {g['grade']}"
            )
    else:
        st.info("Все още няма добавени оценки.")


# ---------------- STUDENTS ----------------

elif page == "👨‍🎓 Ученици":

    st.header("👨‍🎓 Управление на ученици")

    with st.form("student_form"):
        name = st.text_input("Име и фамилия")
        student_class = st.text_input("Клас (например 8А)")

        submitted = st.form_submit_button("Добави ученик")

        if submitted:
            if name.strip() and student_class.strip():
                new_id = max(
                    [s["id"] for s in data["students"]],
                    default=0
                ) + 1

                data["students"].append({
                    "id": new_id,
                    "name": name.strip(),
                    "class": student_class.strip()
                })

                save_data()
                st.success("Ученикът е добавен!")
                st.rerun()
            else:
                st.warning("Попълни всички полета.")

    st.subheader("Списък с ученици")

    if data["students"]:
        df = pd.DataFrame([
            {
                "Име": s["name"],
                "Клас": s["class"],
                "Среден успех": get_average(s["id"])
            }
            for s in data["students"]
        ])

        st.dataframe(df, use_container_width=True)
    else:
        st.info("Няма добавени ученици.")


# ---------------- LESSONS ----------------

elif page == "📖 Уроци":

    st.header("📖 Управление на уроци")

    with st.form("lesson_form"):
        title = st.text_input("Заглавие на урока")
        subject = st.text_input("Предмет")
        description = st.text_area("Описание на урока")

        submitted = st.form_submit_button("Добави урок")

        if submitted:
            if title.strip() and subject.strip():
                data["lessons"].append({
                    "title": title.strip(),
                    "subject": subject.strip(),
                    "description": description.strip()
                })

                save_data()
                st.success("Урокът е добавен!")
                st.rerun()
            else:
                st.warning("Въведи заглавие и предмет.")

    st.subheader("Всички уроци")

    for lesson in data["lessons"]:
        with st.expander(lesson["title"]):
            st.write("Предмет:", lesson["subject"])
            st.write("Описание:", lesson["description"])


# ---------------- GRADES ----------------

elif page == "📝 Оценки":

    st.header("📝 Добавяне на оценки")

    if not data["students"]:
        st.warning("Първо трябва да добавиш ученици.")
    else:
        with st.form("grade_form"):

            student_options = {
                f"{s['name']} ({s['class']})": s["id"]
                for s in data["students"]
            }

            selected_student = st.selectbox(
                "Избери ученик",
                list(student_options.keys())
            )

            subject = st.text_input("Предмет")

            grade = st.selectbox(
                "Оценка",
                [2, 3, 4, 5, 6]
            )

            submitted = st.form_submit_button("Запази оценката")

            if submitted:
                if subject.strip():
                    data["grades"].append({
                        "student_id": student_options[selected_student],
                        "subject": subject.strip(),
                        "grade": grade
                    })

                    save_data()
                    st.success("Оценката е записана!")
                    st.rerun()
                else:
                    st.warning("Въведи предмет.")

    st.subheader("Всички оценки")

    if data["grades"]:
        df = pd.DataFrame([
            {
                "Ученик": get_student_name(g["student_id"]),
                "Предмет": g["subject"],
                "Оценка": g["grade"]
            }
            for g in data["grades"]
        ])

        st.dataframe(df, use_container_width=True)
    else:
        st.info("Няма записани оценки.")


# ---------------- RANKING ----------------

elif page == "🏆 Класация":

    st.header("🏆 Класация на учениците")

    ranking = []

    for student in data["students"]:
        avg = get_average(student["id"])

        if avg > 0:
            ranking.append({
                "Ученик": student["name"],
                "Клас": student["class"],
                "Среден успех": avg
            })

    if ranking:
        df = pd.DataFrame(ranking)
        df = df.sort_values(
            by="Среден успех",
            ascending=False
        ).reset_index(drop=True)

        df.index += 1
        st.dataframe(df, use_container_width=True)

        best = df.iloc[0]
        worst = df.iloc[-1]

        col1, col2 = st.columns(2)

        with col1:
            st.success(
                f"🥇 Най-добър ученик: {best['Ученик']}\n\n"
                f"Среден успех: {best['Среден успех']}"
            )

        with col2:
            st.warning(
                f"📉 Най-нисък среден успех: {worst['Ученик']}\n\n"
                f"Среден успех: {worst['Среден успех']}"
            )

    else:
        st.info("Няма ученици с въведени оценки.")


# ---------------- STATISTICS ----------------

elif page == "📊 Статистика":

    st.header("📊 Статистика на класа")

    if data["grades"]:

        all_grades = [g["grade"] for g in data["grades"]]

        col1, col2, col3 = st.columns(3)

        col1.metric("Най-висока оценка", max(all_grades))
        col2.metric("Най-ниска оценка", min(all_grades))
        col3.metric(
            "Средна оценка",
            round(sum(all_grades) / len(all_grades), 2)
        )

        st.subheader("Оценки по предмети")

        df = pd.DataFrame(data["grades"])

        subject_stats = df.groupby("subject")["grade"].mean()

        st.bar_chart(subject_stats)

        st.subheader("Сравнение между учениците")

        student_stats = pd.DataFrame([
            {
                "Ученик": s["name"],
                "Среден успех": get_average(s["id"])
            }
            for s in data["students"]
            if get_average(s["id"]) > 0
        ])

        if not student_stats.empty:
            st.bar_chart(
                student_stats.set_index("Ученик")
            )

    else:
        st.info("Добави оценки, за да видиш статистиката.")

