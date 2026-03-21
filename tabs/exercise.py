import streamlit as st
from src.database import get_random_quiz, save_log

def render_exercise(db):
    if "current_quiz" not in st.session_state:
        st.session_state.current_quiz = get_random_quiz(db)
        st.session_state.answered = False

    q = st.session_state.current_quiz
    if not q:
        st.write("問題がありません。管理者画面から追加してください。")
        return

    st.subheader(f"📖 {q['law_name']} {q['article_title']}")
    st.info(q['question_text'])

    ans_data = q['answer_json']
    user_inputs = {}
    cols = st.columns(len(ans_data))
    for i, label in enumerate(ans_data.keys()):
        user_inputs[label] = cols[i].text_input(label, key=f"ex_{q['id']}_{i}")

    if st.button("回答する"):
        st.session_state.answered = True
        correct = all([user_inputs[l].strip() == v.strip() for l, v in ans_data.items()])
        save_log(db, q['id'], q['law_name'], correct)
        if correct: st.success("正解！")
        else:
            st.error("不正解...")
            st.json(ans_data)

    if st.session_state.answered and st.button("次の問題"):
        st.session_state.current_quiz = get_random_quiz(db)
        st.session_state.answered = False
        st.rerun()
