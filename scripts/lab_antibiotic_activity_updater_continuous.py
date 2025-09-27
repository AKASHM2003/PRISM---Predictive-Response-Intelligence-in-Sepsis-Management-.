import os
import sys
import json
import logging
import psycopg2
from psycopg2.extras import RealDictCursor
import time
from datetime import datetime, timedelta
from decimal import Decimal

# Setup path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import tools
from agents.tools.sirs_tool import sirs_met
from agents.tools.sofa_tool import sofa_score

# Setup logging
logging.basicConfig(filename='logs/lab_antibiotic_activity.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# Load DB config
config_path = os.path.join(os.path.dirname(__file__), "../config/db_config.json")
with open(config_path) as f:
    db_params = json.load(f)

def is_data_simulator_running():
    """Check if data simulator is running by checking for process or file"""
    import subprocess
    try:
        result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq python.exe'], capture_output=True, text=True)
        if 'data_simulator.py' in result.stdout:
            return True
    except:
        pass
    # Fallback: check if simulator_data.json is being updated recently
    data_file = os.path.join(os.path.dirname(__file__), 'simulator_data.json')
    if os.path.exists(data_file):
        mod_time = os.path.getmtime(data_file)
        if time.time() - mod_time < 60:  # Updated within last minute
            return True
    return False

def is_sepsis_monitor_running():
    """Check if sepsis monitor is running"""
    import subprocess
    try:
        result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq python.exe'], capture_output=True, text=True)
        if 'sepsis_monitor.py' in result.stdout:
            return True
    except:
        pass
    # Fallback: check if detection_results.json is being updated
    results_file = os.path.join(os.path.dirname(__file__), 'detection_results.json')
    if os.path.exists(results_file):
        mod_time = os.path.getmtime(results_file)
        if time.time() - mod_time < 60:
            return True
    return False

def get_active_patients():
    """Get active patient IDs from sepsis monitor"""
    # Assume sepsis monitor writes active patients to a file
    active_file = os.path.join(os.path.dirname(__file__), '../../logs/active_patients.json')
    if os.path.exists(active_file):
        with open(active_file, 'r') as f:
            data = json.load(f)
            return data.get('active_patients', [])
    # Fallback: return all selected patients
    conn = psycopg2.connect(**db_params, cursor_factory=RealDictCursor)
    cursor = conn.cursor()
    cursor.execute("SELECT subject_id FROM mimic.selected_patients")
    patients = [row['subject_id'] for row in cursor.fetchall()]
    conn.close()
    return patients

def get_recent_activities(active_patients):
    """Query recent lab and antibiotic activities for active patients"""
    conn = psycopg2.connect(**db_params, cursor_factory=RealDictCursor)
    cursor = conn.cursor()

    # Get activities from last 24 hours
    since = datetime.now() - timedelta(hours=24)

    query = """
    SELECT * FROM mimic.patient_lab_pharma_activity
    WHERE subject_id = ANY(%s)
    AND (
        (charttime >= %s AND labevent_id IS NOT NULL) OR
        (starttime >= %s AND pharmacy_id IS NOT NULL)
    )
    ORDER BY subject_id, COALESCE(charttime, starttime) DESC
    """

    cursor.execute(query, (active_patients, since, since))
    activities = cursor.fetchall()
    conn.close()
    return activities

def calculate_scores(activities):
    """Calculate SIRS and SOFA scores for patients"""
    patient_scores = {}

    for activity in activities:
        subject_id = activity['subject_id']
        if subject_id not in patient_scores:
            patient_scores[subject_id] = {'sirs': 0, 'sofa': 0, 'activities': []}

        # For lab activities, use for scoring
        if activity['labevent_id']:
            def get_converted_valuenum():
                val = activity.get('valuenum')
                if val is not None:
                    try:
                        if isinstance(val, Decimal):
                            return float(val)
                        return float(val)
                    except Exception:
                        return None
                return None

            vitals = [
                {"itemid": int(activity['itemid']), "valuenum": get_converted_valuenum()},
            ]
            # Calculate SIRS
            sirs_result = sirs_met(json.dumps(vitals))
            sirs_score = json.loads(sirs_result).get('count', 0)
            patient_scores[subject_id]['sirs'] = max(patient_scores[subject_id]['sirs'], sirs_score)

            # Calculate SOFA
            sofa_result = sofa_score(json.dumps(vitals))
            sofa_score_val = json.loads(sofa_result).get('score', 0)
            patient_scores[subject_id]['sofa'] = max(patient_scores[subject_id]['sofa'], sofa_score_val)

        patient_scores[subject_id]['activities'].append(activity)

    return patient_scores

def update_dashboard_block(block_name, content):
    """Update the dashboard block by writing to a JSON file"""
    try:
        file_path = os.path.join(os.path.dirname(__file__), f"{block_name}.json")
        with open(file_path, 'w') as f:
            f.write(content)
        logging.info(f"Updated dashboard block {block_name}")
        print(f"✅ Updated {block_name} at {datetime.now().strftime('%H:%M:%S')}")
    except Exception as e:
        logging.error(f"Failed to update dashboard block {block_name}: {e}")
        print(f"❌ Failed to update {block_name}: {e}")

def format_output(patient_scores):
    """Format the output for dashboard display"""
    output = {
        "timestamp": datetime.now().isoformat(),
        "patients": []
    }

    for subject_id, data in patient_scores.items():
        patient_data = {
            "subject_id": subject_id,
            "sirs_score": data['sirs'],
            "sofa_score": data['sofa'],
            "activities": []
        }

        for activity in data['activities'][:5]:  # Limit to 5 recent activities
            def convert_to_serializable(val):
                if val is None:
                    return None
                try:
                    return str(val)
                except:
                    return str(val)

            act = {
                "type": "lab" if activity['labevent_id'] else "antibiotic",
                "timestamp": activity['charttime'].isoformat() if activity['charttime'] else activity['starttime'].isoformat(),
                "details": convert_to_serializable(activity['value']) or convert_to_serializable(activity['medication']),
                "value": convert_to_serializable(activity['valuenum']) or convert_to_serializable(activity['medication']),
                "unit": convert_to_serializable(activity['valueuom']) or convert_to_serializable(activity['route'])
            }
            patient_data['activities'].append(act)

        output["patients"].append(patient_data)

    return json.dumps(output, indent=2)

def main():
    try:
        logging.info("Starting lab_antibiotic_activity_updater")

        # Check if systems are running
        if not is_data_simulator_running():
            logging.warning("Data simulator not running, skipping update")
            print("⚠️ Data simulator not running, skipping update")
            return

        if not is_sepsis_monitor_running():
            logging.warning("Sepsis monitor not running, skipping update")
            print("⚠️ Sepsis monitor not running, skipping update")
            return

        # Get active patients
        active_patients = get_active_patients()
        if not active_patients:
            logging.info("No active patients found")
            print("ℹ️ No active patients found")
            return

        logging.info(f"Processing {len(active_patients)} active patients")
        print(f"🔍 Processing {len(active_patients)} active patients")

        # Get recent activities
        activities = get_recent_activities(active_patients)

        # Calculate scores
        patient_scores = calculate_scores(activities)

        # Format output
        content = format_output(patient_scores)

        # Update dashboard block
        update_dashboard_block("lab_antibiotic_activity", content)

        logging.info("Successfully updated lab_antibiotic_activity block")

    except Exception as e:
        logging.error(f"Error in lab_antibiotic_activity_updater: {str(e)}")
        print(f"❌ Error: {str(e)}")

def run_continuous():
    """Run the updater in a continuous loop"""
    print("🧪 Starting Lab & Antibiotic Activity Updater...")
    print("🔄 Running in continuous mode - press Ctrl+C to stop")
    print("=" * 60)

    while True:
        try:
            main()
            print(f"⏰ Next update in 30 seconds...")
            print("-" * 40)
            time.sleep(30)  # Update every 30 seconds

        except KeyboardInterrupt:
            print("\n🛑 Lab & Antibiotic Activity Updater stopped by user")
            break
        except Exception as e:
            print(f"❌ Error in continuous loop: {str(e)}")
            logging.error(f"Error in continuous loop: {str(e)}")
            time.sleep(10)  # Wait before retrying

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--continuous":
        run_continuous()
    else:
        main()
