import streamlit as st
from supabase import create_client
import random

def init_supabase():
    return create_client(st.secrets["supabase_url"], st.secrets["supabase_key"])

def get_random_quiz(db):
    try:
        if "quiz_history" not in st.session_state:
            st.session_state.quiz_history = []

        res = db.table("quiz_data").select("id").execute()
        if not res.data: return None
        
        all_ids = [r["id"] for r in res.data]
        # 履歴にない問題を優先（直近10件除外）
        avail = [i for i in all_ids if i not in st.session_state.quiz_history]
        
        if not avail:
            avail = all_ids
            st.session_state.quiz_history = []

        tid = random.choice(avail)
        st.session_state.quiz_history.append(tid)
        st.session_state.quiz_history = st.session_state.quiz_history[-10:]

        return db.table("quiz_data").select("*").eq("id", tid).execute().data[0]
    except: return None