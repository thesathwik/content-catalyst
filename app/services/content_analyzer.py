"""
Content Analyzer Service for Content Catalyst AI
Implements content summarization and theme identification using Phi-3-mini
"""

import json
import time
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime
from dataclasses import dataclass
from pathlib import Path
import uuid

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from ..core.config import settings
from ..utils.llm_client import Phi3Client, GenerationConfig, get_phi3_client

console = Console()

@dataclass
class ContentSummary:
    """Represents a content summary with metadata"""
    id: str
    original_content: str
    summary: str
    key_themes: List[str]
    sentiment: str
    tone: str
    word_count: int
    summary_length: int
    processing_time: float
    created_at: datetime
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "original_content": self.original_content,
            "summary": self.summary,
            "key_themes": self.key_themes,
            "sentiment": self.sentiment,
            "tone": self.tone,
            "word_count": self.word_count,
            "summary_length": self.summary_length,
            "processing_time": self.processing_time,
            "created_at": self.created_at.isoformat(),
            "metadata": self.metadata
        }

@dataclass
class ThemeAnalysis:
    """Represents theme analysis results"""
    themes: List[str]
    primary_theme: str
    theme_confidence: float
    related_concepts: List[str]
    content_categories: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "themes": self.themes,
            "primary_theme": self.primary_theme,
            "theme_confidence": self.theme_confidence,
            "related_concepts": self.related_concepts,
            "content_categories": self.content_categories
        }

class ContentAnalyzerService:
    """
    Service for content summarization and theme identification using Phi-3-mini
    """
    
    def __init__(self):
        self.llm_client = get_phi3_client()
        self.is_initialized = False
        
        # Prompt templates for different analysis tasks
        self.prompts = {
            "summarization": """
            Summarize the following content in a clear and concise manner:
            
            Content: {content}
            
            Create a summary that:
            1. Captures the main points and key messages
            2. Maintains the original tone and style
            3. Is approximately {target_length} words
            4. Highlights the most important information
            
            Summary:
            """,
            
            "theme_identification": """
            Analyze the following content and identify the main themes and topics:
            
            Content: {content}
            
            Extract:
            1. Primary theme (most dominant topic)
            2. Secondary themes (other important topics)
            3. Related concepts and keywords
            4. Content categories (e.g., educational, promotional, news, etc.)
            5. Confidence level for theme identification (0-1)
            
            Respond in JSON format:
            {{
                "primary_theme": "string",
                "secondary_themes": ["string"],
                "related_concepts": ["string"],
                "content_categories": ["string"],
                "confidence": 0.85
            }}
            """,
            
            "sentiment_analysis": """
            Analyze the sentiment and tone of the following content:
            
            Content: {content}
            
            Determine:
            1. Overall sentiment (positive, negative, neutral, mixed)
            2. Tone (formal, casual, friendly, professional, authoritative, etc.)
            3. Emotional undertones
            4. Writing style characteristics
            
            Respond in JSON format:
            {{
                "sentiment": "positive",
                "tone": "professional",
                "emotional_undertones": ["confident", "optimistic"],
                "writing_style": "informative"
            }}
            """,
            
            "comprehensive_analysis": """
            Perform a comprehensive analysis of the following content:
            
            Content: {content}
            
            Provide:
            1. A concise summary ({summary_length} words)
            2. Key themes and topics
            3. Sentiment and tone analysis
            4. Content structure insights
            5. Target audience indicators
            
            Respond in JSON format:
            {{
                "summary": "string",
                "key_themes": ["string"],
                "sentiment": "string",
                "tone": "string",
                "content_structure": "string",
                "target_audience": "string",
                "word_count": 123,
                "key_insights": ["string"]
            }}
            """
        }
    
    def initialize(self) -> bool:
        """Initialize the content analyzer service"""
        if self.is_initialized:
            return True
        
        try:
            console.print("🔄 Initializing Content Analyzer Service...")
            
            # Load the Phi-3 model
            if not self.llm_client.load_model():
                console.print("❌ Failed to load Phi-3 model")
                return False
            
            # Test the model with a simple prompt
            if not self.llm_client.test_generation():
                console.print("❌ Model test failed")
                return False
            
            self.is_initialized = True
            console.print("✅ Content Analyzer Service initialized successfully")
            return True
            
        except Exception as e:
            console.print(f"❌ Initialization failed: {e}")
            return False
    
    def analyze_content(
        self,
        content: str,
        analysis_type: str = "comprehensive",
        target_summary_length: int = 150,
        include_metadata: bool = True
    ) -> ContentSummary:
        """
        Analyze content for summarization and theme identification
        
        Args:
            content: The content to analyze
            analysis_type: Type of analysis (comprehensive, summary_only, themes_only)
            target_summary_length: Target length for summary in words
            include_metadata: Whether to include additional metadata
            
        Returns:
            ContentSummary object with analysis results
        """
        if not self.initialize():
            raise RuntimeError("Content Analyzer Service not initialized")
        
        start_time = time.time()
        content_id = str(uuid.uuid4())
        
        console.print(f"🔍 Analyzing content (ID: {content_id[:8]}...)")
        
        try:
            if analysis_type == "comprehensive":
                return self._comprehensive_analysis(content, content_id, target_summary_length, start_time)
            elif analysis_type == "summary_only":
                return self._summary_only_analysis(content, content_id, target_summary_length, start_time)
            elif analysis_type == "themes_only":
                return self._themes_only_analysis(content, content_id, start_time)
            else:
                raise ValueError(f"Unknown analysis type: {analysis_type}")
                
        except Exception as e:
            console.print(f"❌ Analysis failed: {e}")
            raise
    
    def _comprehensive_analysis(
        self,
        content: str,
        content_id: str,
        target_summary_length: int,
        start_time: float
    ) -> ContentSummary:
        """Perform comprehensive content analysis"""
        
        # Use the comprehensive analysis prompt
        prompt = self.prompts["comprehensive_analysis"].format(
            content=content,
            summary_length=target_summary_length
        )
        
        # Generate analysis with structured output
        config = GenerationConfig(
            max_tokens=1024,
            temperature=0.3,  # Lower temperature for more consistent analysis
            top_p=0.9
        )
        
        system_prompt = """
        You are an expert content analyst specializing in summarization and theme identification.
        Always respond with valid JSON format and provide accurate, insightful analysis.
        """
        
        response = self.llm_client.generate_json(prompt, config, system_prompt)
        
        if "error" in response:
            console.print(f"⚠️  JSON parsing failed, using fallback analysis")
            return self._fallback_analysis(content, content_id, start_time)
        
        processing_time = time.time() - start_time
        
        # Extract results from JSON response
        summary = response.get("summary", "")
        key_themes = response.get("key_themes", [])
        sentiment = response.get("sentiment", "neutral")
        tone = response.get("tone", "neutral")
        word_count = response.get("word_count", len(content.split()))
        
        metadata = {
            "analysis_type": "comprehensive",
            "content_structure": response.get("content_structure", ""),
            "target_audience": response.get("target_audience", ""),
            "key_insights": response.get("key_insights", []),
            "model_used": "phi3-mini",
            "processing_config": {
                "max_tokens": config.max_tokens,
                "temperature": config.temperature
            }
        }
        
        return ContentSummary(
            id=content_id,
            original_content=content,
            summary=summary,
            key_themes=key_themes,
            sentiment=sentiment,
            tone=tone,
            word_count=word_count,
            summary_length=len(summary.split()),
            processing_time=processing_time,
            created_at=datetime.utcnow(),
            metadata=metadata
        )
    
    def _summary_only_analysis(
        self,
        content: str,
        content_id: str,
        target_summary_length: int,
        start_time: float
    ) -> ContentSummary:
        """Perform summary-only analysis"""
        
        prompt = self.prompts["summarization"].format(
            content=content,
            target_length=target_summary_length
        )
        
        config = GenerationConfig(
            max_tokens=512,
            temperature=0.4
        )
        
        response = self.llm_client.generate(prompt, config)
        summary = response.text
        
        processing_time = time.time() - start_time
        
        metadata = {
            "analysis_type": "summary_only",
            "model_used": "phi3-mini",
            "processing_config": {
                "max_tokens": config.max_tokens,
                "temperature": config.temperature
            }
        }
        
        return ContentSummary(
            id=content_id,
            original_content=content,
            summary=summary,
            key_themes=[],  # Not analyzed in summary-only mode
            sentiment="neutral",  # Not analyzed in summary-only mode
            tone="neutral",  # Not analyzed in summary-only mode
            word_count=len(content.split()),
            summary_length=len(summary.split()),
            processing_time=processing_time,
            created_at=datetime.utcnow(),
            metadata=metadata
        )
    
    def _themes_only_analysis(
        self,
        content: str,
        content_id: str,
        start_time: float
    ) -> ContentSummary:
        """Perform themes-only analysis"""
        
        prompt = self.prompts["theme_identification"].format(content=content)
        
        config = GenerationConfig(
            max_tokens=512,
            temperature=0.3
        )
        
        system_prompt = "You are an expert at identifying themes and topics in content. Respond only with valid JSON."
        
        response = self.llm_client.generate_json(prompt, config, system_prompt)
        
        if "error" in response:
            console.print(f"⚠️  JSON parsing failed, using fallback theme analysis")
            return self._fallback_analysis(content, content_id, start_time)
        
        processing_time = time.time() - start_time
        
        # Extract theme information
        primary_theme = response.get("primary_theme", "")
        secondary_themes = response.get("secondary_themes", [])
        all_themes = [primary_theme] + secondary_themes if primary_theme else secondary_themes
        
        metadata = {
            "analysis_type": "themes_only",
            "primary_theme": primary_theme,
            "secondary_themes": secondary_themes,
            "related_concepts": response.get("related_concepts", []),
            "content_categories": response.get("content_categories", []),
            "confidence": response.get("confidence", 0.0),
            "model_used": "phi3-mini"
        }
        
        return ContentSummary(
            id=content_id,
            original_content=content,
            summary="",  # Not generated in themes-only mode
            key_themes=all_themes,
            sentiment="neutral",  # Not analyzed in themes-only mode
            tone="neutral",  # Not analyzed in themes-only mode
            word_count=len(content.split()),
            summary_length=0,
            processing_time=processing_time,
            created_at=datetime.utcnow(),
            metadata=metadata
        )
    
    def _fallback_analysis(
        self,
        content: str,
        content_id: str,
        start_time: float
    ) -> ContentSummary:
        """Fallback analysis when JSON parsing fails"""
        
        # Simple fallback using basic text generation
        prompt = f"Summarize this content in 2-3 sentences: {content[:500]}..."
        
        config = GenerationConfig(
            max_tokens=200,
            temperature=0.5
        )
        
        response = self.llm_client.generate(prompt, config)
        summary = response.text
        
        processing_time = time.time() - start_time
        
        metadata = {
            "analysis_type": "fallback",
            "model_used": "phi3-mini",
            "fallback_reason": "JSON parsing failed"
        }
        
        return ContentSummary(
            id=content_id,
            original_content=content,
            summary=summary,
            key_themes=["general"],  # Fallback theme
            sentiment="neutral",
            tone="neutral",
            word_count=len(content.split()),
            summary_length=len(summary.split()),
            processing_time=processing_time,
            created_at=datetime.utcnow(),
            metadata=metadata
        )
    
    def batch_analyze_content(
        self,
        content_list: List[str],
        analysis_type: str = "comprehensive",
        target_summary_length: int = 150,
        max_concurrent: int = 3
    ) -> List[ContentSummary]:
        """
        Analyze multiple content pieces in batch
        
        Args:
            content_list: List of content strings to analyze
            analysis_type: Type of analysis for all content
            target_summary_length: Target summary length
            max_concurrent: Maximum concurrent analyses
            
        Returns:
            List of ContentSummary objects
        """
        if not self.initialize():
            raise RuntimeError("Content Analyzer Service not initialized")
        
        console.print(f"🔄 Starting batch analysis of {len(content_list)} content pieces...")
        
        results = []
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            
            task = progress.add_task("Analyzing content...", total=len(content_list))
            
            for i, content in enumerate(content_list):
                try:
                    result = self.analyze_content(
                        content=content,
                        analysis_type=analysis_type,
                        target_summary_length=target_summary_length
                    )
                    results.append(result)
                    
                except Exception as e:
                    console.print(f"❌ Failed to analyze content {i+1}: {e}")
                    # Create a minimal result for failed analysis
                    failed_result = ContentSummary(
                        id=str(uuid.uuid4()),
                        original_content=content,
                        summary="Analysis failed",
                        key_themes=[],
                        sentiment="neutral",
                        tone="neutral",
                        word_count=len(content.split()),
                        summary_length=0,
                        processing_time=0,
                        created_at=datetime.utcnow(),
                        metadata={"error": str(e), "analysis_type": "failed"}
                    )
                    results.append(failed_result)
                
                progress.update(task, advance=1)
        
        console.print(f"✅ Batch analysis completed. {len(results)} results generated.")
        return results
    
    def extract_themes_from_content(self, content: str) -> ThemeAnalysis:
        """
        Extract themes from content specifically
        
        Args:
            content: The content to analyze for themes
            
        Returns:
            ThemeAnalysis object with theme information
        """
        if not self.initialize():
            raise RuntimeError("Content Analyzer Service not initialized")
        
        prompt = self.prompts["theme_identification"].format(content=content)
        
        config = GenerationConfig(
            max_tokens=512,
            temperature=0.3
        )
        
        system_prompt = "You are an expert at identifying themes and topics in content. Respond only with valid JSON."
        
        response = self.llm_client.generate_json(prompt, config, system_prompt)
        
        if "error" in response:
            # Fallback theme extraction
            return ThemeAnalysis(
                themes=["general"],
                primary_theme="general",
                theme_confidence=0.5,
                related_concepts=[],
                content_categories=["general"]
            )
        
        return ThemeAnalysis(
            themes=response.get("secondary_themes", []) + [response.get("primary_theme", "")],
            primary_theme=response.get("primary_theme", "general"),
            theme_confidence=response.get("confidence", 0.5),
            related_concepts=response.get("related_concepts", []),
            content_categories=response.get("content_categories", [])
        )
    
    def get_analysis_statistics(self, summaries: List[ContentSummary]) -> Dict[str, Any]:
        """
        Get statistics from a list of content summaries
        
        Args:
            summaries: List of ContentSummary objects
            
        Returns:
            Dictionary with analysis statistics
        """
        if not summaries:
            return {}
        
        total_processing_time = sum(s.processing_time for s in summaries)
        avg_processing_time = total_processing_time / len(summaries)
        
        all_themes = []
        sentiments = []
        tones = []
        
        for summary in summaries:
            all_themes.extend(summary.key_themes)
            sentiments.append(summary.sentiment)
            tones.append(summary.tone)
        
        # Count theme frequencies
        theme_counts = {}
        for theme in all_themes:
            theme_counts[theme] = theme_counts.get(theme, 0) + 1
        
        # Get most common themes
        sorted_themes = sorted(theme_counts.items(), key=lambda x: x[1], reverse=True)
        top_themes = [theme for theme, count in sorted_themes[:10]]
        
        return {
            "total_analyses": len(summaries),
            "total_processing_time": total_processing_time,
            "average_processing_time": avg_processing_time,
            "unique_themes": len(set(all_themes)),
            "top_themes": top_themes,
            "theme_frequencies": theme_counts,
            "sentiment_distribution": {
                sentiment: sentiments.count(sentiment) for sentiment in set(sentiments)
            },
            "tone_distribution": {
                tone: tones.count(tone) for tone in set(tones)
            },
            "average_summary_length": sum(s.summary_length for s in summaries) / len(summaries),
            "average_word_count": sum(s.word_count for s in summaries) / len(summaries)
        }

# Global service instance
_content_analyzer: Optional[ContentAnalyzerService] = None

def get_content_analyzer() -> ContentAnalyzerService:
    """Get or create the global content analyzer instance"""
    global _content_analyzer
    if _content_analyzer is None:
        _content_analyzer = ContentAnalyzerService()
    return _content_analyzer

def initialize_content_analyzer() -> bool:
    """Initialize the content analyzer service"""
    analyzer = get_content_analyzer()
    return analyzer.initialize()

# Convenience functions
def analyze_content(
    content: str,
    analysis_type: str = "comprehensive",
    target_summary_length: int = 150
) -> ContentSummary:
    """Simple content analysis function"""
    analyzer = get_content_analyzer()
    return analyzer.analyze_content(content, analysis_type, target_summary_length)

def extract_themes(content: str) -> ThemeAnalysis:
    """Simple theme extraction function"""
    analyzer = get_content_analyzer()
    return analyzer.extract_themes_from_content(content)

def batch_analyze(
    content_list: List[str],
    analysis_type: str = "comprehensive"
) -> List[ContentSummary]:
    """Simple batch analysis function"""
    analyzer = get_content_analyzer()
    return analyzer.batch_analyze_content(content_list, analysis_type) 