import streamlit as st
import re
from bs4 import BeautifulSoup
import requests

# --- 管理者用：問題生成ロジック ---
def auto_generate_and_save(hourei_no, law_name):
    url = f"https://elaws.e-gov.go.jp/api/1/lawdata/{hourei_no}"
    res = requests.get(url)
    soup = BeautifulSoup(res.content, "xml")
    
    new_questions = []
    articles = soup.find_all("Article")[:20] # テスト用に最初の20条に限定
    
    for art in articles:
        title = art.find("ArticleTitle").text if art.find("ArticleTitle") else ""
        text = "".join([s.text for s in art.find_all("Sentence")])
        
        # 数値抽出（簡易版）
        pattern = r"(\d+日|\d+ヶ月|\d+年|\d+分の\d+)"
        matches = list(dict.fromkeys(re.findall(pattern, text)))
        
        if matches:
            masked_text = text
            ans_json = {}
            for i, m in enumerate(matches):
                label = f"【空欄{i+1}】"
                masked_text = masked_text.replace(m, label)
                ans_json[label] = m
            
            new_questions.append({
                "law_name": law_name,
                "article_title": title,
                "question_text": masked_text,
                "answer_json": ans_json
            })
    
    # Supabaseへ一括保存
    if bnew_questions:
        supabase.table("quiz_data").insert(new_questions).execute()
        return len(new_questions)
    return 0

# --- Streamlit UI への組み込み ---
st.sidebar.markdown("---")
admin_password = st.sidebar.text_input("管理者パスワード", type="password")

if admin_password == st.secrets["admin_password"]:
    st.sidebar.success("管理者モード有効")
    with st.expander("🛠 問題自動生成ツール"):
        h_no = st.text_input("法令番号", value="昭和二十二年法律第四十九号")
        l_name = st.text_input("表示用法律名", value="労働基準法")
        
        if st.button("e-Govから取得して保存"):
            with st.spinner("データを解析中..."):
                count = auto_generate_and_save(h_no, l_name)
                st.success(f"{count}件の問題を新規登録しました！")


import streamlit as st
import pandas as pd
import plotly.express as px
from supabase import create_client, Client

# --- 初期設定 ---
st.set_page_config(page_title="社労士 穴埋め特訓", layout="wide")

@st.cache_resource
def init_connection():
    return create_client(st.secrets["supabase_url"], st.secrets["supabase_key"])

supabase = init_connection()

# --- データ取得関数 ---
def fetch_random_quiz():
    res = supabase.rpc("get_random_quiz").execute()
    return res.data[0] if res.data else None

def get_logs():
    res = supabase.table("user_logs").select("*").execute()
    return pd.DataFrame(res.data)

def save_log(quiz_id, law_name, is_correct):
    supabase.table("user_logs").insert({
        "quiz_id": quiz_id,
        "law_name": law_name,
        "is_correct": is_correct
    }).execute()

# --- サイドバー：統計ダッシュボード ---
st.sidebar.title("📈 学習進捗")
df_logs = get_logs()

if not df_logs.empty:
    total = len(df_logs)
    acc = (df_logs["is_correct"].sum() / total) * 100
    st.sidebar.metric("総演習数", f"{total}問")
    st.sidebar.metric("総合正解率", f"{acc:.1f}%")

    fig = px.pie(df_logs, names='is_correct', height=200,
                 color='is_correct', color_discrete_map={True:'#00CC96', False:'#EF553B'})
    fig.update_layout(margin=dict(l=0,r=0,b=0,t=0), showlegend=False)
    st.sidebar.plotly_chart(fig, use_container_width=True)

# --- メインコンテンツ ---
tab1, tab2 = st.tabs(["✍️ 問題演習", "📊 詳細分析"])

with tab1:
    if "current_quiz" not in st.session_state:
        st.session_state.current_quiz = fetch_random_quiz()
        st.session_state.answered = False

    q = st.session_state.current_quiz
    if q:
        st.subheader(f"{q['law_name']} - {q['article_title']}")
        st.info(q['question_text'])
        
        # 解答入力
        ans_data = q['answer_json'] # 辞書形式 {"【空欄1】": "値"}
        user_inputs = {}
        cols = st.columns(len(ans_data))
        for i, label in enumerate(ans_data.keys()):
            user_inputs[label] = cols[i].text_input(label, key=f"in_{q['id']}_{i}")

        if st.button("回答する"):
            st.session_state.answered = True
            # 全体判定
            results = [user_inputs[lbl].strip() == val.strip() for lbl, val in ans_data.items()]
            is_all_correct = all(results)
            save_log(q['id'], q['law_name'], is_all_correct)
            
            if is_all_correct:
                st.success("🎉 全問正解！")
            else:
                st.error("❌ 惜しい！")
                for lbl, val in ans_data.items():
                    st.write(f"**{lbl}**: {val}")

        if st.session_state.answered:
            if st.button("次の問題へ"):
                st.session_state.current_quiz = fetch_random_quiz()
                st.session_state.answered = False
                st.rerun()

with tab2:
    st.header("科目別分析")
    if not df_logs.empty:
        # 科目別集計
        stats = df_logs.groupby("law_name").agg(
            total=("is_correct", "count"),
            errors=("is_correct", lambda x: (~x).sum())
        ).reset_index()

        # カスタムHTMLカードの表示
        card_cols = st.columns(len(stats))
        for i, row in stats.iterrows():
            with card_cols[i]:
                st.markdown(f"""
                <div style="background:#f9f9f9; padding:15px; border-radius:10px; border-left:5px solid #ff4b4b; box-shadow: 2px 2px 5px rgba(0,0,0,0.05);">
                    <small style="color:#666;">{row['law_name']}</small>
                    <h2 style="margin:5px 0; color:#31333F;">{row['total']}<span style="font-size:12px;">問</span></h2>
                    <p style="margin:0; color:#EF553B; font-weight:bold;">誤答: {row['errors']}</p>
                </div>
                """, unsafe_allow_html=True)
        
        # Plotly棒グラフ
        st.write("---")
        fig_bar = px.bar(df_logs, x="law_name", color="is_correct", barmode="group",
                         labels={"law_name":"科目", "is_correct":"正解"},
                         color_discrete_map={True:'#00CC96', False:'#EF553B'})
        st.plotly_chart(fig_bar, use_container_width=True)
