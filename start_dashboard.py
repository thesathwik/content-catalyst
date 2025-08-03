#!/usr/bin/env python3
"""
Startup script for Content Catalyst AI Streamlit Dashboard
"""

import subprocess
import sys
import os
from pathlib import Path

def main():
    """Start the Streamlit dashboard"""
    print("🚀 Starting Content Catalyst AI Dashboard")
    print("=" * 50)
    
    # Check if we're in the right directory
    project_root = Path(__file__).parent
    if not (project_root / "ui").exists():
        print("❌ Error: Please run this script from the content-catalyst directory")
        sys.exit(1)
    
    # Configuration
    port = 8501
    host = "127.0.0.1"
    
    print(f"📍 Dashboard will be available at: http://{host}:{port}")
    print(f"🔗 API should be running at: http://127.0.0.1:8000")
    print("=" * 50)
    
    try:
        # Start Streamlit
        cmd = [
            sys.executable, "-m", "streamlit", "run",
            "ui/app.py",
            "--server.port", str(port),
            "--server.address", host,
            "--server.headless", "true",
            "--browser.gatherUsageStats", "false"
        ]
        
        print("⏳ Starting Streamlit dashboard...")
        subprocess.run(cmd, cwd=project_root)
        
    except KeyboardInterrupt:
        print("\n🛑 Dashboard stopped by user")
    except Exception as e:
        print(f"❌ Failed to start dashboard: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 