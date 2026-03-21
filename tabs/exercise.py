import streamlit as st
import re
from src.database import get_subject_stats, get_random_quiz_by_subject, save_log

def render_exercise(db):
    if "active_subject" not in st.session_state:
        st.session_state.active_subject = None

    # --- A. 科目選択画面 (ダッシュボード) ---
    if st.session_state.active_subject is None:
        st.title("📚 科目別トレーニング")
        stats = get_subject_stats(db)
        
        if not stats:
            st.warning("問題がありません。管理者画面で生成してください。")
            return

        cols = st.columns(2) 
        for i, (sub, data) in enumerate(stats.items()):
            with cols[i % 2]:
                with st.container(border=True):
                    st.subheader(sub)
                    st.write(f"📈 総数: **{data['total']}**問 / ❌ ミス: **{data['miss']}**問")
                    st.progress(data['progress'])
                    st.caption(f"消化率: {int(data['progress']*100)}% ({data['solved']}/{data['total']})")
                    
                    if st.button(f"{sub} を開始", key=f"start_{sub}", use_container_width=True):
                        st.session_state.active_subject = sub
                        st.session_state.current_quiz = None
                        st.rerun()

    # --- B. 演習画面 ---
    else:
        subject = st.session_state.active_subject
        col_back, col_title = st.columns([0.3, 0.7])
        with col_back:
            if st.button("⬅️ 科目一覧に戻る"):
                st.session_state.active_subject = None
                st.session_state.current_quiz = None
                st.rerun()
        
        # 問題の取得
        if st.session_state.get("current_quiz") is None:
            with st.spinner("問題を取得中..."):
                quiz = get_random_quiz_by_subject(db, subject)
                if quiz:
                    st.session_state.current_quiz = quiz
                    st.session_state.answered = False
                    st.session_state.user_answer = None
                else:
                    st.error("問題が見つかりません。")
                    return

        quiz = st.session_state.current_quiz
        st.caption(f"📍 {quiz['law_name']} / {quiz['article_title']} ({quiz['quiz_type']})")

        # 1. 問題文の表示（数字の太字化）
        display_text = re.sub(r'(\d+(?:日|ヶ月|箇月|年|％|%|以上|以下|未満|を超える))', r'**\1**', quiz['question_text'])
        st.info(display_text)

        # 2. Tips (回答前でも見れるヒント)
        tips_text = quiz['answer_data'].get('tips', 'この条文の重要語句や数字に注目しましょう。')
        with st.expander("💡 解き方のコツ (Tips)"):
            st.write(tips_text)

        # 3. 回答UI (形式によって切り替え)
        if not st.session_state.answered:
            # --- ◯×式の場合 ---
            if quiz['quiz_type'] == "true_false":
                c1, c2 = st.columns(2)
                if c1.button("◯ 正しい", use_container_width=True, type="secondary"):
                    finish_quiz(db, "◯", quiz)
                if c2.button("× 誤り", use_container_width=True, type="secondary"):
                    finish_quiz(db, "×", quiz)
            
            # --- 選択式 (穴埋め) の場合 ---
            elif quiz['quiz_type'] == "selection":
                st.write("【 A 】に入る適切な語句を選択してください：")
                # 穴埋めデータから選択肢を取得
                hole = quiz['answer_data']['holes'][0]
                cols_sel = st.columns(len(hole['choices']))
                for idx, choice in enumerate(hole['choices']):
                    if st.button(choice, key=f"choice_{idx}", use_container_width=True):
                        finish_quiz(db, choice, quiz)
        
        # 4. 回答後のフィードバック
        else:
            render_feedback(quiz)
            if st.button("次の問題へ ➡️", type="primary", use_container_width=True):
                st.session_state.current_quiz = None
                st.rerun()

def render_feedback(quiz):
    """回答後の解説・比較表示"""
    user_ans = st.session_state.user_answer
    
    # ◯×式の結果判定
    if quiz['quiz_type'] == "true_false":
        correct_ans = quiz['answer_data']['correct_answer']
        if user_ans == correct_ans:
            st.success(f"✨ 正解！ (あなたの回答: {user_ans})")
        else:
            st.error(f"❌ 残念... 正解は「{correct_ans}」です")
        
        # 間違い探し比較
        if correct_ans == "×":
            st.warning(f"⚠️ **ここがひっかけ！**\n\n{quiz['answer_data']['explanation']}")
    
    # 選択式の結果判定
    elif quiz['quiz_type'] == "selection":
        correct_ans = quiz['answer_data']['holes'][0]['answer']
        if user_ans == correct_ans:
            st.success(f"✨ 正解！ (正解: {correct_ans})")
        else:
            st.error(f"❌ 残念... 正解は「{correct_ans}」です")
        
        st.info(f"📝 **解説:** この箇所は試験でも穴埋めとして狙われやすいポイントです。")

def finish_quiz(db, user_ans, quiz):
    """回答を確定させ、ログを保存する"""
    st.session_state.user_answer = user_ans
    st.session_state.answered = True
    
    # 正誤判定
    if quiz['quiz_type'] == "true_false":
        is_correct = (user_ans == quiz['answer_data']['correct_answer'])
    else:
        is_correct = (user_ans == quiz['answer_data']['holes'][0]['answer'])
    
    # データベースにログを保存
    save_log(db, quiz['id'], quiz['law_name'], is_correct)
    st.rerun()
