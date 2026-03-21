import streamlit as st
from src.database import get_random_quiz, save_log

def render_exercise(db):
    q = st.session_state.current_quiz
    
    # 共通のヘッダー情報
    st.caption(f"{q['law_name']} | {q['article_title']} | {'過去問' if q['is_past_exam'] else '予想問'}")
    st.markdown(f"#### {q['question_text']}")

    if q['quiz_type'] == 'selection':
        # --- 穴埋め式のUI (前回作成した5択) ---
        render_selection_ui(q)
        
    elif q['quiz_type'] == 'true_false':
        # --- ◯×式のUI ---
        ans_data = q['answer_data']
        col1, col2 = st.columns(2)
        user_ans = None
        with col1:
            if st.button("◯", use_container_width=True): user_ans = "◯"
        with col2:
            if st.button("×", use_container_width=True): user_ans = "×"
            
        if user_ans:
            if user_ans == ans_data['correct_answer']:
                st.success("正解！")
            else:
                st.error(f"不正解（正解は {ans_data['correct_answer']}）")
            st.info(f"【解説】\n{ans_data['explanation']}")