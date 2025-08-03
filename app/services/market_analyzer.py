"""
Market Analyzer Service for Content Catalyst AI
Analyzes competitor content and market trends for strategic insights
"""

import asyncio
import json
import re
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from pathlib import Path
import uuid

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table

from ..core.config import settings, PromptTemplates
from ..utils.scraper import WebScraper, ScrapedContent
from ..utils.embeddings import TextChunker, EmbeddingGenerator, EmbeddingPipeline
from ..utils.llm_client import Phi3Client

console = Console()

@dataclass
class CompetitorContent:
    """Represents competitor content with analysis metadata"""
    id: str
    url: str
    title: str
    content: str
    competitor_name: str
    content_type: str  # blog, social, product, etc.
    published_date: Optional[datetime] = None
    word_count: int = 0
    scraped_at: datetime = None
    analysis: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.scraped_at is None:
            self.scraped_at = datetime.utcnow()
        if self.analysis is None:
            self.analysis = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "url": self.url,
            "title": self.title,
            "content": self.content,
            "competitor_name": self.competitor_name,
            "content_type": self.content_type,
            "published_date": self.published_date.isoformat() if self.published_date else None,
            "word_count": self.word_count,
            "scraped_at": self.scraped_at.isoformat(),
            "analysis": self.analysis
        }

@dataclass
class MarketInsight:
    """Represents a market insight derived from competitor analysis"""
    id: str
    insight_type: str  # trend, opportunity, threat, gap, etc.
    title: str
    description: str
    confidence_score: float
    source_competitors: List[str]
    supporting_evidence: List[str]
    created_at: datetime
    tags: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "insight_type": self.insight_type,
            "title": self.title,
            "description": self.description,
            "confidence_score": self.confidence_score,
            "source_competitors": self.source_competitors,
            "supporting_evidence": self.supporting_evidence,
            "created_at": self.created_at.isoformat(),
            "tags": self.tags
        }

class MarketAnalyzer:
    """
    Service for analyzing competitor content and market trends
    """
    
    def __init__(self):
        # Initialize components
        self.scraper = WebScraper()
        self.chunker = TextChunker()
        self.embedder = EmbeddingGenerator()
        self.pipeline = EmbeddingPipeline(self.chunker, self.embedder)
        self.llm_client = Phi3Client()
        
        # Track analyzed content
        self.analyzed_urls = set()
        self.competitor_content = {}
        self.market_insights = []
        
        console.print("🔍 Market Analyzer initialized")
    
    async def analyze_competitor_content(
        self,
        competitor_urls: List[str],
        competitor_name: str,
        content_types: List[str] = None,
        max_concurrent: int = 3
    ) -> Dict[str, Any]:
        """
        Analyze competitor content from URLs
        
        Args:
            competitor_urls: List of URLs to analyze
            competitor_name: Name of the competitor
            content_types: Types of content to focus on
            max_concurrent: Maximum concurrent scraping requests
            
        Returns:
            Analysis results summary
        """
        if content_types is None:
            content_types = ["blog", "article", "product", "social"]
        
        console.print(f"🎯 Analyzing content for competitor: {competitor_name}")
        console.print(f"📝 Processing {len(competitor_urls)} URLs")
        
        # Filter out already analyzed URLs
        new_urls = [url for url in competitor_urls if url not in self.analyzed_urls]
        if not new_urls:
            console.print("ℹ️  All URLs have already been analyzed")
            return {"status": "no_new_urls", "analyzed": 0}
        
        # Scrape competitor content
        scraped_contents = await self.scraper.scrape_multiple_urls(
            new_urls, 
            max_concurrent=max_concurrent
        )
        
        # Analyze scraped content
        analyzed_content = []
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            
            task = progress.add_task("Analyzing content...", total=len(scraped_contents))
            
            for i, content in enumerate(scraped_contents):
                if content is None:
                    progress.advance(task)
                    continue
                
                # Create competitor content object
                competitor_content = CompetitorContent(
                    id=str(uuid.uuid4()),
                    url=content.url,
                    title=content.title,
                    content=content.content,
                    competitor_name=competitor_name,
                    content_type=self._detect_content_type(content),
                    word_count=content.word_count,
                    scraped_at=content.scraped_at
                )
                
                # Analyze content using LLM
                analysis = await self._analyze_content_with_llm(competitor_content)
                competitor_content.analysis = analysis
                
                # Store analyzed content
                self.competitor_content[competitor_content.id] = competitor_content
                analyzed_content.append(competitor_content)
                
                # Track processed URL
                self.analyzed_urls.add(content.url)
                
                progress.advance(task)
        
        console.print(f"✅ Analyzed {len(analyzed_content)} pieces of content from {competitor_name}")
        
        return {
            "status": "success",
            "analyzed": len(analyzed_content),
            "competitor": competitor_name,
            "content_types": list(set(c.content_type for c in analyzed_content))
        }
    
    async def analyze_multiple_competitors(
        self,
        competitors: Dict[str, List[str]],  # {competitor_name: [urls]}
        max_concurrent_per_competitor: int = 3
    ) -> Dict[str, Any]:
        """
        Analyze content from multiple competitors
        
        Args:
            competitors: Dictionary mapping competitor names to their URLs
            max_concurrent_per_competitor: Max concurrent requests per competitor
            
        Returns:
            Summary of all competitor analyses
        """
        console.print(f"🏢 Analyzing {len(competitors)} competitors")
        
        results = {}
        total_analyzed = 0
        
        for competitor_name, urls in competitors.items():
            console.print(f"\n📊 Analyzing {competitor_name} ({len(urls)} URLs)")
            
            result = await self.analyze_competitor_content(
                urls, 
                competitor_name, 
                max_concurrent=max_concurrent_per_competitor
            )
            
            results[competitor_name] = result
            total_analyzed += result.get("analyzed", 0)
        
        console.print(f"\n✅ Completed analysis of {len(competitors)} competitors")
        console.print(f"📈 Total content analyzed: {total_analyzed}")
        
        return {
            "status": "success",
            "competitors_analyzed": len(competitors),
            "total_content_analyzed": total_analyzed,
            "results": results
        }
    
    async def generate_market_insights(
        self,
        insight_types: List[str] = None,
        min_confidence: float = 0.7
    ) -> List[MarketInsight]:
        """
        Generate market insights from analyzed competitor content
        
        Args:
            insight_types: Types of insights to generate
            min_confidence: Minimum confidence score for insights
            
        Returns:
            List of market insights
        """
        if insight_types is None:
            insight_types = ["trend", "opportunity", "gap", "threat"]
        
        if not self.competitor_content:
            console.print("⚠️  No competitor content available for analysis")
            return []
        
        console.print(f"💡 Generating market insights from {len(self.competitor_content)} content pieces")
        
        # Group content by competitor
        competitor_groups = {}
        for content in self.competitor_content.values():
            if content.competitor_name not in competitor_groups:
                competitor_groups[content.competitor_name] = []
            competitor_groups[content.competitor_name].append(content)
        
        # Generate insights for each type
        insights = []
        
        for insight_type in insight_types:
            console.print(f"🔍 Generating {insight_type} insights...")
            
            type_insights = await self._generate_insights_by_type(
                insight_type, 
                competitor_groups, 
                min_confidence
            )
            
            insights.extend(type_insights)
        
        # Store insights
        self.market_insights.extend(insights)
        
        console.print(f"✅ Generated {len(insights)} market insights")
        
        return insights
    
    def search_competitor_content(
        self,
        query: str,
        competitor_name: str = None,
        content_type: str = None,
        n_results: int = 10
    ) -> List[CompetitorContent]:
        """
        Search competitor content using semantic similarity
        
        Args:
            query: Search query
            competitor_name: Filter by specific competitor
            content_type: Filter by content type
            n_results: Number of results to return
            
        Returns:
            List of relevant competitor content
        """
        if not self.competitor_content:
            return []
        
        # Filter content
        filtered_content = list(self.competitor_content.values())
        
        if competitor_name:
            filtered_content = [c for c in filtered_content if c.competitor_name == competitor_name]
        
        if content_type:
            filtered_content = [c for c in filtered_content if c.content_type == content_type]
        
        if not filtered_content:
            return []
        
        # Generate embeddings for query and content
        query_embedding = self.embedder.generate_single_embedding(query)
        
        # Calculate similarities
        similarities = []
        for content in filtered_content:
            # Use first chunk for similarity calculation
            chunks = self.chunker.chunk_text(content.content, strategy="semantic")
            if chunks:
                chunk_embedding = self.embedder.generate_single_embedding(chunks[0].text)
                similarity = self._calculate_similarity(query_embedding, chunk_embedding)
                similarities.append((content, similarity))
        
        # Sort by similarity and return top results
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return [content for content, _ in similarities[:n_results]]
    
    def get_competitor_analytics(
        self,
        competitor_name: str = None
    ) -> Dict[str, Any]:
        """
        Get analytics about competitor content
        
        Args:
            competitor_name: Specific competitor to analyze
            
        Returns:
            Analytics summary
        """
        if not self.competitor_content:
            return {"total_content": 0}
        
        # Filter content
        content_list = list(self.competitor_content.values())
        if competitor_name:
            content_list = [c for c in content_list if c.competitor_name == competitor_name]
        
        if not content_list:
            return {"total_content": 0}
        
        # Calculate analytics
        total_content = len(content_list)
        total_words = sum(c.word_count for c in content_list)
        avg_words = total_words / total_content if total_content > 0 else 0
        
        # Content type distribution
        content_types = {}
        for content in content_list:
            content_types[content.content_type] = content_types.get(content.content_type, 0) + 1
        
        # Competitor distribution
        competitors = {}
        for content in content_list:
            competitors[content.competitor_name] = competitors.get(content.competitor_name, 0) + 1
        
        # Date analysis
        dates = [c.scraped_at for c in content_list if c.scraped_at]
        if dates:
            earliest_date = min(dates)
            latest_date = max(dates)
        else:
            earliest_date = latest_date = None
        
        return {
            "total_content": total_content,
            "total_words": total_words,
            "average_words_per_content": avg_words,
            "content_types": content_types,
            "competitors": competitors,
            "date_range": {
                "earliest": earliest_date.isoformat() if earliest_date else None,
                "latest": latest_date.isoformat() if latest_date else None
            }
        }
    
    def export_analysis(
        self,
        output_file: str = None,
        include_insights: bool = True
    ) -> Dict[str, Any]:
        """
        Export competitor analysis to JSON file
        
        Args:
            output_file: Output file path
            include_insights: Whether to include market insights
            
        Returns:
            Export summary
        """
        export_data = {
            "exported_at": datetime.utcnow().isoformat(),
            "competitor_content": {
                content_id: content.to_dict() 
                for content_id, content in self.competitor_content.items()
            },
            "analytics": self.get_competitor_analytics()
        }
        
        if include_insights:
            export_data["market_insights"] = [
                insight.to_dict() for insight in self.market_insights
            ]
        
        # Save to file
        if output_file:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            console.print(f"💾 Exported analysis to {output_file}")
        
        return {
            "exported": len(self.competitor_content),
            "insights_exported": len(self.market_insights) if include_insights else 0,
            "output_file": output_file
        }
    
    def display_insights_summary(self):
        """Display a summary of market insights in a formatted table"""
        if not self.market_insights:
            console.print("ℹ️  No market insights available")
            return
        
        table = Table(title="Market Insights Summary")
        table.add_column("Type", style="cyan")
        table.add_column("Title", style="white", max_width=40)
        table.add_column("Confidence", style="green")
        table.add_column("Competitors", style="yellow")
        table.add_column("Tags", style="magenta")
        
        for insight in self.market_insights:
            competitors_str = ", ".join(insight.source_competitors[:2])
            if len(insight.source_competitors) > 2:
                competitors_str += "..."
            
            tags_str = ", ".join(insight.tags[:3])
            if len(insight.tags) > 3:
                tags_str += "..."
            
            table.add_row(
                insight.insight_type.title(),
                insight.title,
                f"{insight.confidence_score:.2f}",
                competitors_str,
                tags_str
            )
        
        console.print(table)
    
    async def _analyze_content_with_llm(self, content: CompetitorContent) -> Dict[str, Any]:
        """Analyze content using LLM for insights"""
        try:
            # Prepare content for analysis
            analysis_text = f"""
            Title: {content.title}
            Content: {content.content[:2000]}...
            Competitor: {content.competitor_name}
            Content Type: {content.content_type}
            Word Count: {content.word_count}
            """
            
            # Use the competitor analysis prompt template
            prompt = PromptTemplates.COMPETITOR_ANALYSIS.format(
                article_content=analysis_text
            )
            
            # Get LLM analysis
            response = self.llm_client.generate(prompt)
            
            # Parse JSON response
            try:
                analysis = json.loads(response.text)
            except json.JSONDecodeError:
                # Fallback to simple analysis if JSON parsing fails
                analysis = {
                    "main_themes": [],
                    "content_strategy": "unknown",
                    "key_takeaways": [],
                    "sentiment": "neutral",
                    "target_audience": "unknown",
                    "raw_analysis": response.text[:1000]  # Limit length for JSON serialization
                }
            
            return analysis
            
        except Exception as e:
            console.print(f"⚠️  LLM analysis failed for {content.url}: {e}")
            return {
                "main_themes": [],
                "content_strategy": "unknown",
                "key_takeaways": [],
                "sentiment": "neutral",
                "target_audience": "unknown",
                "error": str(e)
            }
    
    async def _generate_insights_by_type(
        self,
        insight_type: str,
        competitor_groups: Dict[str, List[CompetitorContent]],
        min_confidence: float
    ) -> List[MarketInsight]:
        """Generate insights of a specific type"""
        insights = []
        
        # Analyze patterns across competitors
        all_content = []
        for competitor, content_list in competitor_groups.items():
            all_content.extend(content_list)
        
        if not all_content:
            return insights
        
        # Generate insight based on type
        if insight_type == "trend":
            insights = await self._generate_trend_insights(all_content, min_confidence)
        elif insight_type == "opportunity":
            insights = await self._generate_opportunity_insights(all_content, min_confidence)
        elif insight_type == "gap":
            insights = await self._generate_gap_insights(all_content, min_confidence)
        elif insight_type == "threat":
            insights = await self._generate_threat_insights(all_content, min_confidence)
        
        return insights
    
    async def _generate_trend_insights(
        self,
        content_list: List[CompetitorContent],
        min_confidence: float
    ) -> List[MarketInsight]:
        """Generate trend insights"""
        # Analyze common themes and patterns
        themes = {}
        for content in content_list:
            if "main_themes" in content.analysis:
                for theme in content.analysis["main_themes"]:
                    themes[theme] = themes.get(theme, 0) + 1
        
        insights = []
        for theme, count in themes.items():
            if count >= 2:  # At least 2 competitors mention this theme
                confidence = min(count / len(content_list), 1.0)
                if confidence >= min_confidence:
                    insight = MarketInsight(
                        id=str(uuid.uuid4()),
                        insight_type="trend",
                        title=f"Emerging Trend: {theme}",
                        description=f"Multiple competitors are focusing on {theme} in their content strategy",
                        confidence_score=confidence,
                        source_competitors=list(set(c.competitor_name for c in content_list)),
                        supporting_evidence=[f"{count} content pieces mention {theme}"],
                        created_at=datetime.utcnow(),
                        tags=["trend", theme.lower()]
                    )
                    insights.append(insight)
        
        return insights
    
    async def _generate_opportunity_insights(
        self,
        content_list: List[CompetitorContent],
        min_confidence: float
    ) -> List[MarketInsight]:
        """Generate opportunity insights"""
        # Look for gaps in competitor coverage
        all_themes = set()
        competitor_themes = {}
        
        for content in content_list:
            if "main_themes" in content.analysis:
                themes = set(content.analysis["main_themes"])
                all_themes.update(themes)
                competitor_themes[content.competitor_name] = competitor_themes.get(content.competitor_name, set()) | themes
        
        insights = []
        
        # Find themes that few competitors cover
        for theme in all_themes:
            coverage_count = sum(1 for themes in competitor_themes.values() if theme in themes)
            if coverage_count <= len(competitor_themes) // 2:  # Less than half cover this theme
                confidence = 1.0 - (coverage_count / len(competitor_themes))
                if confidence >= min_confidence:
                    insight = MarketInsight(
                        id=str(uuid.uuid4()),
                        insight_type="opportunity",
                        title=f"Content Opportunity: {theme}",
                        description=f"Only {coverage_count} out of {len(competitor_themes)} competitors cover {theme}",
                        confidence_score=confidence,
                        source_competitors=list(competitor_themes.keys()),
                        supporting_evidence=[f"Low coverage of {theme} presents an opportunity"],
                        created_at=datetime.utcnow(),
                        tags=["opportunity", theme.lower()]
                    )
                    insights.append(insight)
        
        return insights
    
    async def _generate_gap_insights(
        self,
        content_list: List[CompetitorContent],
        min_confidence: float
    ) -> List[MarketInsight]:
        """Generate gap insights"""
        # Analyze content types and formats
        content_types = {}
        for content in content_list:
            content_types[content.content_type] = content_types.get(content.content_type, 0) + 1
        
        insights = []
        
        # Identify underrepresented content types
        total_content = len(content_list)
        for content_type, count in content_types.items():
            if count <= total_content * 0.2:  # Less than 20% of content
                confidence = 1.0 - (count / total_content)
                if confidence >= min_confidence:
                    insight = MarketInsight(
                        id=str(uuid.uuid4()),
                        insight_type="gap",
                        title=f"Content Gap: {content_type}",
                        description=f"Limited {content_type} content among competitors",
                        confidence_score=confidence,
                        source_competitors=list(set(c.competitor_name for c in content_list)),
                        supporting_evidence=[f"Only {count} {content_type} pieces found"],
                        created_at=datetime.utcnow(),
                        tags=["gap", content_type.lower()]
                    )
                    insights.append(insight)
        
        return insights
    
    async def _generate_threat_insights(
        self,
        content_list: List[CompetitorContent],
        min_confidence: float
    ) -> List[MarketInsight]:
        """Generate threat insights"""
        # Analyze competitor strengths and activity
        competitor_activity = {}
        for content in content_list:
            competitor_activity[content.competitor_name] = competitor_activity.get(content.competitor_name, 0) + 1
        
        insights = []
        
        # Identify highly active competitors
        avg_activity = sum(competitor_activity.values()) / len(competitor_activity)
        for competitor, activity in competitor_activity.items():
            if activity > avg_activity * 1.5:  # 50% more active than average
                confidence = min(activity / (avg_activity * 2), 1.0)
                if confidence >= min_confidence:
                    insight = MarketInsight(
                        id=str(uuid.uuid4()),
                        insight_type="threat",
                        title=f"Competitive Threat: {competitor}",
                        description=f"{competitor} is highly active with {activity} content pieces",
                        confidence_score=confidence,
                        source_competitors=[competitor],
                        supporting_evidence=[f"{activity} content pieces vs {avg_activity:.1f} average"],
                        created_at=datetime.utcnow(),
                        tags=["threat", competitor.lower()]
                    )
                    insights.append(insight)
        
        return insights
    
    def _detect_content_type(self, content: ScrapedContent) -> str:
        """Detect the type of content based on URL and content"""
        url_lower = content.url.lower()
        
        if any(word in url_lower for word in ["blog", "article", "post"]):
            return "blog"
        elif any(word in url_lower for word in ["product", "service", "solution"]):
            return "product"
        elif any(word in url_lower for word in ["about", "company", "team"]):
            return "company"
        elif any(word in url_lower for word in ["case-study", "success", "customer"]):
            return "case_study"
        else:
            return "general"
    
    def _calculate_similarity(self, embedding1, embedding2) -> float:
        """Calculate cosine similarity between two embeddings"""
        import numpy as np
        
        dot_product = np.dot(embedding1, embedding2)
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)

# Global service instance
_market_analyzer: Optional[MarketAnalyzer] = None

def get_market_analyzer() -> MarketAnalyzer:
    """Get or create global market analyzer instance"""
    global _market_analyzer
    if _market_analyzer is None:
        _market_analyzer = MarketAnalyzer()
    return _market_analyzer

# Convenience functions
async def analyze_competitor(competitor_name: str, urls: List[str]) -> Dict[str, Any]:
    """Simple function to analyze a single competitor"""
    analyzer = get_market_analyzer()
    return await analyzer.analyze_competitor_content(urls, competitor_name)

async def analyze_competitors(competitors: Dict[str, List[str]]) -> Dict[str, Any]:
    """Simple function to analyze multiple competitors"""
    analyzer = get_market_analyzer()
    return await analyzer.analyze_multiple_competitors(competitors)

async def generate_insights() -> List[MarketInsight]:
    """Simple function to generate market insights"""
    analyzer = get_market_analyzer()
    return await analyzer.generate_market_insights()
