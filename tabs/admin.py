import streamlit as st
import pandas as pd
from src.generator import fetch_and_process_selection, fetch_and_process_true_false

def render_admin(db):
    st.header("🛠 管理者コンソール")

    # パスワード認証（簡略化）
    pw = st.text_input("管理者パスワード", type="password")
    if pw != st.secrets["admin_password"]:
        return

    st.divider()

    # --- 法令取得設定 ---
    st.subheader("📝 問題生成設定")
    
    col1, col2 = st.columns(2)
    with col1:
        h_no = st.text_input("法令番号", "昭和二十二年法律第四十九号")
        l_name = st.text_input("法律名", "労働基準法")
    
    with col2:
        # 【重要】問題形式の選択
        quiz_type = st.radio(
            "生成する問題形式を選択",
            ["selection", "true_false"],
            format_func=lambda x: "穴埋め（選択式）" if x == "selection" else "◯×（択一式）"
        )
        difficulty = st.select_slider("難易度設定", options=["A", "B", "C"], value="B")

    # --- 実行ボタン ---
    if st.button("🚀 e-Govから取得して問題を生成"):
        with st.spinner("生成中..."):
            try:
                if quiz_type == "selection":
                    # 穴埋めロジックの呼び出し
                    questions = fetch_and_process_selection(h_no, l_name, difficulty)
                else:
                    # ◯×ロジックの呼び出し
                    questions = fetch_and_process_true_false(h_no, l_name, difficulty)
                
                if questions:
                    # Supabaseへ保存
                    db.table("quiz_data").insert(questions).execute()
                    st.success(f"✅ {l_name} の {quiz_type} 問題を {len(questions)} 件登録しました！")
                    
                    # プレビュー表示
                    with st.expander("登録データのサンプルを表示"):
                        st.table(pd.DataFrame(questions).head(5))
                else:
                    st.warning("条件に合う条文が見つかりませんでした。")
            except Exception as e:
                st.error(f"エラー: {e}")

    st.divider()
    # 登録状況の確認などはそのまま
