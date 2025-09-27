-- Create sepsis_alerts table for dashboard
CREATE TABLE IF NOT EXISTS mimic.sepsis_alerts (
    id SERIAL PRIMARY KEY,
    subject_id INTEGER NOT NULL,
    trigger_type VARCHAR(50) NOT NULL,
    trigger_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sirs_score INTEGER,
    sofa_score INTEGER,
    message TEXT,
    clinical_summary TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index for faster queries
CREATE INDEX IF NOT EXISTS idx_sepsis_alerts_subject_id ON mimic.sepsis_alerts(subject_id);
CREATE INDEX IF NOT EXISTS idx_sepsis_alerts_trigger_time ON mimic.sepsis_alerts(trigger_time DESC);
