#!/usr/bin/env python3
"""
Content Catalyst AI - Rich CLI Interface
Comprehensive command-line interface for headless operations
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
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.prompt import Prompt, Confirm
from rich.layout import Layout
from rich.live import Live
from rich.text import Text
from rich.align import Align
from rich.columns import Columns
from rich.syntax import Syntax
from rich.tree import Tree
from rich import box

# Local imports
from app.core.database import get_session
from app.core.models import (
    BrandProfile, CompetitorSite, CompetitorArticle, 
    ContentDraft, SocialMediaPost, UserEdit, ModelVersion
)
from app.services.brand_learner import BrandLearner
from app.services.content_analyzer import ContentAnalyzer
from app.services.drafter import Drafter
from app.services.atomizer import Atomizer
from app.services.market_analyzer import MarketAnalyzer
from app.services.scheduler import AutomatedScheduler
from app.utils.llm_client import Phi3Client
from app.core.config import settings

console = Console()

class ContentCatalystCLI:
    """Main CLI class for Content Catalyst AI operations"""
    
    def __init__(self):
        self.console = console
        self.api_base_url = "http://127.0.0.1:8000/api/v1"
    
    def show_header(self):
        """Display the CLI header"""
        header = Panel.fit(
            "[bold blue]Content Catalyst AI[/bold blue]\n"
            "[dim]Intelligent Content Generation & Management Platform[/dim]",
            border_style="blue",
            box=box.ROUNDED
        )
        self.console.print(header)
    
    def show_status(self):
        """Show system status overview"""
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console
        ) as progress:
            task = progress.add_task("Checking system status...", total=None)
            
            # Check database
            try:
                with get_session() as session:
                    stats = {
                        "brand_profiles": session.query(BrandProfile).count(),
                        "competitor_sites": session.query(CompetitorSite).count(),
                        "content_drafts": session.query(ContentDraft).count(),
                        "user_edits": session.query(UserEdit).count(),
                        "model_versions": session.query(ModelVersion).count()
                    }
                
                # Check API health
                import requests
                try:
                    response = requests.get(f"{self.api_base_url}/health", timeout=5)
                    api_status = "🟢 Online" if response.status_code == 200 else "🔴 Offline"
                except:
                    api_status = "🔴 Offline"
                
                # Check model availability
                model_path = Path(settings.models_directory) / settings.phi3_model_name
                model_status = "🟢 Available" if model_path.exists() else "🔴 Missing"
                
                progress.update(task, completed=True)
                
                # Display status table
                status_table = Table(title="System Status", box=box.ROUNDED)
                status_table.add_column("Component", style="cyan", no_wrap=True)
                status_table.add_column("Status", style="bold")
                status_table.add_column("Details", style="green")
                
                status_table.add_row("API Server", api_status, f"{self.api_base_url}")
                status_table.add_row("Database", "🟢 Connected", f"{sum(stats.values())} total records")
                status_table.add_row("Base Model", model_status, settings.phi3_model_name)
                status_table.add_row("Brand Profiles", "🟢 Active", f"{stats['brand_profiles']} profiles")
                status_table.add_row("Content Drafts", "🟢 Available", f"{stats['content_drafts']} drafts")
                status_table.add_row("User Edits", "🟢 Learning", f"{stats['user_edits']} edits")
                
                self.console.print(status_table)
                
            except Exception as e:
                self.console.print(f"[red]❌ Status check failed: {e}[/red]")

@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.pass_context
def cli(ctx, verbose):
    """Content Catalyst AI - Rich CLI Interface"""
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose
    
    cli_instance = ContentCatalystCLI()
    cli_instance.show_header()
    ctx.obj['cli'] = cli_instance

# Content Generation Commands
@cli.group()
def content():
    """Content generation and management"""
    pass

@content.command()
@click.option('--topic', '-t', required=True, help='Content topic')
@click.option('--type', '-y', default='article', 
              type=click.Choice(['article', 'blog', 'social', 'email']),
              help='Content type')
@click.option('--length', '-l', default=500, help='Target word count')
@click.option('--tone', default='professional', 
              type=click.Choice(['professional', 'casual', 'friendly', 'formal']),
              help='Content tone')
@click.option('--brand', '-b', help='Brand profile name')
@click.option('--output', '-o', help='Output file path')
@click.pass_context
def generate(ctx, topic, type, length, tone, brand, output):
    """Generate new content"""
    cli_instance = ctx.obj['cli']
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=cli_instance.console
    ) as progress:
        task = progress.add_task("Generating content...", total=None)
        
        try:
            # Initialize drafter
            drafter = Drafter()
            
            # Get brand profile if specified
            brand_voice = None
            if brand:
                with get_session() as session:
                    brand_profile = session.query(BrandProfile).filter(
                        BrandProfile.company_name == brand
                    ).first()
                    if brand_profile:
                        brand_voice = brand_profile.voice_characteristics
            
            # Generate content
            content_request = {
                "content_type": type,
                "topic": topic,
                "target_length": length,
                "tone": tone,
                "brand_voice": brand_voice
            }
            
            result = drafter.generate_content(content_request)
            
            if result.get("success"):
                content = result["content"]
                progress.update(task, completed=True)
                
                # Display result
                content_panel = Panel(
                    content,
                    title=f"[bold green]Generated {type.title()}[/bold green]",
                    subtitle=f"Topic: {topic} | Length: {len(content.split())} words",
                    border_style="green"
                )
                cli_instance.console.print(content_panel)
                
                # Save to file if specified
                if output:
                    with open(output, 'w') as f:
                        f.write(content)
                    cli_instance.console.print(f"[green]✅ Content saved to: {output}[/green]")
                
                # Ask if user wants to atomize
                if Confirm.ask("Would you like to atomize this content for social media?"):
                    atomize_content(ctx, content, type)
                    
            else:
                cli_instance.console.print(f"[red]❌ Content generation failed: {result.get('error', 'Unknown error')}[/red]")
                
        except Exception as e:
            cli_instance.console.print(f"[red]❌ Error: {e}[/red]")

@content.command()
@click.argument('content_file')
@click.option('--platforms', '-p', multiple=True, 
              default=['twitter', 'linkedin', 'facebook'],
              help='Target platforms')
@click.option('--output-dir', '-o', default='./output',
              help='Output directory for atomized content')
@click.pass_context
def atomize(ctx, content_file, platforms, output_dir):
    """Atomize content for multiple platforms"""
    cli_instance = ctx.obj['cli']
    
    try:
        # Read content file
        with open(content_file, 'r') as f:
            content = f.read()
        
        atomize_content(ctx, content, 'article', platforms, output_dir)
        
    except FileNotFoundError:
        cli_instance.console.print(f"[red]❌ File not found: {content_file}[/red]")
    except Exception as e:
        cli_instance.console.print(f"[red]❌ Error: {e}[/red]")

def atomize_content(ctx, content, content_type, platforms=None, output_dir='./output'):
    """Helper function to atomize content"""
    cli_instance = ctx.obj['cli']
    
    if platforms is None:
        platforms = ['twitter', 'linkedin', 'facebook']
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=cli_instance.console
    ) as progress:
        task = progress.add_task("Atomizing content...", total=None)
        
        try:
            atomizer = Atomizer()
            
            result = atomizer.atomize_content(
                content=content,
                source_type=content_type,
                target_platforms=list(platforms)
            )
            
            if result.get("success"):
                atomized_content = result["atomized_content"]
                progress.update(task, completed=True)
                
                # Create output directory
                Path(output_dir).mkdir(exist_ok=True)
                
                # Display and save results
                for platform, posts in atomized_content.items():
                    platform_table = Table(title=f"{platform.title()} Posts", box=box.ROUNDED)
                    platform_table.add_column("Post", style="cyan")
                    platform_table.add_column("Length", style="green")
                    
                    for i, post in enumerate(posts):
                        platform_table.add_row(
                            post[:100] + "..." if len(post) > 100 else post,
                            f"{len(post)} chars"
                        )
                    
                    cli_instance.console.print(platform_table)
                    
                    # Save to file
                    output_file = Path(output_dir) / f"{platform}_posts.txt"
                    with open(output_file, 'w') as f:
                        for post in posts:
                            f.write(post + "\n\n---\n\n")
                    
                    cli_instance.console.print(f"[green]✅ {platform.title()} posts saved to: {output_file}[/green]")
                    
            else:
                cli_instance.console.print(f"[red]❌ Atomization failed: {result.get('error', 'Unknown error')}[/red]")
                
        except Exception as e:
            cli_instance.console.print(f"[red]❌ Error: {e}[/red]")

# Brand Learning Commands
@cli.group()
def brand():
    """Brand learning and voice analysis"""
    pass

@brand.command()
@click.option('--name', '-n', required=True, help='Company name')
@click.option('--url', '-u', required=True, help='Company website URL')
@click.option('--description', '-d', help='Brand description')
@click.pass_context
def learn(ctx, name, url, description):
    """Learn brand voice from company website"""
    cli_instance = ctx.obj['cli']
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=cli_instance.console
    ) as progress:
        task = progress.add_task("Learning brand voice...", total=None)
        
        try:
            brand_learner = BrandLearner()
            
            result = brand_learner.learn_brand_voice(
                company_name=name,
                website_url=url,
                brand_description=description
            )
            
            if result.get("success"):
                brand_profile = result["brand_profile"]
                progress.update(task, completed=True)
                
                # Display results
                profile_table = Table(title="Brand Profile Created", box=box.ROUNDED)
                profile_table.add_column("Field", style="cyan")
                profile_table.add_column("Value", style="green")
                
                profile_table.add_row("Company", brand_profile["company_name"])
                profile_table.add_row("Website", brand_profile["source_url"])
                profile_table.add_row("Description", brand_profile.get("brand_description", "N/A"))
                profile_table.add_row("Voice Characteristics", brand_profile.get("voice_characteristics", "N/A")[:100] + "...")
                
                cli_instance.console.print(profile_table)
                cli_instance.console.print("[green]✅ Brand voice learned successfully![/green]")
                
            else:
                cli_instance.console.print(f"[red]❌ Brand learning failed: {result.get('error', 'Unknown error')}[/red]")
                
        except Exception as e:
            cli_instance.console.print(f"[red]❌ Error: {e}[/red]")

@brand.command()
@click.pass_context
def list(ctx):
    """List all brand profiles"""
    cli_instance = ctx.obj['cli']
    
    try:
        with get_session() as session:
            profiles = session.query(BrandProfile).all()
            
            if profiles:
                profile_table = Table(title="Brand Profiles", box=box.ROUNDED)
                profile_table.add_column("ID", style="cyan")
                profile_table.add_column("Company", style="bold")
                profile_table.add_column("Website", style="green")
                profile_table.add_column("Status", style="yellow")
                profile_table.add_column("Created", style="dim")
                
                for profile in profiles:
                    status = "🟢 Active" if profile.is_active else "🔴 Inactive"
                    profile_table.add_row(
                        str(profile.id),
                        profile.company_name,
                        profile.source_url,
                        status,
                        profile.created_at.strftime("%Y-%m-%d")
                    )
                
                cli_instance.console.print(profile_table)
            else:
                cli_instance.console.print("[yellow]No brand profiles found. Use 'brand learn' to create one.[/yellow]")
                
    except Exception as e:
        cli_instance.console.print(f"[red]❌ Error: {e}[/red]")

# Market Analysis Commands
@cli.group()
def market():
    """Market analysis and competitor monitoring"""
    pass

@market.command()
@click.option('--competitor', '-c', required=True, help='Competitor name')
@click.option('--urls', '-u', multiple=True, required=True, help='Competitor URLs')
@click.pass_context
def analyze(ctx, competitor, urls):
    """Analyze competitor content and strategy"""
    cli_instance = ctx.obj['cli']
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=cli_instance.console
    ) as progress:
        task = progress.add_task("Analyzing competitor...", total=None)
        
        try:
            market_analyzer = MarketAnalyzer()
            
            result = market_analyzer.analyze_competitor(
                competitor_name=competitor,
                urls=list(urls)
            )
            
            if result.get("success"):
                analysis = result["analysis"]
                progress.update(task, completed=True)
                
                # Display results
                analysis_panel = Panel(
                    f"[bold]Competitor:[/bold] {competitor}\n"
                    f"[bold]URLs Analyzed:[/bold] {len(urls)}\n"
                    f"[bold]Articles Found:[/bold] {len(analysis.get('articles', []))}\n"
                    f"[bold]Key Themes:[/bold] {', '.join(analysis.get('key_themes', [])[:5])}\n"
                    f"[bold]Content Strategy:[/bold] {analysis.get('content_strategy', 'N/A')}",
                    title="[bold blue]Competitor Analysis[/bold blue]",
                    border_style="blue"
                )
                cli_instance.console.print(analysis_panel)
                
                # Save detailed results
                output_file = f"competitor_analysis_{competitor.lower().replace(' ', '_')}.json"
                with open(output_file, 'w') as f:
                    json.dump(analysis, f, indent=2, default=str)
                
                cli_instance.console.print(f"[green]✅ Detailed analysis saved to: {output_file}[/green]")
                
            else:
                cli_instance.console.print(f"[red]❌ Analysis failed: {result.get('error', 'Unknown error')}[/red]")
                
        except Exception as e:
            cli_instance.console.print(f"[red]❌ Error: {e}[/red]")

@market.command()
@click.option('--days', '-d', default=7, help='Days to look back')
@click.pass_context
def insights(ctx, days):
    """Generate market insights from competitor data"""
    cli_instance = ctx.obj['cli']
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=cli_instance.console
    ) as progress:
        task = progress.add_task("Generating market insights...", total=None)
        
        try:
            market_analyzer = MarketAnalyzer()
            
            result = market_analyzer.generate_market_insights()
            
            if result.get("success"):
                insights = result["insights"]
                progress.update(task, completed=True)
                
                # Display insights
                for insight_type, insight_data in insights.items():
                    insight_table = Table(title=f"{insight_type.title()} Insights", box=box.ROUNDED)
                    insight_table.add_column("Insight", style="cyan")
                    insight_table.add_column("Confidence", style="green")
                    
                    for insight in insight_data:
                        insight_table.add_row(
                            insight.get("description", "N/A"),
                            f"{insight.get('confidence', 0):.1f}%"
                        )
                    
                    cli_instance.console.print(insight_table)
                
            else:
                cli_instance.console.print(f"[red]❌ Insights generation failed: {result.get('error', 'Unknown error')}[/red]")
                
        except Exception as e:
            cli_instance.console.print(f"[red]❌ Error: {e}[/red]")

# Content Analysis Commands
@cli.group()
def analyze():
    """Content analysis and optimization"""
    pass

@analyze.command()
@click.argument('content_file')
@click.option('--output', '-o', help='Output file for analysis')
@click.pass_context
def content(ctx, content_file, output):
    """Analyze content for optimization opportunities"""
    cli_instance = ctx.obj['cli']
    
    try:
        # Read content file
        with open(content_file, 'r') as f:
            content = f.read()
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=cli_instance.console
        ) as progress:
            task = progress.add_task("Analyzing content...", total=None)
            
            try:
                analyzer = ContentAnalyzer()
                
                result = analyzer.analyze_content(content)
                
                if result.get("success"):
                    analysis = result["analysis"]
                    progress.update(task, completed=True)
                    
                    # Display analysis
                    analysis_table = Table(title="Content Analysis", box=box.ROUNDED)
                    analysis_table.add_column("Metric", style="cyan")
                    analysis_table.add_column("Value", style="green")
                    analysis_table.add_column("Status", style="yellow")
                    
                    metrics = [
                        ("Word Count", analysis.get("word_count", 0), "📊"),
                        ("Readability Score", f"{analysis.get('readability_score', 0):.1f}", "📖"),
                        ("SEO Score", f"{analysis.get('seo_score', 0):.1f}%", "🔍"),
                        ("Sentiment", analysis.get("sentiment", "Neutral"), "😊"),
                        ("Key Topics", ", ".join(analysis.get("key_topics", [])[:3]), "🏷️"),
                    ]
                    
                    for metric, value, icon in metrics:
                        analysis_table.add_row(metric, str(value), icon)
                    
                    cli_instance.console.print(analysis_table)
                    
                    # Save detailed analysis
                    if output:
                        with open(output, 'w') as f:
                            json.dump(analysis, f, indent=2)
                        cli_instance.console.print(f"[green]✅ Detailed analysis saved to: {output}[/green]")
                    
                else:
                    cli_instance.console.print(f"[red]❌ Analysis failed: {result.get('error', 'Unknown error')}[/red]")
                    
            except Exception as e:
                cli_instance.console.print(f"[red]❌ Error: {e}[/red]")
                
    except FileNotFoundError:
        cli_instance.console.print(f"[red]❌ File not found: {content_file}[/red]")

# Scheduling Commands
@cli.group()
def schedule():
    """Automated scheduling and monitoring"""
    pass

@schedule.command()
@click.option('--competitor', '-c', required=True, help='Competitor to monitor')
@click.option('--interval', '-i', default=24, help='Check interval in hours')
@click.pass_context
def monitor(ctx, competitor, interval):
    """Set up automated competitor monitoring"""
    cli_instance = ctx.obj['cli']
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=cli_instance.console
    ) as progress:
        task = progress.add_task("Setting up monitoring...", total=None)
        
        try:
            scheduler = AutomatedScheduler()
            
            result = scheduler.setup_competitor_monitoring(
                competitor_name=competitor,
                check_interval_hours=interval
            )
            
            if result.get("success"):
                progress.update(task, completed=True)
                
                status_panel = Panel(
                    f"[bold]Competitor:[/bold] {competitor}\n"
                    f"[bold]Check Interval:[/bold] Every {interval} hours\n"
                    f"[bold]Status:[/bold] 🟢 Monitoring Active\n"
                    f"[bold]Next Check:[/bold] {datetime.now() + timedelta(hours=interval)}",
                    title="[bold green]Monitoring Setup[/bold green]",
                    border_style="green"
                )
                cli_instance.console.print(status_panel)
                
            else:
                cli_instance.console.print(f"[red]❌ Monitoring setup failed: {result.get('error', 'Unknown error')}[/red]")
                
        except Exception as e:
            cli_instance.console.print(f"[red]❌ Error: {e}[/red]")

@schedule.command()
@click.pass_context
def status(ctx):
    """Show scheduler status"""
    cli_instance = ctx.obj['cli']
    
    try:
        scheduler = AutomatedScheduler()
        status = scheduler.get_scheduler_status()
        
        if status.get("success"):
            scheduler_info = status["scheduler_status"]
            
            status_table = Table(title="Scheduler Status", box=box.ROUNDED)
            status_table.add_column("Component", style="cyan")
            status_table.add_column("Status", style="bold")
            status_table.add_column("Details", style="green")
            
            for component, info in scheduler_info.items():
                status_icon = "🟢" if info.get("active", False) else "🔴"
                status_table.add_row(
                    component,
                    f"{status_icon} {'Active' if info.get('active', False) else 'Inactive'}",
                    info.get("description", "N/A")
                )
            
            cli_instance.console.print(status_table)
            
        else:
            cli_instance.console.print(f"[red]❌ Status check failed: {status.get('error', 'Unknown error')}[/red]")
            
    except Exception as e:
        cli_instance.console.print(f"[red]❌ Error: {e}[/red]")

# Database Commands
@cli.group()
def db():
    """Database management and operations"""
    pass

@db.command()
@click.pass_context
def stats(ctx):
    """Show database statistics"""
    cli_instance = ctx.obj['cli']
    
    try:
        from app.core.database import get_database_stats
        
        stats = get_database_stats()
        
        stats_table = Table(title="Database Statistics", box=box.ROUNDED)
        stats_table.add_column("Table", style="cyan")
        stats_table.add_column("Records", style="green")
        
        for table, count in stats.items():
            stats_table.add_row(table.replace('_', ' ').title(), str(count))
        
        cli_instance.console.print(stats_table)
        
    except Exception as e:
        cli_instance.console.print(f"[red]❌ Error: {e}[/red]")

@db.command()
@click.option('--backup-dir', '-d', default='./backups', help='Backup directory')
@click.pass_context
def backup(ctx, backup_dir):
    """Create database backup"""
    cli_instance = ctx.obj['cli']
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=cli_instance.console
    ) as progress:
        task = progress.add_task("Creating backup...", total=None)
        
        try:
            from app.core.database import backup_database
            
            backup_path = backup_database(backup_dir)
            
            if backup_path:
                progress.update(task, completed=True)
                cli_instance.console.print(f"[green]✅ Backup created: {backup_path}[/green]")
            else:
                cli_instance.console.print("[red]❌ Backup failed[/red]")
                
        except Exception as e:
            cli_instance.console.print(f"[red]❌ Error: {e}[/red]")

# System Commands
@cli.command()
@click.pass_context
def status(ctx):
    """Show system status"""
    cli_instance = ctx.obj['cli']
    cli_instance.show_status()

@cli.command()
@click.pass_context
def version(ctx):
    """Show version information"""
    cli_instance = ctx.obj['cli']
    
    version_info = {
        "Content Catalyst AI": settings.app_version,
        "Environment": settings.environment.value,
        "Python": sys.version.split()[0],
        "Database": settings.database_url.split('/')[-1],
        "Base Model": settings.phi3_model_name
    }
    
    version_table = Table(title="Version Information", box=box.ROUNDED)
    version_table.add_column("Component", style="cyan")
    version_table.add_column("Version", style="green")
    
    for component, version in version_info.items():
        version_table.add_row(component, str(version))
    
    cli_instance.console.print(version_table)

@cli.command()
@click.pass_context
def config(ctx):
    """Show current configuration"""
    cli_instance = ctx.obj['cli']
    
    config_data = {
        "App Name": settings.app_name,
        "Environment": settings.environment.value,
        "Debug Mode": settings.debug,
        "Database URL": settings.database_url,
        "Models Directory": settings.models_directory,
        "Max Tokens": settings.max_tokens,
        "Temperature": settings.temperature,
        "Embedding Model": settings.embedding_model,
        "Chroma Directory": settings.chroma_directory
    }
    
    config_table = Table(title="Configuration", box=box.ROUNDED)
    config_table.add_column("Setting", style="cyan")
    config_table.add_column("Value", style="green")
    
    for setting, value in config_data.items():
        config_table.add_row(setting, str(value))
    
    cli_instance.console.print(config_table)

# Interactive Mode
@cli.command()
@click.pass_context
def interactive(ctx):
    """Start interactive mode"""
    cli_instance = ctx.obj['cli']
    
    cli_instance.console.print(Panel.fit(
        "[bold blue]Interactive Mode[/bold blue]\n"
        "Type 'help' for available commands, 'exit' to quit",
        border_style="blue"
    ))
    
    while True:
        try:
            command = Prompt.ask("\n[bold cyan]Content Catalyst[/bold cyan]")
            
            if command.lower() in ['exit', 'quit', 'q']:
                cli_instance.console.print("[yellow]Goodbye![/yellow]")
                break
            elif command.lower() == 'help':
                show_interactive_help(cli_instance)
            elif command.lower() == 'status':
                cli_instance.show_status()
            elif command.lower() == 'version':
                ctx.invoke(version)
            elif command.lower() == 'config':
                ctx.invoke(config)
            else:
                cli_instance.console.print(f"[yellow]Unknown command: {command}[/yellow]")
                cli_instance.console.print("Type 'help' for available commands")
                
        except KeyboardInterrupt:
            cli_instance.console.print("\n[yellow]Goodbye![/yellow]")
            break
        except Exception as e:
            cli_instance.console.print(f"[red]Error: {e}[/red]")

def show_interactive_help(cli_instance):
    """Show help for interactive mode"""
    help_text = """
[bold]Available Commands:[/bold]

[cyan]System:[/cyan]
  status    - Show system status
  version   - Show version information
  config    - Show current configuration

[cyan]Content:[/cyan]
  content generate -t "topic" -y article -l 500
  content atomize file.txt -p twitter linkedin

[cyan]Brand:[/cyan]
  brand learn -n "Company" -u "https://company.com"
  brand list

[cyan]Market:[/cyan]
  market analyze -c "Competitor" -u "https://competitor.com"
  market insights -d 7

[cyan]Analysis:[/cyan]
  analyze content file.txt

[cyan]Schedule:[/cyan]
  schedule monitor -c "Competitor" -i 24
  schedule status

[cyan]Database:[/cyan]
  db stats
  db backup

[cyan]Navigation:[/cyan]
  help      - Show this help
  exit      - Exit interactive mode
"""
    
    cli_instance.console.print(Panel(help_text, title="Interactive Help", border_style="blue"))

if __name__ == "__main__":
    cli() 