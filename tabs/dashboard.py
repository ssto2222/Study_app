import streamlit as st
import pandas as pd
import plotly.express as px
from src.database import get_all_logs

def render_dashboard(db):
    st.header("📊 学習統計")
    logs = get_all_logs(db)
    if not logs:
        st.warning("データがありません。")
        return

    df = pd.DataFrame(logs)
    stats = df.groupby("law_name").agg(total=("is_correct", "count"), 
                                       errors=("is_correct", lambda x: (~x).sum())).reset_index()

    cols = st.columns(len(stats))
    for i, row in stats.iterrows():
        with cols[i]:
            st.markdown(f"""<div style="background:#f0f2f6;padding:15px;border-radius:10px;border-left:5px solid #1E3A8A;">
                <small>{row['law_name']}</small><h3>{row['total']}問</h3>
                <p style="color:red;">誤答: {row['errors']}</p></div>""", unsafe_allow_html=True)

    fig = px.bar(df, x="law_name", color="is_correct", barmode="group",
                 color_discrete_map={True:'#00CC96', False:'#EF553B'})
    st.plotly_chart(fig, use_container_width=True)
