from pathlib import Path
import pandas as pd
import streamlit as st

root = Path(__file__).resolve().parent
st.set_page_config(page_title="German day-ahead forecast audit",layout="wide")
st.title("German day-ahead forecast audit")
st.caption("Historical 2017 replay | Fixed CET | EUR/MWh")
data = pd.read_csv(root / "diagnostics.csv")
model = st.selectbox("Model and input track",sorted(data.model.unique()))
group = st.radio("Compare by",["regime","month","hour"],horizontal=True)
subset = data[(data.model==model)&(data.dimension==group)].set_index("segment")
st.bar_chart(subset[["mae","bias"]])
st.dataframe(subset[["hours","mae","bias"]])
st.caption("Positive bias indicates overprediction. Spikes exceed 72.83 EUR/MWh. Archived fundamentals have unverified publication times.")
ledger = pd.read_csv(root/"results"/(model+".csv"),parse_dates=[0]).set_index("delivery_fixed_CET")
date = st.select_slider("Inspect a delivery day",options=list(ledger.index.normalize().unique()),format_func=lambda x:x.strftime("%d %b"))
st.line_chart(ledger.loc[str(date.date()),["actual","forecast"]])
