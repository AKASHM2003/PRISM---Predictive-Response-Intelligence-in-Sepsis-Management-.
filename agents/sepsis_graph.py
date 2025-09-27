from langgraph.graph import StateGraph, END
from typing import Dict, List, Any, TypedDict
from agents.tools.sirs_tool import sirs_met
from agents.tools.sofa_tool import sofa_score
from agents.tools.llm_summary import llm_sepsis_summary
import json
from datetime import datetime

class SepsisState(TypedDict):
    """State for the sepsis detection graph."""
    subject_id: str
    vitals_data: List[Dict[str, Any]]
    sirs_result: Dict[str, Any]
    sofa_result: Dict[str, Any]
    llm_summary: str
    alert_generated: bool
    timestamp: str

def ingest_data(state: SepsisState) -> SepsisState:
    """Ingest data from MQTT (this would be called from the main agent)."""
    # This function is primarily for the graph structure
    # Actual ingestion happens in the main agent script
    return state

def check_sirs(state: SepsisState) -> SepsisState:
    """Check SIRS criteria."""
    print(f"Checking SIRS criteria for subject {state['subject_id']}")
    vitals_json = json.dumps(state['vitals_data'])
    sirs_result_json = sirs_met(vitals_json)
    sirs_result = json.loads(sirs_result_json)
    state['sirs_result'] = sirs_result
    print(f"SIRS result: {sirs_result}")
    return state

def check_sofa(state: SepsisState) -> SepsisState:
    """Check SOFA criteria."""
    print(f"Checking SOFA criteria for subject {state['subject_id']}")
    vitals_json = json.dumps(state['vitals_data'])
    sofa_result_json = sofa_score(vitals_json)
    sofa_result = json.loads(sofa_result_json)
    state['sofa_result'] = sofa_result
    print(f"SOFA result: {sofa_result}")
    return state

def should_continue(state: SepsisState) -> str:
    """Determine if we should continue to LLM summary and alert."""
    sirs_met = state['sirs_result'].get('met', False)
    sofa_met = state['sofa_result'].get('met', False)
    
    if sirs_met and sofa_met:
        print("Both SIRS and SOFA criteria met - proceeding to alert generation")
        return "generate_alert"
    else:
        print("Criteria not met - stopping workflow")
        return "end"

def generate_llm_summary(state: SepsisState) -> SepsisState:
    """Generate LLM summary for the alert."""
    print(f"Generating LLM summary for subject {state['subject_id']}")
    
    # Prepare input for LLM tool
    llm_input = {
        "subject_id": state['subject_id'],
        "vitals_data": state['vitals_data'],
        "sirs_result": state['sirs_result'],
        "sofa_result": state['sofa_result']
    }
    
    summary = llm_sepsis_summary(json.dumps(llm_input))
    state['llm_summary'] = summary
    print("LLM summary generated")
    return state

import csv
import os

def log_alert(state: SepsisState) -> SepsisState:
    """Log the sepsis alert."""
    print(f"Logging alert for subject {state['subject_id']}")
    
    # Create alert data
    alert_data = {
        "subject_id": state['subject_id'],
        "timestamp": state['timestamp'],
        "alert_type": "SEPSIS_LANGGraph",
        "sirs_triggers": state['sirs_result'].get('triggers', []),
        "sofa_triggers": state['sofa_result'].get('triggers', []),
        "sofa_score": state['sofa_result'].get('score', 0),
        "llm_summary": state['llm_summary'],
        "message": f"Sepsis detected via LangGraph for subject {state['subject_id']}",
        "recommended_actions": [
            "Administer broad-spectrum antibiotics",
            "Obtain blood cultures",
            "Start fluid resuscitation",
            "Monitor vital signs closely"
        ]
    }
    
    # Log to text file
    try:
        with open('./logs/sepsis_alerts_langgraph.txt', 'a') as f:
            f.write(f"{datetime.now().isoformat()} - {json.dumps(alert_data)}\n")
    except Exception as e:
        print(f"Error writing to text alert log: {e}")
    
    # Log to CSV file
    try:
        csv_file = './logs/sepsis_alerts.csv'
        file_exists = os.path.exists(csv_file)
        
        with open(csv_file, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'subject_id', 
                'timestamp', 
                'sofa_score', 
                'sirs_triggers', 
                'sofa_triggers', 
                'llm_summary'
            ])
            
            # Write header if file doesn't exist
            if not file_exists:
                writer.writeheader()
            
            # Write CSV row
            writer.writerow({
                'subject_id': state['subject_id'],
                'timestamp': state['timestamp'],
                'sofa_score': state['sofa_result'].get('score', 0),
                'sirs_triggers': ';'.join(state['sirs_result'].get('triggers', [])),
                'sofa_triggers': ';'.join(state['sofa_result'].get('triggers', [])),
                'llm_summary': state['llm_summary'][:100]  # First 100 characters only
            })
            
        print(f"Alert logged to CSV for subject {state['subject_id']}")
        
    except Exception as e:
        print(f"Error writing to CSV alert log: {e}")
    
    # Publish to MQTT (this would be implemented in the main agent)
    state['alert_generated'] = True
    print(f"Alert logged for subject {state['subject_id']}")
    return state

# Create the graph
workflow = StateGraph(SepsisState)

# Add nodes
workflow.add_node("ingest_data", ingest_data)
workflow.add_node("check_sirs", check_sirs)
workflow.add_node("check_sofa", check_sofa)
workflow.add_node("generate_llm_summary", generate_llm_summary)
workflow.add_node("log_alert", log_alert)

# Set entry point
workflow.set_entry_point("ingest_data")

# Add edges
workflow.add_edge("ingest_data", "check_sirs")
workflow.add_edge("check_sirs", "check_sofa")
workflow.add_conditional_edges(
    "check_sofa",
    should_continue,
    {
        "generate_alert": "generate_llm_summary",
        "end": END
    }
)
workflow.add_edge("generate_llm_summary", "log_alert")
workflow.add_edge("log_alert", END)

# Compile the graph
sepsis_graph = workflow.compile()

def create_initial_state(subject_id: str, vitals_data: List[Dict[str, Any]]) -> SepsisState:
    """Create initial state for the graph."""
    return {
        "subject_id": subject_id,
        "vitals_data": vitals_data,
        "sirs_result": {},
        "sofa_result": {},
        "llm_summary": "",
        "alert_generated": False,
        "timestamp": datetime.now().isoformat()
    }
