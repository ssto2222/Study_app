import streamlit as st
import pandas as pd
import os
from src.generator import fetch_and_process_selection, fetch_and_process_true_false

def render_admin(db):
    st.header("🛠 管理者コンソール")

    # --- 1. 認証機能（簡易版） ---
    # st.secrets["admin_password"] を設定していない場合は直接文字列と比較してください
    admin_pw = st.text_input("管理者パスワードを入力", type="password")
    if admin_pw != st.secrets.get("admin_password", "admin123"):
        st.warning("パスワードが正しくありません。")
        return

    st.success("認証に成功しました。")
    st.divider()

    # --- 2. ひっかけ辞書（CSV）の管理 ---
    st.subheader("📊 ひっかけ辞書（過去問データ）の更新")
    st.write("過去問の「正しい語」と「誤りの語」のペアをCSVでアップロードすることで、生成される問題の質が向上します。")
    
    uploaded_file = st.file_uploader("past_tricks.csv をアップロード", type="csv")
    
    if uploaded_file is not None:
        if st.button("辞書ファイルをサーバーに保存"):
            os.makedirs("data", exist_ok=True)
            with open(os.path.join("data", "past_tricks.csv"), "wb") as f:
                f.write(uploaded_file.getbuffer())
            st.success("✅ ひっかけ辞書を更新しました。")
            
            # 保存された内容をプレビュー
            df_preview = pd.read_csv("data/past_tricks.csv")
            st.dataframe(df_preview, use_container_width=True)

    st.divider()

    # --- 3. 問題生成エンジン ---
    st.subheader("🚀 問題の自動生成（e-Gov連携）")
    
    col1, col2 = st.columns(2)
    with col1:
        law_no = st.text_input("法令番号（e-Gov）", placeholder="例: 昭和二十二年法律第四十九号")
        law_name = st.text_input("表示用法律名", placeholder="例: 労働基準法")
    
    with col2:
        quiz_type = st.radio(
            "生成する問題形式",
            options=["selection", "true_false"],
            format_func=lambda x: "選択式（穴埋め）" if x == "selection" else "択一式（◯×）"
        )
        difficulty = st.select_slider("難易度ランク", options=["A", "B", "C"], value="B")

    if st.button("法令データを取得して問題を生成"):
        if not law_no or not law_name:
            st.error("法令番号と法律名を入力してください。")
        else:
            with st.spinner("e-Gov APIから取得中..."):
                try:
                    # 形式に応じてgeneratorの関数を使い分け
                    if quiz_type == "selection":
                        questions = fetch_and_process_selection(law_no, law_name, difficulty)
                    else:
                        questions = fetch_and_process_true_false(law_no, law_name, difficulty)
                    
                    if questions:
                        # Supabaseに一括インサート
                        res = db.table("quiz_data").insert(questions).execute()
                        st.success(f"✅ {len(questions)} 件の問題を新しく登録しました！")
                        
                        # 生成結果のプレビュー（最新5件）
                        st.write("生成された問題のサンプル:")
                        st.table(pd.DataFrame(questions).head(3)[["article_title", "question_text"]])
                    else:
                        st.warning("対象となる条文が見つかりませんでした。キーワード設定を確認してください。")
                
                except Exception as e:
                    st.error(f"生成エラー: {e}")

    st.divider()

    # --- 4. データベース管理（簡易統計） ---
    st.subheader("📂 現在の登録状況")
    try:
        # 登録件数の集計
        res_count = db.table("quiz_data").select("law_name, quiz_type", count="exact").execute()
        if res_count.data:
            df_count = pd.DataFrame(res_count.data)
            summary = df_count.groupby(['law_name', 'quiz_type']).size().reset_index(name='件数')
            st.table(summary)
            
            if st.button("全問題データをリセット（注意！）"):
                if st.checkbox("本当に削除しますか？"):
                    db.table("quiz_data").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
                    st.success("データベースをクリアしました。")
    except Exception as e:
        st.info("まだデータが登録されていません。")