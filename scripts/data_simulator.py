import os
import sys
import json
import time
import random
import asyncio
from datetime import datetime, timedelta
from psycopg2 import connect, pool, OperationalError
from psycopg2.extras import RealDictCursor

# Set global encoding safeguard
os.environ["PYTHONIOENCODING"] = "utf-8"

# Setup path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Load DB config
config_path = os.path.join(os.path.dirname(__file__), "../config/db_config.json")
with open(config_path) as f:
    db_params = json.load(f)
# Connection pool
try:
    conn_pool = pool.SimpleConnectionPool(minconn=1, maxconn=5, **db_params)
except OperationalError as e:
    print("[FATAL] Database connection failed:", e)
    sys.exit(1)

class SepsisSimulator:
    def __init__(self, batch_size=5):
        self.conn = conn_pool.getconn()
        self.cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        self.batch_size = batch_size

        # Load selected patients from the database table
        self.demo_patient_ids = self.load_selected_patients()
        self.current_patient_index = 0
        self.vitals_cache = {}  # Cache vitals for streaming simulation

    def load_selected_patients(self):
        # Load the 10 selected patients from the database table
        query = "SELECT subject_id FROM mimic.selected_patients ORDER BY subject_id;"
        self.cursor.execute(query)
        patients = [str(row['subject_id']) for row in self.cursor.fetchall()]
        return patients

    def get_patient_vitals(self, subject_id):
        if subject_id not in self.vitals_cache:
            # Fetch vitals from the optimized selected_patients_vitals table
            vitals_q = """
                SELECT itemid, label, charttime, valuenum, valueuom
                FROM mimic.selected_patients_vitals
                WHERE subject_id = %s
                ORDER BY charttime DESC
                LIMIT 200;  -- Get more records for better simulation
            """

            try:
                self.cursor.execute(vitals_q, (subject_id,))
                vitals_data = self.cursor.fetchall()
            except Exception as e:
                print(f"[ERROR] Vitals fetch failed for {subject_id}: {e}")
                self.conn.rollback()
                return []

            # Cache the vitals
            self.vitals_cache[subject_id] = [
                {
                    "itemid": r["itemid"],
                    "label": r["label"],
                    "charttime": r["charttime"],
                    "valuenum": float(r["valuenum"]),
                    "valueuom": r["valueuom"]
                }
                for r in vitals_data
            ]

            # Note: The selected_patients_vitals table already contains both SIRS and SOFA parameters
            # No need to fetch additional SIRS data as it's already included in the vitals table

        # Simulate streaming by updating timestamps to current time
        current_time = datetime.now()
        vitals = []
        for v in self.vitals_cache[subject_id]:
            # Update charttime to simulate real-time streaming
            updated_time = current_time - timedelta(seconds=random.randint(0, 3600))  # Within last hour
            vitals.append({
                "itemid": v["itemid"],
                "label": v["label"],
                "charttime": updated_time.isoformat(),
                "valuenum": v["valuenum"] + random.uniform(-0.1, 0.1) * v["valuenum"],  # Slight variation for realism
                "valueuom": v["valueuom"]
            })

        return vitals[:50]  # Limit to 50 for processing

    async def simulate_patient_stream(self, subject_id, duration_seconds=30.0):
        """Simulate real-time streaming for a patient like ICU devices"""
        print(f"\n[STREAMING] Starting real-time simulation for patient {subject_id} ({duration_seconds}s)")

        start_time = time.time()
        stream_count = 0

        while time.time() - start_time < duration_seconds:
            # Get current vitals with slight variations (like device readings)
            vitals = self.get_patient_vitals(subject_id)
            if not vitals:
                break

            # Write vitals to shared data file for detection runner
            self.write_vitals_to_shared_file(subject_id, vitals)

            # Just output vitals without any processing or recommendations
            print(f"[STREAM] Patient {subject_id} - Reading {stream_count + 1}:")
            for v in vitals[:10]:  # Show first 10 vitals for brevity
                print(f"  {v['label']}: {v['valuenum']:.2f} {v['valueuom']} at {v['charttime']}")

            stream_count += 1

            # Sleep to simulate device reading interval (every 5-15 seconds)
            sleep_time = random.uniform(5, 15)
            print(f"[STREAM] Patient {subject_id} - Reading {stream_count} completed. Next reading in {sleep_time:.1f}s...")
            await asyncio.sleep(sleep_time)

        print(f"[STREAMING] Completed {stream_count} readings for patient {subject_id}")

    def write_vitals_to_shared_file(self, subject_id, vitals):
        """Write vitals data to shared file for detection runner"""
        try:
            shared_data_file = os.path.join(os.path.dirname(__file__), 'simulator_data.json')

            # Read existing data or create empty dict
            if os.path.exists(shared_data_file):
                with open(shared_data_file, 'r') as f:
                    content = f.read().strip()
                    if content:
                        shared_data = json.loads(content)
                    else:
                        shared_data = {}
            else:
                shared_data = {}

            # Add/update patient data (keep last 50 readings)
            patient_key = str(subject_id)
            if patient_key not in shared_data:
                shared_data[patient_key] = []

            # Add new vitals to existing data
            for v in vitals:
                shared_data[patient_key].append(v)

            # Keep only last 50 readings to prevent file from growing too large
            shared_data[patient_key] = shared_data[patient_key][-50:]

            # Write back to file
            with open(shared_data_file, 'w') as f:
                json.dump(shared_data, f, indent=2)

        except Exception as e:
            print(f"[ERROR] Failed to write vitals to shared file for {subject_id}: {e}")

    def run(self):
        print("Real-time ICU vitals simulator started...\n")
        print(f"Using {len(self.demo_patient_ids)} selected patients for continuous streaming")
        print("Simulating real-time ICU device streaming with vitals data...")

        while True:
            # Get current patient ID and move to next
            subject_id = self.demo_patient_ids[self.current_patient_index]
            self.current_patient_index = (self.current_patient_index + 1) % len(self.demo_patient_ids)

            # Simulate streaming for this patient for 30-60 seconds
            stream_duration = random.uniform(30, 60)
            asyncio.run(self.simulate_patient_stream(subject_id, stream_duration))

            # Brief pause between patients
            print(f"\nSwitching to next patient in 2 seconds...")
            time.sleep(2)

    def __del__(self):
        try:
            conn_pool.putconn(self.conn)
        except:
            pass

if __name__ == "__main__":
    sim = SepsisSimulator(batch_size=5)
    sim.run()
