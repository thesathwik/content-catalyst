#!/usr/bin/env python3
"""
CLI tool for Drafter Service
Provides command-line interface for RAG-powered content generation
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

from app.services.drafter import (
    get_drafter_service,
    initialize_drafter,
    generate_content,
    search_and_generate,
    generate_multiple_content,
    ContentRequest,
    GeneratedContent
)

console = Console()

@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Drafter CLI - RAG-powered content generation using ChromaDB and Phi-3-mini"""
    pass

@cli.command()
def init():
    """Initialize the drafter service"""
    try:
        console.print("🔄 Initializing Drafter Service...")
        
        if initialize_drafter():
            console.print("✅ Drafter Service initialized successfully")
            
            # Display service stats
            service = get_drafter_service()
            stats = service.get_generation_stats()
            
            console.print(Panel(
                f"[bold blue]Service Status[/bold blue]\n\n"
                f"[bold]Service Initialized:[/bold] {stats['service_initialized']}\n"
                f"[bold]Model Loaded:[/bold] {stats['model_loaded']}\n"
                f"[bold]Brand Learner Ready:[/bold] {stats['brand_learner_ready']}\n"
                f"[bold]Available Templates:[/bold] {', '.join(stats['available_templates'])}",
                title="Drafter Service Information",
                border_style="blue"
            ))
        else:
            console.print("❌ Drafter Service initialization failed")
            
    except Exception as e:
        console.print(f"❌ Initialization error: {e}")

@cli.command()
def status():
    """Show drafter service status"""
    try:
        service = get_drafter_service()
        stats = service.get_generation_stats()
        
        console.print(Panel(
            f"[bold blue]Drafter Service Status[/bold blue]\n\n"
            f"[bold]Service Initialized:[/bold] {stats['service_initialized']}\n"
            f"[bold]Model Loaded:[/bold] {stats['model_loaded']}\n"
            f"[bold]Brand Learner Ready:[/bold] {stats['brand_learner_ready']}\n"
            f"[bold]RAG Config:[/bold]\n"
            f"  - Max Retrieved Docs: {stats['rag_config']['max_retrieved_docs']}\n"
            f"  - Min Confidence: {stats['rag_config']['min_confidence']}\n"
            f"  - Context Window: {stats['rag_config']['context_window']}\n"
            f"[bold]Available Templates:[/bold] {', '.join(stats['available_templates'])}",
            title="Service Status",
            border_style="blue"
        ))
        
    except Exception as e:
        console.print(f"❌ Failed to get status: {e}")

@cli.command()
@click.option("--type", "-t", "content_type", default="blog", 
              type=click.Choice(["blog", "social", "email", "product"]), 
              help="Type of content to generate")
@click.option("--topic", required=True, help="Topic for content generation")
@click.option("--length", "-l", "target_length", default=500, type=int, help="Target word count")
@click.option("--tone", default="professional", 
              type=click.Choice(["professional", "casual", "friendly", "authoritative"]), 
              help="Tone of the content")
@click.option("--style", default="informative", 
              type=click.Choice(["informative", "persuasive", "educational", "entertaining"]), 
              help="Style of the content")
@click.option("--keywords", "-k", multiple=True, help="Keywords to include")
@click.option("--brand-voice", help="Brand voice to follow")
@click.option("--context", help="Additional context for generation")
@click.option("--output", "-o", help="Output file for generated content")
def generate(content_type, topic, target_length, tone, style, keywords, brand_voice, context, output):
    """Generate content using RAG pipeline"""
    try:
        console.print(f"🔄 Generating {content_type} content about: {topic}")
        
        with Progress(SpinnerColumn(), TextColumn("Generating content..."), console=console) as progress:
            task = progress.add_task("", total=None)
            
            content = generate_content(
                content_type=content_type,
                topic=topic,
                target_length=target_length,
                tone=tone,
                style=style,
                keywords=list(keywords),
                brand_voice=brand_voice,
                additional_context=context
            )
            
            progress.update(task, completed=True)
        
        # Display generated content
        display_generated_content(content)
        
        # Save to file if requested
        if output:
            save_content_to_file(content, output)
        
    except Exception as e:
        console.print(f"❌ Content generation failed: {e}")

@cli.command()
@click.option("--query", "-q", required=True, help="Search query for content generation")
@click.option("--type", "-t", "content_type", default="blog", 
              type=click.Choice(["blog", "social", "email", "product"]), 
              help="Type of content to generate")
@click.option("--length", "-l", "target_length", default=500, type=int, help="Target word count")
@click.option("--tone", default="professional", 
              type=click.Choice(["professional", "casual", "friendly", "authoritative"]), 
              help="Tone of the content")
@click.option("--style", default="informative", 
              type=click.Choice(["informative", "persuasive", "educational", "entertaining"]), 
              help="Style of the content")
@click.option("--output", "-o", help="Output file for generated content")
def search(query, content_type, target_length, tone, style, output):
    """Search and generate content from a query"""
    try:
        console.print(f"🔍 Searching and generating {content_type} content for: {query}")
        
        with Progress(SpinnerColumn(), TextColumn("Searching and generating..."), console=console) as progress:
            task = progress.add_task("", total=None)
            
            content = search_and_generate(
                query=query,
                content_type=content_type,
                target_length=target_length,
                tone=tone,
                style=style
            )
            
            progress.update(task, completed=True)
        
        # Display generated content
        display_generated_content(content)
        
        # Save to file if requested
        if output:
            save_content_to_file(content, output)
        
    except Exception as e:
        console.print(f"❌ Search and generate failed: {e}")

@cli.command()
@click.option("--file", "-f", required=True, help="JSON file with content requests")
@click.option("--output", "-o", help="Output file for generated content")
def batch(file, output):
    """Generate multiple content pieces from a JSON file"""
    try:
        # Load requests from file
        with open(file, 'r', encoding='utf-8') as f:
            requests_data = json.load(f)
        
        # Convert to ContentRequest objects
        requests = []
        for req_data in requests_data:
            request = ContentRequest(
                content_type=req_data.get("content_type", "blog"),
                topic=req_data["topic"],
                target_length=req_data.get("target_length", 500),
                tone=req_data.get("tone", "professional"),
                style=req_data.get("style", "informative"),
                keywords=req_data.get("keywords", []),
                brand_voice=req_data.get("brand_voice"),
                additional_context=req_data.get("additional_context")
            )
            requests.append(request)
        
        console.print(f"📝 Generating {len(requests)} content pieces...")
        
        with Progress(SpinnerColumn(), TextColumn("Generating..."), console=console) as progress:
            task = progress.add_task("", total=len(requests))
            
            results = generate_multiple_content(requests)
            
            progress.update(task, completed=len(requests))
        
        console.print(f"✅ Generated {len(results)} content pieces")
        
        # Display summary
        table = Table(title="Generated Content Summary")
        table.add_column("Type", style="cyan")
        table.add_column("Topic", style="magenta")
        table.add_column("Words", style="green")
        table.add_column("Time", style="yellow")
        
        for content in results:
            table.add_row(
                content.content_type,
                content.topic[:30] + "..." if len(content.topic) > 30 else content.topic,
                str(content.word_count),
                f"{content.generation_time:.2f}s"
            )
        
        console.print(table)
        
        # Save to file if requested
        if output:
            save_multiple_content_to_file(results, output)
        
    except Exception as e:
        console.print(f"❌ Batch generation failed: {e}")

@cli.command()
@click.option("--topic", required=True, help="Topic to analyze")
@click.option("--type", "-t", "content_type", default="blog", 
              type=click.Choice(["blog", "social", "email", "product"]), 
              help="Content type for analysis")
def analyze(topic, content_type):
    """Analyze RAG context for a topic without generating content"""
    try:
        service = get_drafter_service()
        
        # Create a test request
        request = ContentRequest(
            content_type=content_type,
            topic=topic,
            target_length=200,
            tone="professional",
            style="informative"
        )
        
        console.print(f"🔍 Analyzing RAG context for: {topic}")
        
        # Get RAG context
        rag_context = service._retrieve_knowledge(request)
        
        # Display analysis
        console.print(Panel(
            f"[bold blue]RAG Context Analysis[/bold blue]\n\n"
            f"[bold]Query:[/bold] {rag_context.query}\n"
            f"[bold]Confidence Score:[/bold] {rag_context.confidence_score:.3f}\n"
            f"[bold]Retrieval Time:[/bold] {rag_context.retrieval_time:.3f}s\n"
            f"[bold]Total Documents:[/bold] {rag_context.metadata['total_docs_retrieved']}\n"
            f"[bold]Relevant Documents:[/bold] {rag_context.metadata['relevant_docs']}\n\n"
            f"[bold]Relevant Snippets:[/bold]\n"
            f"{chr(10).join(f'{i+1}. {snippet[:100]}...' if len(snippet) > 100 else f'{i+1}. {snippet}' for i, snippet in enumerate(rag_context.relevant_snippets[:3]))}",
            title="RAG Analysis Results",
            border_style="green"
        ))
        
    except Exception as e:
        console.print(f"❌ RAG analysis failed: {e}")

@cli.command()
@click.option("--max-docs", type=int, help="Maximum documents to retrieve")
@click.option("--min-confidence", type=float, help="Minimum confidence threshold")
@click.option("--context-window", type=int, help="Context window size")
def config(max_docs, min_confidence, context_window):
    """Update RAG configuration"""
    try:
        service = get_drafter_service()
        
        config_updates = {}
        if max_docs is not None:
            config_updates["max_retrieved_docs"] = max_docs
        if min_confidence is not None:
            config_updates["min_confidence"] = min_confidence
        if context_window is not None:
            config_updates["context_window"] = context_window
        
        if config_updates:
            if service.update_rag_config(**config_updates):
                console.print("✅ RAG configuration updated successfully")
                
                # Show updated config
                stats = service.get_generation_stats()
                console.print(f"   Max Retrieved Docs: {stats['rag_config']['max_retrieved_docs']}")
                console.print(f"   Min Confidence: {stats['rag_config']['min_confidence']}")
                console.print(f"   Context Window: {stats['rag_config']['context_window']}")
            else:
                console.print("❌ Failed to update RAG configuration")
        else:
            console.print("⚠️  No configuration updates provided")
        
    except Exception as e:
        console.print(f"❌ Configuration update failed: {e}")

@cli.command()
def templates():
    """Show available content templates"""
    try:
        service = get_drafter_service()
        stats = service.get_generation_stats()
        
        console.print(Panel(
            f"[bold blue]Available Content Templates[/bold blue]\n\n"
            f"{chr(10).join(f'• {template}' for template in stats['available_templates'])}",
            title="Content Templates",
            border_style="blue"
        ))
        
    except Exception as e:
        console.print(f"❌ Failed to get templates: {e}")

@cli.command()
def test():
    """Test the drafter service with sample content"""
    try:
        console.print("🧪 Testing drafter service...")
        
        # Test simple content generation
        content = generate_content(
            content_type="blog",
            topic="AI content generation",
            target_length=100,
            tone="professional",
            style="informative"
        )
        
        console.print("✅ Test content generated successfully")
        console.print(f"   Type: {content.content_type}")
        console.print(f"   Topic: {content.topic}")
        console.print(f"   Words: {content.word_count}")
        console.print(f"   Time: {content.generation_time:.2f}s")
        console.print(f"   RAG Confidence: {content.rag_context.confidence_score:.3f}")
        
        # Show a preview of the content
        preview = content.content[:100] + "..." if len(content.content) > 100 else content.content
        console.print(f"   Preview: {preview}")
        
    except Exception as e:
        console.print(f"❌ Test failed: {e}")

def display_generated_content(content: GeneratedContent):
    """Display generated content in a formatted way"""
    console.print(Panel(
        f"[bold blue]{content.content_type.upper()} CONTENT[/bold blue]\n\n"
        f"[bold]Topic:[/bold] {content.topic}\n"
        f"[bold]Word Count:[/bold] {content.word_count}\n"
        f"[bold]Generation Time:[/bold] {content.generation_time:.2f}s\n"
        f"[bold]RAG Confidence:[/bold] {content.rag_context.confidence_score:.3f}\n\n"
        f"[bold]Generated Content:[/bold]\n"
        f"{content.content}",
        title=f"Generated Content - {content.id[:8]}",
        border_style="green"
    ))

def save_content_to_file(content: GeneratedContent, filename: str):
    """Save generated content to file"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(content.to_dict(), f, indent=2, default=str)
        
        console.print(f"✅ Content saved to {filename}")
        
    except Exception as e:
        console.print(f"❌ Failed to save content: {e}")

def save_multiple_content_to_file(content_list: List[GeneratedContent], filename: str):
    """Save multiple generated content pieces to file"""
    try:
        export_data = {
            "export_timestamp": content_list[0].created_at.isoformat() if content_list else None,
            "total_content": len(content_list),
            "content": [content.to_dict() for content in content_list]
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, default=str)
        
        console.print(f"✅ {len(content_list)} content pieces saved to {filename}")
        
    except Exception as e:
        console.print(f"❌ Failed to save content: {e}")

if __name__ == "__main__":
    cli() 