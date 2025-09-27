
# File: web/sepsis_dashboard.py

import streamlit as st
import pandas as pd
import psycopg2
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv
import os
import graphviz  # For agent orchestration diagram
import time

# Load environment variables
load_dotenv()
DB_CONFIG_PATH = "../config/db_config.json"

# Load DB config once
@st.cache_resource
def load_db_config():
    with open(DB_CONFIG_PATH) as f:
        return json.load(f)

# Always fresh DB connection
def get_connection():
    return psycopg2.connect(**load_db_config())

# Fetch data from simulator and detection results
def fetch_simulator_data():
    """Read latest data from simulator_data.json"""
    try:
        simulator_file = os.path.join(os.path.dirname(__file__), "../scripts/simulator_data.json")
        if os.path.exists(simulator_file):
            with open(simulator_file, 'r') as f:
                return json.load(f)
        return {}
    except Exception as e:
        st.warning(f"Could not read simulator data: {e}")
        return {}

def fetch_detection_results():
    """Read latest detection results from shared file"""
    try:
        results_file = os.path.join(os.path.dirname(__file__), "../scripts/detection_results.json")
        if os.path.exists(results_file):
            with open(results_file, 'r') as f:
                return json.load(f)
        return {}
    except Exception as e:
        return {}

def fetch_lab_antibiotic_activity():
    """Read latest lab and antibiotic activity data"""
    try:
        activity_file = os.path.join(os.path.dirname(__file__), "../scripts/lab_antibiotic_activity.json")
        if os.path.exists(activity_file):
            with open(activity_file, 'r') as f:
                return json.load(f)
        return {}
    except Exception as e:
        st.warning(f"Could not read lab antibiotic activity data: {e}")
        return {}

# Fetch vitals/labs for selected patient
def fetch_patient_data(subject_id):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT itemid, label, charttime, valuenum, valueuom
                    FROM mimic.patient_data_flat
                    WHERE subject_id = %s
                    ORDER BY charttime DESC
                    LIMIT 100;
                """, (subject_id,))
                rows = cur.fetchall()
                df = pd.DataFrame(rows, columns=["Item ID", "Label", "Time", "Value", "Unit"])
                df["Time"] = pd.to_datetime(df["Time"]).dt.strftime("%Y-%m-%d %H:%M")
                return df
    except Exception as e:
        st.error(f"Error fetching patient data: {e}")
        return pd.DataFrame()

def generate_clinical_timeline(selected_patient, detection_results):
    """Generate a detailed clinical timeline for sepsis care simulation"""
    events = []
    patient_id = selected_patient['subject_id']
    sirs_score = selected_patient['sirs_score']
    sofa_score = selected_patient['sofa_score']
    patient_result = detection_results.get(str(patient_id), {})
    sepsis_diagnosed = patient_result.get('sepsis_diagnosed', False)
    detection_timestamp = patient_result.get('timestamp', datetime.now().timestamp())
    detection_time = datetime.fromtimestamp(detection_timestamp).strftime("%m/%d %H:%M")

    if sepsis_diagnosed:
        # Sepsis detection event
        events.append({
            'timestamp': detection_time,
            'type': 'alert',
            'details': f"Sepsis detected (SIRS {sirs_score}, SOFA {sofa_score}, Infection suspected)",
            'icon': '🆘'
        })

        # Lab orders
        lab_order_time = (datetime.fromtimestamp(detection_timestamp) + timedelta(minutes=1)).strftime("%m/%d %H:%M")
        events.append({
            'timestamp': lab_order_time,
            'type': 'lab_order',
            'details': "Ordered: Serum lactate, Blood cultures x2, CBC, Creatinine, Coagulation profile",
            'icon': '🧪'
        })

        # Antibiotic administration
        abx_time = (datetime.fromtimestamp(detection_timestamp) + timedelta(minutes=15)).strftime("%m/%d %H:%M")
        events.append({
            'timestamp': abx_time,
            'type': 'antibiotic',
            'details': "Started Piperacillin-Tazobactam 4.5g IV",
            'icon': '💉'
        })

        # Lab result
        lab_result_time = (datetime.fromtimestamp(detection_timestamp) + timedelta(minutes=26)).strftime("%m/%d %H:%M")
        events.append({
            'timestamp': lab_result_time,
            'type': 'lab_result',
            'details': "Lactate result: 4.1 mmol/L (HIGH, Normal <2.0)—Repeat in 2 hours per protocol",
            'icon': '🧪'
        })

        # Bundle milestone
        milestone_time = (datetime.fromtimestamp(detection_timestamp) + timedelta(minutes=30)).strftime("%m/%d %H:%M")
        events.append({
            'timestamp': milestone_time,
            'type': 'milestone',
            'details': "Bundle milestone: Antibiotics given within 1h of sepsis recognition ✔️",
            'icon': '🔼'
        })

        # Repeat lab
        repeat_time = (datetime.fromtimestamp(detection_timestamp) + timedelta(hours=2, minutes=25)).strftime("%m/%d %H:%M")
        events.append({
            'timestamp': repeat_time,
            'type': 'lab_result',
            'details': "Repeat lactate: 2.5 mmol/L (still elevated, monitor)",
            'icon': '🧪'
        })

    # Add existing activities from data
    activities = selected_patient.get('activities', [])
    for act in activities:
        timestamp = datetime.fromisoformat(act['timestamp']).strftime("%m/%d %H:%M") if 'T' in act['timestamp'] else act['timestamp']

        if act['type'] == 'lab':
            details = act.get('details') or "Lab test"
            value = act.get('value') or ""
            unit = act.get('unit') or ""
            value_str = f" - {value} {unit}" if value else ""
            events.append({
                'timestamp': timestamp,
                'type': 'lab_result',
                'details': f"Lab Result: {details}{value_str}",
                'icon': '🧪'
            })
        elif act['type'] == 'antibiotic':
            details = act.get('details') or "Antibiotic"
            value = act.get('value') or ""
            unit = act.get('unit') or ""
            dose_str = f" {value} {unit}" if value else ""
            events.append({
                'timestamp': timestamp,
                'type': 'antibiotic',
                'details': f"Antibiotic Administered: {details}{dose_str}",
                'icon': '💉'
            })
        else:
            events.append({
                'timestamp': timestamp,
                'type': act['type'],
                'details': act['details'] or 'N/A',
                'icon': '📋'
            })

    # Sort events by timestamp
    events_sorted = sorted(events, key=lambda x: x['timestamp'])
    return events_sorted

# Agent orchestration diagram
def display_agent_orchestration():
    st.subheader("Agent Orchestration Architecture")
    dot = graphviz.Digraph()
    dot.attr(rankdir='TB')  # Top to bottom layout for better flow

    # Core agents
    dot.node("Data Simulator", shape="note", style="filled", color="orange", tooltip="sepsis_project_release/scripts/data_simulator.py")
    dot.node("Planner Agent", shape="ellipse", style="filled", color="lightblue", tooltip="Planner agent for care plans")
    dot.node("Executor Agent", shape="ellipse", style="filled", color="lightgreen", tooltip="Executor agent for actions")

    # Sepsis monitoring and detection
    dot.node("Sepsis Monitor", shape="box", style="filled", color="yellow", tooltip="sepsis_project_release/scripts/sepsis_monitor.py")
    dot.node("SIRS Tool", shape="note", style="filled", color="orange", tooltip="sepsis_project_release/agents/tools/sirs_tool.py")
    dot.node("SOFA Tool", shape="note", style="filled", color="orange", tooltip="sepsis_project_release/agents/tools/sofa_tool.py")

    # Lab and antibiotic management
    dot.node("Lab Antibiotic Updater", shape="folder", style="filled", color="lightyellow", tooltip="sepsis_project_release/scripts/lab_antibiotic_activity_updater.py")
    dot.node("Lab Tool", shape="note", style="filled", color="orange", tooltip="sepsis_project_release/agents/tools/lab_tool.py")
    dot.node("Pharma Tool", shape="note", style="filled", color="orange", tooltip="sepsis_project_release/agents/tools/pharma_tool.py")

    # Notification and logging
    dot.node("Logger Tool", shape="box", style="filled", color="lightgrey", tooltip="sepsis_project_release/scripts/logger.py")
    dot.node("Notify Tool", shape="note", style="filled", color="orange", tooltip="sepsis_project_release/agents/tools/notify_tool.py")

    # Data storage and display
    dot.node("PostgreSQL Database", shape="cylinder", style="filled", color="lightgrey", tooltip="Stores patient data and orders")
    dot.node("Streamlit Dashboard", shape="box", style="filled", color="lightpink", tooltip="User interface for monitoring")

    # Additional components
    dot.node("LLM Summary Tool", shape="note", style="filled", color="orange", tooltip="sepsis_project_release/agents/tools/llm_summary.py")

    # Edges - complex workflow as described
    # 1. Data flow from simulator to planner
    dot.edge("Data Simulator", "Planner Agent", label="patient vitals data")

    # 2. Planner drafts plan for executor
    dot.edge("Planner Agent", "Executor Agent", label="care plan")

    # 3. Executor sends data to sepsis monitor for detection
    dot.edge("Executor Agent", "Sepsis Monitor", label="execute detection")
    dot.edge("Data Simulator", "Sepsis Monitor", label="vitals data")
    dot.edge("Sepsis Monitor", "SIRS Tool", label="uses")
    dot.edge("Sepsis Monitor", "SOFA Tool", label="uses")

    # 4. Detection results and data to lab/antibiotic updater
    dot.edge("Sepsis Monitor", "Lab Antibiotic Updater", label="detection results")
    dot.edge("Data Simulator", "Lab Antibiotic Updater", label="patient data")
    dot.edge("Lab Antibiotic Updater", "Lab Tool", label="decides labs")
    dot.edge("Lab Antibiotic Updater", "Pharma Tool", label="decides antibiotics")

    # 5. Continuous monitoring loop
    dot.edge("Lab Antibiotic Updater", "Sepsis Monitor", label="monitor changes", style="dashed", color="blue")
    dot.edge("Sepsis Monitor", "Sepsis Monitor", label="repeat detection", style="dashed", color="red")

    # 6. Data logging
    dot.edge("Data Simulator", "Logger Tool", label="vitals")
    dot.edge("Sepsis Monitor", "Logger Tool", label="detection history")
    dot.edge("Lab Antibiotic Updater", "Logger Tool", label="labs & antibiotics")

    # 7. Notifications
    dot.edge("Sepsis Monitor", "Notify Tool", label="alerts")
    dot.edge("Lab Antibiotic Updater", "Notify Tool", label="updates")
    dot.edge("Notify Tool", "Clinicians/Doctors", label="notifications", dir="forward")

    # 8. All data to dashboard
    dot.edge("Data Simulator", "Streamlit Dashboard", label="real-time data")
    dot.edge("Sepsis Monitor", "Streamlit Dashboard", label="detection results")
    dot.edge("Lab Antibiotic Updater", "Streamlit Dashboard", label="activities")
    dot.edge("Logger Tool", "Streamlit Dashboard", label="logs")
    dot.edge("LLM Summary Tool", "Streamlit Dashboard", label="AI summaries")

    # Database storage
    dot.edge("Lab Antibiotic Updater", "PostgreSQL Database", label="store orders")
    dot.edge("Logger Tool", "PostgreSQL Database", label="store logs")

    st.graphviz_chart(dot)

# --- Streamlit Page Layout ---
st.set_page_config(layout="wide", page_title="ICU Sepsis Dashboard")
st.title("🩺 ICU Sepsis Monitoring Dashboard")
st.caption("Real-time sepsis detection with agent orchestration.")

# Manual refresh button
col_refresh, col_auto = st.columns([1, 3])
with col_refresh:
    if st.button("🔄 Refresh Data", key="refresh_button"):
        st.rerun()

with col_auto:
    st.caption("Data auto-refreshes every 5 seconds. Click refresh to update immediately.")

# Orchestration view
with st.expander("🔄 Agent Workflow (LangGraph)", expanded=False):
    display_agent_orchestration()

# Fetch real-time data
simulator_data = fetch_simulator_data()
detection_results = fetch_detection_results()
lab_antibiotic_activity = fetch_lab_antibiotic_activity()

# Check for sepsis alerts and auto-switch to first patient with sepsis
sepsis_patients = [pid for pid, result in detection_results.items() if result.get('sepsis_diagnosed', False)]
auto_switch_triggered = False

if sepsis_patients:
    # Always prioritize sepsis patients - auto-switch if current patient is not sepsis
    current_patient = st.session_state.get('selected_patient')
    if current_patient not in sepsis_patients:
        # Auto-switch to first sepsis patient for immediate attention
        st.session_state.selected_patient = sepsis_patients[0]
        auto_switch_triggered = True

# Debug info
st.write("---")
st.write("**Debug Info:**")
st.write(f"Simulator data keys: {list(simulator_data.keys()) if simulator_data else 'None'}")
st.write(f"Detection results keys: {list(detection_results.keys()) if detection_results else 'None'}")
st.write(f"Lab Antibiotic Activity: {'Available' if lab_antibiotic_activity else 'None'}")
if sepsis_patients:
    st.write(f"🚨 Sepsis Alert Patients: {sepsis_patients}")
    if auto_switch_triggered:
        st.write("🔄 **AUTO-SWITCHED** to sepsis patient for immediate attention!")
st.write("---")

# Create comprehensive dashboard view
st.subheader("📊 Real-Time System Status")

# System status overview
col1, col2, col3, col4 = st.columns(4)

with col1:
    patient_count = len(simulator_data) if simulator_data else 0
    st.metric("👥 Active Patients", patient_count)

with col2:
    total_vitals = sum(len(vitals) for vitals in simulator_data.values()) if simulator_data else 0
    st.metric("📈 Total Vitals Points", total_vitals)

with col3:
    sepsis_cases = len([r for r in detection_results.values() if r.get('sepsis_diagnosed', False)]) if detection_results else 0
    st.metric("🚨 Sepsis Cases", sepsis_cases)

with col4:
    summaries_count = len([r for r in detection_results.values() if r.get('clinical_summary')]) if detection_results else 0
    st.metric("🧠 AI Summaries", summaries_count)

# Add global CSS for light theme
st.markdown("""
<style>
/* Global background and text color */
body, .main, .stApp {
    background-color: #ffffff !important;
    color: #000000 !important;
}

/* Override Streamlit default background */
[data-testid="stAppViewContainer"], [data-testid="stAppViewBlockContainer"] {
    background-color: #ffffff !important;
    color: #000000 !important;
}

/* Sidebar */
section[data-testid="stSidebar"] > div {
    background-color: #f8f9fa !important;
    color: #000000 !important;
}

/* Header and footer */
header, footer, .st-emotion-cache-1r4w23a {
    background-color: #ffffff !important;
    color: #000000 !important;
}

/* Metrics */
[data-testid="metric-container"] {
    background-color: #ffffff !important;
    color: #000000 !important;
}
.stMetric > label {
    color: #000000 !important;
}
.stMetric > .stMetricValue {
    color: #000000 !important;
}

/* Charts and plots */
[data-testid="stPlotlyChart"], [data-testid="stVegaLiteChart"] {
    background-color: #ffffff !important;
}

/* Dataframes */
.stDataFrame {
    background-color: #ffffff !important;
}
.stDataFrame thead th {
    background-color: #f8f9fa !important;
    color: #000000 !important;
}
.stDataFrame tbody td {
    background-color: #ffffff !important;
    color: #000000 !important;
}

/* Expanders */
.st-expander {
    background-color: #ffffff !important;
    color: #000000 !important;
}
.st-expander > div > label {
    color: #000000 !important;
}

/* Selectboxes and inputs */
.stSelectbox > div > div > div {
    background-color: #ffffff !important;
    color: #000000 !important;
}
.stSelectbox label {
    color: #000000 !important;
}

/* Text areas and inputs */
.stTextArea > label, .stTextInput > label {
    color: #000000 !important;
}
.stTextArea textarea, .stTextInput input {
    background-color: #ffffff !important;
    color: #000000 !important;
    border: 1px solid #ced4da !important;
}

/* Patient status alert styles updated for light theme */
.patient-alert {
    border-radius: 10px;
    padding: 15px;
    margin: 10px 0;
    color: #000000;
}
.patient-normal {
    background-color: #e8f5e8;
    border: 2px solid #4caf50;
    color: #000000;
}
.patient-possible {
    background-color: #fff9c4;
    border: 2px solid #ffeb3b;
    color: #000000;
}
.patient-moderate {
    background-color: #ffe0b2;
    border: 2px solid #ff9800;
    color: #000000;
}
.patient-severe {
    background-color: #ffccbc;
    border: 2px solid #ff5722;
    color: #000000;
}

/* Button styles for light theme */
.stButton > button {
    background-color: #007bff !important;
    color: #000000 !important;
    border: 1px solid #007bff !important;
}
.stButton > button:hover {
    background-color: #0056b3 !important;
    color: #000000 !important;
}

/* Progress bars */
.stProgress > div > div > div {
    background-color: #007bff !important;
}

/* Info, success, warning, error messages */
.stAlert {
    color: #000000 !important;
}

/* Headers */
h1, h2, h3, h4, h5, h6 {
    color: #000000 !important;
}

/* Tables */
.stTable {
    background-color: #ffffff !important;
    color: #000000 !important;
}

/* JSON display */
.stJson {
    background-color: #f8f9fa !important;
    color: #000000 !important;
}

/* Markdown */
.stMarkdown {
    color: #000000 !important;
}

/* Captions */
.stCaption {
    color: #000000 !important;
}

/* Graphviz */
.stGraphviz {
    background-color: #ffffff !important;
}

/* Override any remaining dark elements */
[data-testid="stVerticalBlock"], [data-testid="stHorizontalBlock"] {
    background-color: #ffffff !important;
    color: #000000 !important;
}

/* Containers */
.stContainer {
    background-color: #ffffff !important;
    color: #000000 !important;
}

/* Columns */
.stColumn {
    background-color: #ffffff !important;
    color: #000000 !important;
}

/* Override Streamlit metrics colors */
div[data-testid="stMetricValue"] {
    color: #000000 !important;
}
div[data-testid="stMetricDelta"] {
    color: #444444 !important;
}

/* Override expander background and text */
div[role="button"][aria-expanded="false"] {
    background-color: #f0f0f0 !important;
    color: #000000 !important;
}
div[role="button"][aria-expanded="true"] {
    background-color: #e0e0e0 !important;
    color: #000000 !important;
}

/* Override dataframe background and text */
div[data-testid="stDataFrameContainer"] {
    background-color: #ffffff !important;
    color: #000000 !important;
}

/* Override markdown text color */
div[data-testid="stMarkdownContainer"] {
    color: #000000 !important;
}

/* Override caption text color */
div[data-testid="stCaption"] {
    color: #333333 !important;
}

/* Override Graphviz node colors for light theme */
.graphviz .node rect {
    fill: #f0f0f0 !important;
    stroke: #888888 !important;
}
.graphviz .node ellipse {
    fill: #d0f0d0 !important;
    stroke: #4caf50 !important;
}
.graphviz .node box {
    fill: #f0f0f0 !important;
    stroke: #888888 !important;
}

/* Override selectbox dropdown */
div[role="listbox"] {
    background-color: #ffffff !important;
    color: #000000 !important;
}

/* Override selectbox options */
div[role="option"] {
    background-color: #ffffff !important;
    color: #000000 !important;
}
</style>
""", unsafe_allow_html=True)

# Sepsis Alerts Panel - Show only 4 most recent sepsis alerts
if sepsis_patients:
    st.subheader("🚨 **ACTIVE SEPSIS ALERTS** (Latest 4)")

    # Sort sepsis patients by detection timestamp (most recent first)
    sepsis_alerts = []
    for patient_id in sepsis_patients:
        patient_result = detection_results.get(patient_id, {})
        timestamp = patient_result.get('timestamp', 0)
        sepsis_alerts.append({
            'patient_id': patient_id,
            'timestamp': timestamp,
            'result': patient_result
        })

    # Sort by timestamp (most recent first) and limit to 4
    sepsis_alerts_sorted = sorted(sepsis_alerts, key=lambda x: x['timestamp'], reverse=True)[:4]

    # Create a container for sepsis alerts
    with st.container():
        st.markdown("""
        """, unsafe_allow_html=True)

        for alert in sepsis_alerts_sorted:
            patient_id = alert['patient_id']
            patient_result = alert['result']
            sirs_score = patient_result.get('sirs_score', 0)
            sofa_score = patient_result.get('sofa_score', 0)
            total_severity = sirs_score + sofa_score

            # Determine severity level
            if total_severity >= 15:
                severity = "CRITICAL"
                severity_class = "patient-severe"
                severity_icon = "🔴"
            elif total_severity >= 10:
                severity = "HIGH"
                severity_class = "patient-moderate"
                severity_icon = "🟠"
            else:
                severity = "MODERATE"
                severity_class = "patient-possible"
                severity_icon = "🟡"

            # Create alert card
            st.markdown(f"""
            <div class="patient-alert {severity_class}">
                <h4>{severity_icon} Patient {patient_id} - {severity} SEVERITY</h4>
                <p><strong>SIRS Score:</strong> {sirs_score} | <strong>SOFA Score:</strong> {sofa_score}</p>
                <p><strong>Total Severity:</strong> {total_severity} | <strong>Status:</strong> IMMEDIATE ATTENTION REQUIRED</p>
            </div>
            """, unsafe_allow_html=True)

            # Add quick action button
            if st.button(f"📋 View Details - {patient_id}", key=f"sepsis_view_{patient_id}"):
                st.session_state.selected_patient = patient_id
                st.rerun()

    st.markdown("---")

# Patient Status Panel - Dynamic list of all patients with status indicators
if simulator_data:
    st.subheader("📊 **ACTIVE PATIENT STATUS**")

    # Create a container for patient status alerts
    with st.container():
        st.markdown("""
        """, unsafe_allow_html=True)

        for patient_id in list(simulator_data.keys())[:4]:
            patient_result = detection_results.get(patient_id, {})
            sirs_score = patient_result.get('sirs_score', 0)
            sofa_score = patient_result.get('sofa_score', 0)
            total_severity = sirs_score + sofa_score

            # Determine patient status level
            if sirs_score >= 2 and sofa_score >= 2:
                if total_severity >= 10:
                    status = "SEVERE SEPSIS"
                    status_class = "patient-severe"
                    status_icon = "🔴"
                    status_message = "CRITICAL - IMMEDIATE ATTENTION REQUIRED"
                else:
                    status = "MODERATE SEPSIS"
                    status_class = "patient-moderate"
                    status_icon = "🟠"
                    status_message = "MODERATE - CLINICAL ATTENTION REQUIRED"
            elif sirs_score >= 2 or sofa_score >= 2:
                status = "POSSIBLE SEPSIS"
                status_class = "patient-possible"
                status_icon = "🟡"
                status_message = "MONITOR CLOSELY - POSSIBLE INFECTION"
            else:
                status = "NORMAL"
                status_class = "patient-normal"
                status_icon = "🟢"
                status_message = "STABLE - AGENT MONITORING"

            # Create status card
            st.markdown(f"""
            <div class="patient-alert {status_class}">
                <h4>{status_icon} Patient {patient_id} - {status}</h4>
                <p><strong>SIRS Score:</strong> {sirs_score} | <strong>SOFA Score:</strong> {sofa_score}</p>
                <p><strong>Total Severity:</strong> {total_severity} | <strong>Status:</strong> {status_message}</p>
            </div>
            """, unsafe_allow_html=True)

            # Add quick action button
            if st.button(f"📋 View Details - {patient_id}", key=f"status_view_{patient_id}"):
                st.session_state.selected_patient = patient_id
                st.rerun()

    st.markdown("---")

# Main content area
if not simulator_data:
    st.info("🔍 No simulator data available. Start the data simulator to see real-time monitoring.")
    st.info("💡 Run: `python scripts/data_simulator.py` in a separate terminal")
else:
    # Patient selection
    patient_ids = list(simulator_data.keys())

    # Use session state for patient selection to enable auto-switching
    if 'selected_patient' not in st.session_state or st.session_state.selected_patient not in patient_ids:
        st.session_state.selected_patient = patient_ids[0] if patient_ids else None

    selected_patient = st.selectbox(
        "👤 Select Patient to Monitor",
        patient_ids,
        index=patient_ids.index(st.session_state.selected_patient) if st.session_state.selected_patient in patient_ids else 0,
        key="patient_selector"
    )

    # Update session state when user manually selects a patient
    if selected_patient != st.session_state.selected_patient:
        st.session_state.selected_patient = selected_patient

    if selected_patient:
        col1, col2 = st.columns([1, 1])

        with col1:
            st.subheader(f"📊 Live Vitals - Patient {selected_patient}")

            # Display vitals from simulator
            patient_vitals = simulator_data.get(selected_patient, [])
            if patient_vitals:
                # Convert to DataFrame for display
                vitals_df = pd.DataFrame(patient_vitals)
                if not vitals_df.empty:
                    # Format the data nicely
                    display_df = vitals_df[['label', 'valuenum', 'valueuom', 'charttime']].tail(10)
                    display_df.columns = ['Vital', 'Value', 'Unit', 'Time']
                    st.dataframe(display_df, use_container_width=True, height=300)

                    # Show latest values as metrics - get actual latest values for each vital type
                    if len(vitals_df) > 0:
                        st.subheader("📈 Latest Readings")

                        # Get latest values for different vital types
                        heart_rate_data = vitals_df[vitals_df['label'].str.contains('Heart Rate', case=False, na=False)]
                        temp_data = vitals_df[vitals_df['label'].str.contains('Temperature', case=False, na=False)]
                        bp_data = vitals_df[vitals_df['label'].str.contains('Blood Pressure', case=False, na=False)]

                        latest_hr = heart_rate_data.iloc[-1]['valuenum'] if not heart_rate_data.empty else 'N/A'
                        latest_temp = temp_data.iloc[-1]['valuenum'] if not temp_data.empty else 'N/A'
                        latest_bp = bp_data.iloc[-1]['valuenum'] if not bp_data.empty else 'N/A'

                        metric_cols = st.columns(3)
                        with metric_cols[0]:
                            st.metric("Heart Rate", f"{latest_hr}")
                        with metric_cols[1]:
                            st.metric("Temperature", f"{latest_temp}")
                        with metric_cols[2]:
                            st.metric("Blood Pressure", f"{latest_bp}")
            else:
                st.info("No vitals data available for this patient.")

        with col2:
            st.subheader(f"🔍 Detection Results - Patient {selected_patient}")

            # Show detection results
            patient_result = detection_results.get(selected_patient)
            if patient_result:
                # SIRS/SOFA Scores
                score_cols = st.columns(2)
                with score_cols[0]:
                    sirs_score = patient_result.get('sirs_score', 0)
                    st.metric("📈 SIRS Score", sirs_score,
                             delta="⚠️ High" if sirs_score >= 2 else "✅ Normal")
                with score_cols[1]:
                    sofa_score = patient_result.get('sofa_score', 0)
                    st.metric("🫁 SOFA Score", sofa_score,
                             delta="🚨 Critical" if sofa_score >= 2 else "✅ Normal")

                # Sepsis Status
                sepsis_status = patient_result.get('sepsis_diagnosed', False)
                if sepsis_status:
                    st.error("🚨 **SEPSIS DETECTED** - Immediate clinical attention required!")
                else:
                    st.success("✅ **Normal** - No sepsis indicators detected")

                # Clinical Summary
                clinical_summary = patient_result.get('clinical_summary')
                if clinical_summary:
                    st.subheader("🧠 AI Clinical Summary")
                    st.markdown(clinical_summary)
                else:
                    st.info("🤖 AI summary will be generated when sepsis is detected")

                # Detection timestamp
                timestamp = patient_result.get('timestamp')
                if timestamp:
                    st.caption(f"📅 Last analyzed: {datetime.fromtimestamp(timestamp).strftime('%H:%M:%S')}")
            else:
                st.info("No detection results available yet. Detection analysis will appear here.")

# Lab and Antibiotic Activity Block
if lab_antibiotic_activity:
    st.subheader("🧪 Lab and Antibiotic Activity")
    st.caption("Real-time clinical timeline for selected patient")

    patients = lab_antibiotic_activity.get('patients', [])
    if patients:
        # Patient selection dropdown
        patient_ids = [str(p['subject_id']) for p in patients]
        selected_patient_id = st.selectbox(
            "Select Patient for Activity Timeline",
            patient_ids,
            key="lab_patient_selector"
        )

        # Find selected patient data
        selected_patient = next((p for p in patients if str(p['subject_id']) == selected_patient_id), None)

        if selected_patient:
            st.markdown(f"**Patient {selected_patient_id}** - SIRS: {selected_patient['sirs_score']}, SOFA: {selected_patient['sofa_score']}")

            activities = selected_patient.get('activities', [])
            if activities:
                # Sort activities by timestamp
                activities_sorted = sorted(activities, key=lambda x: x['timestamp'])

                # Display as clinical timeline
                st.markdown("### 📋 Clinical Activity Timeline")
                events = generate_clinical_timeline(selected_patient, detection_results)
                for event in events:
                    st.markdown(f"{event['icon']} **{event['timestamp']}** — {event['details']}")
            else:
                st.info("No recent activities for this patient")
    else:
        st.info("No patient activity data available")

    # Timestamp
    timestamp = lab_antibiotic_activity.get('timestamp')
    if timestamp:
        st.caption(f"Last updated: {datetime.fromisoformat(timestamp).strftime('%H:%M:%S')}")

# System logs section
with st.expander("📋 System Logs & Raw Data", expanded=False):
    if simulator_data:
        st.subheader("🔄 Simulator Data (JSON)")
        st.json(simulator_data)

    if detection_results:
        st.subheader("🔍 Detection Results (JSON)")
        st.json(detection_results)

    if lab_antibiotic_activity:
        st.subheader("🧪 Lab Antibiotic Activity (JSON)")
        st.json(lab_antibiotic_activity)

# Footer with refresh info
st.markdown("---")
st.caption("🔄 Manual refresh available | 🗄️ Data stored in PostgreSQL | 🤖 Agent orchestration via LangGraph")

# Add placeholder for auto-refresh countdown
placeholder = st.empty()

# Auto-refresh countdown
for i in range(5, 0, -1):
    placeholder.text(f"🔄 Next auto-refresh in {i} seconds...")
    time.sleep(1)

# Auto-refresh
placeholder.text("🔄 Refreshing data...")
st.rerun()
