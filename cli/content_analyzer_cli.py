#!/usr/bin/env python3
"""
CLI tool for Content Analyzer Service
Provides command-line interface for content analysis and theme identification
"""

import sys
import json
from pathlib import Path
from typing import Optional, List

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "app"))

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from app.services.content_analyzer import (
    get_content_analyzer,
    initialize_content_analyzer,
    analyze_content,
    extract_themes,
    batch_analyze,
    ContentSummary,
    ThemeAnalysis
)

console = Console()

@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Content Analyzer CLI - AI-powered content analysis and theme identification"""
    pass

@cli.command()
@click.option("--content", "-c", help="Content to analyze")
@click.option("--file", "-f", type=click.Path(exists=True), help="File containing content to analyze")
@click.option("--type", "-t", default="comprehensive", 
              type=click.Choice(["comprehensive", "summary_only", "themes_only"]),
              help="Type of analysis to perform")
@click.option("--length", "-l", default=150, help="Target summary length in words")
@click.option("--output", "-o", type=click.Path(), help="Output file for results (JSON)")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
def analyze(content: Optional[str], file: Optional[str], type: str, length: int, output: Optional[str], verbose: bool):
    """Analyze content for summarization and theme identification"""
    
    if not content and not file:
        console.print("[red]❌ Please provide either --content or --file option[/red]")
        return
    
    if file:
        try:
            with open(file, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            console.print(f"[red]❌ Failed to read file: {e}[/red]")
            return
    
    if not content.strip():
        console.print("[red]❌ Content is empty[/red]")
        return
    
    try:
        # Initialize service
        if verbose:
            console.print("🔄 Initializing Content Analyzer Service...")
        
        if not initialize_content_analyzer():
            console.print("[red]❌ Failed to initialize Content Analyzer Service[/red]")
            return
        
        if verbose:
            console.print("✅ Service initialized successfully")
        
        # Analyze content
        with Progress(SpinnerColumn(), TextColumn("Analyzing content..."), console=console) as progress:
            task = progress.add_task("", total=None)
            
            summary = analyze_content(
                content=content,
                analysis_type=type,
                target_summary_length=length
            )
            
            progress.update(task, completed=True)
        
        # Display results
        if verbose:
            display_detailed_summary(summary)
        else:
            display_summary(summary)
        
        # Save to file if requested
        if output:
            try:
                with open(output, 'w', encoding='utf-8') as f:
                    json.dump(summary.to_dict(), f, indent=2, default=str)
                console.print(f"✅ Results saved to {output}")
            except Exception as e:
                console.print(f"[red]❌ Failed to save results: {e}[/red]")
    
    except Exception as e:
        console.print(f"[red]❌ Analysis failed: {e}[/red]")

@cli.command()
@click.option("--content", "-c", help="Content to analyze for themes")
@click.option("--file", "-f", type=click.Path(exists=True), help="File containing content")
@click.option("--output", "-o", type=click.Path(), help="Output file for results (JSON)")
def themes(content: Optional[str], file: Optional[str], output: Optional[str]):
    """Extract themes from content"""
    
    if not content and not file:
        console.print("[red]❌ Please provide either --content or --file option[/red]")
        return
    
    if file:
        try:
            with open(file, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            console.print(f"[red]❌ Failed to read file: {e}[/red]")
            return
    
    if not content.strip():
        console.print("[red]❌ Content is empty[/red]")
        return
    
    try:
        # Initialize service
        if not initialize_content_analyzer():
            console.print("[red]❌ Failed to initialize Content Analyzer Service[/red]")
            return
        
        # Extract themes
        with Progress(SpinnerColumn(), TextColumn("Extracting themes..."), console=console) as progress:
            task = progress.add_task("", total=None)
            
            theme_analysis = extract_themes(content)
            
            progress.update(task, completed=True)
        
        # Display results
        display_theme_analysis(theme_analysis)
        
        # Save to file if requested
        if output:
            try:
                with open(output, 'w', encoding='utf-8') as f:
                    json.dump(theme_analysis.to_dict(), f, indent=2)
                console.print(f"✅ Results saved to {output}")
            except Exception as e:
                console.print(f"[red]❌ Failed to save results: {e}[/red]")
    
    except Exception as e:
        console.print(f"[red]❌ Theme extraction failed: {e}[/red]")

@cli.command()
@click.option("--files", "-f", multiple=True, type=click.Path(exists=True), 
              help="Files containing content to analyze")
@click.option("--type", "-t", default="comprehensive", 
              type=click.Choice(["comprehensive", "summary_only", "themes_only"]),
              help="Type of analysis to perform")
@click.option("--output", "-o", type=click.Path(), help="Output file for results (JSON)")
def batch(files: List[str], type: str, output: Optional[str]):
    """Analyze multiple files in batch"""
    
    if not files:
        console.print("[red]❌ Please provide at least one file with --files option[/red]")
        return
    
    try:
        # Read content from files
        content_list = []
        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    if content:
                        content_list.append(content)
                    else:
                        console.print(f"[yellow]⚠️  File {file_path} is empty, skipping[/yellow]")
            except Exception as e:
                console.print(f"[red]❌ Failed to read file {file_path}: {e}[/red]")
        
        if not content_list:
            console.print("[red]❌ No valid content found in provided files[/red]")
            return
        
        # Initialize service
        if not initialize_content_analyzer():
            console.print("[red]❌ Failed to initialize Content Analyzer Service[/red]")
            return
        
        # Batch analyze
        with Progress(SpinnerColumn(), TextColumn(f"Analyzing {len(content_list)} files..."), console=console) as progress:
            task = progress.add_task("", total=len(content_list))
            
            summaries = batch_analyze(content_list, analysis_type=type)
            
            progress.update(task, completed=len(content_list))
        
        # Display results
        display_batch_results(summaries, files)
        
        # Save to file if requested
        if output:
            try:
                results = [summary.to_dict() for summary in summaries]
                with open(output, 'w', encoding='utf-8') as f:
                    json.dump(results, f, indent=2, default=str)
                console.print(f"✅ Results saved to {output}")
            except Exception as e:
                console.print(f"[red]❌ Failed to save results: {e}[/red]")
    
    except Exception as e:
        console.print(f"[red]❌ Batch analysis failed: {e}[/red]")

@cli.command()
def test():
    """Test the content analyzer service"""
    
    console.print(Panel(
        "[bold blue]Content Analyzer Service Test[/bold blue]\n"
        "Testing the service with sample content",
        border_style="blue"
    ))
    
    try:
        # Initialize service
        console.print("🔄 Initializing service...")
        if not initialize_content_analyzer():
            console.print("[red]❌ Service initialization failed[/red]")
            return
        
        console.print("✅ Service initialized successfully")
        
        # Test with sample content
        sample_content = """
        Artificial Intelligence is transforming the way businesses operate and interact with customers. 
        From chatbots providing instant customer support to predictive analytics helping companies 
        make data-driven decisions, AI technologies are becoming essential tools for modern enterprises. 
        The integration of machine learning algorithms enables organizations to automate complex tasks, 
        improve efficiency, and deliver personalized experiences at scale.
        """
        
        console.print("🧪 Testing content analysis...")
        summary = analyze_content(sample_content, analysis_type="comprehensive", target_summary_length=50)
        
        console.print("✅ Analysis completed successfully")
        display_summary(summary)
        
        console.print("🧪 Testing theme extraction...")
        theme_analysis = extract_themes(sample_content)
        
        console.print("✅ Theme extraction completed successfully")
        display_theme_analysis(theme_analysis)
        
        console.print("\n[bold green]🎉 All tests passed![/bold green]")
    
    except Exception as e:
        console.print(f"[red]❌ Test failed: {e}[/red]")

@cli.command()
def info():
    """Show information about the content analyzer service"""
    
    try:
        analyzer = get_content_analyzer()
        model_info = analyzer.llm_client.get_model_info()
        
        console.print(Panel(
            f"[bold blue]Content Analyzer Service Information[/bold blue]\n\n"
            f"[bold]Service Status:[/bold] {'Initialized' if analyzer.is_initialized else 'Not Initialized'}\n"
            f"[bold]Model Loaded:[/bold] {'Yes' if analyzer.llm_client.is_loaded else 'No'}\n"
            f"[bold]Model Path:[/bold] {model_info.get('model_path', 'N/A')}\n"
            f"[bold]Model Size:[/bold] {model_info.get('model_size_mb', 0):.1f} MB\n"
            f"[bold]Context Size:[/bold] {model_info.get('context_size', 'N/A')} tokens",
            border_style="blue"
        ))
    
    except Exception as e:
        console.print(f"[red]❌ Failed to get service information: {e}[/red]")

def display_summary(summary: ContentSummary):
    """Display a concise summary"""
    console.print(Panel(
        f"[bold]Summary:[/bold] {summary.summary}\n\n"
        f"[bold]Themes:[/bold] {', '.join(summary.key_themes)}\n"
        f"[bold]Sentiment:[/bold] {summary.sentiment}\n"
        f"[bold]Tone:[/bold] {summary.tone}\n"
        f"[bold]Processing Time:[/bold] {summary.processing_time:.2f}s",
        title="Content Analysis Results",
        border_style="green"
    ))

def display_detailed_summary(summary: ContentSummary):
    """Display a detailed summary with all information"""
    console.print(Panel(
        f"[bold blue]Detailed Analysis Results[/bold blue]\n\n"
        f"[bold]Summary:[/bold]\n{summary.summary}\n\n"
        f"[bold]Key Themes:[/bold] {', '.join(summary.key_themes)}\n"
        f"[bold]Sentiment:[/bold] {summary.sentiment}\n"
        f"[bold]Tone:[/bold] {summary.tone}\n"
        f"[bold]Word Count:[/bold] {summary.word_count}\n"
        f"[bold]Summary Length:[/bold] {summary.summary_length} words\n"
        f"[bold]Processing Time:[/bold] {summary.processing_time:.2f}s\n"
        f"[bold]Analysis ID:[/bold] {summary.id}",
        title="Content Analysis Results",
        border_style="blue"
    ))

def display_theme_analysis(theme_analysis: ThemeAnalysis):
    """Display theme analysis results"""
    console.print(Panel(
        f"[bold green]Theme Analysis Results[/bold green]\n\n"
        f"[bold]Primary Theme:[/bold] {theme_analysis.primary_theme}\n"
        f"[bold]All Themes:[/bold] {', '.join(theme_analysis.themes)}\n"
        f"[bold]Confidence:[/bold] {theme_analysis.theme_confidence:.2f}\n"
        f"[bold]Related Concepts:[/bold] {', '.join(theme_analysis.related_concepts)}\n"
        f"[bold]Content Categories:[/bold] {', '.join(theme_analysis.content_categories)}",
        title="Theme Analysis",
        border_style="green"
    ))

def display_batch_results(summaries: List[ContentSummary], files: List[str]):
    """Display batch analysis results"""
    table = Table(title="Batch Analysis Results")
    table.add_column("File", style="cyan")
    table.add_column("Summary Length", style="magenta")
    table.add_column("Themes", style="green")
    table.add_column("Sentiment", style="yellow")
    table.add_column("Processing Time", style="blue")
    
    for i, summary in enumerate(summaries):
        file_name = Path(files[i]).name if i < len(files) else f"Content {i+1}"
        table.add_row(
            file_name,
            str(summary.summary_length),
            str(len(summary.key_themes)),
            summary.sentiment,
            f"{summary.processing_time:.2f}s"
        )
    
    console.print(table)
    
    # Summary statistics
    total_time = sum(s.processing_time for s in summaries)
    console.print(f"\n[bold]Total processing time:[/bold] {total_time:.2f}s")
    console.print(f"[bold]Average processing time:[/bold] {total_time/len(summaries):.2f}s")

if __name__ == "__main__":
    cli() 