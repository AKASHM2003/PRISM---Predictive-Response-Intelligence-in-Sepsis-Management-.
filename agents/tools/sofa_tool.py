from langchain.tools import tool
from typing import List, Dict, Any
import json

@tool
def sofa_score(vitals_data_json: str) -> str:
    """
    Calculate SOFA score from vitals and lab data.

    Parameters:
        vitals_data_json (str): JSON string of vitals/labs

    Returns:
        JSON string with:
        - met (bool): SOFA >= 2
        - score (int): Total SOFA score
        - triggers (List[str]): Triggers that contributed to the score
    """
    try:
        vitals_data: List[Dict[str, Any]] = json.loads(vitals_data_json)
    except json.JSONDecodeError:
        return json.dumps({"error": "Invalid JSON input"})

    sofa_score_total = 0
    triggers = []

    # Initialize organ scores
    respiratory_score = 0
    coagulation_score = 0
    liver_score = 0
    cardiovascular_score = 0
    cns_score = 0
    renal_score = 0

    # Helper function to update score and triggers
    def add_score(system_name, value, threshold_desc):
        triggers.append(f"{system_name}: {value} {threshold_desc}")

    for vital in vitals_data:
        itemid = vital.get('itemid')
        valuenum = vital.get('valuenum')

        if valuenum is None:
            continue

        # Respiratory: PaO2/FiO2 ratio (approximate, assuming FiO2 constant or 1.0)
        if itemid == 50821:  # PaO2
            # Assuming FiO2 = 1 for calculation if FiO2 not available
            pao2_fio2 = valuenum  # Adjust if FiO2 is available
            if pao2_fio2 >= 400:
                respiratory_score = 0
            elif 300 <= pao2_fio2 < 400:
                respiratory_score = 1
                add_score("Respiratory", pao2_fio2, "≥300 and <400 (Score 1)")
            elif 200 <= pao2_fio2 < 300:
                respiratory_score = 2
                add_score("Respiratory", pao2_fio2, "≥200 and <300 (Score 2)")
            elif 100 <= pao2_fio2 < 200:
                respiratory_score = 3
                add_score("Respiratory", pao2_fio2, "≥100 and <200 (Score 3)")
            else:
                respiratory_score = 4
                add_score("Respiratory", pao2_fio2, "<100 (Score 4)")

        # Coagulation: Platelet count
        elif itemid == 51265:
            if valuenum >= 150:
                coagulation_score = 0
            elif 100 <= valuenum < 150:
                coagulation_score = 1
                add_score("Coagulation (Platelets)", valuenum, "≥100 and <150 (Score 1)")
            elif 50 <= valuenum < 100:
                coagulation_score = 2
                add_score("Coagulation (Platelets)", valuenum, "≥50 and <100 (Score 2)")
            elif 20 <= valuenum < 50:
                coagulation_score = 3
                add_score("Coagulation (Platelets)", valuenum, "≥20 and <50 (Score 3)")
            else:
                coagulation_score = 4
                add_score("Coagulation (Platelets)", valuenum, "<20 (Score 4)")

        # Liver: Bilirubin (mg/dL)
        elif itemid == 50885:
            if valuenum < 1.2:
                liver_score = 0
            elif 1.2 <= valuenum < 2.0:
                liver_score = 1
                add_score("Liver (Bilirubin)", valuenum, "≥1.2 and <2.0 (Score 1)")
            elif 2.0 <= valuenum < 6.0:
                liver_score = 2
                add_score("Liver (Bilirubin)", valuenum, "≥2.0 and <6.0 (Score 2)")
            elif 6.0 <= valuenum < 12.0:
                liver_score = 3
                add_score("Liver (Bilirubin)", valuenum, "≥6.0 and <12.0 (Score 3)")
            else:
                liver_score = 4
                add_score("Liver (Bilirubin)", valuenum, "≥12.0 (Score 4)")

        # Cardiovascular: MAP and Vasopressor (assumed item for MAP)
        elif itemid == 220052:
            # MAP thresholds and vasopressor assumption (no vasopressor data provided)
            if valuenum >= 70:
                cardiovascular_score = 0
            elif valuenum < 70:
                cardiovascular_score = 1
                add_score("Cardiovascular (MAP)", valuenum, "<70 (Score 1)")
            # To implement vasopressor info, more data would be needed

        # CNS: Glasgow Coma Scale (GCS)
        elif itemid == 198:
            if valuenum == 15:
                cns_score = 0
            elif 13 <= valuenum < 15:
                cns_score = 1
                add_score("Neurologic (GCS)", valuenum, "13-14 (Score 1)")
            elif 10 <= valuenum < 13:
                cns_score = 2
                add_score("Neurologic (GCS)", valuenum, "10-12 (Score 2)")
            elif 6 <= valuenum < 10:
                cns_score = 3
                add_score("Neurologic (GCS)", valuenum, "6-9 (Score 3)")
            else:
                cns_score = 4
                add_score("Neurologic (GCS)", valuenum, "<6 (Score 4)")

        # Renal: Creatinine
        elif itemid == 50912:
            if valuenum < 1.2:
                renal_score = 0
            elif 1.2 <= valuenum < 2.0:
                renal_score = 1
                add_score("Renal (Creatinine)", valuenum, "≥1.2 and <2.0 (Score 1)")
            elif 2.0 <= valuenum < 3.5:
                renal_score = 2
                add_score("Renal (Creatinine)", valuenum, "≥2.0 and <3.5 (Score 2)")
            elif 3.5 <= valuenum < 5.0:
                renal_score = 3
                add_score("Renal (Creatinine)", valuenum, "≥3.5 and <5.0 (Score 3)")
            else:
                renal_score = 4
                add_score("Renal (Creatinine)", valuenum, "≥5.0 (Score 4)")
            
        # Optional: Renal urine output can be additional scoring input (if data available)

    sofa_score_total = (respiratory_score + coagulation_score + liver_score +
                       cardiovascular_score + cns_score + renal_score)

    result = {
        "met": sofa_score_total >= 2,
        "score": sofa_score_total,
        "triggers": triggers
    }

    return json.dumps(result)
