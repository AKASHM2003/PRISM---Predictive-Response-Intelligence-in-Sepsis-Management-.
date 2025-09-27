@echo off
echo 🧪 Starting Lab & Antibiotic Activity Updater (Continuous Mode)
echo.
cd /d %~dp0
python scripts/lab_antibiotic_activity_updater_continuous.py --continuous
pause
