import streamlit as st
import re
from src.database import get_random_quiz, save_log

def render_exercise(db):
    # 1. 問題の取得
    if "current_quiz" not in st.session_state or st.session_state.current_quiz is None:
        st.session_state.current_quiz = get_random_quiz(db)
        st.session_state.answered = False
        st.session_state.user_answer = None

    quiz = st.session_state.current_quiz
    if not quiz:
        st.warning("問題が見つかりません。管理者画面で問題を生成してください。")
        return

    # ヘッダー情報の表示
    st.caption(f"📍 {quiz['law_name']} / {quiz['article_title']}")
    
    # --- 視覚的改善: 数字の強調 ---
    # 単位が続く数字を正規表現で太字にする（算用数字正規化済み前提）
    display_text = re.sub(r'(\d+(?:日|ヶ月|箇月|年|分|割|％|%|以上|以下|未満|を超える))', r'**\1**', quiz['question_text'])
    
    # 問題文をカード形式で表示
    st.info(display_text)

    # --- 形式に応じたUIと判定 ---
    if quiz['quiz_type'] == "true_false":
        render_true_false(db, quiz)
    else:
        render_selection(db, quiz)

def render_true_false(db, quiz):
    """◯×式のUI"""
    if not st.session_state.answered:
        col1, col2 = st.columns(2)
        with col1:
            if st.button("◯ 正しい", use_container_width=True):
                process_answer(db, quiz, "◯")
        with col2:
            if st.button("× 誤り", use_container_width=True):
                process_answer(db, quiz, "×")
    else:
        show_explanation(quiz)

def render_selection(db, quiz):
    """選択式（穴埋め）のUI"""
    holes = quiz['answer_data'].get('holes', [])
    if not st.session_state.answered:
        user_ans = {}
        # 穴埋め回答用セレクトボックス
        for h in holes:
            user_ans[h['label']] = st.selectbox(
                f"{h['label']} に入る語句は？", 
                options=["選択してください"] + h['choices'],
                key=f"select_{quiz['id']}_{h['label']}"
            )
        
        if st.button("回答確定", use_container_width=True):
            if all(v != "選択してください" for v in user_ans.values()):
                # 正誤判定（すべて一致で正解とする）
                correct_count = sum(1 for h in holes if user_ans[h['label']] == h['answer'])
                is_all_correct = (correct_count == len(holes))
                
                # ログ保存と状態更新
                process_answer(db, quiz, "◯" if is_all_correct else "×")
            else:
                st.error("全ての空欄を選択してください。")
    else:
        show_explanation(quiz)

def process_answer(db, quiz, user_choice):
    """正誤判定の共通処理とログ保存"""
    st.session_state.user_answer = user_choice
    st.session_state.answered = True
    
    # 正解かどうかの判定
    if quiz['quiz_type'] == "true_false":
        is_correct = (user_choice == quiz['answer_data']['correct_answer'])
    else:
        # 選択式は引数の user_choice に判定結果("◯" or "×")が入ってくる
        is_correct = (user_choice == "◯")
    
    # 回答ログを保存（分析用）
    save_log(db, quiz['id'], quiz['law_name'], is_correct)
    st.rerun()

def show_explanation(quiz):
    """共通の解説表示"""
    # ◯×か選択式かで正解の出し方を出し分け
    if quiz['quiz_type'] == "true_false":
        correct_ans = quiz['answer_data']['correct_answer']
        is_correct = (st.session_state.user_answer == correct_ans)
    else:
        is_correct = (st.session_state.user_answer == "◯")

    # 結果表示
    if is_correct:
        st.success("✨ 正解！")
    else:
        if quiz['quiz_type'] == "true_false":
            st.error(f"残念... 正解は 「{correct_ans}」 でした")
        else:
            st.error("残念... 一部または全部が間違っています")

    # 穴埋めの場合は各ラベルの正解を表示
    if quiz['quiz_type'] == "selection":
        st.write("🔍 **正解の組み合わせ**")
        for h in quiz['answer_data']['holes']:
            st.write(f"🔹 **{h['label']}**: {h['answer']}")
    else:
        # 択一式の場合は解説文を表示
        explanation = quiz['answer_data'].get('explanation', '条文通りの内容です。')
        st.warning(f"💡 **解説**\n\n{explanation}")

    # 次の問題へ
    if st.button("次の問題へ", use_container_width=True):
        st.session_state.current_quiz = None
        st.rerun()
