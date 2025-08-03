#!/usr/bin/env python3
"""
CLI tool for Content Atomizer Service
Provides command-line interface for social media post generation from content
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

from app.services.atomizer import (
    get_atomizer_service,
    initialize_atomizer,
    atomize_content,
    atomize_from_drafter,
    get_platform_info,
    AtomizationResult
)

from app.services.drafter import (
    get_drafter_service,
    initialize_drafter
)

console = Console()

@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Content Atomizer CLI - Convert content into social media posts"""
    pass

@cli.command()
def init():
    """Initialize the atomizer service"""
    try:
        console.print("🔄 Initializing Content Atomizer...")
        
        if initialize_atomizer():
            console.print("✅ Content Atomizer initialized successfully")
            
            # Display platform info
            platforms = get_platform_info()
            
            platform_list = []
            for info in platforms.values():
                platform_list.append(f"• {info['name']}: {info['max_chars']} chars, {info['hashtag_limit']} hashtags")
            
            console.print(Panel(
                f"[bold blue]Supported Platforms[/bold blue]\n\n"
                f"{chr(10).join(platform_list)}",
                title="Platform Information",
                border_style="blue"
            ))
        else:
            console.print("❌ Content Atomizer initialization failed")
            
    except Exception as e:
        console.print(f"❌ Initialization error: {e}")

@cli.command()
def platforms():
    """Show supported social media platforms"""
    try:
        platforms = get_platform_info()
        
        table = Table(title="Supported Social Media Platforms")
        table.add_column("Platform", style="cyan")
        table.add_column("Max Chars", style="magenta")
        table.add_column("Hashtag Limit", style="green")
        table.add_column("Image Support", style="yellow")
        table.add_column("Video Support", style="blue")
        table.add_column("Features", style="red")
        
        for platform, info in platforms.items():
            features = ", ".join(info['features'][:2])  # Show first 2 features
            table.add_row(
                info['name'],
                str(info['max_chars']),
                str(info['hashtag_limit']),
                "✅" if info['image_support'] else "❌",
                "✅" if info['video_support'] else "❌",
                features
            )
        
        console.print(table)
        
    except Exception as e:
        console.print(f"❌ Failed to get platforms: {e}")

@cli.command()
@click.option("--file", "-f", help="Input file with content to atomize")
@click.option("--content", "-c", help="Content text to atomize")
@click.option("--type", "-t", "source_type", default="blog", 
              type=click.Choice(["blog", "article", "email", "product"]), 
              help="Type of source content")
@click.option("--platforms", "-p", multiple=True, 
              type=click.Choice(["twitter", "linkedin", "facebook", "instagram", "tiktok"]),
              default=["twitter", "linkedin"], help="Target platforms")
@click.option("--brand-voice", help="Brand voice to follow")
@click.option("--tone", default="professional", 
              type=click.Choice(["professional", "casual", "friendly", "authoritative"]), 
              help="Tone of the posts")
@click.option("--style", default="informative", 
              type=click.Choice(["informative", "persuasive", "educational", "entertaining"]), 
              help="Style of the posts")
@click.option("--output", "-o", help="Output file for atomized content")
def atomize(file, content, source_type, platforms, brand_voice, tone, style, output):
    """Atomize content into social media posts"""
    try:
        # Get content from file or direct input
        if file:
            with open(file, 'r', encoding='utf-8') as f:
                content_text = f.read()
        elif content:
            content_text = content
        else:
            console.print("❌ Please provide content via --file or --content")
            return
        
        console.print(f"🔪 Atomizing {source_type} content for {len(platforms)} platforms...")
        
        with Progress(SpinnerColumn(), TextColumn("Atomizing content..."), console=console) as progress:
            task = progress.add_task("", total=None)
            
            result = atomize_content(
                content=content_text,
                source_type=source_type,
                target_platforms=list(platforms),
                brand_voice=brand_voice,
                tone=tone,
                style=style
            )
            
            progress.update(task, completed=True)
        
        # Display results
        display_atomization_result(result)
        
        # Save to file if requested
        if output:
            save_atomization_result(result, output)
        
    except Exception as e:
        console.print(f"❌ Content atomization failed: {e}")

@cli.command()
@click.option("--topic", required=True, help="Topic for content generation")
@click.option("--type", "-t", "content_type", default="blog", 
              type=click.Choice(["blog", "article", "email", "product"]), 
              help="Type of content to generate")
@click.option("--length", "-l", "target_length", default=500, type=int, help="Target word count")
@click.option("--tone", default="professional", 
              type=click.Choice(["professional", "casual", "friendly", "authoritative"]), 
              help="Tone of the content")
@click.option("--style", default="informative", 
              type=click.Choice(["informative", "persuasive", "educational", "entertaining"]), 
              help="Style of the content")
@click.option("--keywords", "-k", multiple=True, help="Keywords to include")
@click.option("--brand-voice", help="Brand voice to follow")
@click.option("--platforms", "-p", multiple=True, 
              type=click.Choice(["twitter", "linkedin", "facebook", "instagram", "tiktok"]),
              default=["twitter", "linkedin"], help="Target platforms")
@click.option("--output", "-o", help="Output file for atomized content")
def generate(topic, content_type, target_length, tone, style, keywords, brand_voice, platforms, output):
    """Generate content and atomize it into social media posts"""
    try:
        # Initialize drafter service
        if not initialize_drafter():
            console.print("❌ Failed to initialize drafter service")
            return
        
        # Create content request
        content_request = {
            "content_type": content_type,
            "topic": topic,
            "target_length": target_length,
            "tone": tone,
            "style": style,
            "keywords": list(keywords),
            "brand_voice": brand_voice
        }
        
        console.print(f"🔪 Generating and atomizing content about: {topic}")
        
        with Progress(SpinnerColumn(), TextColumn("Generating and atomizing..."), console=console) as progress:
            task = progress.add_task("", total=None)
            
            result = atomize_from_drafter(
                content_request=content_request,
                target_platforms=list(platforms)
            )
            
            progress.update(task, completed=True)
        
        # Display results
        display_atomization_result(result)
        
        # Save to file if requested
        if output:
            save_atomization_result(result, output)
        
    except Exception as e:
        console.print(f"❌ Generation and atomization failed: {e}")

@cli.command()
@click.option("--platform", "-p", type=click.Choice(["twitter", "linkedin", "facebook", "instagram", "tiktok"]), 
              help="Specific platform to analyze")
def analyze(platform):
    """Analyze platform specifications"""
    try:
        if platform:
            info = get_platform_info(platform)
            if "error" not in info:
                console.print(Panel(
                    f"[bold blue]{info['name']} Platform Analysis[/bold blue]\n\n"
                    f"[bold]Max Characters:[/bold] {info['max_chars']}\n"
                    f"[bold]Hashtag Limit:[/bold] {info['hashtag_limit']}\n"
                    f"[bold]Image Support:[/bold] {'✅' if info['image_support'] else '❌'}\n"
                    f"[bold]Video Support:[/bold] {'✅' if info['video_support'] else '❌'}\n"
                    f"[bold]Link Support:[/bold] {'✅' if info['link_support'] else '❌'}\n"
                    f"[bold]Features:[/bold] {', '.join(info['features'])}",
                    title=f"{info['name']} Specifications",
                    border_style="green"
                ))
            else:
                console.print(f"❌ {info['error']}")
        else:
            # Show all platforms
            platforms()
        
    except Exception as e:
        console.print(f"❌ Platform analysis failed: {e}")

@cli.command()
@click.option("--file", "-f", required=True, help="JSON file with atomization result")
def view(file):
    """View atomization results from a file"""
    try:
        with open(file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Reconstruct result object
        from app.services.atomizer import AtomizationResult, SocialPost
        
        posts = []
        for post_data in data.get('posts', []):
            post = SocialPost(
                id=post_data['id'],
                platform=post_data['platform'],
                content=post_data['content'],
                hashtags=post_data['hashtags'],
                call_to_action=post_data.get('call_to_action'),
                character_count=post_data['character_count'],
                word_count=post_data['word_count'],
                sentiment=post_data['sentiment'],
                engagement_score=post_data['engagement_score'],
                source_chunk_id=post_data['source_chunk_id'],
                metadata=post_data.get('metadata', {})
            )
            posts.append(post)
        
        result = AtomizationResult(
            id=data['id'],
            source_content=data['source_content'],
            source_type=data['source_type'],
            total_chunks=data['total_chunks'],
            total_posts=data['total_posts'],
            platforms=data['platforms'],
            posts=posts,
            atomization_time=data['atomization_time'],
            metadata=data.get('metadata', {})
        )
        
        display_atomization_result(result)
        
    except Exception as e:
        console.print(f"❌ Failed to view file: {e}")

@cli.command()
def test():
    """Test the atomizer service with sample content"""
    try:
        console.print("🧪 Testing atomizer service...")
        
        # Sample content
        sample_content = """
        Artificial intelligence is revolutionizing content creation. 
        By leveraging machine learning algorithms, businesses can now 
        generate high-quality content at scale while maintaining brand 
        consistency and voice.
        
        The key benefits include increased productivity, consistent 
        brand messaging, data-driven insights, and personalized 
        audience targeting.
        """
        
        # Test atomization
        result = atomize_content(
            content=sample_content,
            source_type="blog",
            target_platforms=["twitter", "linkedin"],
            brand_voice="professional",
            tone="informative",
            style="educational"
        )
        
        console.print("✅ Test completed successfully")
        console.print(f"   Generated {result.total_posts} posts from {result.total_chunks} chunks")
        console.print(f"   Platforms: {', '.join(result.platforms)}")
        console.print(f"   Time: {result.atomization_time:.2f}s")
        
        # Show first post preview
        if result.posts:
            first_post = result.posts[0]
            console.print(f"   Sample post ({first_post.platform}): {first_post.content[:50]}...")
        
    except Exception as e:
        console.print(f"❌ Test failed: {e}")

def display_atomization_result(result: AtomizationResult):
    """Display atomization result in a formatted way"""
    console.print(Panel(
        f"[bold blue]Atomization Results[/bold blue]\n\n"
        f"[bold]Source Type:[/bold] {result.source_type}\n"
        f"[bold]Total Chunks:[/bold] {result.total_chunks}\n"
        f"[bold]Total Posts:[/bold] {result.total_posts}\n"
        f"[bold]Platforms:[/bold] {', '.join(result.platforms)}\n"
        f"[bold]Atomization Time:[/bold] {result.atomization_time:.2f}s\n"
        f"[bold]Avg Posts per Chunk:[/bold] {result.metadata.get('avg_posts_per_chunk', 0):.1f}",
        title=f"Atomization Summary - {result.id[:8]}",
        border_style="green"
    ))
    
    # Display posts by platform
    if result.posts:
        platform_posts = {}
        for post in result.posts:
            if post.platform not in platform_posts:
                platform_posts[post.platform] = []
            platform_posts[post.platform].append(post)
        
        for platform, posts in platform_posts.items():
            console.print(f"\n[bold]{platform} Posts ({len(posts)}):[/bold]")
            
            table = Table(title=f"{platform} Posts")
            table.add_column("Post", style="cyan")
            table.add_column("Hashtags", style="magenta")
            table.add_column("CTA", style="green")
            table.add_column("Score", style="yellow")
            table.add_column("Chars", style="blue")
            
            for i, post in enumerate(posts, 1):
                table.add_row(
                    f"Post {i}",
                    " ".join(post.hashtags),
                    post.call_to_action or "None",
                    f"{post.engagement_score:.2f}",
                    str(post.character_count)
                )
            
            console.print(table)
            
            # Show full content for first post
            if posts:
                first_post = posts[0]
                console.print(Panel(
                    f"[bold]Sample {platform} Post:[/bold]\n\n"
                    f"{first_post.content}\n\n"
                    f"[bold]Hashtags:[/bold] {' '.join(first_post.hashtags)}\n"
                    f"[bold]CTA:[/bold] {first_post.call_to_action or 'None'}\n"
                    f"[bold]Engagement Score:[/bold] {first_post.engagement_score:.2f}",
                    title=f"{platform} Sample Post",
                    border_style="blue"
                ))

def save_atomization_result(result: AtomizationResult, filename: str):
    """Save atomization result to file"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(result.to_dict(), f, indent=2, default=str)
        
        console.print(f"✅ Atomization result saved to {filename}")
        
    except Exception as e:
        console.print(f"❌ Failed to save result: {e}")

if __name__ == "__main__":
    cli() 