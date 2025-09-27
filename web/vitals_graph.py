# 📁 File: web/vitals_graph.py

import streamlit as st
import pandas as pd
import psycopg2
import json
from datetime import datetime
import plotly.express as px
from dotenv import load_dotenv
import os

# Load env vars
load_dotenv()
DB_CONFIG_PATH = "./config/db_config.json"

@st.cache_resource
def load_db_config():
    with open(DB_CONFIG_PATH) as f:
        return json.load(f)

def get_connection():
    return psycopg2.connect(**load_db_config())

def fetch_vitals_time_series(subject_id, limit=200):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT charttime, label, valuenum
                    FROM mimic.patient_data_flat
                    WHERE subject_id = %s
                    ORDER BY charttime DESC
                    LIMIT %s;
                """, (subject_id, limit))
                rows = cur.fetchall()
                df = pd.DataFrame(rows, columns=["Time", "Vital", "Value"])
                df["Time"] = pd.to_datetime(df["Time"])
                return df
    except Exception as e:
        st.error(f"Error fetching time-series data: {e}")
        return pd.DataFrame()

# Page setup
st.set_page_config(layout="wide", page_title="📈 Patient Vitals Chart")
st.title("📈 Vitals Over Time")

subject_id = st.text_input("Enter Patient Subject ID")

if subject_id:
    data = fetch_vitals_time_series(subject_id)

    if data.empty:
        st.warning("No data available.")
    else:
        vitals = data["Vital"].unique()
        selected_vital = st.selectbox("Select Vital to Plot", vitals)

        filtered = data[data["Vital"] == selected_vital]
        fig = px.line(filtered, x="Time", y="Value", title=f"{selected_vital} Over Time")
        st.plotly_chart(fig, use_container_width=True)

        st.caption("Real-time monitoring of selected patient's vitals")
