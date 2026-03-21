import streamlit as st
import os
import pandas as pd
from src.generator import fetch_and_process_true_false, fetch_and_process_selection

def render_admin(db):
    # ログインセッション管理
    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:
        with st.form("login"):
            pw = st.text_input("Admin Password", type="password")
            if st.form_submit_button("Login"):
                if pw == st.secrets["admin_password"]:
                    st.session_state.admin_logged_in = True
                    st.rerun()
                else: st.error("Invalid password")
        return

    if st.button("Logout"):
        st.session_state.admin_logged_in = False
        st.rerun()

    st.title("🛠 Admin Control")

    # 1. データ初期化
    with st.expander("🗑 Database Reset"):
        st.warning("全ての登録済み問題を削除します。")
        if st.checkbox("削除に同意する"):
            if st.button("全問題データを初期化"):
                db.table("quiz_data").delete().neq("law_name", "DUMMY").execute()
                st.success("初期化完了")

    # 2. CSVアップロード
    st.subheader("📁 ひっかけ辞書(CSV)更新")
    file = st.file_uploader("past_tricks.csv", type="csv")
    if file and st.button("Upload CSV"):
        os.makedirs("data", exist_ok=True)
        with open("data/past_tricks.csv", "wb") as f:
            f.write(file.getbuffer())
        st.success("CSV saved.")

    # 3. 問題生成
    st.subheader("✨ 問題自動生成")
    l_no = st.text_input("法令番号 (e.g., 昭和二十二年法律第四十九号)")
    l_nm = st.text_input("法律名 (e.g., 労働基準法)")
    q_tp = st.selectbox("形式", ["true_false", "selection"])
    
    if st.button("Generate & Store"):
        with st.spinner("正規化しながら生成中..."):
            func = fetch_and_process_true_false if q_tp == "true_false" else fetch_and_process_selection
            qs = func(l_no, l_nm)
            if qs:
                db.table("quiz_data").insert(qs).execute()
                st.success(f"{len(qs)}件保存しました。")