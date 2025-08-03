#!/usr/bin/env python3
"""
CLI tool for Automated Scheduler Service
Provides command-line interface for managing automated competitor monitoring
"""

import sys
import json
from pathlib import Path
from typing import Optional, List

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from app.services.scheduler import (
    get_automated_scheduler,
    initialize_scheduler,
    shutdown_scheduler,
    add_competitor_for_monitoring,
    schedule_daily_monitoring,
    run_manual_monitoring,
    CompetitorConfig,
    MonitoringJob
)

console = Console()

@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Automated Scheduler CLI - Manage automated competitor monitoring"""
    pass

@cli.command()
def init():
    """Initialize the automated scheduler"""
    try:
        console.print("🔄 Initializing Automated Scheduler...")
        
        if initialize_scheduler():
            console.print("✅ Scheduler initialized successfully")
            
            # Display status
            scheduler = get_automated_scheduler()
            display_scheduler_status(scheduler)
        else:
            console.print("❌ Scheduler initialization failed")
            
    except Exception as e:
        console.print(f"❌ Initialization error: {e}")

@cli.command()
def status():
    """Show scheduler status and jobs"""
    try:
        scheduler = get_automated_scheduler()
        display_scheduler_status(scheduler)
        
    except Exception as e:
        console.print(f"❌ Failed to get status: {e}")

@cli.command()
@click.option("--limit", "-l", default=10, help="Number of recent jobs to show")
def history(limit):
    """Show monitoring job history"""
    try:
        scheduler = get_automated_scheduler()
        display_monitoring_history(scheduler, limit)
        
    except Exception as e:
        console.print(f"❌ Failed to get history: {e}")

@cli.command()
@click.option("--name", "-n", required=True, help="Competitor name")
@click.option("--urls", "-u", required=True, multiple=True, help="URLs to monitor")
@click.option("--types", "-t", multiple=True, default=["blog", "product"], help="Content types to monitor")
@click.option("--frequency", "-f", default="daily", type=click.Choice(["daily", "weekly", "monthly"]), help="Monitoring frequency")
def add(name, urls, types, frequency):
    """Add a competitor for monitoring"""
    try:
        console.print(f"🔄 Adding competitor: {name}")
        
        success = add_competitor_for_monitoring(
            name=name,
            urls=list(urls),
            content_types=list(types),
            frequency=frequency
        )
        
        if success:
            console.print(f"✅ Added competitor: {name}")
            console.print(f"   URLs: {len(urls)}")
            console.print(f"   Content types: {', '.join(types)}")
            console.print(f"   Frequency: {frequency}")
        else:
            console.print(f"❌ Failed to add competitor: {name}")
            
    except Exception as e:
        console.print(f"❌ Add competitor failed: {e}")

@cli.command()
@click.option("--name", "-n", required=True, help="Competitor name")
def remove(name):
    """Remove a competitor from monitoring"""
    try:
        scheduler = get_automated_scheduler()
        
        if scheduler.remove_competitor(name):
            console.print(f"✅ Removed competitor: {name}")
        else:
            console.print(f"❌ Failed to remove competitor: {name}")
            
    except Exception as e:
        console.print(f"❌ Remove competitor failed: {e}")

@cli.command()
@click.option("--name", "-n", required=True, help="Competitor name")
def enable(name):
    """Enable monitoring for a competitor"""
    try:
        scheduler = get_automated_scheduler()
        
        if scheduler.enable_competitor_monitoring(name):
            console.print(f"✅ Enabled monitoring for: {name}")
        else:
            console.print(f"❌ Failed to enable monitoring for: {name}")
            
    except Exception as e:
        console.print(f"❌ Enable monitoring failed: {e}")

@cli.command()
@click.option("--name", "-n", required=True, help="Competitor name")
def disable(name):
    """Disable monitoring for a competitor"""
    try:
        scheduler = get_automated_scheduler()
        
        if scheduler.disable_competitor_monitoring(name):
            console.print(f"✅ Disabled monitoring for: {name}")
        else:
            console.print(f"❌ Failed to disable monitoring for: {name}")
            
    except Exception as e:
        console.print(f"❌ Disable monitoring failed: {e}")

@cli.command()
@click.option("--hour", "-h", default=9, help="Hour to run daily monitoring (0-23)")
@click.option("--minute", "-m", default=0, help="Minute to run daily monitoring (0-59)")
def schedule(hour, minute):
    """Schedule daily competitor monitoring"""
    try:
        console.print(f"🔄 Scheduling daily monitoring at {hour:02d}:{minute:02d} UTC")
        
        if schedule_daily_monitoring(hour, minute):
            console.print(f"✅ Daily monitoring scheduled at {hour:02d}:{minute:02d} UTC")
        else:
            console.print("❌ Failed to schedule daily monitoring")
            
    except Exception as e:
        console.print(f"❌ Schedule failed: {e}")

@cli.command()
@click.option("--competitor", "-c", help="Specific competitor to monitor (optional)")
def monitor(competitor):
    """Run manual competitor monitoring"""
    try:
        if competitor:
            console.print(f"🔄 Running manual monitoring for: {competitor}")
        else:
            console.print("🔄 Running manual monitoring for all competitors")
        
        with Progress(SpinnerColumn(), TextColumn("Monitoring..."), console=console) as progress:
            task = progress.add_task("", total=None)
            
            result = run_manual_monitoring(competitor)
            
            progress.update(task, completed=True)
        
        if "error" in result:
            console.print(f"❌ Monitoring failed: {result['error']}")
        else:
            console.print("✅ Monitoring completed successfully")
            
            # Display results summary
            if isinstance(result, dict):
                for comp_name, comp_result in result.items():
                    if "error" in comp_result:
                        console.print(f"   ❌ {comp_name}: {comp_result['error']}")
                    else:
                        content_count = len(comp_result.get("content", []))
                        console.print(f"   ✅ {comp_name}: {content_count} content pieces")
            
    except Exception as e:
        console.print(f"❌ Manual monitoring failed: {e}")

@cli.command()
@click.option("--output", "-o", help="Output file name (optional)")
def export(output):
    """Export monitoring data and insights"""
    try:
        scheduler = get_automated_scheduler()
        
        console.print("🔄 Exporting monitoring data...")
        
        export_result = scheduler.export_monitoring_data(output)
        
        if "success" in export_result:
            console.print(f"✅ Data exported successfully to {export_result['file']}")
            
            # Check file size
            file_path = Path(export_result['file'])
            if file_path.exists():
                file_size = file_path.stat().st_size / 1024  # KB
                console.print(f"   File size: {file_size:.1f} KB")
        else:
            console.print(f"❌ Export failed: {export_result.get('error', 'Unknown error')}")
            
    except Exception as e:
        console.print(f"❌ Export failed: {e}")

@cli.command()
def list():
    """List all configured competitors"""
    try:
        scheduler = get_automated_scheduler()
        
        if not scheduler.competitors:
            console.print("📝 No competitors configured")
            return
        
        table = Table(title="Configured Competitors")
        table.add_column("Name", style="cyan")
        table.add_column("URLs", style="magenta")
        table.add_column("Content Types", style="green")
        table.add_column("Frequency", style="yellow")
        table.add_column("Status", style="blue")
        table.add_column("Last Monitored", style="red")
        
        for name, config in scheduler.competitors.items():
            status = "✅ Enabled" if config.enabled else "❌ Disabled"
            last_monitored = "Never" if not config.last_monitored else config.last_monitored.strftime("%Y-%m-%d %H:%M")
            
            table.add_row(
                name,
                str(len(config.urls)),
                ", ".join(config.content_types),
                config.monitoring_frequency,
                status,
                last_monitored
            )
        
        console.print(table)
        
    except Exception as e:
        console.print(f"❌ Failed to list competitors: {e}")

@cli.command()
def test():
    """Test the scheduler with sample competitors"""
    try:
        console.print("🧪 Testing scheduler with sample competitors...")
        
        # Initialize scheduler
        if not initialize_scheduler():
            console.print("❌ Scheduler initialization failed")
            return
        
        # Add sample competitors
        sample_competitors = [
            {
                "name": "TestCorp",
                "urls": ["https://example.com/blog", "https://example.com/about"],
                "content_types": ["blog", "company"],
                "frequency": "daily"
            },
            {
                "name": "SampleLabs",
                "urls": ["https://example.org/insights"],
                "content_types": ["blog"],
                "frequency": "weekly"
            }
        ]
        
        for comp in sample_competitors:
            success = add_competitor_for_monitoring(
                name=comp["name"],
                urls=comp["urls"],
                content_types=comp["content_types"],
                frequency=comp["frequency"]
            )
            
            if success:
                console.print(f"✅ Added test competitor: {comp['name']}")
            else:
                console.print(f"❌ Failed to add test competitor: {comp['name']}")
        
        # Schedule daily monitoring
        if schedule_daily_monitoring(hour=10, minute=0):
            console.print("✅ Scheduled daily monitoring at 10:00 UTC")
        
        # Display status
        scheduler = get_automated_scheduler()
        display_scheduler_status(scheduler)
        
        console.print("\n[bold green]🎉 Scheduler test completed successfully![/bold green]")
        
    except Exception as e:
        console.print(f"❌ Scheduler test failed: {e}")

@cli.command()
def shutdown():
    """Shutdown the scheduler gracefully"""
    try:
        console.print("🛑 Shutting down scheduler...")
        shutdown_scheduler()
        console.print("✅ Scheduler shutdown complete")
        
    except Exception as e:
        console.print(f"❌ Shutdown failed: {e}")

def display_scheduler_status(scheduler):
    """Display scheduler status and jobs"""
    status = scheduler.get_job_status()
    
    console.print(Panel(
        f"[bold blue]Scheduler Status[/bold blue]\n\n"
        f"[bold]Running:[/bold] {status.get('scheduler_running', False)}\n"
        f"[bold]Total Jobs:[/bold] {status.get('total_jobs', 0)}\n"
        f"[bold]Competitors:[/bold] {len(scheduler.competitors)}",
        title="Scheduler Information",
        border_style="blue"
    ))
    
    if status.get('jobs'):
        table = Table(title="Scheduled Jobs")
        table.add_column("Job ID", style="cyan")
        table.add_column("Name", style="magenta")
        table.add_column("Next Run", style="green")
        table.add_column("Trigger", style="yellow")
        
        for job in status['jobs']:
            next_run = job.get('next_run_time', 'N/A')
            if next_run and next_run != 'None':
                next_run = next_run[:19]  # Truncate to readable format
            
            table.add_row(
                job.get('id', 'N/A'),
                job.get('name', 'N/A'),
                next_run,
                str(job.get('trigger', 'N/A'))
            )
        
        console.print(table)

def display_monitoring_history(scheduler, limit=10):
    """Display recent monitoring history"""
    history = scheduler.get_monitoring_history(limit)
    
    if not history:
        console.print("📝 No monitoring history available")
        return
    
    table = Table(title=f"Recent Monitoring History (Last {len(history)} jobs)")
    table.add_column("Job Type", style="cyan")
    table.add_column("Status", style="magenta")
    table.add_column("Start Time", style="green")
    table.add_column("Duration", style="yellow")
    table.add_column("Result", style="blue")
    
    for job in history:
        duration = "N/A"
        if job.end_time:
            duration = f"{(job.end_time - job.start_time).total_seconds():.1f}s"
        
        result_summary = "N/A"
        if job.result:
            if isinstance(job.result, dict):
                if "error" in job.result:
                    result_summary = f"Error: {job.result['error'][:30]}..."
                elif "message" in job.result:
                    result_summary = job.result["message"]
                else:
                    result_summary = f"{len(job.result)} items processed"
        
        table.add_row(
            job.job_type,
            job.status,
            job.start_time.strftime("%Y-%m-%d %H:%M"),
            duration,
            result_summary
        )
    
    console.print(table)

if __name__ == "__main__":
    cli() 