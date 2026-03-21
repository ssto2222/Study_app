import streamlit as st
from supabase import create_client
import random

def init_supabase():
    return create_client(st.secrets["supabase_url"], st.secrets["supabase_key"])

def get_random_quiz(db):
    try:
        # IDのみ取得
        res = db.table("quiz_data").select("id").execute()
        
        # データが空の場合のハンドリング
        if not res.data or len(res.data) == 0:
            return None
            
        target_id = random.choice(res.data)["id"]
        
        # IDで1件取得
        final_res = db.table("quiz_data").select("*").eq("id", target_id).execute()
        return final_res.data[0] if final_res.data else None
        
    except Exception as e:
        # ログに詳細を表示（デバッグ用）
        st.error(f"DB Error: {e}")
        return None

def save_log(db, quiz_id, law_name, is_correct):
    # ログテーブル（user_logs）も作成されている必要があります
    try:
        db.table("user_logs").insert({
            "quiz_id": quiz_id, 
            "law_name": law_name, 
            "is_correct": is_correct
        }).execute()
    except:
        pass # ログ保存失敗でアプリを止めない
        
def get_all_logs(db):
    res = db.table("user_logs").select("*").execute()
    return res.data
