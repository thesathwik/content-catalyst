#!/usr/bin/env python3
"""
Startup script for Content Catalyst AI FastAPI server
"""

import uvicorn
import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def main():
    """Start the FastAPI server"""
    print("🚀 Starting Content Catalyst AI API Server")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not (project_root / "app").exists():
        print("❌ Error: Please run this script from the content-catalyst directory")
        sys.exit(1)
    
    # Configuration
    host = "127.0.0.1"
    port = 8000
    reload = True
    
    print(f"📍 Server will be available at: http://{host}:{port}")
    print(f"📚 API Documentation: http://{host}:{port}/docs")
    print(f"🔄 Auto-reload: {'enabled' if reload else 'disabled'}")
    print("=" * 50)
    
    try:
        # Start the server
        uvicorn.run(
            "app.api.main:app",
            host=host,
            port=port,
            reload=reload,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 