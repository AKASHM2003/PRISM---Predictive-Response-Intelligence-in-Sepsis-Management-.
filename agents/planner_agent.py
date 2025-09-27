# 📁 File: agents/planner_agent.py

import json
from langgraph.graph import StateGraph, END
from agents.tools.sirs_tool import sirs_met
from agents.tools.sofa_tool import sofa_score
from agents.tools.llm_summary import llm_sepsis_summary
# from agents.tools.pharma_tool import order_antibiotic
# from agents.tools.lab_tool import order_labs
# from agents.tools.notify_tool import notify_clinicians

class PlannerAgent:
    def __init__(self):
        pass

    def plan_actions(self, state):
        patient_id = state["subject_id"]
        vitals_data = state.get("vitals_data", [])
        sofa_score_val = state.get("sofa_result", {}).get("score", 0)
        sirs_count = state.get("sirs_result", {}).get("count", 0)
        plan = []

        # Rule-based planning based on sepsis criteria
        if sirs_count >= 2 and sofa_score_val >= 2:
            plan.append("generate_clinical_summary")
            plan.append("order_antibiotics")
            plan.append("order_labs")
            plan.append("notify_clinicians")
        elif sirs_count >= 2:
            plan.append("generate_clinical_summary")
            plan.append("monitor_patient")
            plan.append("repeat_labs")
        else:
            plan.append("routine_monitoring")

        return ", ".join(plan)  # Return plan as a string

planner = PlannerAgent()

# LangGraph node function for planner
def planner_node(state):
    """
    LangGraph node function to create a plan using planner agent with ClinicalBERT integration
    """
    try:
        print(f"[DEBUG] Planner received state: {json.dumps(state, indent=2, default=str)}")

        patient_id = state.get("subject_id", "UNKNOWN")
        vitals_data = state.get("vitals_data", [])

        # Calculate SIRS and SOFA if not already provided
        if "sirs_result" not in state:
            sirs_result = sirs_met(vitals_data)
            state["sirs_result"] = sirs_result
        else:
            sirs_result = state["sirs_result"]

        if "sofa_result" not in state:
            sofa_result = sofa_score(vitals_data)
            state["sofa_result"] = sofa_result
        else:
            sofa_result = state["sofa_result"]

        # Generate plan using the planner agent
        plan = planner.plan_actions(state)
        state["plan"] = plan

        print(f"[DEBUG] Planner generated plan: {plan}")
        return state

    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(f"[ERROR] Planner failed:\n{tb}")
        state["plan"] = f"Planning failed: {str(e)}"
        return state
