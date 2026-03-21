import streamlit as st
from supabase import create_client

def init_supabase():
    return create_client(st.secrets["supabase_url"], st.secrets["supabase_key"])

def get_random_quiz(db):
    res = db.rpc("get_random_quiz").execute()
    return res.data[0] if res.data else None

def save_log(db, quiz_id, law_name, is_correct):
    db.table("user_logs").insert({
        "quiz_id": quiz_id, "law_name": law_name, "is_correct": is_correct
    }).execute()

def get_all_logs(db):
    res = db.table("user_logs").select("*").execute()
    return res.data
