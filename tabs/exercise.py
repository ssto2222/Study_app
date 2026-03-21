import streamlit as st
import re
from src.database import get_subject_stats, get_random_quiz_by_subject, save_log

def render_exercise(db):
    # 状態管理：現在どの科目を解いているか
    if "active_subject" not in st.session_state:
        st.session_state.active_subject = None

    # --- A. 科目選択画面（カード一覧） ---
    if st.session_state.active_subject is None:
        st.title("📚 科目別演習")
        stats = get_subject_stats(db)
        
        if not stats:
            st.info("問題が登録されていません。管理者画面で生成してください。")
            return

        # 3カラムでカードを並べる
        cols = st.columns(3)
        for i, (sub, data) in enumerate(stats.items()):
            with cols[i % 3]:
                # Streamlitのコンテナ枠を使用
                with st.container(border=True):
                    st.subheader(sub)
                    st.write(f"📊 総問題数: **{data['total']}** 問")
                    st.write(f"❌ 間違えた数: {data['miss']} 問")
                    
                    # 進捗バー
                    st.progress(data['progress'])
                    st.caption(f"消化率: {int(data['progress']*100)}% ({data['solved']}/{data['total']})")
                    
                    if st.button(f"{sub} を開始", key=f"btn_{sub}", use_container_width=True):
                        st.session_state.active_subject = sub
                        st.session_state.current_quiz = None # 前回の問題をクリア
                        st.rerun()
    
    # --- B. 演習モード ---
    else:
        render_quiz_screen(db, st.session_state.active_subject)

def render_quiz_screen(db, subject):
    # 戻るボタン
    if st.button("⬅️ 科目選択に戻る"):
        st.session_state.active_subject = None
        st.session_state.current_quiz = None
        st.rerun()

    st.divider()

    # 問題の取得
    if st.session_state.get("current_quiz") is None:
        quiz = get_random_quiz_by_subject(db, subject)
        if quiz:
            st.session_state.current_quiz = quiz
            st.session_state.answered = False
            st.session_state.user_answer = None
        else:
            st.error(f"「{subject}」の問題データを読み込めませんでした。")
            return

    quiz = st.session_state.current_quiz
    st.caption(f"📍 {quiz['law_name']} / {quiz['article_title']}")

    # 数字の太字化（見読性アップ）
    q_text = quiz['question_text']
    display_text = re.sub(r'(\d+(?:日|ヶ月|箇月|年|分|割|％|%|以上|以下|未満|を超える))', r'**\1**', q_text)
    
    st.info(display_text)

    # 解答ボタン
    if not st.session_state.answered:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("◯ 正しい", use_container_width=True):
                process_answer(db, "◯")
        with c2:
            if st.button("× 誤り", use_container_width=True):
                process_answer(db, "×")
    else:
        # 結果表示
        correct_ans = quiz['answer_data']['correct_answer']
        if st.session_state.user_answer == correct_ans:
            st.success("✨ 正解！")
        else:
            st.error(f"残念... 正解は「{correct_ans}」です")
        
        # 比較解説（×の場合）
        if correct_ans == "×":
            st.warning(f"💡 **ひっかけのポイント:**\n{quiz['answer_data']['explanation']}")
        
        if st.button("次の問題へ", type="primary", use_container_width=True):
            st.session_state.current_quiz = None
            st.rerun()

def process_answer(db, ans):
    st.session_state.user_answer = ans
    st.session_state.answered = True
    # ログ保存処理（科目、ID、正誤を保存）
    quiz = st.session_state.current_quiz
    is_correct = (ans == quiz['answer_data']['correct_answer'])
    # save_log 関数が db, quiz_id, law_name, is_correct を受け取ると想定
    save_log(db, quiz['id'], quiz['law_name'], is_correct)
    st.rerun()