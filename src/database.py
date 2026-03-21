import streamlit as st
from supabase import create_client
import random

def init_supabase():
    """Supabaseクライアントの初期化"""
    return create_client(st.secrets["supabase_url"], st.secrets["supabase_key"])

def get_random_quiz(db):
    """履歴を考慮してランダムに1問取得する"""
    try:
        if "quiz_history" not in st.session_state:
            st.session_state.quiz_history = []

        # 1. 全IDを取得
        res = db.table("quiz_data").select("id").execute()
        if not res.data: 
            return None
        
        all_ids = [r["id"] for r in res.data]
        
        # 2. 直近10件に含まれないIDを抽出
        avail = [i for i in all_ids if i not in st.session_state.quiz_history]
        
        # 全て解き終わったか、問題が少ない場合はリセット
        if not avail:
            avail = all_ids
            st.session_state.quiz_history = []

        # 3. ランダムに1つ選択
        tid = random.choice(avail)
        
        # 履歴を更新
        st.session_state.quiz_history.append(tid)
        st.session_state.quiz_history = st.session_state.quiz_history[-10:]

        # 4. 詳細データを取得
        final_res = db.table("quiz_data").select("*").eq("id", tid).execute()
        return final_res.data[0] if final_res.data else None
    except Exception as e:
        st.error(f"Database Error (get_quiz): {e}")
        return None

def save_log(db, quiz_id, law_name, is_correct):
    """回答ログを保存する（ImportError対策で必須）"""
    try:
        data = {
            "quiz_id": quiz_id,
            "law_name": law_name,
            "is_correct": is_correct
        }
        db.table("user_logs").insert(data).execute()
    except Exception as e:
        # ログ保存失敗でメイン機能を止めないようパスする
        print(f"Log Save Error: {e}")
        pass

def get_all_logs(db):
    """分析画面用の全ログ取得"""
    try:
        res = db.table("user_logs").select("*").execute()
        return res.data
    except:
        return []
