"""
Content Atomizer Service for Content Catalyst AI
Converts long-form content into social media posts for various platforms
"""

import json
import time
import re
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime
from dataclasses import dataclass
from pathlib import Path
import uuid

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich.panel import Panel

from ..core.config import settings, PromptTemplates
from ..utils.llm_client import Phi3Client, GenerationConfig, LLMResponse, get_phi3_client
from .drafter import get_drafter_service, DrafterService

console = Console()

@dataclass
class SocialPlatform:
    """Represents a social media platform with its specifications"""
    name: str
    max_chars: int
    hashtag_limit: int
    image_support: bool
    video_support: bool
    link_support: bool
    features: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "max_chars": self.max_chars,
            "hashtag_limit": self.hashtag_limit,
            "image_support": self.image_support,
            "video_support": self.video_support,
            "link_support": self.link_support,
            "features": self.features
        }

@dataclass
class ContentChunk:
    """Represents a chunk of content for atomization"""
    id: str
    content: str
    chunk_type: str  # paragraph, section, bullet_point, quote, etc.
    key_points: List[str]
    sentiment: str
    word_count: int
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "content": self.content,
            "chunk_type": self.chunk_type,
            "key_points": self.key_points,
            "sentiment": self.sentiment,
            "word_count": self.word_count,
            "metadata": self.metadata
        }

@dataclass
class SocialPost:
    """Represents a generated social media post"""
    id: str
    platform: str
    content: str
    hashtags: List[str]
    call_to_action: Optional[str]
    character_count: int
    word_count: int
    sentiment: str
    engagement_score: float
    source_chunk_id: str
    metadata: Dict[str, Any] = None
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "platform": self.platform,
            "content": self.content,
            "hashtags": self.hashtags,
            "call_to_action": self.call_to_action,
            "character_count": self.character_count,
            "word_count": self.word_count,
            "sentiment": self.sentiment,
            "engagement_score": self.engagement_score,
            "source_chunk_id": self.source_chunk_id,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat()
        }

@dataclass
class AtomizationResult:
    """Represents the result of content atomization"""
    id: str
    source_content: str
    source_type: str  # blog, article, email, etc.
    total_chunks: int
    total_posts: int
    platforms: List[str]
    posts: List[SocialPost]
    atomization_time: float
    metadata: Dict[str, Any] = None
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source_content": self.source_content,
            "source_type": self.source_type,
            "total_chunks": self.total_chunks,
            "total_posts": self.total_posts,
            "platforms": self.platforms,
            "posts": [post.to_dict() for post in self.posts],
            "atomization_time": self.atomization_time,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat()
        }

class ContentAtomizer:
    """
    Content atomizer service for converting long-form content into social media posts
    """
    
    def __init__(self):
        self.llm_client = get_phi3_client()
        self.drafter_service = get_drafter_service()
        self.is_initialized = False
        
        # Supported social media platforms
        self.platforms = {
            "twitter": SocialPlatform(
                name="Twitter",
                max_chars=280,
                hashtag_limit=3,
                image_support=True,
                video_support=True,
                link_support=True,
                features=["threads", "polls", "spaces"]
            ),
            "linkedin": SocialPlatform(
                name="LinkedIn",
                max_chars=3000,
                hashtag_limit=5,
                image_support=True,
                video_support=True,
                link_support=True,
                features=["articles", "polls", "events"]
            ),
            "facebook": SocialPlatform(
                name="Facebook",
                max_chars=63206,
                hashtag_limit=10,
                image_support=True,
                video_support=True,
                link_support=True,
                features=["stories", "reels", "groups"]
            ),
            "instagram": SocialPlatform(
                name="Instagram",
                max_chars=2200,
                hashtag_limit=30,
                image_support=True,
                video_support=True,
                link_support=False,
                features=["stories", "reels", "carousel"]
            ),
            "tiktok": SocialPlatform(
                name="TikTok",
                max_chars=150,
                hashtag_limit=20,
                image_support=False,
                video_support=True,
                link_support=False,
                features=["duets", "stitches", "trending"]
            )
        }
        
        # Atomization configuration
        self.config = {
            "max_chunk_size": 300,  # words per chunk
            "min_chunk_size": 10,   # minimum words per chunk
            "overlap_size": 20,     # words overlap between chunks
            "max_posts_per_chunk": 3,  # maximum posts per content chunk
            "engagement_keywords": [
                "amazing", "incredible", "essential", "must-know", "game-changer",
                "revolutionary", "breakthrough", "expert", "proven", "effective"
            ]
        }
        
        console.print("🔪 Content Atomizer initialized")
    
    def initialize(self) -> bool:
        """Initialize the atomizer service"""
        try:
            console.print("🔄 Initializing Content Atomizer...")
            
            # Initialize LLM client if not already done
            if not self.llm_client.is_loaded:
                if not self.llm_client.load_model():
                    console.print("❌ Failed to load Phi-3 model")
                    return False
            
            self.is_initialized = True
            console.print("✅ Content Atomizer initialized successfully")
            return True
            
        except Exception as e:
            console.print(f"❌ Content Atomizer initialization failed: {e}")
            return False
    
    def atomize_content(
        self,
        content: str,
        source_type: str = "blog",
        target_platforms: List[str] = None,
        brand_voice: str = None,
        tone: str = "professional",
        style: str = "informative"
    ) -> AtomizationResult:
        """Atomize content into social media posts"""
        if not self.is_initialized:
            raise RuntimeError("Content Atomizer not initialized. Call initialize() first.")
        
        start_time = time.time()
        
        try:
            console.print(f"🔪 Atomizing {source_type} content for social media...")
            
            # Set default platforms if none specified
            if target_platforms is None:
                target_platforms = ["twitter", "linkedin", "facebook"]
            
            # Step 1: Chunk the content
            chunks = self._chunk_content(content)
            
            # Step 2: Generate posts for each chunk
            all_posts = []
            for chunk in chunks:
                chunk_posts = self._generate_posts_for_chunk(
                    chunk, target_platforms, brand_voice, tone, style
                )
                all_posts.extend(chunk_posts)
            
            # Step 3: Create atomization result
            atomization_time = time.time() - start_time
            
            result = AtomizationResult(
                id=str(uuid.uuid4()),
                source_content=content,
                source_type=source_type,
                total_chunks=len(chunks),
                total_posts=len(all_posts),
                platforms=target_platforms,
                posts=all_posts,
                atomization_time=atomization_time,
                metadata={
                    "brand_voice": brand_voice,
                    "tone": tone,
                    "style": style,
                    "avg_posts_per_chunk": len(all_posts) / len(chunks) if chunks else 0
                }
            )
            
            console.print(f"✅ Generated {len(all_posts)} social media posts from {len(chunks)} chunks")
            return result
            
        except Exception as e:
            console.print(f"❌ Content atomization failed: {e}")
            raise
    
    def _chunk_content(self, content: str) -> List[ContentChunk]:
        """Chunk content into smaller, meaningful pieces"""
        chunks = []
        
        # Split content into paragraphs
        paragraphs = re.split(r'\n\s*\n', content.strip())
        
        for i, paragraph in enumerate(paragraphs):
            if not paragraph.strip():
                continue
            
            # Skip very short paragraphs
            word_count = len(paragraph.split())
            if word_count < self.config["min_chunk_size"]:
                continue
            
            # Determine chunk type
            chunk_type = self._determine_chunk_type(paragraph)
            
            # Extract key points
            key_points = self._extract_key_points(paragraph)
            
            # Determine sentiment
            sentiment = self._analyze_sentiment(paragraph)
            
            chunk = ContentChunk(
                id=str(uuid.uuid4()),
                content=paragraph.strip(),
                chunk_type=chunk_type,
                key_points=key_points,
                sentiment=sentiment,
                word_count=word_count,
                metadata={
                    "paragraph_index": i,
                    "original_length": len(paragraph)
                }
            )
            
            chunks.append(chunk)
        
        return chunks
    
    def _determine_chunk_type(self, content: str) -> str:
        """Determine the type of content chunk"""
        content_lower = content.lower()
        
        if any(word in content_lower for word in ["conclusion", "summary", "in conclusion"]):
            return "conclusion"
        elif any(word in content_lower for word in ["introduction", "overview", "background"]):
            return "introduction"
        elif re.search(r'^\d+\.|^•|^-|^\[', content):
            return "bullet_point"
        elif '"' in content and len(content.split('"')) > 2:
            return "quote"
        elif any(word in content_lower for word in ["benefit", "advantage", "pro", "positive"]):
            return "benefit"
        elif any(word in content_lower for word in ["challenge", "problem", "issue", "con"]):
            return "challenge"
        else:
            return "paragraph"
    
    def _extract_key_points(self, content: str) -> List[str]:
        """Extract key points from content chunk"""
        try:
            # Use LLM to extract key points
            prompt = f"""
            Extract 2-3 key points from this content:
            
            Content: {content}
            
            Return only the key points as a simple list, one per line.
            """
            
            with self.llm_client.ensure_loaded():
                response = self.llm_client.generate(
                    prompt,
                    GenerationConfig(max_tokens=100, temperature=0.3)
                )
            
            # Parse response into key points
            key_points = [
                point.strip().lstrip('- ').lstrip('* ').lstrip('• ')
                for point in response.text.strip().split('\n')
                if point.strip()
            ]
            
            return key_points[:3]  # Limit to 3 key points
            
        except Exception as e:
            console.print(f"⚠️  Failed to extract key points: {e}")
            # Fallback: simple keyword extraction
            words = content.split()
            return [word for word in words if len(word) > 5][:3]
    
    def _analyze_sentiment(self, content: str) -> str:
        """Analyze sentiment of content chunk"""
        try:
            prompt = f"""
            Analyze the sentiment of this content:
            
            Content: {content}
            
            Return only: positive, negative, or neutral
            """
            
            with self.llm_client.ensure_loaded():
                response = self.llm_client.generate(
                    prompt,
                    GenerationConfig(max_tokens=20, temperature=0.1)
                )
            
            sentiment = response.text.strip().lower()
            if sentiment in ["positive", "negative", "neutral"]:
                return sentiment
            else:
                return "neutral"
                
        except Exception as e:
            console.print(f"⚠️  Failed to analyze sentiment: {e}")
            return "neutral"
    
    def _generate_posts_for_chunk(
        self,
        chunk: ContentChunk,
        platforms: List[str],
        brand_voice: str,
        tone: str,
        style: str
    ) -> List[SocialPost]:
        """Generate social media posts for a content chunk"""
        posts = []
        
        for platform_name in platforms:
            if platform_name not in self.platforms:
                continue
            
            platform = self.platforms[platform_name]
            
            try:
                # Generate post for this platform
                post = self._generate_platform_post(
                    chunk, platform, brand_voice, tone, style
                )
                
                if post:
                    posts.append(post)
                    
            except Exception as e:
                console.print(f"⚠️  Failed to generate {platform_name} post: {e}")
        
        return posts
    
    def _generate_platform_post(
        self,
        chunk: ContentChunk,
        platform: SocialPlatform,
        brand_voice: str,
        tone: str,
        style: str
    ) -> Optional[SocialPost]:
        """Generate a social media post for a specific platform"""
        
        # Create platform-specific prompt
        prompt = self._create_platform_prompt(chunk, platform, brand_voice, tone, style)
        
        try:
            with self.llm_client.ensure_loaded():
                response = self.llm_client.generate(
                    prompt,
                    GenerationConfig(
                        max_tokens=platform.max_chars * 2,
                        temperature=0.7,
                        top_p=0.9
                    )
                )
            
            # Parse the response
            post_content = self._parse_post_response(response.text, platform)
            
            if not post_content:
                return None
            
            # Generate hashtags
            hashtags = self._generate_hashtags(chunk, platform)
            
            # Calculate engagement score
            engagement_score = self._calculate_engagement_score(post_content, hashtags)
            
            # Create social post
            post = SocialPost(
                id=str(uuid.uuid4()),
                platform=platform.name,
                content=post_content,
                hashtags=hashtags,
                call_to_action=self._extract_call_to_action(post_content),
                character_count=len(post_content),
                word_count=len(post_content.split()),
                sentiment=chunk.sentiment,
                engagement_score=engagement_score,
                source_chunk_id=chunk.id,
                metadata={
                    "chunk_type": chunk.chunk_type,
                    "key_points": chunk.key_points,
                    "platform_features": platform.features
                }
            )
            
            return post
            
        except Exception as e:
            console.print(f"⚠️  Failed to generate {platform.name} post: {e}")
            return None
    
    def _create_platform_prompt(
        self,
        chunk: ContentChunk,
        platform: SocialPlatform,
        brand_voice: str,
        tone: str,
        style: str
    ) -> str:
        """Create platform-specific generation prompt"""
        
        platform_guidelines = {
            "Twitter": "Keep it concise and engaging. Use hashtags strategically. Include a call-to-action.",
            "LinkedIn": "Professional tone. Focus on insights and value. Use industry-relevant hashtags.",
            "Facebook": "Conversational and friendly. Encourage engagement and sharing.",
            "Instagram": "Visual and engaging. Use relevant hashtags. Focus on storytelling.",
            "TikTok": "Trendy and entertaining. Use popular hashtags. Keep it short and catchy."
        }
        
        prompt = f"""
        Create a {platform.name} post from this content:
        
        Content: {chunk.content}
        
        Platform: {platform.name}
        Max Characters: {platform.max_chars}
        Hashtag Limit: {platform.hashtag_limit}
        
        Guidelines: {platform_guidelines.get(platform.name, "Engaging and relevant content.")}
        
        Brand Voice: {brand_voice or "professional"}
        Tone: {tone}
        Style: {style}
        
        Key Points: {', '.join(chunk.key_points)}
        
        Create a single post that:
        1. Captures the main message
        2. Fits the platform's character limit
        3. Includes relevant hashtags
        4. Matches the brand voice and tone
        5. Is engaging and actionable
        
        Return only the post content with hashtags included.
        """
        
        return prompt
    
    def _parse_post_response(self, response: str, platform: SocialPlatform) -> str:
        """Parse and clean the generated post response"""
        # Clean the response
        post = response.strip()
        
        # Remove common artifacts
        artifacts = [
            "Post:", "Content:", "Here's the post:", "Generated post:",
            "Twitter post:", "LinkedIn post:", "Facebook post:",
            "Instagram post:", "TikTok post:"
        ]
        
        for artifact in artifacts:
            if post.startswith(artifact):
                post = post[len(artifact):].strip()
        
        # Ensure it fits character limit
        if len(post) > platform.max_chars:
            # Truncate and add ellipsis
            post = post[:platform.max_chars - 3] + "..."
        
        return post
    
    def _generate_hashtags(self, chunk: ContentChunk, platform: SocialPlatform) -> List[str]:
        """Generate relevant hashtags for the post"""
        try:
            prompt = f"""
            Generate {platform.hashtag_limit} relevant hashtags for this content:
            
            Content: {chunk.content}
            Platform: {platform.name}
            
            Key Points: {', '.join(chunk.key_points)}
            
            Return only the hashtags, separated by spaces, starting with #.
            """
            
            with self.llm_client.ensure_loaded():
                response = self.llm_client.generate(
                    prompt,
                    GenerationConfig(max_tokens=100, temperature=0.5)
                )
            
            # Parse hashtags
            hashtags = [
                tag.strip() for tag in response.text.strip().split()
                if tag.startswith('#') and len(tag) > 1
            ]
            
            return hashtags[:platform.hashtag_limit]
            
        except Exception as e:
            console.print(f"⚠️  Failed to generate hashtags: {e}")
            # Fallback: simple hashtag generation
            words = chunk.content.lower().split()
            hashtags = [f"#{word}" for word in words if len(word) > 4 and word.isalpha()][:3]
            return hashtags
    
    def _extract_call_to_action(self, content: str) -> Optional[str]:
        """Extract call-to-action from post content"""
        cta_patterns = [
            r'(?i)(follow us|like us|share this|comment below|click here|learn more|get started|sign up|download|subscribe)',
            r'(?i)(what do you think|let me know|share your thoughts|join the conversation)',
            r'(?i)(save this|bookmark|pin this|retweet|repost)'
        ]
        
        for pattern in cta_patterns:
            match = re.search(pattern, content)
            if match:
                return match.group(1)
        
        return None
    
    def _calculate_engagement_score(self, content: str, hashtags: List[str]) -> float:
        """Calculate engagement score for the post"""
        score = 0.0
        
        # Base score
        score += 0.3
        
        # Hashtag score
        score += min(len(hashtags) * 0.1, 0.3)
        
        # Engagement keyword score
        content_lower = content.lower()
        engagement_keywords = sum(
            1 for keyword in self.config["engagement_keywords"]
            if keyword.lower() in content_lower
        )
        score += min(engagement_keywords * 0.05, 0.2)
        
        # Question score
        if '?' in content:
            score += 0.1
        
        # Call-to-action score
        if self._extract_call_to_action(content):
            score += 0.1
        
        # Length optimization score
        if 100 <= len(content) <= 200:
            score += 0.1
        
        return min(score, 1.0)
    
    def atomize_from_drafter(
        self,
        content_request: Dict[str, Any],
        target_platforms: List[str] = None
    ) -> AtomizationResult:
        """Atomize content generated by the drafter service"""
        try:
            # Generate content using drafter service
            content = self.drafter_service.generate_content(
                content_type=content_request["content_type"],
                topic=content_request["topic"],
                target_length=content_request.get("target_length", 500),
                tone=content_request.get("tone", "professional"),
                style=content_request.get("style", "informative"),
                keywords=content_request.get("keywords", []),
                brand_voice=content_request.get("brand_voice")
            )
            
            # Atomize the generated content
            return self.atomize_content(
                content=content.content,
                source_type=content_request["content_type"],
                target_platforms=target_platforms,
                brand_voice=content_request.get("brand_voice"),
                tone=content_request.get("tone", "professional"),
                style=content_request.get("style", "informative")
            )
            
        except Exception as e:
            console.print(f"❌ Failed to atomize from drafter: {e}")
            raise
    
    def get_platform_info(self, platform_name: str = None) -> Dict[str, Any]:
        """Get information about supported platforms"""
        if platform_name:
            if platform_name in self.platforms:
                return self.platforms[platform_name].to_dict()
            else:
                return {"error": f"Platform '{platform_name}' not supported"}
        
        return {
            platform: info.to_dict()
            for platform, info in self.platforms.items()
        }
    
    def export_atomization_result(
        self,
        result: AtomizationResult,
        output_file: str = None
    ) -> Dict[str, Any]:
        """Export atomization result to file"""
        try:
            if not output_file:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = f"atomized_content_{timestamp}.json"
            
            # Save to file
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result.to_dict(), f, indent=2, default=str)
            
            console.print(f"✅ Atomized content exported to {output_file}")
            return {"success": True, "file": output_file}
            
        except Exception as e:
            console.print(f"❌ Export failed: {e}")
            return {"error": str(e)}

# Global service instance
_atomizer_service: Optional[ContentAtomizer] = None

def get_atomizer_service() -> ContentAtomizer:
    """Get or create the global atomizer service instance"""
    global _atomizer_service
    if _atomizer_service is None:
        _atomizer_service = ContentAtomizer()
    return _atomizer_service

def initialize_atomizer() -> bool:
    """Initialize the atomizer service"""
    service = get_atomizer_service()
    return service.initialize()

# Convenience functions
def atomize_content(
    content: str,
    source_type: str = "blog",
    target_platforms: List[str] = None,
    brand_voice: str = None,
    tone: str = "professional",
    style: str = "informative"
) -> AtomizationResult:
    """Atomize content with simple parameters"""
    service = get_atomizer_service()
    return service.atomize_content(
        content=content,
        source_type=source_type,
        target_platforms=target_platforms,
        brand_voice=brand_voice,
        tone=tone,
        style=style
    )

def atomize_from_drafter(
    content_request: Dict[str, Any],
    target_platforms: List[str] = None
) -> AtomizationResult:
    """Atomize content generated by drafter service"""
    service = get_atomizer_service()
    return service.atomize_from_drafter(content_request, target_platforms)

def get_platform_info(platform_name: str = None) -> Dict[str, Any]:
    """Get platform information"""
    service = get_atomizer_service()
    return service.get_platform_info(platform_name)
