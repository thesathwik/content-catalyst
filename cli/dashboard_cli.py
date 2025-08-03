#!/usr/bin/env python3
"""
Content Catalyst AI - Dashboard CLI
Rich dashboard interface for monitoring and analytics
"""

import click
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import asyncio

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.layout import Layout
from rich.live import Live
from rich.text import Text
from rich.align import Align
from rich.columns import Columns
from rich.syntax import Syntax
from rich.tree import Tree
from rich import box
from rich.console import Group
from rich.markdown import Markdown

# Local imports
from app.core.database import get_session
from app.core.models import (
    BrandProfile, CompetitorSite, CompetitorArticle, 
    ContentDraft, SocialMediaPost, UserEdit, ModelVersion
)
from app.services.market_analyzer import MarketAnalyzer
from app.core.config import settings

console = Console()

class DashboardCLI:
    """Dashboard CLI for monitoring and analytics"""
    
    def __init__(self):
        self.console = console
    
    def show_dashboard(self):
        """Show main dashboard"""
        # Create layout
        layout = Layout()
        
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        
        layout["main"].split_row(
            Layout(name="left"),
            Layout(name="right")
        )
        
        layout["left"].split_column(
            Layout(name="stats"),
            Layout(name="recent")
        )
        
        layout["right"].split_column(
            Layout(name="performance"),
            Layout(name="alerts")
        )
        
        # Header
        header = Panel(
            Align.center(
                Text("Content Catalyst AI Dashboard", style="bold blue")
            ),
            border_style="blue"
        )
        layout["header"].update(header)
        
        # Footer
        footer = Panel(
            Align.center(
                Text(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", style="dim")
            ),
            border_style="dim"
        )
        layout["footer"].update(footer)
        
        # Update content
        self._update_stats(layout["stats"])
        self._update_recent_activity(layout["recent"])
        self._update_performance(layout["performance"])
        self._update_alerts(layout["alerts"])
        
        # Display
        self.console.print(layout)
    
    def _update_stats(self, layout):
        """Update statistics section"""
        try:
            with get_session() as session:
                stats = {
                    "Brand Profiles": session.query(BrandProfile).count(),
                    "Competitor Sites": session.query(CompetitorSite).count(),
                    "Content Drafts": session.query(ContentDraft).count(),
                    "Social Posts": session.query(SocialMediaPost).count(),
                    "User Edits": session.query(UserEdit).count(),
                    "Model Versions": session.query(ModelVersion).count()
                }
            
            stats_text = "\n".join([
                f"📊 {key}: {value}" for key, value in stats.items()
            ])
            
            stats_panel = Panel(
                stats_text,
                title="[bold cyan]System Statistics[/bold cyan]",
                border_style="cyan"
            )
            layout.update(stats_panel)
            
        except Exception as e:
            layout.update(Panel(f"Error loading stats: {e}", border_style="red"))
    
    def _update_recent_activity(self, layout):
        """Update recent activity section"""
        try:
            with get_session() as session:
                # Recent content drafts
                recent_drafts = session.query(ContentDraft).order_by(
                    ContentDraft.created_at.desc()
                ).limit(5).all()
                
                # Recent user edits
                recent_edits = session.query(UserEdit).order_by(
                    UserEdit.created_at.desc()
                ).limit(5).all()
                
                activity_text = "[bold]Recent Content Drafts:[/bold]\n"
                for draft in recent_drafts:
                    activity_text += f"• {draft.title[:30]}... ({draft.created_at.strftime('%m-%d')})\n"
                
                activity_text += "\n[bold]Recent User Edits:[/bold]\n"
                for edit in recent_edits:
                    activity_text += f"• {edit.edit_type} edit ({edit.created_at.strftime('%m-%d')})\n"
            
            activity_panel = Panel(
                activity_text,
                title="[bold green]Recent Activity[/bold green]",
                border_style="green"
            )
            layout.update(activity_panel)
            
        except Exception as e:
            layout.update(Panel(f"Error loading activity: {e}", border_style="red"))
    
    def _update_performance(self, layout):
        """Update performance section"""
        try:
            with get_session() as session:
                # Active model
                active_model = session.query(ModelVersion).filter(
                    ModelVersion.is_active == True
                ).first()
                
                # Performance metrics
                if active_model and active_model.performance_metrics:
                    metrics = json.loads(active_model.performance_metrics)
                    perf_text = f"[bold]Active Model:[/bold] {active_model.version_name}\n"
                    perf_text += f"[bold]Training Data:[/bold] {active_model.training_data_count} examples\n"
                    perf_text += f"[bold]Perplexity:[/bold] {metrics.get('avg_perplexity', 'N/A'):.3f}\n"
                    perf_text += f"[bold]Edit Accuracy:[/bold] {metrics.get('avg_edit_accuracy', 'N/A'):.1%}\n"
                else:
                    perf_text = "No active model found"
            
            perf_panel = Panel(
                perf_text,
                title="[bold yellow]Model Performance[/bold yellow]",
                border_style="yellow"
            )
            layout.update(perf_panel)
            
        except Exception as e:
            layout.update(Panel(f"Error loading performance: {e}", border_style="red"))
    
    def _update_alerts(self, layout):
        """Update alerts section"""
        try:
            alerts = []
            
            # Check for unused edits
            with get_session() as session:
                unused_edits = session.query(UserEdit).filter(
                    UserEdit.is_used_for_training == False
                ).count()
                
                if unused_edits > 50:
                    alerts.append(f"⚠️  {unused_edits} unused edits available for training")
                
                # Check for recent model versions
                recent_models = session.query(ModelVersion).filter(
                    ModelVersion.training_date >= datetime.utcnow() - timedelta(days=7)
                ).count()
                
                if recent_models == 0:
                    alerts.append("⚠️  No recent model training")
            
            if not alerts:
                alerts.append("✅ All systems operational")
            
            alerts_text = "\n".join(alerts)
            
            alerts_panel = Panel(
                alerts_text,
                title="[bold red]Alerts[/bold red]",
                border_style="red"
            )
            layout.update(alerts_panel)
            
        except Exception as e:
            layout.update(Panel(f"Error loading alerts: {e}", border_style="red"))

@click.group()
def cli():
    """Content Catalyst AI - Dashboard CLI"""
    pass

@cli.command()
def show():
    """Show main dashboard"""
    dashboard = DashboardCLI()
    dashboard.show_dashboard()

@cli.command()
@click.option('--refresh', '-r', default=30, help='Refresh interval in seconds')
def live(refresh):
    """Show live updating dashboard"""
    dashboard = DashboardCLI()
    
    def generate_layout():
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        
        layout["main"].split_row(
            Layout(name="left"),
            Layout(name="right")
        )
        
        layout["left"].split_column(
            Layout(name="stats"),
            Layout(name="recent")
        )
        
        layout["right"].split_column(
            Layout(name="performance"),
            Layout(name="alerts")
        )
        
        # Header
        header = Panel(
            Align.center(
                Text("Content Catalyst AI - Live Dashboard", style="bold blue")
            ),
            border_style="blue"
        )
        layout["header"].update(header)
        
        # Footer
        footer = Panel(
            Align.center(
                Text(f"Auto-refreshing every {refresh}s | Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", style="dim")
            ),
            border_style="dim"
        )
        layout["footer"].update(footer)
        
        # Update content
        dashboard._update_stats(layout["stats"])
        dashboard._update_recent_activity(layout["recent"])
        dashboard._update_performance(layout["performance"])
        dashboard._update_alerts(layout["alerts"])
        
        return layout
    
    with Live(generate_layout(), refresh_per_second=1, screen=True) as live:
        try:
            while True:
                live.update(generate_layout())
                asyncio.sleep(refresh)
        except KeyboardInterrupt:
            console.print("\n[yellow]Dashboard stopped[/yellow]")

@cli.command()
@click.option('--days', '-d', default=30, help='Days to analyze')
def analytics(days):
    """Show detailed analytics"""
    console.print(Panel.fit(
        "[bold blue]Content Catalyst AI - Analytics[/bold blue]",
        border_style="blue"
    ))
    
    cutoff_date = datetime.utcnow() - timedelta(days=days)
    
    try:
        with get_session() as session:
            # Content generation stats
            recent_drafts = session.query(ContentDraft).filter(
                ContentDraft.created_at >= cutoff_date
            ).all()
            
            # User edit stats
            recent_edits = session.query(UserEdit).filter(
                UserEdit.created_at >= cutoff_date
            ).all()
            
            # Model training stats
            recent_models = session.query(ModelVersion).filter(
                ModelVersion.training_date >= cutoff_date
            ).all()
            
            # Create analytics table
            analytics_table = Table(title=f"Analytics (Last {days} days)", box=box.ROUNDED)
            analytics_table.add_column("Metric", style="cyan")
            analytics_table.add_column("Count", style="green")
            analytics_table.add_column("Trend", style="yellow")
            
            analytics_table.add_row("Content Drafts", str(len(recent_drafts)), "📈")
            analytics_table.add_row("User Edits", str(len(recent_edits)), "📝")
            analytics_table.add_row("Model Versions", str(len(recent_models)), "🤖")
            
            # Edit type breakdown
            edit_types = {}
            for edit in recent_edits:
                edit_types[edit.edit_type] = edit_types.get(edit.edit_type, 0) + 1
            
            console.print(analytics_table)
            
            if edit_types:
                edit_table = Table(title="Edit Types Breakdown", box=box.ROUNDED)
                edit_table.add_column("Edit Type", style="cyan")
                edit_table.add_column("Count", style="green")
                edit_table.add_column("Percentage", style="yellow")
                
                total_edits = len(recent_edits)
                for edit_type, count in edit_types.items():
                    percentage = (count / total_edits * 100) if total_edits > 0 else 0
                    edit_table.add_row(edit_type, str(count), f"{percentage:.1f}%")
                
                console.print(edit_table)
            
            # Performance trends
            if recent_models:
                perf_table = Table(title="Model Performance Trends", box=box.ROUNDED)
                perf_table.add_column("Version", style="cyan")
                perf_table.add_column("Training Date", style="green")
                perf_table.add_column("Perplexity", style="yellow")
                perf_table.add_column("Status", style="bold")
                
                for model in recent_models:
                    metrics = json.loads(model.performance_metrics or "{}")
                    status = "✅ Active" if model.is_active else "⏸️  Inactive"
                    perf_table.add_row(
                        model.version_name,
                        model.training_date.strftime("%m-%d"),
                        f"{metrics.get('avg_perplexity', 'N/A'):.3f}",
                        status
                    )
                
                console.print(perf_table)
                
    except Exception as e:
        console.print(f"[red]❌ Analytics error: {e}[/red]")

@cli.command()
@click.option('--competitor', '-c', help='Specific competitor to analyze')
def market_insights(competitor):
    """Show market insights and competitor analysis"""
    console.print(Panel.fit(
        "[bold blue]Market Insights & Competitor Analysis[/bold blue]",
        border_style="blue"
    ))
    
    try:
        market_analyzer = MarketAnalyzer()
        
        if competitor:
            # Analyze specific competitor
            with get_session() as session:
                competitor_site = session.query(CompetitorSite).filter(
                    CompetitorSite.company_name == competitor
                ).first()
                
                if competitor_site:
                    articles = session.query(CompetitorArticle).filter(
                        CompetitorArticle.competitor_site_id == competitor_site.id
                    ).order_by(CompetitorArticle.published_date.desc()).limit(10).all()
                    
                    comp_table = Table(title=f"Recent Articles - {competitor}", box=box.ROUNDED)
                    comp_table.add_column("Title", style="cyan")
                    comp_table.add_column("Published", style="green")
                    comp_table.add_column("Word Count", style="yellow")
                    comp_table.add_column("Sentiment", style="bold")
                    
                    for article in articles:
                        sentiment_icon = "😊" if article.sentiment_score and article.sentiment_score > 0 else "😐"
                        comp_table.add_row(
                            article.title[:50] + "..." if len(article.title) > 50 else article.title,
                            article.published_date.strftime("%m-%d") if article.published_date else "N/A",
                            str(article.word_count or 0),
                            sentiment_icon
                        )
                    
                    console.print(comp_table)
                else:
                    console.print(f"[yellow]No data found for competitor: {competitor}[/yellow]")
        else:
            # Show general market insights
            result = market_analyzer.generate_market_insights()
            
            if result.get("success"):
                insights = result["insights"]
                
                for insight_type, insight_data in insights.items():
                    insight_table = Table(title=f"{insight_type.title()} Insights", box=box.ROUNDED)
                    insight_table.add_column("Insight", style="cyan")
                    insight_table.add_column("Confidence", style="green")
                    insight_table.add_column("Impact", style="yellow")
                    
                    for insight in insight_data:
                        confidence = insight.get('confidence', 0)
                        impact = "High" if confidence > 80 else "Medium" if confidence > 50 else "Low"
                        insight_table.add_row(
                            insight.get("description", "N/A"),
                            f"{confidence:.1f}%",
                            impact
                        )
                    
                    console.print(insight_table)
            else:
                console.print("[yellow]No market insights available[/yellow]")
                
    except Exception as e:
        console.print(f"[red]❌ Market insights error: {e}[/red]")

@cli.command()
def system_health():
    """Show system health check"""
    console.print(Panel.fit(
        "[bold blue]System Health Check[/bold blue]",
        border_style="blue"
    ))
    
    health_table = Table(title="System Health Status", box=box.ROUNDED)
    health_table.add_column("Component", style="cyan")
    health_table.add_column("Status", style="bold")
    health_table.add_column("Details", style="green")
    
    # Check database
    try:
        with get_session() as session:
            session.execute("SELECT 1")
            db_status = "🟢 Healthy"
            db_details = "Connected and responsive"
    except Exception as e:
        db_status = "🔴 Unhealthy"
        db_details = f"Error: {e}"
    
    # Check model files
    model_path = Path(settings.models_directory) / settings.phi3_model_name
    if model_path.exists():
        model_status = "🟢 Available"
        model_details = f"Size: {model_path.stat().st_size / (1024*1024):.1f} MB"
    else:
        model_status = "🔴 Missing"
        model_details = "Model file not found"
    
    # Check API
    try:
        import requests
        response = requests.get("http://127.0.0.1:8000/api/v1/health", timeout=5)
        api_status = "🟢 Online" if response.status_code == 200 else "🔴 Offline"
        api_details = f"Status: {response.status_code}"
    except:
        api_status = "🔴 Offline"
        api_details = "Cannot connect to API"
    
    # Check disk space
    try:
        import shutil
        total, used, free = shutil.disk_usage(".")
        disk_status = "🟢 OK" if free > 1024*1024*1024 else "🟡 Low"
        disk_details = f"Free: {free / (1024*1024*1024):.1f} GB"
    except:
        disk_status = "🔴 Error"
        disk_details = "Cannot check disk space"
    
    health_table.add_row("Database", db_status, db_details)
    health_table.add_row("Base Model", model_status, model_details)
    health_table.add_row("API Server", api_status, api_details)
    health_table.add_row("Disk Space", disk_status, disk_details)
    
    console.print(health_table)
    
    # Overall health
    if all("🟢" in row[1] for row in health_table.rows):
        console.print("[green]✅ All systems healthy![/green]")
    else:
        console.print("[yellow]⚠️  Some issues detected. Check details above.[/yellow]")

if __name__ == "__main__":
    cli() 