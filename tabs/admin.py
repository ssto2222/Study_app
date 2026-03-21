import streamlit as st
from src.generator import fetch_and_process_law
import pandas as pd

def render_admin(db):
    st.header("🛠 管理者専用コンソール")

    # セッション状態での認証チェック（app.py側で制御してもOK）
    pw = st.text_input("管理者パスワードを入力してください", type="password")
    
    if pw != st.secrets["admin_password"]:
        if pw: # 何か入力されたが間違っている場合
            st.error("パスワードが正しくありません。")
        return

    st.success("認証に成功しました。法令データの更新が可能です。")
    st.divider()

    # --- 法令取得セクション ---
    st.subheader("📡 e-Gov 法令データ同期")
    col1, col2 = st.columns(2)
    with col1:
        h_no = st.text_input("法令番号", value="昭和二十二年法律第四十九号", help="e-Govの法令番号を入力")
    with col2:
        l_name = st.text_input("表示用法律名", value="労働基準法")

    if st.button("🚀 この法令から問題を自動生成して保存"):
        with st.spinner("e-Gov APIから取得中..."):
            try:
                # generator.py のロジックを呼び出し
                questions = fetch_and_process_law(h_no, l_name)
                
                if questions:
                    # Supabaseに一括挿入
                    res = db.table("quiz_data").insert(questions).execute()
                    st.success(f"✅ 【{l_name}】の問題を {len(questions)} 件登録しました！")
                else:
                    st.warning("数値を含む条文が見つかりませんでした。")
            except Exception as e:
                st.error(f"エラーが発生しました: {e}")

    st.divider()

    # --- データメンテナンスセクション ---
    st.subheader("🧹 登録データ管理")
    # 現在の登録件数を集計して表示
    res_count = db.table("quiz_data").select("law_name", count="exact").execute()
    if res_count.data:
        df_count = pd.DataFrame(res_count.data)
        st.write("現在の登録状況:")
        st.table(df_count["law_name"].value_counts())
        
        if st.button("⚠️ 全問題データを削除（初期化）"):
            # 慎重に運用するためのリセットボタン
            if st.checkbox("本当に削除しますか？"):
                db.table("quiz_data").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
                st.info("全データを削除しました。")
