import streamlit as st
from supabase import create_client

# src/database.py の修正案（RPCを使わない場合）
import random

def get_random_quiz(db):
    # 全件ではなく、IDだけをまず取得（負荷軽減）
    res = db.table("quiz_data").select("id").execute()
    
    if not res.data:
        return None
        
    # Python側でランダムにIDを1つ選ぶ
    target_id = random.choice(res.data)["id"]
    
    # そのIDの詳細を取得
    final_res = db.table("quiz_data").select("*").eq("id", target_id).single().execute()
    return final_res.data
    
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
