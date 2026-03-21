import streamlit as st
from supabase import create_client
import random

def init_supabase():
    """Supabaseクライアントの初期化（secretsから環境変数を読み込み）"""
    return create_client(st.secrets["supabase_url"], st.secrets["supabase_key"])

def get_random_quiz(db):
    """
    重複出題を防止しつつ、ランダムに1問取得する。
    漢数字が正規化されたデータを前提とする。
    """
    try:
        # 1. セッション状態の初期化
        if "quiz_history" not in st.session_state:
            st.session_state.quiz_history = []

        # 2. 全問題のIDを取得
        res = db.table("quiz_data").select("id").execute()
        if not res.data or len(res.data) == 0:
            return None
        
        all_ids = [r["id"] for r in res.data]
        
        # 3. 直近10件に含まれないIDを抽出
        # ※全問題数が10問以下の場合は、履歴の半分までを除外対象とする（詰まり防止）
        history_limit = min(len(all_ids) // 2, 10) if len(all_ids) < 10 else 10
        recent_history = st.session_state.quiz_history[-history_limit:] if st.session_state.quiz_history else []
        
        avail = [i for i in all_ids if i not in recent_history]
        
        # 全て解き終わったか、候補がない場合は履歴をリセットして全件から選ぶ
        if not avail:
            avail = all_ids
            st.session_state.quiz_history = []

        # 4. ランダムに1つ選択
        tid = random.choice(avail)
        
        # 履歴を更新
        st.session_state.quiz_history.append(tid)
        # 履歴が肥大化しないよう最新20件程度に制限
        if len(st.session_state.quiz_history) > 20:
            st.session_state.quiz_history.pop(0)

        # 5. 詳細データを取得
        final_res = db.table("quiz_data").select("*").eq("id", tid).execute()
        return final_res.data[0] if final_res.data else None

    except Exception as e:
        # 管理者以外には詳細なエラーを出さず、ログに記録
        st.error("問題の読み込み中にエラーが発生しました。")
        print(f"Database Error (get_quiz): {e}")
        return None

def save_log(db, quiz_id, law_name, is_correct):
    """
    ユーザーの回答ログを保存する。
    分析画面（dashboard.py）での集計に使用。
    """
    try:
        data = {
            "quiz_id": quiz_id,
            "law_name": law_name,
            "is_correct": is_correct
        }
        # user_logsテーブルが存在することを前提とする
        db.table("user_logs").insert(data).execute()
    except Exception as e:
        # ログ保存の失敗で学習を止めないよう、エラーは表示しない
        print(f"Log Save Error: {e}")
        pass

def get_all_logs(db):
    """分析画面（dashboard.py）用の統計データ取得"""
    try:
        res = db.table("user_logs").select("*").execute()
        return res.data if res.data else []
    except Exception as e:
        print(f"Get Logs Error: {e}")
        return []
