

import streamlit as st
import pandas as pd
import json
import os
import torch

from transformers import AutoTokenizer, AutoModelForCausalLM

# =====================================
# НАСТРОЙКИ
# =====================================

st.set_page_config(
    page_title="Учителски дневник",
    page_icon="📚",
    layout="wide"
)

DATA_FILE = "school_data.json"
MODEL_NAME = "Qwen/Qwen2.5-0.5B-Instruct"


# =====================================
# ЗАРЕЖДАНЕ И ЗАПАЗВАНЕ НА ДАННИ
# =====================================

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)

            return {
                "students": saved.get("students", []),
                "lessons": saved.get("lessons", []),
                "grades": saved.get("grades", [])
            }
        except (json.JSONDecodeError, OSError):
            st.error("Грешка при зареждане на данните.")

    return {
        "students": [],
        "lessons": [],
        "grades": []
    }


def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


data = load_data()


# =====================================
# ПОМОЩНИ ФУНКЦИИ
# =====================================

def get_average(student_id):
    grades = [
        g["grade"]
        for g in data["grades"]
        if g["student_id"] == student_id
    ]

    if not grades:
        return 0

    return round(sum(grades) / len(grades), 2)


def get_student_name(student_id):
    for student in data["students"]:
        if student["id"] == student_id:
            return student["name"]

    return "Неизвестен ученик"


def get_ranking():
    ranking = []

    for student in data["students"]:
        avg = get_average(student["id"])

        if avg > 0:
            ranking.append({
                "Име": student["name"],
                "Клас": student["class"],
                "Среден успех": avg
            })

    return sorted(
        ranking,
        key=lambda x: x["Среден успех"],
        reverse=True
    )


# =====================================
# AI ЧАТБОТ - TRANSFORMERS
# =====================================

@st.cache_resource
def load_ai_model():

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_NAME
    )

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        torch_dtype=torch.float32
    )

    model.to("cpu")
    model.eval()

    return tokenizer, model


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

    for l in data["lessons"]:
        context += (
            f"- {l['title']}, предмет {l['subject']}\n"
        )

    return context


def generate_ai_response():

    tokenizer, model = load_ai_model()

    messages = [
        {
            "role": "system",
            "content": (
                "Ти си AI помощник на учител. "
                "Говориш на български език. "
                "Отговаряй ясно, кратко и любезно. "
                "Помагай с училищни въпроси, "
                "уроци, упражнения и идеи за преподаване. "
                "Използвай информацията от дневника, "
                "когато те питат за ученици и оценки. "
                "Не измисляй ученици и оценки.\n\n"
                + get_school_context()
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
        outputs = model.generate(
            **inputs,
            max_new_tokens=180,
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
            pad_token_id=tokenizer.eos_token_id
        )

    generated = outputs[
        0,
        inputs["input_ids"].shape[1]:
    ]

    return tokenizer.decode(
        generated,
        skip_special_tokens=True
    ).strip()


# =====================================
# МЕНЮ
# =====================================

st.sidebar.title("📚 УЧИТЕЛСКИ ДНЕВНИК")

page = st.sidebar.radio(
    "Избери страница:",
    [
        "🏠 Начало",
        "👨‍🎓 Ученици",
        "📖 Уроци",
        "📝 Оценки",
        "🏆 Класация",
        "📊 Статистика",
        "🤖 AI Чатбот"
    ]
)


# =====================================
# НАЧАЛО
# =====================================

if page == "🏠 Начало":

    st.title("📚 Учителски дневник")

    st.write("Добре дошли във вашето приложение!")

    col1, col2, col3 = st.columns(3)

    col1.metric("Ученици", len(data["students"]))
    col2.metric("Уроци", len(data["lessons"]))
    col3.metric("Оценки", len(data["grades"]))

    ranking = get_ranking()

    if ranking:
        avg = round(
            sum(x["Среден успех"] for x in ranking)
            / len(ranking), 2
        )

        st.metric("Среден успех на класа", avg)

    st.divider()

    st.subheader("Последни оценки")

    for g in data["grades"][-5:][::-1]:
        st.write(
            f"{get_student_name(g['student_id'])} "
            f"— {g['subject']} — **{g['grade']}**"
        )


# =====================================
# УЧЕНИЦИ
# =====================================

elif page == "👨‍🎓 Ученици":

    st.title("👨‍🎓 Ученици")

    st.subheader("Добавяне на ученик")

    with st.form("student_form"):

        name = st.text_input("Име и фамилия")
        student_class = st.text_input("Клас")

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

    st.divider()

    st.subheader("Списък с ученици")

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

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("Изтриване на ученик")

        selected = st.selectbox(
            "Избери ученик",
            data["students"],
            format_func=lambda s:
                f"{s['name']} ({s['class']}) - ID {s['id']}"
        )

        confirm = st.checkbox("Потвърждавам изтриването")

        if st.button("🗑️ Изтрий ученика"):

            if confirm:

                student_id = selected["id"]

                data["students"] = [
                    s for s in data["students"]
                    if s["id"] != student_id
                ]

                data["grades"] = [
                    g for g in data["grades"]
                    if g["student_id"] != student_id
                ]

                save_data()
                st.success("Ученикът е изтрит!")
                st.rerun()

            else:
                st.warning("Потвърди изтриването.")

    else:
        st.info("Няма добавени ученици.")


# =====================================
# УРОЦИ
# =====================================

elif page == "📖 Уроци":

    st.title("📖 Уроци")

    with st.form("lesson_form"):

        title = st.text_input("Заглавие на урока")
        subject = st.text_input("Предмет")
        description = st.text_area("Описание")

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
                st.warning("Попълни заглавие и предмет.")

    st.divider()

    for i, lesson in enumerate(data["lessons"]):

        with st.expander(lesson["title"]):

            st.write("Предмет:", lesson["subject"])
            st.write("Описание:", lesson["description"])

            if st.button("Изтрий урок", key=f"lesson_{i}"):

                data["lessons"].pop(i)
                save_data()
                st.rerun()


# =====================================
# ОЦЕНКИ
# =====================================

elif page == "📝 Оценки":

    st.title("📝 Оценки")

    if data["students"]:

        with st.form("grade_form"):

            options = {
                f"{s['name']} ({s['class']}) ID:{s['id']}":
                s["id"]
                for s in data["students"]
            }

            selected = st.selectbox(
                "Ученик",
                list(options.keys())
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
                        "student_id": options[selected],
                        "subject": subject.strip(),
                        "grade": grade
                    })

                    save_data()
                    st.success("Оценката е записана!")
                    st.rerun()

                else:
                    st.warning("Въведи предмет.")

    else:
        st.warning("Първо добави ученик.")

    st.divider()

    st.subheader("Всички оценки")

    for i, g in enumerate(data["grades"]):

        col1, col2 = st.columns([5, 1])

        col1.write(
            f"{get_student_name(g['student_id'])} "
            f"| {g['subject']} | Оценка: {g['grade']}"
        )

        if col2.button("🗑️", key=f"grade_{i}"):

            data["grades"].pop(i)
            save_data()
            st.rerun()


# =====================================
# КЛАСАЦИЯ
# =====================================

elif page == "🏆 Класация":

    st.title("🏆 Класация")

    ranking = get_ranking()

    if ranking:

        st.dataframe(
            pd.DataFrame(ranking),
            use_container_width=True,
            hide_index=True
        )

        st.success(
            f"🥇 Най-висок успех: {ranking[0]['Име']} "
            f"({ranking[0]['Среден успех']})"
        )

        st.warning(
            f"📉 Най-нисък успех: {ranking[-1]['Име']} "
            f"({ranking[-1]['Среден успех']})"
        )

    else:
        st.info("Няма оценки за класиране.")


# =====================================
# СТАТИСТИКА
# =====================================

elif page == "📊 Статистика":

    st.title("📊 Статистика")

    if data["grades"]:

        grades = [g["grade"] for g in data["grades"]]

        col1, col2, col3 = st.columns(3)

        col1.metric("Най-висока оценка", max(grades))
        col2.metric("Най-ниска оценка", min(grades))
        col3.metric(
            "Средна оценка",
            round(sum(grades) / len(grades), 2)
        )

        st.subheader("Оценки по предмети")

        grades_df = pd.DataFrame(data["grades"])

        st.bar_chart(
            grades_df.groupby("subject")["grade"].mean()
        )

        st.subheader("Среден успех на учениците")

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
        st.info("Няма въведени оценки.")


# =====================================
# AI ЧАТБОТ
# =====================================

elif page == "🤖 AI Чатбот":

    st.title("🤖 AI Асистент на госпожата")

    st.write(
        "Здравейте! Можете да ме питате за ученици, "
        "оценки, уроци или да поискате идеи за преподаване."
    )

    st.info(
        "Локален AI модел Qwen. Не се използва API ключ."
    )

    if "ai_history" not in st.session_state:
        st.session_state.ai_history = []

    for message in st.session_state.ai_history:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Напишете съобщение...")

    if question:

        st.session_state.ai_history.append({
            "role": "user",
            "content": question
        })

        with st.spinner("AI подготвя отговор..."):

            try:
                answer = generate_ai_response()

                if not answer:
                    answer = "Не успях да генерирам отговор."

            except Exception as error:
                answer = f"Грешка: {error}"

        st.session_state.ai_history.append({
            "role": "assistant",
            "content": answer
        })

        st.rerun()

    if st.button("Изчисти разговора"):

        st.session_state.ai_history = []
        st.rerun()
