# 📁 File: agents/langgraph/graph_builder.py

from langgraph.graph import StateGraph
from agents.planner_agent import planner_node
from agents.executor_agent import executor_node
from typing import TypedDict, List, Optional

class SepsisState(TypedDict):
    subject_id: str
    sirs_result: dict
    sofa_result: dict
    vitals_data: List[dict]
    plan: List[str]
    execution_summary: Optional[str]

def build_langgraph_flow():
    builder = StateGraph(SepsisState)

    builder.add_node("planner", planner_node)
    builder.add_node("executor", executor_node)

    builder.set_entry_point("planner")
    builder.add_edge("planner", "executor")
    builder.set_finish_point("executor")

    return builder.compile()
