import streamlit as st
import re
from src.database import get_random_quiz, save_log

def render_exercise(db):
    # 1. 問題の取得
    if "current_quiz" not in st.session_state or st.session_state.current_quiz is None:
        with st.spinner("次の方、どうぞ..."):
            st.session_state.current_quiz = get_random_quiz(db)
            st.session_state.answered = False
            st.session_state.user_answer = None

    quiz = st.session_state.current_quiz
    if not quiz:
        st.warning("問題が登録されていません。管理者画面で生成してください。")
        return

    st.caption(f"📍 {quiz['law_name']} / {quiz['article_title']} (難易度: {quiz['difficulty_rank']})")

    # --- 視覚的改善: 数字を太字にして強調 ---
    # 単位（日、月、年、%など）が続く数字を正規表現で太字にする
    display_text = re.sub(r'(\d+(?:日|ヶ月|箇月|年|分|割|％|%|以上|以下|未満|を超える))', r'**\1**', quiz['question_text'])

    # 問題文をカード形式で表示
    st.info(display_text)

    # 2. 回答アクション
    if not st.session_state.answered:
        col1, col2 = st.columns(2)
        with col1:
            if st.button("◯ 正しい", use_container_width=True):
                check_answer(db, "◯")
        with col2:
            if st.button("× 誤り", use_container_width=True):
                check_answer(db, "×")
    else:
        # --- 解説画面: ビフォーアフター比較 ---
        correct_ans = quiz['answer_data']['correct_answer']
        is_correct = st.session_state.user_answer == correct_ans

        if is_correct:
            st.success("✨ 正解！")
        else:
            st.error(f"残念... 正解は「{correct_ans}」です")

        # 比較用テーブル
        st.write("🔍 **間違い探しチェック**")
        
        # 「正しい条文」を推測（×の問題なら、解説文から逆算するか、本来の条文を表示）
        # ※現在は解説文に「正しくは〜」と入っているので、それを活用
        comparison_data = {
            "種別": ["出題された文章", "本来の正しい内容"],
            "内容": [quiz['question_text'], quiz['answer_data'].get('explanation', '条文通り')]
        }
        
        # ×問題の場合のみ比較表を出すと分かりやすい
        if correct_ans == "×":
            st.warning(f"💡 **ひっかけ箇所:** {quiz['answer_data']['explanation']}")
        
        if st.button("次の問題へ"):
            st.session_state.current_quiz = None
            st.rerun()

def check_answer(db, answer):
    st.session_state.user_answer = answer
    st.session_state.answered = True
    # ログ保存 (quiz_id, law_name, is_correct)
    quiz = st.session_state.current_quiz
    is_correct = (answer == quiz['answer_data']['correct_answer'])
    # save_log(db, quiz['id'], quiz['law_name'], is_correct) # 実装済みの場合は有効化
    st.rerun()