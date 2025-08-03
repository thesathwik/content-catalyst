"""
Automated Scheduler Service for Content Catalyst AI
Handles scheduled tasks for competitor monitoring and content analysis
"""

import asyncio
import json
import logging
from typing import List, Dict, Optional, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from pathlib import Path
import uuid

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from ..core.config import settings
from .market_analyzer import get_market_analyzer, MarketAnalyzer, CompetitorContent, MarketInsight
from .content_analyzer import get_content_analyzer, ContentAnalyzerService
from .brand_learner import get_brand_learner, BrandLearningService

console = Console()
logger = logging.getLogger(__name__)

@dataclass
class CompetitorConfig:
    """Configuration for a competitor to monitor"""
    name: str
    urls: List[str]
    content_types: List[str] = None  # blog, social, product, etc.
    monitoring_frequency: str = "daily"  # daily, weekly, monthly
    enabled: bool = True
    last_monitored: Optional[datetime] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.content_types is None:
            self.content_types = ["blog", "product", "company"]
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "urls": self.urls,
            "content_types": self.content_types,
            "monitoring_frequency": self.monitoring_frequency,
            "enabled": self.enabled,
            "last_monitored": self.last_monitored.isoformat() if self.last_monitored else None,
            "metadata": self.metadata
        }

@dataclass
class MonitoringJob:
    """Represents a monitoring job execution"""
    id: str
    job_type: str  # competitor_monitoring, content_analysis, insight_generation
    status: str  # pending, running, completed, failed
    start_time: datetime
    end_time: Optional[datetime] = None
    result: Dict[str, Any] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "job_type": self.job_type,
            "status": self.status,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "result": self.result,
            "error": self.error,
            "metadata": self.metadata
        }

class AutomatedScheduler:
    """
    Automated scheduler for competitor monitoring and content analysis
    """
    
    def __init__(self):
        self.scheduler: Optional[BackgroundScheduler] = None
        self.is_initialized = False
        
        # Service instances
        self.market_analyzer: Optional[MarketAnalyzer] = None
        self.content_analyzer: Optional[ContentAnalyzerService] = None
        self.brand_learner: Optional[BrandLearningService] = None
        
        # Configuration
        self.competitors: Dict[str, CompetitorConfig] = {}
        self.job_history: List[MonitoringJob] = []
        
        # Job store configuration
        self.jobstore_url = f"sqlite:///{settings.database_url.replace('sqlite:///', '')}"
        
        console.print("🤖 Automated Scheduler initialized")
    
    def initialize(self) -> bool:
        """Initialize the scheduler and services"""
        try:
            console.print("🔄 Initializing Automated Scheduler...")
            
            # Initialize services
            self.market_analyzer = get_market_analyzer()
            self.content_analyzer = get_content_analyzer()
            self.brand_learner = get_brand_learner()
            
            # Initialize APScheduler with simpler configuration
            job_defaults = {
                'coalesce': False,
                'max_instances': 3
            }
            
            self.scheduler = BackgroundScheduler(
                job_defaults=job_defaults,
                timezone='UTC'
            )
            
            # Add event listeners
            self.scheduler.add_listener(self._job_executed, EVENT_JOB_EXECUTED)
            self.scheduler.add_listener(self._job_error, EVENT_JOB_ERROR)
            
            # Load competitor configurations
            self._load_competitor_configs()
            
            # Start the scheduler
            self.scheduler.start()
            
            self.is_initialized = True
            console.print("✅ Automated Scheduler initialized successfully")
            return True
            
        except Exception as e:
            console.print(f"❌ Failed to initialize scheduler: {e}")
            logger.error(f"Scheduler initialization failed: {e}")
            return False
    
    def shutdown(self):
        """Shutdown the scheduler gracefully"""
        if self.scheduler:
            try:
                self.scheduler.shutdown(wait=False)
                console.print("🛑 Scheduler shutdown complete")
            except Exception as e:
                console.print(f"⚠️  Scheduler shutdown warning: {e}")
    
    def add_competitor(self, config: CompetitorConfig) -> bool:
        """Add a competitor for monitoring"""
        try:
            self.competitors[config.name] = config
            
            # Schedule monitoring job based on frequency
            if config.enabled:
                self._schedule_competitor_monitoring(config)
            
            # Save configuration
            self._save_competitor_configs()
            
            console.print(f"✅ Added competitor: {config.name}")
            return True
            
        except Exception as e:
            console.print(f"❌ Failed to add competitor {config.name}: {e}")
            return False
    
    def remove_competitor(self, competitor_name: str) -> bool:
        """Remove a competitor from monitoring"""
        try:
            if competitor_name in self.competitors:
                # Remove scheduled jobs
                job_id = f"monitor_{competitor_name}"
                if self.scheduler.get_job(job_id):
                    self.scheduler.remove_job(job_id)
                
                del self.competitors[competitor_name]
                self._save_competitor_configs()
                
                console.print(f"✅ Removed competitor: {competitor_name}")
                return True
            else:
                console.print(f"⚠️  Competitor {competitor_name} not found")
                return False
                
        except Exception as e:
            console.print(f"❌ Failed to remove competitor {competitor_name}: {e}")
            return False
    
    def update_competitor(self, competitor_name: str, config: CompetitorConfig) -> bool:
        """Update competitor configuration"""
        try:
            if competitor_name in self.competitors:
                # Remove old job
                old_job_id = f"monitor_{competitor_name}"
                if self.scheduler.get_job(old_job_id):
                    self.scheduler.remove_job(old_job_id)
                
                # Update configuration
                self.competitors[competitor_name] = config
                
                # Schedule new job if enabled
                if config.enabled:
                    self._schedule_competitor_monitoring(config)
                
                self._save_competitor_configs()
                
                console.print(f"✅ Updated competitor: {competitor_name}")
                return True
            else:
                console.print(f"⚠️  Competitor {competitor_name} not found")
                return False
                
        except Exception as e:
            console.print(f"❌ Failed to update competitor {competitor_name}: {e}")
            return False
    
    def enable_competitor_monitoring(self, competitor_name: str) -> bool:
        """Enable monitoring for a competitor"""
        if competitor_name in self.competitors:
            config = self.competitors[competitor_name]
            config.enabled = True
            self._schedule_competitor_monitoring(config)
            self._save_competitor_configs()
            console.print(f"✅ Enabled monitoring for: {competitor_name}")
            return True
        return False
    
    def disable_competitor_monitoring(self, competitor_name: str) -> bool:
        """Disable monitoring for a competitor"""
        if competitor_name in self.competitors:
            config = self.competitors[competitor_name]
            config.enabled = False
            
            # Remove scheduled job
            job_id = f"monitor_{competitor_name}"
            if self.scheduler.get_job(job_id):
                self.scheduler.remove_job(job_id)
            
            self._save_competitor_configs()
            console.print(f"✅ Disabled monitoring for: {competitor_name}")
            return True
        return False
    
    def schedule_daily_monitoring(self, hour: int = 9, minute: int = 0) -> bool:
        """Schedule daily competitor monitoring"""
        try:
            job_id = "daily_competitor_monitoring"
            
            # Remove existing job if it exists
            if self.scheduler.get_job(job_id):
                self.scheduler.remove_job(job_id)
            
            # Add new job
            self.scheduler.add_job(
                func=self._run_daily_monitoring_sync,
                trigger=CronTrigger(hour=hour, minute=minute),
                id=job_id,
                name="Daily Competitor Monitoring",
                replace_existing=True
            )
            
            console.print(f"✅ Scheduled daily monitoring at {hour:02d}:{minute:02d} UTC")
            return True
            
        except Exception as e:
            console.print(f"❌ Failed to schedule daily monitoring: {e}")
            return False
    
    def schedule_weekly_insight_generation(self, day_of_week: int = 0, hour: int = 10) -> bool:
        """Schedule weekly insight generation (0=Monday)"""
        try:
            job_id = "weekly_insight_generation"
            
            if self.scheduler.get_job(job_id):
                self.scheduler.remove_job(job_id)
            
            self.scheduler.add_job(
                func=self._run_weekly_insight_generation_sync,
                trigger=CronTrigger(day_of_week=day_of_week, hour=hour),
                id=job_id,
                name="Weekly Insight Generation",
                replace_existing=True
            )
            
            console.print(f"✅ Scheduled weekly insight generation on day {day_of_week} at {hour:02d}:00 UTC")
            return True
            
        except Exception as e:
            console.print(f"❌ Failed to schedule weekly insight generation: {e}")
            return False
    
    def run_manual_monitoring(self, competitor_name: str = None) -> Dict[str, Any]:
        """Run manual competitor monitoring"""
        try:
            if competitor_name:
                # Monitor specific competitor
                if competitor_name in self.competitors:
                    return self._monitor_competitor_sync(self.competitors[competitor_name])
                else:
                    return {"error": f"Competitor {competitor_name} not found"}
            else:
                # Monitor all enabled competitors
                return self._run_daily_monitoring_sync()
                
        except Exception as e:
            console.print(f"❌ Manual monitoring failed: {e}")
            return {"error": str(e)}
    
    def get_job_status(self) -> Dict[str, Any]:
        """Get status of all scheduled jobs"""
        if not self.scheduler:
            return {"error": "Scheduler not initialized"}
        
        jobs = []
        for job in self.scheduler.get_jobs():
            try:
                next_run = job.next_run_time.isoformat() if job.next_run_time else None
            except AttributeError:
                next_run = None
            
            jobs.append({
                "id": job.id,
                "name": getattr(job, 'name', 'Unknown'),
                "next_run_time": next_run,
                "trigger": str(getattr(job, 'trigger', 'Unknown'))
            })
        
        return {
            "scheduler_running": self.scheduler.running,
            "total_jobs": len(jobs),
            "jobs": jobs
        }
    
    def get_monitoring_history(self, limit: int = 50) -> List[MonitoringJob]:
        """Get recent monitoring job history"""
        return sorted(
            self.job_history,
            key=lambda x: x.start_time,
            reverse=True
        )[:limit]
    
    def export_monitoring_data(self, output_file: str = None) -> Dict[str, Any]:
        """Export monitoring data and insights"""
        try:
            if not output_file:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = f"monitoring_export_{timestamp}.json"
            
            # Collect data
            export_data = {
                "export_timestamp": datetime.now().isoformat(),
                "competitors": {name: config.to_dict() for name, config in self.competitors.items()},
                "job_history": [job.to_dict() for job in self.job_history[-100:]],  # Last 100 jobs
                "scheduler_status": self.get_job_status()
            }
            
            # Save to file
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, default=str)
            
            console.print(f"✅ Monitoring data exported to {output_file}")
            return {"success": True, "file": output_file}
            
        except Exception as e:
            console.print(f"❌ Export failed: {e}")
            return {"error": str(e)}
    
    def _run_daily_monitoring_sync(self) -> Dict[str, Any]:
        """Run daily competitor monitoring (synchronous)"""
        job = MonitoringJob(
            id=str(uuid.uuid4()),
            job_type="daily_monitoring",
            status="running",
            start_time=datetime.utcnow()
        )
        
        try:
            console.print("🔄 Starting daily competitor monitoring...")
            
            results = {}
            enabled_competitors = [c for c in self.competitors.values() if c.enabled]
            
            if not enabled_competitors:
                console.print("⚠️  No enabled competitors to monitor")
                job.status = "completed"
                job.result = {"message": "No enabled competitors"}
                self.job_history.append(job)
                return job.result
            
            # Monitor each competitor
            for config in enabled_competitors:
                try:
                    result = self._monitor_competitor_sync(config)
                    results[config.name] = result
                    config.last_monitored = datetime.utcnow()
                except Exception as e:
                    console.print(f"❌ Failed to monitor {config.name}: {e}")
                    results[config.name] = {"error": str(e)}
            
            # Update configurations
            self._save_competitor_configs()
            
            job.status = "completed"
            job.result = results
            job.end_time = datetime.utcnow()
            
            console.print(f"✅ Daily monitoring completed for {len(enabled_competitors)} competitors")
            
        except Exception as e:
            job.status = "failed"
            job.error = str(e)
            job.end_time = datetime.utcnow()
            console.print(f"❌ Daily monitoring failed: {e}")
        
        self.job_history.append(job)
        return job.result
    
    def _run_weekly_insight_generation_sync(self) -> Dict[str, Any]:
        """Run weekly insight generation (synchronous)"""
        job = MonitoringJob(
            id=str(uuid.uuid4()),
            job_type="weekly_insights",
            status="running",
            start_time=datetime.utcnow()
        )
        
        try:
            console.print("🔄 Generating weekly market insights...")
            
            # For now, return a simple result since we can't use async market analyzer
            # In a real implementation, you'd need to handle the async calls properly
            result = {
                "insights_generated": 0,
                "insight_summaries": [],
                "note": "Synchronous insight generation - async analysis not implemented"
            }
            
            job.status = "completed"
            job.result = result
            job.end_time = datetime.utcnow()
            
            console.print("✅ Weekly insight generation completed")
            
        except Exception as e:
            job.status = "failed"
            job.error = str(e)
            job.end_time = datetime.utcnow()
            console.print(f"❌ Weekly insight generation failed: {e}")
        
        self.job_history.append(job)
        return job.result
    
    def _monitor_competitor_sync(self, config: CompetitorConfig) -> Dict[str, Any]:
        """Monitor a specific competitor (synchronous)"""
        try:
            console.print(f"🔍 Monitoring competitor: {config.name}")
            
            # For now, return a simple result since we can't use async market analyzer
            # In a real implementation, you'd need to handle the async calls properly
            result = {
                "competitor": config.name,
                "urls_monitored": len(config.urls),
                "content_types": config.content_types,
                "status": "monitored",
                "timestamp": datetime.utcnow().isoformat(),
                "note": "Synchronous monitoring - async analysis not implemented"
            }
            
            return result
            
        except Exception as e:
            console.print(f"❌ Competitor monitoring failed for {config.name}: {e}")
            raise
    
    def _schedule_competitor_monitoring(self, config: CompetitorConfig):
        """Schedule monitoring for a specific competitor"""
        try:
            job_id = f"monitor_{config.name}"
            
            # Remove existing job if it exists
            if self.scheduler.get_job(job_id):
                self.scheduler.remove_job(job_id)
            
            # Determine trigger based on frequency
            if config.monitoring_frequency == "daily":
                trigger = CronTrigger(hour=9, minute=0)  # 9 AM UTC
            elif config.monitoring_frequency == "weekly":
                trigger = CronTrigger(day_of_week=0, hour=9, minute=0)  # Monday 9 AM
            elif config.monitoring_frequency == "monthly":
                trigger = CronTrigger(day=1, hour=9, minute=0)  # 1st of month 9 AM
            else:
                trigger = CronTrigger(hour=9, minute=0)  # Default to daily
            
            # Add job
            self.scheduler.add_job(
                func=self._monitor_competitor_sync,
                trigger=trigger,
                args=[config],
                id=job_id,
                name=f"Monitor {config.name}",
                replace_existing=True
            )
            
        except Exception as e:
            console.print(f"❌ Failed to schedule monitoring for {config.name}: {e}")
    
    def _load_competitor_configs(self):
        """Load competitor configurations from file"""
        try:
            config_file = Path("competitor_configs.json")
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                for competitor_data in data.get("competitors", []):
                    config = CompetitorConfig(
                        name=competitor_data["name"],
                        urls=competitor_data["urls"],
                        content_types=competitor_data.get("content_types"),
                        monitoring_frequency=competitor_data.get("monitoring_frequency", "daily"),
                        enabled=competitor_data.get("enabled", True),
                        metadata=competitor_data.get("metadata", {})
                    )
                    
                    if competitor_data.get("last_monitored"):
                        config.last_monitored = datetime.fromisoformat(competitor_data["last_monitored"])
                    
                    self.competitors[config.name] = config
                
                console.print(f"✅ Loaded {len(self.competitors)} competitor configurations")
            
        except Exception as e:
            console.print(f"⚠️  Failed to load competitor configs: {e}")
    
    def _save_competitor_configs(self):
        """Save competitor configurations to file"""
        try:
            config_file = Path("competitor_configs.json")
            data = {
                "last_updated": datetime.now().isoformat(),
                "competitors": [config.to_dict() for config in self.competitors.values()]
            }
            
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            
        except Exception as e:
            console.print(f"⚠️  Failed to save competitor configs: {e}")
    
    def _job_executed(self, event):
        """Handle job execution events"""
        console.print(f"✅ Job completed: {event.job_id}")
        logger.info(f"Job {event.job_id} completed successfully")
    
    def _job_error(self, event):
        """Handle job error events"""
        console.print(f"❌ Job failed: {event.job_id} - {event.exception}")
        logger.error(f"Job {event.job_id} failed: {event.exception}")

# Global scheduler instance
_automated_scheduler: Optional[AutomatedScheduler] = None

def get_automated_scheduler() -> AutomatedScheduler:
    """Get or create the global automated scheduler instance"""
    global _automated_scheduler
    if _automated_scheduler is None:
        _automated_scheduler = AutomatedScheduler()
    return _automated_scheduler

def initialize_scheduler() -> bool:
    """Initialize the automated scheduler"""
    scheduler = get_automated_scheduler()
    return scheduler.initialize()

def shutdown_scheduler():
    """Shutdown the automated scheduler"""
    try:
        scheduler = get_automated_scheduler()
        scheduler.shutdown()
    except Exception as e:
        console.print(f"⚠️  Scheduler shutdown error: {e}")

# Convenience functions
def add_competitor_for_monitoring(
    name: str,
    urls: List[str],
    content_types: List[str] = None,
    frequency: str = "daily"
) -> bool:
    """Add a competitor for automated monitoring"""
    scheduler = get_automated_scheduler()
    config = CompetitorConfig(
        name=name,
        urls=urls,
        content_types=content_types,
        monitoring_frequency=frequency
    )
    return scheduler.add_competitor(config)

def schedule_daily_monitoring(hour: int = 9, minute: int = 0) -> bool:
    """Schedule daily competitor monitoring"""
    scheduler = get_automated_scheduler()
    return scheduler.schedule_daily_monitoring(hour, minute)

def run_manual_monitoring(competitor_name: str = None) -> Dict[str, Any]:
    """Run manual competitor monitoring"""
    scheduler = get_automated_scheduler()
    return scheduler.run_manual_monitoring(competitor_name)
