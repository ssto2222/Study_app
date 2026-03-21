import streamlit as st
import re
from src.database import get_random_quiz

def render_exercise(db):
    if "current_quiz" not in st.session_state or st.session_state.current_quiz is None:
        st.session_state.current_quiz = get_random_quiz(db)
        st.session_state.answered = False
        st.session_state.user_answer = None

    quiz = st.session_state.current_quiz
    if not quiz:
        st.warning("問題が見つかりません。")
        return

    st.caption(f"📍 {quiz['law_name']} / {quiz['article_title']}")
    
    # 数字の強調
    display_text = re.sub(r'(\d+(?:日|ヶ月|箇月|年|分|割|％|%|以上|以下|未満|を超える))', r'**\1**', quiz['question_text'])
    st.info(display_text)

    # --- 形式に応じたUIと判定 ---
    if quiz['quiz_type'] == "true_false":
        render_true_false(quiz)
    else:
        render_selection(quiz)

def render_true_false(quiz):
    """◯×式のUI"""
    if not st.session_state.answered:
        col1, col2 = st.columns(2)
        with col1:
            if st.button("◯ 正しい", use_container_width=True):
                finish_quiz("◯", quiz['answer_data']['correct_answer'])
        with col2:
            if st.button("× 誤り", use_container_width=True):
                finish_quiz("×", quiz['answer_data']['correct_answer'])
    else:
        show_explanation(quiz)

def render_selection(quiz):
    """選択式（穴埋め）のUI"""
    holes = quiz['answer_data'].get('holes', [])
    if not st.session_state.answered:
        # 穴埋め回答用セレクトボックス
        user_ans = {}
        for h in holes:
            user_ans[h['label']] = st.selectbox(f"{h['label']} に入る語句は？", options=["選択してください"] + h['choices'])
        
        if st.button("回答確定"):
            # 全ての穴が埋まっているか確認
            if all(v != "選択してください" for v in user_ans.values()):
                # 正誤判定（すべて一致で正解とする簡易ロジック）
                correct_count = sum(1 for h in holes if user_ans[h['label']] == h['answer'])
                is_all_correct = (correct_count == len(holes))
                st.session_state.user_answer = "◯" if is_all_correct else "×"
                st.session_state.answered = True
                st.rerun()
            else:
                st.error("全ての空欄を選択してください。")
    else:
        show_explanation(quiz)

def finish_quiz(user_choice, correct_choice):
    st.session_state.user_answer = user_choice
    st.session_state.answered = True
    st.rerun()

def show_explanation(quiz):
    """共通の解説表示"""
    # ◯×か選択式かで正解の出し方を変える
    if quiz['quiz_type'] == "true_false":
        correct_ans = quiz['answer_data']['correct_answer']
        is_correct = (st.session_state.user_answer == correct_ans)
    else:
        # 選択式は上で判定済み
        is_correct = (st.session_state.user_answer == "◯")
        correct_ans = "（選択肢を確認してください）"

    if is_correct:
        st.success("✨ 正解！")
    else:
        st.error(f"残念... 正解は 「{correct_ans}」 でした")

    # 共通の解説文表示
    if quiz['quiz_type'] == "selection":
        for h in quiz['answer_data']['holes']:
            st.write(f"🔹 **{h['label']}**: {h['answer']}")
    else:
        st.warning(f"💡 **解説**: {quiz['answer_data'].get('explanation', '条文通りの内容です。')}")

    if st.button("次の問題へ"):
        st.session_state.current_quiz = None
        st.rerun()
