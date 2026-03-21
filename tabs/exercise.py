import streamlit as st
import re
from src.database import get_subject_stats, get_random_quiz_by_subject, save_log

def render_exercise(db):
    if "active_subject" not in st.session_state: st.session_state.active_subject = None

    if st.session_state.active_subject is None:
        st.title("📚 科目別トレーニング")
        stats = get_subject_stats(db)
        if not stats:
            st.info("管理画面から問題を生成してください。")
            return
        cols = st.columns(2)
        for i, (sub, data) in enumerate(stats.items()):
            with cols[i % 2]:
                with st.container(border=True):
                    st.subheader(sub)
                    st.write(f"📈 総数: {data['total']} / ❌ ミス: {data['miss']}")
                    st.progress(data['progress'])
                    if st.button(f"{sub}を開始", key=f"s_{sub}", use_container_width=True):
                        st.session_state.active_subject, st.session_state.current_quiz = sub, None
                        st.rerun()
    else:
        render_quiz_screen(db)

def render_quiz_screen(db):
    if st.button("⬅️ 戻る"):
        st.session_state.active_subject, st.session_state.current_quiz = None, None
        st.rerun()

    if st.session_state.get("current_quiz") is None:
        st.session_state.current_quiz = get_random_quiz_by_subject(db, st.session_state.active_subject)
        st.session_state.answered = False

    quiz = st.session_state.current_quiz
    # 強調表示ロジック
    q_text = quiz['question_text']
    q_text = re.sub(r'(\d+(?:日|ヶ月|年|％|%|以上|以下|未満|を超える))', r'**\1**', q_text)
    if quiz['quiz_type'] == "selection": q_text = q_text.replace("【 A 】", ":red[**【 A 】**]")

    st.markdown(f'<div style="background:#f0f2f6;padding:20px;border-left:5px solid #ff4b4b;border-radius:10px">{q_text}</div>', unsafe_allow_html=True)
    
    with st.expander("💡 Tips (ヒント)"):
        st.write(quiz['answer_data'].get('tips', '精読しましょう。'))

    if not st.session_state.answered:
        c1, c2 = st.columns(2)
        if c1.button("◯ 正しい", use_container_width=True): process_ans(db, "◯", quiz)
        if c2.button("× 誤り", use_container_width=True): process_ans(db, "×", quiz)
    else:
        ans = quiz['answer_data']['correct_answer']
        if st.session_state.user_answer == ans: st.success("✨ 正解！")
        else:
            st.error(f"❌ 不正解... 正解は「{ans}」")
            st.warning(f"💡 解説: {quiz['answer_data']['explanation']}")
        if st.button("次へ", type="primary"):
            st.session_state.current_quiz = None
            st.rerun()

def process_ans(db, ua, q):
    st.session_state.user_answer, st.session_state.answered = ua, True
    save_log(db, q['id'], q['law_name'], ua == q['answer_data']['correct_answer'])
    st.rerun()
