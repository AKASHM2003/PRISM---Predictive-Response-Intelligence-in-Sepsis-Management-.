import json
import traceback
from agents.tools.sirs_tool import sirs_met
from agents.tools.sofa_tool import sofa_score
from agents.tools.llm_summary import llm_sepsis_summary
from sepsis_project_release.agents.tools.notify_tool import notify_clinicians
from agents.tools.web_scraper import fetch_care_pathway_snippets
from scripts.logger import log_trigger

def executor_node(state):
    """
    LangGraph node function to execute the plan using executor agent
    """
    try:
        print(f"[DEBUG] Executor received state: {json.dumps(state, indent=2, default=str)}")

        plan_text = state.get("plan", "")
        if not plan_text:
            state["execution_summary"] = "ERROR: No plan provided to executor"
            return state

        actions = [a.strip() for a in plan_text.split(",") if a.strip()]
        print(f"[DEBUG] Parsed actions: {actions}")

        patient_id = state.get("subject_id", "UNKNOWN")
        sirs = state.get("sirs_result", {})
        sofa = state.get("sofa_result", {})
        vitals_data = state.get("vitals_data", [])

        # Get dynamic pathway snippets for context
        pathway_snippets = fetch_care_pathway_snippets()
        if not isinstance(pathway_snippets, str):
            if isinstance(pathway_snippets, list):
                pathway_snippets = "\n".join(pathway_snippets)
            else:
                print("[ERROR] Web scraper returned invalid format")
                pathway_snippets = "Standard sepsis care pathway: [fallback text]"

        # Generate ClinicalBERT summary if action is requested
        summary = ""
        if "generate_clinical_summary" in actions:
            print("[INFO] Generating ClinicalBERT clinical summary...")
            summary = llm_sepsis_summary(patient_id, vitals_data, sirs, sofa, pathway_snippets)
            print("[SUCCESS] ClinicalBERT summary generated successfully")

        # Execute other actions based on plan
        executed_actions = []
        for action in actions:
            if action == "generate_clinical_summary":
                executed_actions.append("✅ Clinical summary generated with ClinicalBERT")
            elif action == "notify_clinicians":
                # Send notification to clinicians
                notify_result = notify_clinicians.invoke({
                    "subject_id": patient_id,
                    "message": summary or f"Sepsis alert for patient {patient_id}"
                })
                executed_actions.append(f"✅ Clinicians notified: {notify_result}")
                print(f"[NOTIFICATION] {notify_result}")
            elif action == "order_antibiotics":
                executed_actions.append("✅ Antibiotics ordered (simulated)")
            elif action == "order_labs":
                executed_actions.append("✅ Labs ordered (simulated)")
            elif action == "monitor_patient":
                executed_actions.append("✅ Patient monitoring initiated")
            elif action == "repeat_labs":
                executed_actions.append("✅ Repeat labs scheduled")
            elif action == "routine_monitoring":
                executed_actions.append("✅ Routine monitoring continued")
            else:
                executed_actions.append(f"⚠️ Unknown action: {action}")

        state["execution_summary"] = summary if summary else f"Executed actions: {', '.join(executed_actions)}"
        state["sirs_score"] = sirs
        state["sofa_score"] = sofa
        state["actions_executed"] = executed_actions

        # Send notification to clinicians
        notify_result = notify_clinicians.invoke({
            "subject_id": patient_id,
            "message": summary
        })
        print(f"[NOTIFICATION] {notify_result}")

        # Log the trigger with proper parameters
        from datetime import datetime
        trigger_time = datetime.now().isoformat()
        trigger_type = "sepsis_alert"
        message = f"Sepsis alert for patient {patient_id}: {summary}"
        log_trigger(patient_id, trigger_time, trigger_type, message)
        return state

    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(f"[ERROR] Executor failed:\n{tb}")
        state["execution_summary"] = f"Execution failed: {str(e)}"
        return state
