#!/usr/bin/env python3
"""
Content Catalyst AI - Unified CLI Launcher
Main entry point for all CLI operations
"""

import click
import sys
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

console = Console()

@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.pass_context
def cli(ctx, verbose):
    """Content Catalyst AI - Unified CLI Launcher"""
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose
    
    # Show header
    header = Panel.fit(
        "[bold blue]Content Catalyst AI[/bold blue]\n"
        "[dim]Unified Command Line Interface[/dim]",
        border_style="blue",
        box=box.ROUNDED
    )
    console.print(header)

@cli.command()
def help():
    """Show comprehensive help"""
    help_text = """
[bold]Content Catalyst AI - Available Commands[/bold]

[cyan]Main Operations:[/cyan]
  content     - Content generation and management
  brand       - Brand learning and voice analysis
  market      - Market analysis and competitor monitoring
  analyze     - Content analysis and optimization
  schedule    - Automated scheduling and monitoring
  retrain     - LoRA fine-tuning from user edits
  dashboard   - Monitoring and analytics dashboard
  db          - Database management and operations

[cyan]System Commands:[/cyan]
  status      - Show system status
  version     - Show version information
  config      - Show current configuration
  interactive - Start interactive mode

[cyan]Quick Examples:[/cyan]
  # Generate content
  python cli/launcher.py content generate -t "AI in Marketing" -y article -l 800

  # Learn brand voice
  python cli/launcher.py brand learn -n "TechCorp" -u "https://techcorp.com"

  # Analyze competitor
  python cli/launcher.py market analyze -c "Competitor" -u "https://competitor.com"

  # Start retraining
  python cli/launcher.py retrain train --config standard --days 30

  # Show dashboard
  python cli/launcher.py dashboard show

  # Interactive mode
  python cli/launcher.py interactive

[cyan]For detailed help on any command:[/cyan]
  python cli/launcher.py <command> --help
"""
    
    console.print(Panel(help_text, title="Help", border_style="blue"))

@cli.command()
def status():
    """Show system status"""
    from cli.main_cli import ContentCatalystCLI
    cli_instance = ContentCatalystCLI()
    cli_instance.show_status()

@cli.command()
def version():
    """Show version information"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(main_cli, ['version'])
    console.print(result.output)

@cli.command()
def config():
    """Show current configuration"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(main_cli, ['config'])
    console.print(result.output)

@cli.command()
def interactive():
    """Start interactive mode"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(main_cli, ['interactive'])
    console.print(result.output)

# Content commands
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
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    args = ['content', 'generate', '-t', topic, '-y', type, '-l', str(length), '--tone', tone]
    if brand:
        args.extend(['-b', brand])
    if output:
        args.extend(['-o', output])
    
    result = runner.invoke(main_cli, args)
    console.print(result.output)

@content.command()
@click.argument('content_file')
@click.option('--platforms', '-p', multiple=True, 
              default=['twitter', 'linkedin', 'facebook'],
              help='Target platforms')
@click.option('--output-dir', '-o', default='./output',
              help='Output directory for atomized content')
def atomize(content_file, platforms, output_dir):
    """Atomize content for multiple platforms"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    args = ['content', 'atomize', content_file, '-o', output_dir]
    for platform in platforms:
        args.extend(['-p', platform])
    
    result = runner.invoke(main_cli, args)
    console.print(result.output)

# Brand commands
@cli.group()
def brand():
    """Brand learning and voice analysis"""
    pass

@brand.command()
@click.option('--name', '-n', required=True, help='Company name')
@click.option('--url', '-u', required=True, help='Company website URL')
@click.option('--description', '-d', help='Brand description')
def learn(name, url, description):
    """Learn brand voice from company website"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    args = ['brand', 'learn', '-n', name, '-u', url]
    if description:
        args.extend(['-d', description])
    
    result = runner.invoke(main_cli, args)
    console.print(result.output)

@brand.command()
def list():
    """List all brand profiles"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(main_cli, ['brand', 'list'])
    console.print(result.output)

# Market commands
@cli.group()
def market():
    """Market analysis and competitor monitoring"""
    pass

@market.command()
@click.option('--competitor', '-c', required=True, help='Competitor name')
@click.option('--urls', '-u', multiple=True, required=True, help='Competitor URLs')
def analyze(competitor, urls):
    """Analyze competitor content and strategy"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    args = ['market', 'analyze', '-c', competitor]
    for url in urls:
        args.extend(['-u', url])
    
    result = runner.invoke(main_cli, args)
    console.print(result.output)

@market.command()
@click.option('--days', '-d', default=7, help='Days to look back')
def insights(days):
    """Generate market insights from competitor data"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(main_cli, ['market', 'insights', '-d', str(days)])
    console.print(result.output)

# Analysis commands
@cli.group()
def analyze():
    """Content analysis and optimization"""
    pass

@analyze.command()
@click.argument('content_file')
@click.option('--output', '-o', help='Output file for analysis')
def content(content_file, output):
    """Analyze content for optimization opportunities"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    args = ['analyze', 'content', content_file]
    if output:
        args.extend(['-o', output])
    
    result = runner.invoke(main_cli, args)
    console.print(result.output)

# Schedule commands
@cli.group()
def schedule():
    """Automated scheduling and monitoring"""
    pass

@schedule.command()
@click.option('--competitor', '-c', required=True, help='Competitor to monitor')
@click.option('--interval', '-i', default=24, help='Check interval in hours')
def monitor(competitor, interval):
    """Set up automated competitor monitoring"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(main_cli, ['schedule', 'monitor', '-c', competitor, '-i', str(interval)])
    console.print(result.output)

@schedule.command()
def status():
    """Show scheduler status"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(main_cli, ['schedule', 'status'])
    console.print(result.output)

# Retraining commands
@cli.group()
def retrain():
    """LoRA fine-tuning from user edits"""
    pass

@retrain.command()
@click.option('--config', '-c', default='standard', 
              type=click.Choice(['quick', 'standard', 'extensive']),
              help='Training configuration preset')
@click.option('--days', '-d', default=30, help='Days of edits to collect')
@click.option('--evaluate', '-e', is_flag=True, help='Run evaluation after training')
@click.option('--force', '-f', is_flag=True, help='Force training even with few edits')
@click.option('--model', '-m', default='phi3_mini',
              type=click.Choice(['phi3_mini', 'phi3_small']),
              help='Base model to fine-tune')
def train(config, days, evaluate, force, model):
    """Start LoRA fine-tuning from user edits"""
    from cli.retrain_cli import cli as retrain_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    args = ['train', '-c', config, '-d', str(days), '-m', model]
    if evaluate:
        args.append('-e')
    if force:
        args.append('-f')
    
    result = runner.invoke(retrain_cli, args)
    console.print(result.output)

@retrain.command()
def status():
    """Show retraining status and model versions"""
    from cli.retrain_cli import cli as retrain_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(retrain_cli, ['status'])
    console.print(result.output)

@retrain.command()
@click.option('--version', '-v', help='Model version to activate')
def activate(version):
    """Activate a specific model version"""
    from cli.retrain_cli import cli as retrain_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    args = ['activate']
    if version:
        args.extend(['-v', version])
    
    result = runner.invoke(retrain_cli, args)
    console.print(result.output)

@retrain.command()
@click.option('--days', '-d', default=7, help='Days to look back')
def stats(days):
    """Show retraining statistics"""
    from cli.retrain_cli import cli as retrain_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(retrain_cli, ['stats', '-d', str(days)])
    console.print(result.output)

@retrain.command()
def test():
    """Test retraining components"""
    from cli.retrain_cli import cli as retrain_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(retrain_cli, ['test'])
    console.print(result.output)

# Dashboard commands
@cli.group()
def dashboard():
    """Monitoring and analytics dashboard"""
    pass

@dashboard.command()
def show():
    """Show main dashboard"""
    from cli.dashboard_cli import cli as dashboard_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(dashboard_cli, ['show'])
    console.print(result.output)

@dashboard.command()
@click.option('--refresh', '-r', default=30, help='Refresh interval in seconds')
def live(refresh):
    """Show live updating dashboard"""
    from cli.dashboard_cli import cli as dashboard_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(dashboard_cli, ['live', '-r', str(refresh)])
    console.print(result.output)

@dashboard.command()
@click.option('--days', '-d', default=30, help='Days to analyze')
def analytics(days):
    """Show detailed analytics"""
    from cli.dashboard_cli import cli as dashboard_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(dashboard_cli, ['analytics', '-d', str(days)])
    console.print(result.output)

@dashboard.command()
@click.option('--competitor', '-c', help='Specific competitor to analyze')
def market_insights(competitor):
    """Show market insights and competitor analysis"""
    from cli.dashboard_cli import cli as dashboard_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    args = ['market-insights']
    if competitor:
        args.extend(['-c', competitor])
    
    result = runner.invoke(dashboard_cli, args)
    console.print(result.output)

@dashboard.command()
def system_health():
    """Show system health check"""
    from cli.dashboard_cli import cli as dashboard_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(dashboard_cli, ['system-health'])
    console.print(result.output)

# Database commands
@cli.group()
def db():
    """Database management and operations"""
    pass

@db.command()
def stats():
    """Show database statistics"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(main_cli, ['db', 'stats'])
    console.print(result.output)

@db.command()
@click.option('--backup-dir', '-d', default='./backups', help='Backup directory')
def backup(backup_dir):
    """Create database backup"""
    from cli.main_cli import cli as main_cli
    import click.testing
    
    runner = click.testing.CliRunner()
    result = runner.invoke(main_cli, ['db', 'backup', '-d', backup_dir])
    console.print(result.output)

if __name__ == "__main__":
    cli() 