import streamlit as st
import re
from src.database import get_subject_stats, get_random_quiz_by_subject, save_log

def render_exercise(db):
    if "active_subject" not in st.session_state:
        st.session_state.active_subject = None

    # --- A. 科目選択画面 ---
    if st.session_state.active_subject is None:
        st.title("📚 科目別トレーニング")
        stats = get_subject_stats(db)
        
        if not stats:
            st.warning("問題がありません。管理者画面で生成してください。")
            return

        cols = st.columns(2) # 2列で表示
        for i, (sub, data) in enumerate(stats.items()):
            with cols[i % 2]:
                with st.container(border=True):
                    st.subheader(sub)
                    st.write(f"📈 総数: {data['total']}問 / ❌ ミス: {data['miss']}問")
                    st.progress(data['progress'])
                    st.caption(f"消化率: {int(data['progress']*100)}%")
                    
                    if st.button(f"{sub}を開始", key=f"start_{sub}", use_container_width=True):
                        st.session_state.active_subject = sub
                        st.session_state.current_quiz = None
                        st.rerun()

    # --- B. 演習画面 ---
    else:
        subject = st.session_state.active_subject
        if st.button("⬅️ 科目一覧に戻る"):
            st.session_state.active_subject = None
            st.session_state.current_quiz = None
            st.rerun()
            
        if st.session_state.get("current_quiz") is None:
            quiz = get_random_quiz_by_subject(db, subject)
            if quiz:
                st.session_state.current_quiz = quiz
                st.session_state.answered = False
            else:
                st.error("問題が見つかりません")
                return

        quiz = st.session_state.current_quiz
        # 数字の太字化
        display_text = re.sub(r'(\d+(?:日|ヶ月|年|％|%|以上|以下))', r'**\1**', quiz['question_text'])
        st.info(display_text)

        if not st.session_state.get("answered"):
            c1, c2 = st.columns(2)
            if c1.button("◯ 正しい", use_container_width=True):
                finish_quiz(db, "◯", quiz)
            if c2.button("× 誤り", use_container_width=True):
                finish_quiz(db, "×", quiz)
        else:
            ans = quiz['answer_data']['correct_answer']
            if st.session_state.user_answer == ans:
                st.success("✨ 正解！")
            else:
                st.error(f"残念... 正解は「{ans}」")
                st.warning(f"💡 解説: {quiz['answer_data']['explanation']}")
            
            if st.button("次の問題へ", type="primary"):
                st.session_state.current_quiz = None
                st.rerun()

def finish_quiz(db, user_ans, quiz):
    st.session_state.user_answer = user_ans
    st.session_state.answered = True
    is_correct = (user_ans == quiz['answer_data']['correct_answer'])
    save_log(db, quiz['id'], quiz['law_name'], is_correct)
    st.rerun()
