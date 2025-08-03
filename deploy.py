#!/usr/bin/env python3
"""
Content Catalyst AI - Deployment Script
"""

import os
import sys
import subprocess
import shutil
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
        print(f"Error output: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ is required")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} detected")
    return True

def create_directories():
    """Create necessary directories"""
    directories = [
        "logs",
        "models",
        "chroma_db",
        "config"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✅ Created directory: {directory}")

def setup_environment():
    """Setup environment variables"""
    env_file = Path(".env")
    if not env_file.exists():
        env_content = """# Content Catalyst AI Environment Variables
APP_NAME=Content Catalyst AI
ENVIRONMENT=production
DEBUG=false

# Database
DATABASE_URL=sqlite:///./contentai.db

# Models
MODELS_DIR=models
PHI3_MODEL=phi3-mini-4k-instruct-q4.gguf

# API
API_HOST=0.0.0.0
API_PORT=8000

# Dashboard
DASHBOARD_PORT=8501

# Logging
LOG_LEVEL=INFO
"""
        with open(env_file, 'w') as f:
            f.write(env_content)
        print("✅ Created .env file")

def install_dependencies():
    """Install Python dependencies"""
    return run_command("pip install -r requirements.txt", "Installing dependencies")

def setup_models():
    """Setup AI models"""
    return run_command("python scripts/setup_models.py", "Setting up AI models")

def create_startup_scripts():
    """Create startup scripts"""
    
    # API startup script
    api_script = """#!/bin/bash
# Content Catalyst AI - API Server Startup Script

export PYTHONPATH="${PYTHONPATH}:$(pwd)"
python start_api.py
"""
    
    # Dashboard startup script
    dashboard_script = """#!/bin/bash
# Content Catalyst AI - Dashboard Startup Script

export PYTHONPATH="${PYTHONPATH}:$(pwd)"
python start_dashboard.py
"""
    
    # Combined startup script
    combined_script = """#!/bin/bash
# Content Catalyst AI - Combined Startup Script

export PYTHONPATH="${PYTHONPATH}:$(pwd)"

echo "Starting Content Catalyst AI..."
echo "API Server: http://localhost:8000"
echo "Dashboard: http://localhost:8501"
echo ""

# Start API server in background
python start_api.py &
API_PID=$!

# Wait a moment for API to start
sleep 3

# Start dashboard
python start_dashboard.py &
DASHBOARD_PID=$!

echo "Content Catalyst AI is running!"
echo "Press Ctrl+C to stop all services"

# Wait for interrupt
trap "echo 'Stopping services...'; kill $API_PID $DASHBOARD_PID; exit" INT
wait
"""
    
    with open("start_api.sh", "w") as f:
        f.write(api_script)
    
    with open("start_dashboard.sh", "w") as f:
        f.write(dashboard_script)
    
    with open("start_all.sh", "w") as f:
        f.write(combined_script)
    
    # Make scripts executable
    os.chmod("start_api.sh", 0o755)
    os.chmod("start_dashboard.sh", 0o755)
    os.chmod("start_all.sh", 0o755)
    
    print("✅ Created startup scripts")

def create_systemd_service():
    """Create systemd service file"""
    service_content = """[Unit]
Description=Content Catalyst AI
After=network.target

[Service]
Type=simple
User=content-catalyst
WorkingDirectory=/opt/content-catalyst-ai
Environment=PYTHONPATH=/opt/content-catalyst-ai
ExecStart=/usr/bin/python3 start_api.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
    
    with open("content-catalyst-ai.service", "w") as f:
        f.write(service_content)
    
    print("✅ Created systemd service file")

def create_dockerfile():
    """Create Dockerfile for containerization"""
    dockerfile_content = """FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    build-essential \\
    curl \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p logs models chroma_db config

# Expose ports
EXPOSE 8000 8501

# Set environment variables
ENV PYTHONPATH=/app
ENV ENVIRONMENT=production

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \\
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

# Start command
CMD ["python", "start_all.sh"]
"""
    
    with open("Dockerfile", "w") as f:
        f.write(dockerfile_content)
    
    print("✅ Created Dockerfile")

def create_docker_compose():
    """Create docker-compose.yml"""
    compose_content = """version: '3.8'

services:
  content-catalyst-ai:
    build: .
    ports:
      - "8000:8000"  # API
      - "8501:8501"  # Dashboard
    volumes:
      - ./logs:/app/logs
      - ./models:/app/models
      - ./chroma_db:/app/chroma_db
      - ./contentai.db:/app/contentai.db
    environment:
      - ENVIRONMENT=production
      - API_HOST=0.0.0.0
      - DASHBOARD_PORT=8501
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
"""
    
    with open("docker-compose.yml", "w") as f:
        f.write(compose_content)
    
    print("✅ Created docker-compose.yml")

def main():
    """Main deployment function"""
    print("🚀 Content Catalyst AI - Deployment Script")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Create directories
    create_directories()
    
    # Setup environment
    setup_environment()
    
    # Install dependencies
    if not install_dependencies():
        print("❌ Failed to install dependencies")
        sys.exit(1)
    
    # Setup models
    if not setup_models():
        print("❌ Failed to setup models")
        sys.exit(1)
    
    # Create startup scripts
    create_startup_scripts()
    
    # Create deployment files
    create_systemd_service()
    create_dockerfile()
    create_docker_compose()
    
    print("\n🎉 Deployment completed successfully!")
    print("\n📋 Next Steps:")
    print("1. Start the application:")
    print("   ./start_all.sh")
    print("\n2. Or use Docker:")
    print("   docker-compose up -d")
    print("\n3. Or use systemd (Linux):")
    print("   sudo cp content-catalyst-ai.service /etc/systemd/system/")
    print("   sudo systemctl enable content-catalyst-ai")
    print("   sudo systemctl start content-catalyst-ai")
    print("\n4. Access the application:")
    print("   API: http://localhost:8000")
    print("   Dashboard: http://localhost:8501")
    print("   CLI: python cli/launcher.py status")

if __name__ == "__main__":
    main() 