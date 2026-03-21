import streamlit as st
from src.database import init_supabase
from tabs import exercise, admin

st.set_page_config(page_title="社労士StudyApp", layout="wide")

# 初期化
db = init_supabase()

# サイドバー
menu = st.sidebar.selectbox("MENU", ["演習", "管理者設定"])

if menu == "演習":
    exercise.render_exercise(db)
elif menu == "管理者設定":
    admin.render_admin(db)
