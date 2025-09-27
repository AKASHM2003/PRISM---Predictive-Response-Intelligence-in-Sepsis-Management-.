#!/usr/bin/env python3
"""
Dashboard Launcher for ICU Sepsis Monitoring System
Launches the Streamlit dashboard for real-time sepsis monitoring
"""

import os
import sys
import subprocess
import argparse

def main():
    # Setup path to include parent directory
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    sys.path.insert(0, parent_dir)

    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Launch ICU Sepsis Dashboard')
    parser.add_argument('--port', type=int, default=8501, help='Port to run the dashboard on (default: 8501)')
    parser.add_argument('--host', type=str, default='localhost', help='Host to bind to (default: localhost)')
    parser.add_argument('--dashboard', type=str, choices=['main', 'vitals', 'agent'], default='main',
                       help='Which dashboard to launch (default: main)')

    args = parser.parse_args()

    # Select dashboard file based on choice
    dashboard_files = {
        'main': 'sepsis_dashboard.py',
        'vitals': 'vitals_graph.py',
        'agent': 'agent_graph.py'
    }

    dashboard_file = dashboard_files[args.dashboard]
    dashboard_path = os.path.join(current_dir, dashboard_file)

    if not os.path.exists(dashboard_path):
        print(f"❌ Error: Dashboard file '{dashboard_file}' not found at {dashboard_path}")
        sys.exit(1)

    print("🚀 Starting ICU Sepsis Monitoring Dashboard...")
    print(f"📊 Dashboard: {args.dashboard}")
    print(f"🌐 URL: http://{args.host}:{args.port}")
    print("=" * 50)

    # Launch Streamlit
    try:
        cmd = [
            sys.executable, '-m', 'streamlit', 'run',
            dashboard_path,
            '--server.port', str(args.port),
            '--server.address', args.host,
            '--server.headless', 'true',
            '--browser.gatherUsageStats', 'false'
        ]

        subprocess.run(cmd, cwd=parent_dir)

    except KeyboardInterrupt:
        print("\n🛑 Dashboard stopped by user")
    except Exception as e:
        print(f"❌ Error launching dashboard: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
