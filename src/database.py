import streamlit as st
import pandas as pd
import random
from supabase import create_client

def init_supabase():
    return create_client(st.secrets["supabase_url"], st.secrets["supabase_key"])

def get_subject_stats(db):
    """科目ごとの統計（総数・消化数・ミス数）を取得"""
    try:
        # 全問題データ
        all_res = db.table("quiz_data").select("law_name").execute()
        # 回答ログ（※user_logsテーブルが必要。なければ空リスト）
        log_res = db.table("user_logs").select("law_name, is_correct").execute()
        
        df_q = pd.DataFrame(all_res.data)
        df_l = pd.DataFrame(log_res.data)
        
        if df_q.empty:
            return {}
            
        stats = {}
        for sub in df_q['law_name'].unique():
            total = len(df_q[df_q['law_name'] == sub])
            solved = 0
            miss = 0
            if not df_l.empty:
                sub_l = df_l[df_l['law_name'] == sub]
                solved = len(sub_l)
                miss = len(sub_l[sub_l['is_correct'] == False])
            
            stats[sub] = {
                "total": total,
                "solved": solved,
                "miss": miss,
                "progress": min(1.0, solved / total) if total > 0 else 0
            }
        return stats
    except:
        return {}

def get_random_quiz_by_subject(db, subject):
    """選択された科目の問題を1問取得"""
    res = db.table("quiz_data").select("*").eq("law_name", subject).execute()
    if not res.data:
        return None
    return random.choice(res.data)

def save_log(db, quiz_id, law_name, is_correct):
    """回答結果を保存"""
    data = {
        "quiz_id": quiz_id,
        "law_name": law_name,
        "is_correct": is_correct
    }
    db.table("user_logs").insert(data).execute()
