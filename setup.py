#!/usr/bin/env python3
"""
Content Catalyst AI - Setup Script
Quick setup after cloning the repository
"""

import os
import sys
import subprocess
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 Content Catalyst AI - Quick Setup")
    print("=" * 40)
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ is required")
        sys.exit(1)
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    
    # Install dependencies
    if not run_command("pip install -r requirements.txt", "Installing dependencies"):
        print("❌ Failed to install dependencies")
        sys.exit(1)
    
    # Create necessary directories
    directories = ["logs", "models", "chroma_db", "config"]
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✅ Created directory: {directory}")
    
    # Setup models
    if not run_command("python scripts/setup_models.py", "Setting up AI models"):
        print("⚠️  Model setup failed - you can run this manually later")
    
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next Steps:")
    print("1. Start the application:")
    print("   python deploy.py")
    print("\n2. Or start manually:")
    print("   python start_api.py &")
    print("   python start_dashboard.py")
    print("\n3. Access the application:")
    print("   API: http://localhost:8000")
    print("   Dashboard: http://localhost:8501")
    print("   CLI: python cli/launcher.py status")

if __name__ == "__main__":
    main() 