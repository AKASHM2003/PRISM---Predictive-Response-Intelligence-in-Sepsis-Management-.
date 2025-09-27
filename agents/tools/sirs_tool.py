from langchain.tools import tool
from typing import List, Dict, Any
import json

@tool
def sirs_met(vitals_data_json: str) -> str:
    """
    Evaluate SIRS criteria for a patient using vitals data.
    
    Parameters:
        vitals_data_json (str): JSON string containing a list of vitals
    
    Returns:
        JSON string with:
        - met (bool): Whether SIRS criteria are met (>=2 triggers)
        - count (int): Number of SIRS triggers
        - triggers (List[str]): Descriptions of triggered conditions
    """
    try:
        vitals_data: List[Dict[str, Any]] = json.loads(vitals_data_json)
    except json.JSONDecodeError:
        return json.dumps({"error": "Invalid JSON input"})
    
    sirs_count = 0
    triggers = []

    for vital in vitals_data:
        itemid = vital.get('itemid')
        valuenum = vital.get('valuenum')
        label = vital.get('label', '').lower()

        if valuenum is None:
            continue

        # Heart Rate > 90 bpm
        if itemid == 220045 and valuenum > 90:
            sirs_count += 1
            triggers.append(f"Heart Rate: {valuenum} > 90 bpm")

        # Respiratory Rate > 20 breaths/min or PaCO2 < 32 mmHg
        elif itemid == 220210 and valuenum > 20:
            sirs_count += 1
            triggers.append(f"Respiratory Rate: {valuenum} > 20 breaths/min")
        elif itemid == 220224 and valuenum < 32:  # PaCO2 itemid assumed as 220224
            sirs_count += 1
            triggers.append(f"PaCO2: {valuenum} < 32 mmHg")

        # Temperature <36°C or >38°C
        elif itemid == 50825 and (valuenum < 36 or valuenum > 38):
            sirs_count += 1
            triggers.append(f"Temperature: {valuenum} °C")

        # WBC count < 4 or > 12 x10^9/L or band forms > 10%
        elif itemid in [51300, 51301] and (valuenum < 4 or valuenum > 12):
            sirs_count += 1
            triggers.append(f"WBC: {valuenum} x10^9/L")

        # Optional: Band forms check (if available)
        # elif itemid == <band_forms_itemid> and valuenum > 10:
        #     sirs_count += 1
        #     triggers.append(f"Band Forms: {valuenum}% > 10%")

    result = {
        "met": sirs_count >= 2,
        "count": sirs_count,
        "triggers": triggers
    }
    return json.dumps(result)
