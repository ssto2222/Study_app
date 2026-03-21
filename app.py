# app.py の1行目に追加
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
# ... その後に続く from src... などのインポー
import streamlit as st
from src.database import init_supabase
from tabs.exercise import render_exercise
from tabs.dashboard import render_dashboard

# app.py (修正後)
from src.generator import fetch_and_process_selection, fetch_and_process_true_false
from tabs.admin import render_admin

db = init_supabase()

st.sidebar.title("社労士試験対策アプリ")
menu = st.sidebar.radio("メニュー", ["演習", "分析", "管理者設定"])

# サイドバーにミニ進捗表示
logs = db.table("user_logs").select("is_correct").execute()
if logs.data:
    st.sidebar.metric("総演習数", f"{len(logs.data)}問")

if menu == "演習":
    render_exercise(db)
elif menu == "分析":
    render_dashboard(db)
elif menu == "管理者設定":
    render_admin(db)