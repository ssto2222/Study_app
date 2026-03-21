import streamlit as st
import os
import pandas as pd
from src.generator import fetch_and_process_true_false, fetch_and_process_selection

# --- 法令マッピング定義 ---
LAW_MAPPING = {
    "労働基準法": "322AC0000000049",
    "労働安全衛生法": "347AC0000000057",
    "労災保険法": "322AC0000000050",
    "雇用保険法": "349AC0000000116",
    "労働保険徴収法": "344AC0000000084",
    "健康保険法": "406AC0000000070",
    "厚生年金保険法": "329AC0000000115",
    "国民年金法": "334AC0000000141",
    "社会保険労務士法": "343AC0000000089"
}

LAW_PACKS = {
    "労一パック（主要3法）": [
        {"id": "420AC0000000128", "name": "労働契約法"},
        {"id": "360AC0000000088", "name": "労働者派遣法"},
        {"id": "405AC0000000076", "name": "パート・有期雇用労働法"}
    ],
    "社一パック（年金・医療以外）": [
        {"id": "343AC0000000089", "name": "社会保険労務士法"},
        {"id": "413AC0000000050", "name": "確定給付企業年金法"},
        {"id": "413AC0000000088", "name": "確定拠出年金法"},
        {"id": "334AC0000000145", "name": "国民健康保険法"}
    ]
}

def render_admin(db):
    # --- 1. ログインセッション管理 ---
    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:
        with st.form("admin_login_form"):
            st.subheader("🔐 管理者認証")
            pw = st.text_input("パスワード", type="password")
            if st.form_submit_button("ログイン"):
                if pw == st.secrets.get("admin_password", "admin123"):
                    st.session_state.admin_logged_in = True
                    st.rerun()
                else:
                    st.error("パスワードが正しくありません")
        return

    # ログイン中の操作
    col_title, col_logout = st.columns([0.8, 0.2])
    with col_title:
        st.title("🛠 管理者コントロールパネル")
    with col_logout:
        if st.button("ログアウト", use_container_width=True):
            st.session_state.admin_logged_in = False
            st.rerun()

    st.divider()

    # --- 2. データベース初期化 ---
    with st.expander("🗑 データベースのリセット（全削除）"):
        st.warning("実行すると、現在登録されているすべての問題データが消去されます。")
        confirm_reset = st.checkbox("データの全削除に同意します")
        if st.button("🚀 データベースを初期化する", type="primary"):
            if confirm_reset:
                try:
                    db.table("quiz_data").delete().neq("law_name", "DUMMY_DATA").execute()
                    st.success("✅ データベースを初期化しました。")
                except Exception as e:
                    st.error(f"エラーが発生しました: {e}")
            else:
                st.error("同意のチェックボックスを入れてください。")

    st.divider()

    # --- 3. ひっかけ辞書（CSV）管理 ---
    st.subheader("📁 ひっかけ辞書(CSV)の更新")
    st.caption("算用数字（30日、10日等）で構成された過去問パターンをアップロードしてください。")
    file = st.file_uploader("past_tricks.csv を選択", type="csv")
    if file and st.button("CSVをサーバーに保存"):
        os.makedirs("data", exist_ok=True)
        with open("data/past_tricks.csv", "wb") as f:
            f.write(file.getbuffer())
        st.success("✅ 辞書ファイルを更新しました。次回生成時から反映されます。")

    st.divider()

    # --- 4. 問題生成セクション ---
    st.subheader("✨ 問題の自動生成")
    
    tab1, tab2 = st.tabs(["科目別に生成", "一括パック生成"])

    with tab1:
        # 単一科目生成
        sel_law = st.selectbox("法律名を選択", options=list(LAW_MAPPING.keys()) + ["直接入力"])
        if sel_law == "直接入力":
            target_id = st.text_input("法令ID (15桁)", placeholder="例: 322AC0000000049")
            target_name = st.text_input("表示名", placeholder="例: 労働基準法")
        else:
            target_id = LAW_MAPPING[sel_law]
            target_name = sel_law
            st.info(f"選択中のID: `{target_id}`")

        q_type = st.radio("生成形式", ["true_false", "selection"], 
                         format_func=lambda x: "択一式（◯×）" if x=="true_false" else "選択式（穴埋め）", key="single")
        diff = st.select_slider("難易度", options=["A", "B", "C"], value="B", key="single_diff")

        if st.button("🚀 問題を生成してDBへ保存"):
            with st.spinner(f"{target_name} を正規化して生成中..."):
                func = fetch_and_process_true_false if q_type == "true_false" else fetch_and_process_selection
                qs = func(target_id, target_name, diff)
                if qs:
                    db.table("quiz_data").insert(qs).execute()
                    st.success(f"✅ {len(qs)}件 の問題を登録しました。")

    with tab2:
        # パック生成
        sel_pack = st.selectbox("法令パックを選択", options=list(LAW_PACKS.keys()))
        pack_q_type = st.radio("生成形式", ["true_false", "selection"], 
                              format_func=lambda x: "択一式（◯×）" if x=="true_false" else "選択式（穴埋め）", key="pack")
        
        if st.button(f"🚀 {sel_pack} を一括生成"):
            pack_items = LAW_PACKS[sel_pack]
            total = 0
            prog = st.progress(0)
            status = st.empty()
            
            for i, item in enumerate(pack_items):
                status.text(f"処理中: {item['name']}...")
                func = fetch_and_process_true_false if pack_q_type == "true_false" else fetch_and_process_selection
                qs = func(item['id'], item['name'], "B")
                if qs:
                    db.table("quiz_data").insert(qs).execute()
                    total += len(qs)
                prog.progress((i + 1) / len(pack_items))
            
            status.text("✅ 一括処理完了！")
            st.success(f"合計 {total} 件の問題を登録しました。")

