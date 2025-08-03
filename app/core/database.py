"""
Database setup and session management for Content Catalyst AI
"""

from sqlmodel import SQLModel, create_engine, Session
from typing import Generator
import os
from pathlib import Path

# Database configuration
DATABASE_URL = "sqlite:///./contentai.db"

# Create engine with SQLite-specific settings
engine = create_engine(
    DATABASE_URL,
    echo=False,  # Set to True for SQL query logging
    connect_args={"check_same_thread": False}  # SQLite specific
)

def create_database():
    """Create all database tables"""
    SQLModel.metadata.create_all(engine)
    print("✅ Database tables created successfully")

def get_session() -> Generator[Session, None, None]:
    """Dependency to get database session"""
    with Session(engine) as session:
        yield session

def init_database():
    """Initialize database with tables"""
    # Ensure database directory exists
    db_path = Path("contentai.db")
    if not db_path.exists():
        print("📦 Creating new database...")
    
    # Create all tables
    create_database()
    
    # Check if database has existing data
    try:
        with Session(engine) as session:
            from .models import BrandProfile
            existing_profiles = session.query(BrandProfile).count()
            
            if existing_profiles == 0:
                print("🌱 Database is empty - ready for first brand profile")
            else:
                print(f"📊 Database initialized with {existing_profiles} existing brand profiles")
    except Exception as e:
        print(f"⚠️  Note: {e}")
        print("✅ Database tables created successfully")

# Database utility functions
def reset_database():
    """Reset database by dropping and recreating all tables"""
    print("⚠️  Resetting database...")
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    print("✅ Database reset complete")

def backup_database(backup_path: str = None):
    """Create a backup of the database"""
    import shutil
    from datetime import datetime
    
    if backup_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"contentai_backup_{timestamp}.db"
    
    try:
        shutil.copy2("contentai.db", backup_path)
        print(f"✅ Database backed up to: {backup_path}")
        return backup_path
    except Exception as e:
        print(f"❌ Backup failed: {e}")
        return None

def get_database_stats():
    """Get basic database statistics"""
    with Session(engine) as session:
        from .models import (
            BrandProfile, CompetitorSite, CompetitorArticle, 
            ContentDraft, SocialMediaPost, UserEdit
        )
        
        stats = {
            "brand_profiles": session.query(BrandProfile).count(),
            "competitor_sites": session.query(CompetitorSite).count(),
            "competitor_articles": session.query(CompetitorArticle).count(),
            "content_drafts": session.query(ContentDraft).count(),
            "social_posts": session.query(SocialMediaPost).count(),
            "user_edits": session.query(UserEdit).count(),
        }
        
        return stats