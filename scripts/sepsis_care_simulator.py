import os
import sys
import json
import logging
import time
from datetime import datetime, timedelta
from collections import defaultdict
import random

# Setup path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Setup logging
logging.basicConfig(filename='logs/sepsis_care_simulator.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

class SepsisCareSimulator:
    def __init__(self):
        self.active_simulations = {}  # patient_id -> simulation state
        self.event_log = []  # Global event log
        self.sepsis_bundle_labs = {
            'lactate': {'name': 'Serum Lactate', 'critical_time': 60, 'followup_interval': 120},
            'blood_cultures': {'name': 'Blood Cultures (Aerobic/Anaerobic)', 'critical_time': 60},
            'cbc': {'name': 'Complete Blood Count (CBC)', 'critical_time': 60},
            'renal_panel': {'name': 'Renal Function Panel (Creatinine, BUN)', 'critical_time': 60},
            'liver_panel': {'name': 'Liver Function Panel (ALT, AST, Bilirubin)', 'critical_time': 120},
            'coagulation': {'name': 'Coagulation Studies (PT/INR, PTT)', 'critical_time': 120},
            'procalcitonin': {'name': 'Procalcitonin', 'critical_time': 180}
        }

        self.antibiotics = {
            'cefepime': {'name': 'Cefepime', 'dose': '2g', 'route': 'IV', 'frequency': 'q8h'},
            'vancomycin': {'name': 'Vancomycin', 'dose': '15-20mg/kg', 'route': 'IV', 'frequency': 'q8-12h'},
            'piperacillin_tazobactam': {'name': 'Piperacillin-Tazobactam (Zosyn)', 'dose': '4.5g', 'route': 'IV', 'frequency': 'q6h'},
            'meropenem': {'name': 'Meropenem', 'dose': '1g', 'route': 'IV', 'frequency': 'q8h'}
        }

    def start_patient_simulation(self, patient_id, sirs_score, sofa_score):
        """Start sepsis care simulation for a patient"""
        if patient_id in self.active_simulations:
            return  # Already running

        simulation_start = datetime.now()
        self.active_simulations[patient_id] = {
            'start_time': simulation_start,
            'sirs_score': sirs_score,
            'sofa_score': sofa_score,
            'events': [],
            'labs_ordered': set(),
            'labs_completed': set(),
            'antibiotics_started': False,
            'blood_cultures_drawn': False,
            'fluid_bolus_given': False,
            'vasopressors_started': False,
            'current_phase': 'initial_assessment'
        }

        # Initial sepsis alert event
        alert_event = {
            'timestamp': simulation_start.isoformat(),
            'patient_id': patient_id,
            'event_type': 'sepsis_alert',
            'message': f'🚨 SEPSIS ALERT triggered for patient {patient_id} at {simulation_start.strftime("%H:%M")} (SIRS: {sirs_score}, SOFA: {sofa_score})',
            'priority': 'CRITICAL'
        }

        self.add_event(alert_event)
        logging.info(f"Started sepsis simulation for patient {patient_id}")

    def add_event(self, event):
        """Add event to log and update simulation state"""
        self.event_log.append(event)

        patient_id = event['patient_id']
        if patient_id in self.active_simulations:
            self.active_simulations[patient_id]['events'].append(event)

        # Keep only recent events (last 100)
        if len(self.event_log) > 100:
            self.event_log = self.event_log[-100:]

    def simulate_initial_response(self, patient_id):
        """Simulate initial sepsis response - order critical labs"""
        sim_state = self.active_simulations.get(patient_id)
        if not sim_state or sim_state['current_phase'] != 'initial_assessment':
            return

        current_time = datetime.now()
        time_since_alert = (current_time - sim_state['start_time']).total_seconds() / 60  # minutes

        # Order lactate and blood cultures immediately (within 5 minutes)
        if time_since_alert >= 1 and 'lactate' not in sim_state['labs_ordered']:
            self.order_lab(patient_id, 'lactate', current_time)
            self.order_lab(patient_id, 'blood_cultures', current_time + timedelta(minutes=2))

        # Order CBC and renal panel (within 10 minutes)
        if time_since_alert >= 5 and 'cbc' not in sim_state['labs_ordered']:
            self.order_lab(patient_id, 'cbc', current_time)
            self.order_lab(patient_id, 'renal_panel', current_time + timedelta(minutes=3))

        # Start antibiotics if blood cultures drawn and within 1 hour
        if (time_since_alert >= 15 and sim_state['blood_cultures_drawn'] and
            not sim_state['antibiotics_started']):
            self.start_empiric_antibiotics(patient_id, current_time)

        # Move to monitoring phase after initial orders
        if time_since_alert >= 30:
            sim_state['current_phase'] = 'monitoring'

    def order_lab(self, patient_id, lab_type, order_time):
        """Order a specific lab test"""
        lab_info = self.sepsis_bundle_labs[lab_type]
        sim_state = self.active_simulations[patient_id]

        # Order event
        order_event = {
            'timestamp': order_time.isoformat(),
            'patient_id': patient_id,
            'event_type': 'lab_ordered',
            'message': f'🧪 {lab_info["name"]} ordered at {order_time.strftime("%H:%M")}',
            'lab_type': lab_type,
            'priority': 'HIGH'
        }
        self.add_event(order_event)
        sim_state['labs_ordered'].add(lab_type)

        # Simulate lab completion (results available after 30-90 minutes)
        result_delay = random.randint(30, 90)  # minutes
        result_time = order_time + timedelta(minutes=result_delay)

        # Schedule lab result event
        result_value = self.generate_lab_result(lab_type)
        result_event = {
            'timestamp': result_time.isoformat(),
            'patient_id': patient_id,
            'event_type': 'lab_result',
            'message': f'📊 {lab_info["name"]} result: {result_value} at {result_time.strftime("%H:%M")}',
            'lab_type': lab_type,
            'result': result_value,
            'priority': 'NORMAL'
        }

        # Add result event (in a real system, this would be triggered by timer)
        self.add_event(result_event)
        sim_state['labs_completed'].add(lab_type)

        # Special handling for blood cultures
        if lab_type == 'blood_cultures':
            sim_state['blood_cultures_drawn'] = True

    def start_empiric_antibiotics(self, patient_id, start_time):
        """Start empiric antibiotic therapy"""
        sim_state = self.active_simulations[patient_id]

        # Choose antibiotic based on suspected source (simplified)
        antibiotic_key = random.choice(list(self.antibiotics.keys()))
        antibiotic = self.antibiotics[antibiotic_key]

        antibiotic_event = {
            'timestamp': start_time.isoformat(),
            'patient_id': patient_id,
            'event_type': 'antibiotic_started',
            'message': f'💊 EMPIRIC ANTIBIOTIC THERAPY INITIATED: {antibiotic["name"]} {antibiotic["dose"]} {antibiotic["route"]} {antibiotic["frequency"]} at {start_time.strftime("%H:%M")}',
            'antibiotic': antibiotic,
            'priority': 'CRITICAL'
        }

        self.add_event(antibiotic_event)
        sim_state['antibiotics_started'] = True

        # Check if within 1-hour bundle target
        time_to_antibiotics = (start_time - sim_state['start_time']).total_seconds() / 60
        if time_to_antibiotics <= 60:
            target_event = {
                'timestamp': start_time.isoformat(),
                'patient_id': patient_id,
                'event_type': 'bundle_target_met',
                'message': f'✅ SEPSIS BUNDLE TARGET MET: Antibiotics initiated within 1 hour ({time_to_antibiotics:.1f} minutes)',
                'priority': 'SUCCESS'
            }
            self.add_event(target_event)

    def generate_lab_result(self, lab_type):
        """Generate realistic lab result values"""
        results = {
            'lactate': f'{random.uniform(1.2, 4.5):.1f} mmol/L',
            'cbc': f'WBC: {random.uniform(8.0, 18.0):.1f} K/μL, Hgb: {random.uniform(10.0, 14.0):.1f} g/dL',
            'renal_panel': f'Creatinine: {random.uniform(0.7, 2.5):.1f} mg/dL, BUN: {random.uniform(15, 45):.0f} mg/dL',
            'liver_panel': f'ALT: {random.uniform(20, 80):.0f} U/L, AST: {random.uniform(15, 60):.0f} U/L',
            'coagulation': f'PT: {random.uniform(11, 15):.1f} sec, INR: {random.uniform(0.8, 1.2):.1f}',
            'procalcitonin': f'{random.uniform(0.1, 5.0):.2f} ng/mL',
            'blood_cultures': 'Pending (final results in 48 hours)' if random.random() > 0.7 else 'No growth at 48 hours'
        }
        return results.get(lab_type, 'Result pending')

    def simulate_monitoring_phase(self, patient_id):
        """Simulate ongoing monitoring and follow-up care"""
        sim_state = self.active_simulations.get(patient_id)
        if not sim_state or sim_state['current_phase'] != 'monitoring':
            return

        current_time = datetime.now()
        time_since_alert = (current_time - sim_state['start_time']).total_seconds() / 60

        # Follow-up lactate (every 2 hours for first 6 hours)
        if (time_since_alert >= 120 and 'lactate' in sim_state['labs_completed'] and
            time_since_alert % 120 < 30):  # Check every ~2 hours
            self.order_lab(patient_id, 'lactate', current_time)

        # Additional labs if not ordered yet
        if time_since_alert >= 60 and 'liver_panel' not in sim_state['labs_ordered']:
            self.order_lab(patient_id, 'liver_panel', current_time)

        if time_since_alert >= 90 and 'coagulation' not in sim_state['labs_ordered']:
            self.order_lab(patient_id, 'coagulation', current_time)

    def update_simulations(self):
        """Update all active simulations"""
        for patient_id in list(self.active_simulations.keys()):
            try:
                self.simulate_initial_response(patient_id)
                self.simulate_monitoring_phase(patient_id)
            except Exception as e:
                logging.error(f"Error updating simulation for patient {patient_id}: {e}")

    def get_recent_events(self, limit=20):
        """Get recent events for dashboard display"""
        return sorted(self.event_log[-limit:], key=lambda x: x['timestamp'], reverse=True)

    def get_patient_events(self, patient_id, limit=10):
        """Get events for specific patient"""
        patient_events = [e for e in self.event_log if e['patient_id'] == patient_id]
        return sorted(patient_events[-limit:], key=lambda x: x['timestamp'], reverse=True)

    def cleanup_old_simulations(self):
        """Remove simulations older than 24 hours"""
        cutoff_time = datetime.now() - timedelta(hours=24)
        to_remove = []

        for patient_id, sim_state in self.active_simulations.items():
            if sim_state['start_time'] < cutoff_time:
                to_remove.append(patient_id)

        for patient_id in to_remove:
            del self.active_simulations[patient_id]
            logging.info(f"Cleaned up old simulation for patient {patient_id}")

# Global simulator instance
simulator = SepsisCareSimulator()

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

def check_for_new_sepsis_alerts():
    """Check detection results for new sepsis alerts"""
    try:
        results_file = os.path.join(os.path.dirname(__file__), 'detection_results.json')
        if os.path.exists(results_file):
            with open(results_file, 'r') as f:
                detection_results = json.load(f)

            for patient_id, result in detection_results.items():
                if result.get('sepsis_diagnosed', False):
                    sirs_score = result.get('sirs_score', 0)
                    sofa_score = result.get('sofa_score', 0)

                    # Start simulation if not already running
                    if patient_id not in simulator.active_simulations:
                        simulator.start_patient_simulation(patient_id, sirs_score, sofa_score)
                        print(f"🎯 Started sepsis care simulation for patient {patient_id}")

    except Exception as e:
        logging.error(f"Error checking for sepsis alerts: {e}")

def format_events_for_dashboard():
    """Format recent events for dashboard display"""
    recent_events = simulator.get_recent_events(15)

    output = {
        "timestamp": datetime.now().isoformat(),
        "active_simulations": len(simulator.active_simulations),
        "events": recent_events
    }

    return json.dumps(output, indent=2)

def main():
    """Main simulation loop"""
    try:
        print("🏥 Starting Sepsis Care Simulator...")

        # Check for new sepsis alerts
        check_for_new_sepsis_alerts()

        # Update all active simulations
        simulator.update_simulations()

        # Cleanup old simulations
        simulator.cleanup_old_simulations()

        # Update dashboard
        content = format_events_for_dashboard()
        update_dashboard_block("sepsis_care_simulation", content)

        print(f"📊 Active simulations: {len(simulator.active_simulations)}")

    except Exception as e:
        logging.error(f"Error in sepsis care simulator: {str(e)}")
        print(f"❌ Error: {str(e)}")

def run_continuous():
    """Run the simulator in continuous mode"""
    print("🏥 Starting Sepsis Care Simulator (Continuous Mode)")
    print("🔄 Simulating real-time ICU sepsis care workflow...")
    print("=" * 60)

    while True:
        try:
            main()
            print(f"⏰ Next simulation update in 30 seconds...")
            print("-" * 40)
            time.sleep(30)

        except KeyboardInterrupt:
            print("\n🛑 Sepsis Care Simulator stopped by user")
            break
        except Exception as e:
            print(f"❌ Error in continuous loop: {str(e)}")
            logging.error(f"Error in continuous loop: {str(e)}")
            time.sleep(10)

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--continuous":
        run_continuous()
    else:
        main()
