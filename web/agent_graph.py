# 📁 File: web/agent_graph.py

import streamlit as st
import networkx as nx
import matplotlib.pyplot as plt

# Define the orchestration logic
G = nx.DiGraph()

G.add_node("Clinician Input", layer=0)
G.add_node("🧠 Planner Agent", layer=1)
G.add_node("🛠️ Executor Agent", layer=2)
G.add_node("🧪 Labs Tool", layer=3)
G.add_node("💊 Pharma Tool", layer=3)
G.add_node("📨 Notify Tool", layer=3)
G.add_node("✅ Action Summary", layer=4)

G.add_edges_from([
    ("Clinician Input", "🧠 Planner Agent"),
    ("🧠 Planner Agent", "🛠️ Executor Agent"),
    ("🛠️ Executor Agent", "🧪 Labs Tool"),
    ("🛠️ Executor Agent", "💊 Pharma Tool"),
    ("🛠️ Executor Agent", "📨 Notify Tool"),
    ("🛠️ Executor Agent", "✅ Action Summary")
])

# Draw the graph
pos = nx.multipartite_layout(G, subset_key="layer")
st.set_page_config(layout="wide")
st.title("🧠 Sepsis Agent Orchestration Overview")
st.caption("This diagram shows how agents and tools interact in our ICU Sepsis detection pipeline.")

fig, ax = plt.subplots(figsize=(10, 6))
nx.draw(G, pos, with_labels=True, node_size=5000, node_color="#f9f9f9", edge_color="#999",
        font_size=10, font_weight="bold", font_color="black", ax=ax)
st.pyplot(fig)

st.markdown("""
### 🧠 Planner Agent
Responsible for generating the plan of actions based on sepsis detection, using care pathway rules.

### 🛠️ Executor Agent
Executes the plan using:
- 🧪 Labs Tool (orders blood, creatinine, lactate)
- 💊 Pharma Tool (orders antibiotics)
- 📨 Notify Tool (messages ICU doctor)

### ✅ Action Summary
Logs and displays the actions taken and sent to the dashboard.
""")
