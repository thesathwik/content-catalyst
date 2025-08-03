"""
FastAPI application for Content Catalyst AI
Provides REST API endpoints for content analysis and generation
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uvicorn

from .routes import router

# Initialize FastAPI app
app = FastAPI(
    title="Content Catalyst AI API",
    description="AI-powered content analysis and generation API",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routes
app.include_router(router, prefix="/api/v1")

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    try:
        # Initialize all services
        from ..services.content_analyzer import initialize_content_analyzer
        from ..services.drafter import initialize_drafter
        from ..services.atomizer import initialize_atomizer
        from ..services.scheduler import initialize_scheduler
        
        # Initialize content analyzer service
        if not initialize_content_analyzer():
            print("⚠️  Warning: Failed to initialize Content Analyzer Service")
        
        # Initialize drafter service
        if not initialize_drafter():
            print("⚠️  Warning: Failed to initialize Drafter Service")
        
        # Initialize atomizer service
        if not initialize_atomizer():
            print("⚠️  Warning: Failed to initialize Atomizer Service")
        
        # Initialize scheduler service
        if not initialize_scheduler():
            print("⚠️  Warning: Failed to initialize Scheduler Service")
        
        print("✅ Content Catalyst AI API started successfully")
        
    except Exception as e:
        print(f"❌ Failed to start API: {e}")
        raise

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    try:
        from ..services.scheduler import shutdown_scheduler
        shutdown_scheduler()
        print("✅ Content Catalyst AI API shutdown successfully")
    except Exception as e:
        print(f"⚠️  Warning: Error during shutdown: {e}")

if __name__ == "__main__":
    uvicorn.run(
        "app.api.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )
