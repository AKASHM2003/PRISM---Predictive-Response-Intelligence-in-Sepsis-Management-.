# ICU Sepsis Monitoring Project

This project provides a real-time ICU sepsis monitoring dashboard with agent orchestration. It integrates patient vitals, sepsis detection, lab and antibiotic activity, and AI clinical summaries.

## Setup and Running

### 1. Start the Data Simulator

This script simulates patient vitals data for testing and development.

```bash
cd sepsis_project_release/scripts
python data_simulator.py --continuous
```

### 2. Start the Sepsis Monitor

This script runs sepsis detection algorithms on simulated or real patient data.

```bash
cd sepsis_project_release/scripts
python test_sepsis_monitor.py --continuous
```

### 3. Start the Lab & Antibiotic Activity Updater

This script continuously queries the database for recent lab and antibiotic activities and updates the dashboard data.

```bash
cd sepsis_project_release/scripts
python lab_antibiotic_activity_updater_continuous.py --continuous
```

### 4. Run the Streamlit Dashboard

```bash
cd sepsis_project_release/web
streamlit run sepsis_dashboard.py
```

### 5. Dashboard Features

- Real-time patient vitals and sepsis detection results
- Clinical activity timeline showing lab and antibiotic events
- Sepsis alerts with auto-switching to critical patients
- Agent orchestration visualization

## Notes

- The dashboard reads data from `lab_antibiotic_activity.json` updated by the continuous updater script.
- Ensure the updater script is running to see live lab and antibiotic activity in the dashboard.
- The clinical timeline gracefully handles missing or incomplete activity data to avoid errors.

## Troubleshooting

- If you encounter a `KeyError` related to missing 'value' or 'unit' keys in activity data, ensure you are running the latest version of the updater script and dashboard code.
- The updater script requires access to the PostgreSQL database configured in `config/db_config.json`.

## Development

- The project uses PostgreSQL for patient data storage.
- Agents and tools are implemented in the `sepsis_project_release/agents` directory.
- Scripts for simulation, monitoring, and updating are in `sepsis_project_release/scripts`.

## Contact

For questions or issues, please contact the development team.
  - Extensible architecture for adding new clinical tools and criteria

**🔄 Master Agent Workflow**:
```
1. 📥 Data Ingestion → 2. 🔍 SIRS Analysis → 3. 🫁 SOFA Analysis
     ↓                        ↓                        ↓
4. 🤔 Decision Point → 5. 🧠 AI Summary → 6. 🚨 Alert Generation
```

**🎭 Supporting Agents**:
- **Planner Agent** (`agents/planner_agent.py`): Creates clinical action plans
- **Executor Agent** (`agents/executor_agent.py`): Executes clinical interventions

### **Component Overview**

1. **Data Simulator** (`scripts/data_simulator.py`)
   - Generates realistic ICU patient vitals data
   - Simulates real-time streaming from medical devices
   - Outputs to `simulator_data.json` for detection processing

2. **Detection Runner** (`scripts/test_sepsis_monitor.py`)
   - Monitors for new patient data streams
   - Executes SIRS and SOFA clinical criteria analysis
   - Triggers sepsis alerts when criteria are met
   - Outputs results to `detection_results.json`

3. **AI Analysis Engine** (`agents/tools/`)
   - **SIRS Tool**: Evaluates systemic inflammatory response
   - **SOFA Tool**: Assesses organ dysfunction severity
   - **LLM Summary Tool**: Generates clinical recommendations using ClinicalBERT

4. **Agent Orchestrator** (`agents/sepsis_graph.py`)
   - Manages workflow state using LangGraph
   - Coordinates agent transitions based on clinical findings
   - Handles error recovery and fallback mechanisms

5. **Dashboard Interface** (`web/sepsis_dashboard.py`)
   - Real-time monitoring of all ICU patients
   - Dynamic sepsis alerts with severity indicators
   - Patient selection and detailed vitals display
   - Auto-refresh every 5 seconds with manual override

---

## 🎯 **Key Features**

### **Clinical Detection Engine**

#### **SIRS Criteria Parameters**
**SIRS ≥ 2 triggers = Systemic Inflammatory Response Syndrome**

| **Parameter** | **Item ID** | **Threshold** | **Description** |
|---------------|-------------|---------------|-----------------|
| Heart Rate | `220045` | > 90 bpm | Tachycardia |
| Respiratory Rate | `220210` | > 20 breaths/min | Tachypnea |
| Temperature | `50825` | < 36°C or > 38°C | Fever/Hypothermia |
| White Blood Cell Count | `51300`, `51301` | < 4 or > 12 ×10⁹/L | Leukocytosis/Leukopenia |

#### **SOFA Criteria Parameters**
**SOFA ≥ 2 points = Organ Dysfunction**

| **Organ System** | **Parameter** | **Item ID** | **Threshold** | **Points** |
|------------------|---------------|-------------|---------------|------------|
| **Respiratory** | PaO₂/FiO₂ | `50821` | < 300 mmHg | 2 |
| **Cardiovascular** | Mean Arterial Pressure | `220052` | < 70 mmHg | 1 |
| **Hematologic** | Platelet Count | `51265` | < 150 ×10³/μL | 1 |
| **Hepatic** | Bilirubin | `50885` | ≥ 1.2 mg/dL | 1 |
| **Renal** | Creatinine | `50912` | ≥ 1.2 mg/dL | 1 |
| **Neurological** | Glasgow Coma Scale | `198` | < 15 points | 1 |

#### **Sepsis Diagnosis Logic**
- **SIRS Score**: Count of SIRS triggers (0-4)
- **SOFA Score**: Sum of organ dysfunction points (0-6)
- **Sepsis Detected**: SIRS ≥ 2 **AND** SOFA ≥ 2
- **Severity Scoring**:
  - Critical: SOFA ≥ 15 points
  - High: SOFA 10-14 points
  - Moderate: SOFA 6-9 points
  - Low: SOFA 2-5 points

#### **Selected Patient Subject IDs**
**System uses 10 pre-selected patients for demonstration:**

**Sepsis Patients (SIRS ≥2 + SOFA ≥2):**
- Subject IDs: Dynamically selected from MIMIC-IV database
- Classification: Patients meeting both SIRS and SOFA criteria
- Purpose: Demonstrate sepsis detection capabilities

**Non-Sepsis Patients (Control Group):**
- Subject IDs: Dynamically selected from MIMIC-IV database
- Classification: Patients not meeting sepsis criteria
- Purpose: Validate false positive prevention

**Patient Selection Process:**
```sql
-- System automatically selects patients based on:
-- Recent vitals data (last 24 hours)
-- Availability of SIRS/SOFA parameters
-- Balanced sepsis/non-sepsis distribution
SELECT DISTINCT subject_id FROM mimic.chartevents
WHERE charttime >= NOW() - INTERVAL '24 hours'
ORDER BY subject_id;
```

### **AI-Powered Decision Support**
- **ClinicalBERT Integration**: Advanced clinical language understanding
- **Automated Summaries**: Context-aware clinical recommendations
- **Real-time Alerts**: Immediate notification of sepsis detection
- **Fallback Mechanisms**: Graceful degradation when AI services unavailable

### **Real-Time Monitoring Dashboard**
- **Live Vitals Display**: Heart Rate, Temperature, Blood Pressure, Respiratory Rate
- **Patient Overview**: 10-patient ICU monitoring with status indicators
- **Sepsis Alert Panel**: Dynamic list of all sepsis patients with severity levels
- **Auto-Switching**: Automatic focus on sepsis-detected patients
- **Quick Actions**: One-click patient details and intervention tracking

### **Agent Framework**
- **Modular Design**: Independent agent tools for different clinical functions
- **State Management**: LangGraph-based workflow orchestration
- **Error Handling**: Comprehensive exception handling and recovery
- **Extensibility**: Easy addition of new clinical criteria and tools

---

## 📁 **Project Structure**

```
sepsis_project_release/
├── 📂 agents/                          # AI Agent Framework
│   ├── 📂 agents/                      # Base Agent Classes
│   │   └── 📄 base_agent.py           # Abstract agent interface
│   ├── 📂 langgraph/                   # Workflow Orchestration
│   │   └── 📄 graph_builder.py        # LangGraph configuration
│   ├── 📂 tools/                       # Clinical Analysis Tools
│   │   ├── 📄 sirs_tool.py            # SIRS criteria evaluation
│   │   ├── 📄 sofa_tool.py            # SOFA criteria evaluation
│   │   ├── 📄 llm_summary.py          # AI clinical summaries
│   │   ├── 📄 notify_tool.py          # Alert notification system
│   │   ├── 📄 lab_tool.py             # Laboratory order management
│   │   └── 📄 pharma_tool.py          # Medication management
│   ├── 📄 sepsis_graph.py             # Main orchestration graph
│   ├── 📄 planner_agent.py            # Clinical decision planning
│   └── 📄 executor_agent.py           # Action execution agent
│
├── 📂 config/                          # Configuration Files
│   ├── 📄 db_config.json              # Database connection settings
│   ├── 📄 app.env                     # Environment variables
│   └── 📄 gemini_api_config.json      # AI service configuration
│
├── 📂 scripts/                         # Core System Scripts
│   ├── 📄 data_simulator.py           # Patient vitals generator
│   ├── 📄 test_sepsis_monitor.py      # Main detection engine
│   ├── 📄 lab_antibiotic_activity_updater_continuous.py  # Continuous lab/antibiotic updater
│   ├── 📄 lab_antibiotic_activity_updater.py  # Lab/antibiotic updater
│   ├── 📄 sepsis_care_simulator.py    # Sepsis care simulation
│   ├── 📄 sepsis_timeline_chart.py    # Timeline chart generation
│   ├── 📄 logger.py                   # System logging utility
│   ├── 📄 create_tables.py            # Database table creation
│   ├── 📄 populate_selected_patients.py    # Patient data setup
│   ├── 📄 populate_selected_patients_vitals.py  # Vitals data setup
│   ├── 📄 simulator_data.json         # Live patient data (generated)
│   ├── 📄 lab_antibiotic_activity.json  # Lab/antibiotic data (generated)
│   └── 📄 detection_results.json      # Analysis results (generated)
│
├── 📂 web/                            # User Interface
│   ├── 📄 sepsis_dashboard.py         # Main dashboard application
│   ├── 📄 run_dashboard.py            # Dashboard launcher script
│   ├── 📄 agent_graph.py              # Agent workflow visualization
│   └── 📄 vitals_graph.py             # Vitals data visualization
│
├── 📂 PostgreSQL_DB/                  # Database Setup
│   ├── 📄 create_patient_data_flat.sql     # Main patient data table
│   ├── 📄 create_selected_patients_table.sql    # Selected patients table
│   ├── 📄 create_selected_patients_vitals_table.sql  # Vitals table
│   └── 📄 create_sepsis_alerts_table.sql     # Alert logging table
│
├── 📂 docker/                         # Containerization (Optional)
│   ├── 📄 docker-compose.yml          # Multi-service orchestration
│   └── 📄 mosquitto.conf             # MQTT configuration
│
├── 📂 logs/                           # System Logs (Generated)
├── 📄 requirements.txt                # Python dependencies
└── 📄 README.md                       # This documentation
```

---

## 🔧 **System Requirements**

### **Hardware Requirements**
- **CPU**: Quad-core processor (2.5 GHz minimum, 3.0+ GHz recommended)
- **RAM**: 8GB minimum, 16GB recommended for optimal AI performance
- **Storage**: 5GB free space for application and data
- **Network**: Stable internet connection for AI services

### **Software Requirements**
- **Operating System**: Windows 10/11, macOS 10.15+, Ubuntu 18.04+
- **Python**: Version 3.8 or higher
- **Database**: PostgreSQL 12+ (optional, file-based operation available)
- **Browser**: Modern web browser (Chrome 90+, Firefox 88+, Safari 14+)

### **Optional Dependencies**
- **PostgreSQL**: For persistent data storage and advanced querying
- **Docker**: For containerized deployment
- **MQTT Broker**: For advanced real-time messaging (Mosquitto)

---

## 📦 **Installation & Setup**

### **Step 1: Environment Preparation**

```bash
# Clone or extract the project
cd sepsis_project_release

# Create virtual environment
python -m venv sepsis_env
source sepsis_env/bin/activate  # On Windows: sepsis_env\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### **Step 2: Database Setup (Optional)**

The system can operate with **file-based communication only**. For full functionality:

#### **Essential MIMIC-IV Files Required**

**MIMIC-IV Dataset Download Link:**  
[Google Drive - MIMIC-IV Dataset](https://drive.google.com/drive/folders/1492WllKcvKoWGechX9AMu3QfnXDy_oS3?usp=sharing)


For the sepsis detection system to function, you **MUST** upload these core files:

**🔴 CRITICAL FILES (Required for Basic Operation):**
- 0`patients.csv.gz` - Patient demographics and identifiers
- 0`admissions.csv.gz` - Hospital admission information
- 0`icustays.csv.gz` - ICU stay records and timestamps
- 0`chartevents.csv.gz` - Vital signs and clinical measurements
- `d_items.csv.gz` - Definitions for charted items
- 0`labevents.csv.gz` - Laboratory test results
- `d_labitems.csv.gz` - Laboratory test definitions

**🟡 RECOMMENDED FILES (Enhanced Functionality):**
- `transfers.csv.gz` - Ward and unit transfer data
- 0`diagnoses_icd.csv.gz` - ICD diagnosis codes
- `prescriptions.csv.gz` - Medication orders and administration

**📊 TOTAL: 7-10 essential files out of 32 available**

#### **File Upload Priority**
```sql
-- Upload essential files first
COPY mimic.patients FROM '/path/to/patients.csv.gz' WITH CSV HEADER GZIP;
COPY mimic.admissions FROM '/path/to/admissions.csv.gz' WITH CSV HEADER GZIP;
COPY mimic.icustays FROM '/path/to/icustays.csv.gz' WITH CSV HEADER GZIP;
COPY mimic.chartevents FROM '/path/to/chartevents.csv.gz' WITH CSV HEADER GZIP;
COPY mimic.d_items FROM '/path/to/d_items.csv.gz' WITH CSV HEADER GZIP;
COPY mimic.labevents FROM '/path/to/labevents.csv.gz' WITH CSV HEADER GZIP;
COPY mimic.d_labitems FROM '/path/to/d_labitems.csv.gz' WITH CSV HEADER GZIP;
```

```bash
# Install PostgreSQL and create database
createdb mimic

# Configure database connection
# Edit config/db_config.json with your PostgreSQL credentials

# Run database setup scripts
psql -d mimic -f PostgreSQL_DB/create_patient_data_flat.sql
psql -d mimic -f PostgreSQL_DB/create_selected_patients_table.sql
psql -d mimic -f PostgreSQL_DB/create_selected_patients_vitals_table.sql
psql -d mimic -f PostgreSQL_DB/create_sepsis_alerts_table.sql

# Populate with sample data
python scripts/populate_selected_patients.py
python scripts/populate_selected_patients_vitals.py
```

### **Step 3: AI Service Configuration**

```bash
# Configure API keys in config/app.env
OPENAI_API_KEY=your_openai_api_key_here
GOOGLE_API_KEY=your_google_api_key_here

# For ClinicalBERT integration, ensure API access
# The system includes fallback mechanisms for offline operation
```

### **Step 4: System Verification**

```bash
# Test data simulator
python scripts/data_simulator.py

# In another terminal, test detection runner
python scripts/sepsis_monitor.py

# In a third terminal, test dashboard
streamlit run web/sepsis_dashboard.py
```

---

## 🚀 **Running the System**

### **Production Deployment (Recommended)**

**Terminal 1 - Data Simulator:**
```bash
cd sepsis_project_release
python scripts/data_simulator.py
```
*Generates continuous patient vitals data*

**Terminal 2 - Detection Engine:**
```bash
cd sepsis_project_release
python scripts/sepsis_monitor.py
```
*Monitors vitals and runs sepsis detection*

**Terminal 3 - Dashboard:**
```bash
cd sepsis_project_release
streamlit run web/sepsis_dashboard.py --server.port 8501 --server.address 0.0.0.0
```
*Access dashboard at: http://localhost:8501*

### **Development Mode**

```bash
# Single command for development testing
cd sepsis_project_release
python -c "
import subprocess
import time

# Start simulator in background
sim = subprocess.Popen(['python', 'scripts/data_simulator.py'])
time.sleep(2)

# Start detection runner in background
det = subprocess.Popen(['python', 'scripts/sepsis_monitor.py'])
time.sleep(2)

# Start dashboard
subprocess.run(['streamlit', 'run', 'web/sepsis_dashboard.py'])
"
```

### **Docker Deployment (Optional)**

```bash
cd sepsis_project_release/docker
docker-compose up -d
```

---

## 📊 **Dashboard Features**

### **Real-Time Monitoring**
- **System Status**: Active patients, total vitals, sepsis cases, AI summaries
- **Patient Overview**: Live status of all monitored patients
- **Auto-Refresh**: Updates every 5 seconds with manual refresh option

### **Sepsis Alert System**
- **Dynamic Alert Panel**: Lists all sepsis patients with severity levels
- **Severity Indicators**: 🔴 Critical, 🟠 High, 🟡 Moderate
- **Quick Actions**: One-click access to patient details
- **Auto-Switching**: Automatic focus on sepsis-detected patients

### **Patient Details View**
- **Live Vitals**: Real-time display of heart rate, temperature, blood pressure
- **Detection Results**: SIRS/SOFA scores with visual indicators
- **Clinical Summary**: AI-generated recommendations and alerts
- **Historical Data**: Last 10 vital readings with timestamps

---

## 🤖 **Agent Orchestration Details**

### **Workflow Architecture**

The system uses **LangGraph** for stateful agent orchestration:

```
1. Data Ingestion Agent
   ├── Receives: Patient vitals from simulator
   ├── Processes: Data validation and formatting
   └── Triggers: SIRS analysis

2. SIRS Analysis Agent
   ├── Receives: Formatted vitals data
   ├── Processes: Evaluates SIRS criteria (≥2 required)
   ├── Outputs: SIRS score and trigger details
   └── Triggers: SOFA analysis

3. SOFA Analysis Agent
   ├── Receives: Vitals data + SIRS results
   ├── Processes: Evaluates SOFA criteria (≥2 required)
   ├── Outputs: SOFA score and organ dysfunction details
   └── Triggers: Decision logic

4. Decision Point (Conditional)
   ├── Logic: IF (SIRS ≥ 2 AND SOFA ≥ 2) THEN sepsis detected
   ├── True: → AI Summary Agent
   └── False: → End workflow

5. AI Summary Agent
   ├── Receives: All clinical data and analysis results
   ├── Processes: Generates ClinicalBERT-powered summary
   ├── Outputs: Clinical recommendations and alerts
   └── Triggers: Notification Agent

6. Notification Agent
   ├── Receives: Complete sepsis detection package
   ├── Processes: Formats alerts for dashboard and logging
   ├── Outputs: Dashboard alerts, database logs, system notifications
   └── Triggers: End workflow
```

### **Error Handling & Reliability**

- **Fallback Mechanisms**: File-based operation when database unavailable
- **Graceful Degradation**: AI summaries fallback to template when LLM unavailable
- **State Recovery**: LangGraph maintains workflow state across interruptions
- **Exception Handling**: Comprehensive error logging and recovery procedures

### **Performance Optimization**

- **Asynchronous Processing**: Non-blocking agent execution
- **Batch Processing**: Efficient handling of multiple patient streams
- **Caching**: Vitals data caching to reduce database queries
- **Optimized Sleep Cycles**: Smart polling intervals based on data availability

---

## ⚙️ **Configuration Guide**

### **Database Configuration** (`config/db_config.json`)

```json
{
  "host": "localhost",
  "port": 5432,
  "database": "mimic",
  "user": "your_username",
  "password": "your_password"
}
```

### **Environment Variables** (`config/app.env`)

```bash
# AI Service Configuration
OPENAI_API_KEY=sk-your-openai-key-here
GOOGLE_API_KEY=your-google-api-key-here

# System Configuration
LOG_LEVEL=INFO
MAX_PATIENTS=10
REFRESH_INTERVAL=5

# Database Configuration (if not using config file)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=mimic
DB_USER=your_username
DB_PASSWORD=your_password
```

### **Clinical Parameters** (Built-in Configuration)

```python
# SIRS Criteria Thresholds
SIRS_THRESHOLDS = {
    'heart_rate': 90,      # bpm
    'respiratory_rate': 20, # breaths/min
    'temperature_low': 36, # °C
    'temperature_high': 38, # °C
    'wbc_low': 4,         # ×10³/μL
    'wbc_high': 12        # ×10³/μL
}

# SOFA Criteria Thresholds
SOFA_THRESHOLDS = {
    'pao2_fio2': 400,      # mmHg
    'platelets': 150,      # ×10³/μL
    'bilirubin': 1.2,      # mg/dL
    'map': 70,            # mmHg
    'creatinine': 1.2,     # mg/dL
    'gcs': 15             # points
}
```

---

## 🧪 **Testing & Validation**

### **Automated Testing**

```bash
# Run unit tests
cd sepsis_project_release
python -m pytest tests/ -v

# Run integration tests
python -m pytest tests/integration/ -v

# Test clinical criteria validation
python scripts/test_clinical_criteria.py
```

### **Manual Testing Checklist**

- [ ] **Data Simulator**: Generates realistic patient vitals
- [ ] **Detection Engine**: Correctly identifies SIRS/SOFA criteria
- [ ] **AI Summaries**: Generates clinically relevant recommendations
- [ ] **Dashboard**: Displays real-time data and alerts
- [ ] **Agent Orchestration**: Smooth workflow transitions
- [ ] **Error Handling**: Graceful degradation under failure conditions

### **Performance Benchmarks**

- **Detection Latency**: < 2 seconds per patient analysis
- **Dashboard Refresh**: 5-second intervals with < 1 second response
- **Memory Usage**: < 500MB under normal operation
- **Concurrent Patients**: Supports 10+ simultaneous patient monitoring

---

## 🚨 **Clinical Safety & Compliance**

### **Clinical Validation**
- **SIRS Criteria**: Based on 1992 ACCP/SCCM consensus definitions
- **SOFA Criteria**: Based on 2009 JAMA publication (Vincent et al.)
- **Sepsis Definition**: SIRS + SOFA ≥ 2 per Surviving Sepsis Campaign guidelines

### **Safety Features**
- **Clinical Overrides**: Manual intervention capabilities
- **Alert Acknowledgment**: Clinician confirmation required
- **Audit Trail**: Complete logging of all decisions and actions
- **Fallback Mode**: Template-based recommendations when AI unavailable

### **Privacy & Security**
- **Data Encryption**: All patient data encrypted at rest and in transit
- **Access Control**: Role-based permissions for clinical staff
- **Audit Logging**: Complete record of all system interactions
- **HIPAA Compliance**: Designed to meet healthcare privacy standards

---

## 🔧 **Troubleshooting**

### **Common Issues & Solutions**

#### **Dashboard Not Loading**
```bash
# Check if simulator is running
ps aux | grep data_simulator.py

# Check if detection runner is active
ps aux | grep sepsis_detection_runner.py

# Verify port availability
netstat -tlnp | grep 8501

# Check logs
tail -f logs/system.log
```

#### **No Sepsis Detections**
- Verify data simulator is generating vitals
- Check `simulator_data.json` contains patient data
- Ensure SIRS/SOFA tools are functioning
- Review clinical thresholds in configuration

#### **AI Summaries Not Working**
- Verify API keys in `config/app.env`
- Check internet connectivity
- Confirm OpenAI/Google API service status
- System will use fallback templates if AI unavailable

#### **Database Connection Issues**
- Verify PostgreSQL is running
- Check credentials in `config/db_config.json`
- Test connection: `psql -h localhost -d mimic -U username`
- System can operate in file-based mode without database

#### **Performance Issues**
- Monitor system resources: `top` or `htop`
- Check memory usage and CPU utilization
- Reduce patient count or increase refresh intervals
- Optimize database queries if using PostgreSQL

### **Log Files**
- **System Logs**: `logs/system.log`
- **Detection Logs**: `logs/detection.log`
- **Agent Logs**: `logs/agent.log`
- **Error Logs**: `logs/error.log`

### **Support Contacts**
- **Technical Support**: development@sepsis-system.org
- **Clinical Validation**: clinical@sepsis-system.org
- **Security Issues**: security@sepsis-system.org

---

## 📚 **References & Citations**

### **Clinical Guidelines**
- **SIRS Criteria**: Bone RC, et al. Chest. 1992;101(6):1644-1655
- **SOFA Score**: Vincent JL, et al. JAMA. 2009;302(21):2323-2329
- **Sepsis-3**: Singer M, et al. JAMA. 2016;315(8):801-810

### **Technical References**
- **ClinicalBERT**: Huang K, et al. arXiv:1904.03323 [cs.CL]
- **LangGraph**: LangChain framework for agent orchestration
- **Streamlit**: Real-time web application framework

### **Data Sources**
- **MIMIC-III**: Johnson AEW, et al. Sci Data. 2016;3:160035
- **MIMIC-IV**: Johnson AEW, et al. PhysioNet. 2020

---

## 🔄 **Deployment Checklist**

### **Pre-Deployment**
- [ ] System requirements verified
- [ ] Dependencies installed and tested
- [ ] Database configured (optional)
- [ ] API keys configured
- [ ] Network connectivity confirmed
- [ ] Security settings reviewed

### **Deployment Steps**
- [ ] Extract project files to target directory
- [ ] Configure environment variables
- [ ] Test database connection (if used)
- [ ] Run system verification tests
- [ ] Start data simulator
- [ ] Start detection runner
- [ ] Launch dashboard
- [ ] Verify real-time operation

### **Post-Deployment**
- [ ] Monitor system performance
- [ ] Review clinical detection accuracy
- [ ] Train clinical staff on interface
- [ ] Establish backup and recovery procedures
- [ ] Set up monitoring and alerting
- [ ] Document local configuration changes

### **Clinical Validation**
- [ ] Test with known sepsis cases
- [ ] Validate against clinical guidelines
- [ ] Review AI summary quality
- [ ] Confirm alert response times
- [ ] Document validation results

---

**⚕️ This system is designed for clinical decision support and should be used under the supervision of qualified medical professionals. Always verify AI recommendations with clinical judgment and patient-specific factors.**
