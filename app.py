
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
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            st.error("Проблем при зареждането на данните.")
    return {
        "students": [],
        "lessons": [],
        "grades": []
    }
def get_school_context():

    context = "Информация от училищния дневник:\n"

    context += "\nУЧЕНИЦИ:\n"

    for s in data["students"]:
        context += (
            f"- {s['name']}, клас {s['class']}, "
            f"среден успех {get_average(s['id'])}\n"
        )

    context += "\nОЦЕНКИ:\n"

    for g in data["grades"]:
        context += (
            f"- {get_student_name(g['student_id'])}: "
            f"{g['subject']} - {g['grade']}\n"
        )

    context += "\nУРОЦИ:\n"
"🤖 AI Асистент"

# ---------------- AI CHATBOT ----------------

elif page == "🤖 AI Асистент":

    st.header("🤖 AI Асистент на учителя")

    st.write(
        "Здравейте! Аз съм вашият AI помощник. "
        "Можете да ме питате за училище, ученици и оценки."
    )

    if "ai_history" not in st.session_state:
        st.session_state.ai_history = []

    for message in st.session_state.ai_history:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Напишете вашия въпрос...")

    if question:

        st.session_state.ai_history.append({
            "role": "user",
            "content": question
        })

        with st.spinner("AI мисли..."):

            try:
                tokenizer, model = load_ai_model()

                school_context = get_school_context()

                messages = [
                    {
                        "role": "system",
                        "content": (
                            "Ти си полезен AI помощник на учител. "
                            "Отговаряй на български език. "
                            "Помагай с училищни въпроси. "
                            "Когато отговаряш за ученици и оценки, "
                            "използвай предоставените данни. "
                            "Не измисляй оценки или ученици.\n\n"
                            + school_context
                        )
                    }
                ]

                messages.extend(
                    st.session_state.ai_history[-8:]
                )

                prompt = tokenizer.apply_chat_template(
                    messages,
                    tokenize=False,
                    add_generation_prompt=True
                )

                inputs = tokenizer(
                    prompt,
                    return_tensors="pt",
                    truncation=True,
                    max_length=2048
                )

                with torch.no_grad():

                    output = model.generate(
                        **inputs,
                        max_new_tokens=180,
                        do_sample=True,
                        temperature=0.7,
                        top_p=0.9,
                        pad_token_id=tokenizer.eos_token_id
                    )

                answer = tokenizer.decode(
                    output[0][inputs["input_ids"].shape[1]:],
                    skip_special_tokens=True
                )

                if not answer.strip():
                    answer = "Не успях да генерирам отговор. Опитайте отново."

            except Exception as e:
                answer = f"Възникна грешка при AI модела: {e}"

        st.session_state.ai_history.append({
            "role": "assistant",
            "content": answer
        })

        st.rerun()

    if st.button("🗑️ Изчисти разговора"):

        st.session_state.ai_history = []
        st.rerun()

    for l in data["lessons"]:
        context += f"- {l['title']}, предмет {l['subject']}\n"

    return context

def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


data = load_data()
# ---------------- LOCAL AI MODEL ----------------

@st.cache_resource
def load_ai_model():

    model_name = "Qwen/Qwen2.5-0.5B-Instruct"

    tokenizer = AutoTokenizer.from_pretrained(model_name)

    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=torch.float32
    )

    model.to("cpu")
    model.eval()

    return tokenizer, model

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


# ---------------- HOME ----------------

if page == "🏠 Начало":

    st.header("Добре дошли в учителския дневник!")

    col1, col2, col3 = st.columns(3)

    col1.metric("👨‍🎓 Ученици", len(data["students"]))
    col2.metric("📖 Уроци", len(data["lessons"]))
    col3.metric("📝 Оценки", len(data["grades"]))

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
        for g in data["grades"][-5:][::-1]:
            st.write(
                f"👤 {get_student_name(g['student_id'])} "
                f"— {g['subject']} — оценка: {g['grade']}"
            )
    else:
        st.info("Все още няма добавени оценки.")


# ---------------- STUDENTS ----------------

elif page == "👨‍🎓 Ученици":

    st.header("👨‍🎓 Управление на ученици")

    # ADD STUDENT

    st.subheader("➕ Добавяне на ученик")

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

    # STUDENT LIST

    st.divider()
    st.subheader("📋 Списък с ученици")

    if data["students"]:

        df = pd.DataFrame([
            {
                "ID": s["id"],
                "Име": s["name"],
                "Клас": s["class"],
                "Среден успех": get_average(s["id"])
            }
            for s in data["students"]
        ])

        st.dataframe(df, use_container_width=True)

    else:
        st.info("Няма добавени ученици.")

    # DELETE STUDENT

    st.divider()
    st.subheader("🗑️ Изтриване на ученик")

    if data["students"]:

        student_to_delete = st.selectbox(
            "Избери ученик за изтриване",
            data["students"],
            format_func=lambda s: (
                f"{s['name']} ({s['class']}) - ID: {s['id']}"
            ),
            key="delete_student"
        )

        confirm_delete = st.checkbox(
            "Потвърждавам, че искам да изтрия този ученик.",
            key="confirm_delete_student"
        )

        if st.button("🗑️ Изтрий ученика", type="primary"):

            if confirm_delete:

                student_id = student_to_delete["id"]

                data["students"] = [
                    s for s in data["students"]
                    if s["id"] != student_id
                ]

                data["grades"] = [
                    g for g in data["grades"]
                    if g["student_id"] != student_id
                ]

                save_data()
                st.success("Ученикът и неговите оценки са изтрити!")
                st.rerun()

            else:
                st.warning("Първо потвърди изтриването.")

    else:
        st.info("Няма ученици за изтриване.")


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

    st.divider()
    st.subheader("📚 Всички уроци")

    if data["lessons"]:

        for i, lesson in enumerate(data["lessons"]):

            with st.expander(lesson["title"]):

                st.write("Предмет:", lesson["subject"])
                st.write("Описание:", lesson["description"])

                if st.button("🗑️ Изтрий урок", key=f"delete_lesson_{i}"):

                    data["lessons"].pop(i)
                    save_data()
                    st.rerun()

    else:
        st.info("Няма добавени уроци.")


# ---------------- GRADES ----------------

elif page == "📝 Оценки":

    st.header("📝 Управление на оценки")

    if not data["students"]:

        st.warning("Първо трябва да добавиш ученици.")

    else:

        st.subheader("➕ Добавяне на оценка")

        with st.form("grade_form"):

            student_options = {
                f"{s['name']} ({s['class']}) - ID: {s['id']}": s["id"]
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

    # ALL GRADES

    st.divider()
    st.subheader("📋 Всички оценки")

    if data["grades"]:

        for i, g in enumerate(data["grades"]):

            col1, col2 = st.columns([4, 1])

            col1.write(
                f"👤 {get_student_name(g['student_id'])} "
                f"| {g['subject']} | Оценка: {g['grade']}"
            )

            if col2.button("🗑️", key=f"delete_grade_{i}"):

                data["grades"].pop(i)
                save_data()
                st.rerun()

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
                f"🥇 Най-висок успех: {best['Ученик']}\n\n"
                f"Среден успех: {best['Среден успех']}"
            )

        with col2:

            st.warning(
                f"📉 Най-нисък успех: {worst['Ученик']}\n\n"
                f"Среден успех: {worst['Среден успех']}"
            )

    else:
        st.info("Няма ученици с въведени оценки.")


# ---------------- STATISTICS ----------------

elif page == "📊 Статистика":

    st.header("📊 Статистика на класа")

    if data["grades"]:

        all_grades = [
            g["grade"] for g in data["grades"]
        ]

        col1, col2, col3 = st.columns(3)

        col1.metric("Най-висока оценка", max(all_grades))
        col2.metric("Най-ниска оценка", min(all_grades))

        col3.metric(
            "Средна оценка",
            round(sum(all_grades) / len(all_grades), 2)
        )

        st.divider()
        st.subheader("📚 Средни оценки по предмети")

        grades_df = pd.DataFrame(data["grades"])

        subject_stats = grades_df.groupby(
            "subject"
        )["grade"].mean()

        st.bar_chart(subject_stats)

        st.divider()
        st.subheader("👨‍🎓 Сравнение между учениците")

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
