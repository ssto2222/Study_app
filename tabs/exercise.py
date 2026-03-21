import streamlit as st
from src.database import get_random_quiz, save_log

# tabs/exercise.py の冒頭を以下に差し替え

def render_exercise(db):
    # --- 1. セッション状態の初期化 (より安全な書き方) ---
    
    # .get() を使うことで AttributeError を回避
    if st.session_state.get("current_quiz") is None:
        # 初回アクセス時、または「次の問題」で del された直後にここを通る
        with st.spinner("問題を読み込み中..."):
            st.session_state.current_quiz = get_random_quiz(db)
            st.session_state.answered = False
            if "logged" in st.session_state:
                del st.session_state.logged

    # DBが空、あるいは取得に失敗した場合のガード
    q = st.session_state.get("current_quiz")
    if q is None:
        st.warning("⚠️ 表示できる問題がありません。管理者画面から問題を生成してください。")
        return

    # ここから先は q が確実に存在するので、q['law_name'] などが使える
    q = st.session_state.current_quiz
    quiz_type = q.get("quiz_type", "selection") # デフォルトは穴埋め

    # --- 2. 共通ヘッダー表示 ---
    st.subheader(f"📖 {q['law_name']} 演習")
    st.caption(f"{q['article_title']} | 難易度: {q.get('difficulty_rank', 'B')}")
    
    # 問題文の表示
    st.info(q['question_text'])

    # --- 3. クイズ形式別のUI出し分け ---
    
    # A. 穴埋め形式 (Selection)
    if quiz_type == "selection":
        render_selection_interface(db, q)

    # B. ◯×形式 (True/False)
    else:
        render_true_false_interface(db, q)

# --- 内部関数：穴埋めUI ---
def render_selection_interface(db, q):
    ans_data = q['answer_data'] # {"holes": [{"label": "【空欄A】", "answer": "...", "choices": [...]}, ...]}
    holes = ans_data.get("holes", [])
    
    user_inputs = {}
    cols = st.columns(len(holes))
    
    for i, hole in enumerate(holes):
        with cols[i]:
            user_inputs[hole['label']] = st.selectbox(
                hole['label'],
                options=["選択してください"] + hole['choices'],
                key=f"sel_{q['id']}_{i}"
            )

    if st.button("採点する", type="primary") or st.session_state.answered:
        st.session_state.answered = True
        correct_count = 0
        
        st.write("---")
        for hole in holes:
            user_val = user_inputs.get(hole['label'])
            correct_val = hole['answer']
            
            if user_val == correct_val:
                st.success(f"{hole['label']}: 正解！")
                correct_count += 1
            else:
                st.error(f"{hole['label']}: 不正解（正解: {correct_val}）")
        
        if st.session_state.answered:
            finish_quiz(db, q, (correct_count == len(holes)))

# --- 内部関数：◯×UI ---
def render_true_false_interface(db, q):
    ans_data = q['answer_data'] # {"correct_answer": "◯", "explanation": "..."}
    
    col1, col2 = st.columns(2)
    user_choice = None
    
    with col1:
        if st.button("◯ 正しい", use_container_width=True, key="btn_true"):
            user_choice = "◯"
    with col2:
        if st.button("× 誤り", use_container_width=True, key="btn_false"):
            user_choice = "×"

    if user_choice or st.session_state.answered:
        # 回答直後の判定用（session_stateに保存しておくのが安全）
        if user_choice:
            st.session_state.last_user_choice = user_choice
            st.session_state.answered = True
        
        st.write("---")
        correct_val = ans_data['correct_answer']
        if st.session_state.get("last_user_choice") == correct_val:
            st.success(f"🎯 正解！ (答え: {correct_val})")
            is_correct = True
        else:
            st.error(f"❌ 不正解... (答え: {correct_val})")
            is_correct = False
            
        st.markdown(f"**【解説】**\n{ans_data['explanation']}")
        finish_quiz(db, q, is_correct)

# --- 共通：終了処理 ---
def finish_quiz(db, q, is_correct):
    # ログ保存（回答直後のみ実行）
    if "logged" not in st.session_state:
        save_log(db, q['id'], q['law_name'], is_correct)
        st.session_state.logged = True

    if st.button("次の問題へ 👉"):
        # 全てのセッション状態をリセットしてリロード
        for key in ["current_quiz", "answered", "logged", "last_user_choice"]:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()