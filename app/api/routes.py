"""
FastAPI routes for Content Catalyst AI core services
Provides REST API endpoints for all major services
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
import asyncio

# Import all services
from ..services.brand_learner import (
    get_brand_learner, BrandLearningService,
    learn_from_urls, learn_from_text, search_brand_knowledge
)
from ..services.drafter import (
    get_drafter_service, DrafterService,
    generate_content, search_and_generate, generate_multiple_content,
    ContentRequest, GeneratedContent
)
from ..services.atomizer import (
    get_atomizer_service, ContentAtomizer,
    atomize_content, atomize_from_drafter, get_platform_info,
    AtomizationResult
)
from ..services.market_analyzer import (
    get_market_analyzer, MarketAnalyzer,
    analyze_competitor, analyze_competitors, generate_insights
)
from ..services.scheduler import (
    get_automated_scheduler, AutomatedScheduler,
    add_competitor_for_monitoring, schedule_daily_monitoring,
    run_manual_monitoring
)
from ..services.content_analyzer import (
    get_content_analyzer, ContentAnalyzerService,
    analyze_content, extract_themes, batch_analyze
)

# Create router
router = APIRouter()

# ============================================================================
# BRAND LEARNING ROUTES
# ============================================================================

class BrandLearningRequest(BaseModel):
    urls: List[str] = Field(..., description="List of URLs to learn from")
    brand_id: Optional[str] = Field(None, description="Brand identifier")
    max_concurrent: int = Field(default=5, description="Maximum concurrent requests")
    chunking_strategy: str = Field(default="semantic", description="Text chunking strategy")

class TextLearningRequest(BaseModel):
    text: str = Field(..., description="Text content to learn from")
    source_name: str = Field(default="manual", description="Source name")
    brand_id: Optional[str] = Field(None, description="Brand identifier")
    chunking_strategy: str = Field(default="semantic", description="Text chunking strategy")

class BrandSearchRequest(BaseModel):
    query: str = Field(..., description="Search query")
    n_results: int = Field(default=10, description="Number of results to return")
    filter_metadata: Optional[Dict[str, Any]] = Field(None, description="Filter metadata")

class BrandInsightsRequest(BaseModel):
    brand_id: Optional[str] = Field(None, description="Brand identifier")
    limit: int = Field(default=100, description="Maximum number of insights")

@router.post("/learn-brand/urls")
async def learn_brand_from_urls(request: BrandLearningRequest):
    """Learn brand knowledge from URLs"""
    try:
        result = await learn_from_urls(
            urls=request.urls,
            brand_id=request.brand_id
        )
        return {
            "success": True,
            "message": "Brand learning completed successfully",
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Brand learning failed: {str(e)}")

@router.post("/learn-brand/text")
async def learn_brand_from_text(request: TextLearningRequest):
    """Learn brand knowledge from text content"""
    try:
        result = learn_from_text(
            text=request.text,
            source_name=request.source_name,
            brand_id=request.brand_id
        )
        return {
            "success": True,
            "message": "Text learning completed successfully",
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Text learning failed: {str(e)}")

@router.post("/learn-brand/search")
async def search_brand_knowledge_endpoint(request: BrandSearchRequest):
    """Search brand knowledge database"""
    try:
        results = search_brand_knowledge(
            query=request.query,
            n_results=request.n_results,
            filter_metadata=request.filter_metadata
        )
        return {
            "success": True,
            "results": results,
            "count": len(results)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@router.get("/learn-brand/insights")
async def get_brand_insights(brand_id: Optional[str] = None, limit: int = 100):
    """Get brand insights and analytics"""
    try:
        service = get_brand_learner()
        insights = service.get_brand_insights(brand_id=brand_id, limit=limit)
        return {
            "success": True,
            "insights": insights
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get insights: {str(e)}")

@router.delete("/learn-brand/clear")
async def clear_brand_knowledge(brand_id: Optional[str] = None):
    """Clear brand knowledge database"""
    try:
        service = get_brand_learner()
        success = service.clear_brand_knowledge(brand_id=brand_id)
        return {
            "success": success,
            "message": "Brand knowledge cleared successfully" if success else "Failed to clear brand knowledge"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear brand knowledge: {str(e)}")

@router.post("/learn-brand/export")
async def export_brand_knowledge(brand_id: Optional[str] = None, output_file: Optional[str] = None):
    """Export brand knowledge to file"""
    try:
        service = get_brand_learner()
        result = service.export_brand_knowledge(brand_id=brand_id, output_file=output_file)
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

# ============================================================================
# CONTENT DRAFTING ROUTES
# ============================================================================

class ContentDraftRequest(BaseModel):
    content_type: str = Field(..., description="Type of content (blog, social, email, etc.)")
    topic: str = Field(..., description="Content topic")
    target_length: int = Field(default=500, description="Target word count")
    tone: str = Field(default="professional", description="Content tone")
    style: str = Field(default="informative", description="Content style")
    keywords: Optional[List[str]] = Field(None, description="Target keywords")
    brand_voice: Optional[str] = Field(None, description="Brand voice")
    additional_context: Optional[str] = Field(None, description="Additional context")

class MultipleContentRequest(BaseModel):
    requests: List[ContentDraftRequest] = Field(..., description="List of content requests")
    max_concurrent: int = Field(default=3, description="Maximum concurrent generations")

class SearchAndGenerateRequest(BaseModel):
    query: str = Field(..., description="Search query")
    content_type: str = Field(default="blog", description="Content type")
    target_length: int = Field(default=500, description="Target word count")
    tone: str = Field(default="professional", description="Content tone")
    style: str = Field(default="informative", description="Content style")

@router.post("/draft/content")
async def draft_content(request: ContentDraftRequest):
    """Generate content using the drafter service"""
    try:
        result = generate_content(
            content_type=request.content_type,
            topic=request.topic,
            target_length=request.target_length,
            tone=request.tone,
            style=request.style,
            keywords=request.keywords,
            brand_voice=request.brand_voice,
            additional_context=request.additional_context
        )
        return {
            "success": True,
            "content": result.to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Content generation failed: {str(e)}")

@router.post("/draft/multiple")
async def draft_multiple_content(request: MultipleContentRequest):
    """Generate multiple content pieces"""
    try:
        # Convert to ContentRequest objects
        content_requests = [
            ContentRequest(
                content_type=req.content_type,
                topic=req.topic,
                target_length=req.target_length,
                tone=req.tone,
                style=req.style,
                keywords=req.keywords,
                brand_voice=req.brand_voice,
                additional_context=req.additional_context
            )
            for req in request.requests
        ]
        
        results = generate_multiple_content(content_requests)
        return {
            "success": True,
            "contents": [result.to_dict() for result in results]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Multiple content generation failed: {str(e)}")

@router.post("/draft/search-generate")
async def search_and_generate_content(request: SearchAndGenerateRequest):
    """Search brand knowledge and generate content"""
    try:
        result = search_and_generate(
            query=request.query,
            content_type=request.content_type,
            target_length=request.target_length,
            tone=request.tone,
            style=request.style
        )
        return {
            "success": True,
            "content": result.to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search and generate failed: {str(e)}")

@router.get("/draft/stats")
async def get_drafter_stats():
    """Get drafter service statistics"""
    try:
        service = get_drafter_service()
        stats = service.get_generation_stats()
        return {
            "success": True,
            "stats": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")

# ============================================================================
# CONTENT ATOMIZATION ROUTES
# ============================================================================

class AtomizeRequest(BaseModel):
    content: str = Field(..., description="Content to atomize")
    source_type: str = Field(default="blog", description="Source content type")
    target_platforms: Optional[List[str]] = Field(None, description="Target platforms")
    brand_voice: Optional[str] = Field(None, description="Brand voice")
    tone: str = Field(default="professional", description="Content tone")
    style: str = Field(default="informative", description="Content style")

class AtomizeFromDrafterRequest(BaseModel):
    content_request: ContentDraftRequest = Field(..., description="Content request for drafter")
    target_platforms: Optional[List[str]] = Field(None, description="Target platforms")

@router.post("/atomize/content")
async def atomize_content_endpoint(request: AtomizeRequest):
    """Atomize content into social media posts"""
    try:
        result = atomize_content(
            content=request.content,
            source_type=request.source_type,
            target_platforms=request.target_platforms,
            brand_voice=request.brand_voice,
            tone=request.tone,
            style=request.style
        )
        return {
            "success": True,
            "result": result.to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Content atomization failed: {str(e)}")

@router.post("/atomize/from-drafter")
async def atomize_from_drafter_endpoint(request: AtomizeFromDrafterRequest):
    """Generate content with drafter and atomize it"""
    try:
        # First generate content with drafter
        content_result = generate_content(
            content_type=request.content_request.content_type,
            topic=request.content_request.topic,
            target_length=request.content_request.target_length,
            tone=request.content_request.tone,
            style=request.content_request.style,
            keywords=request.content_request.keywords,
            brand_voice=request.content_request.brand_voice,
            additional_context=request.content_request.additional_context
        )
        
        # Then atomize the generated content
        atomize_result = atomize_content(
            content=content_result.content,
            source_type=request.content_request.content_type,
            target_platforms=request.target_platforms,
            brand_voice=request.content_request.brand_voice,
            tone=request.content_request.tone,
            style=request.content_request.style
        )
        
        return {
            "success": True,
            "original_content": content_result.to_dict(),
            "atomized_result": atomize_result.to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Drafter atomization failed: {str(e)}")

@router.get("/atomize/platforms")
async def get_platforms_info(platform_name: Optional[str] = None):
    """Get information about supported platforms"""
    try:
        info = get_platform_info(platform_name=platform_name)
        return {
            "success": True,
            "platforms": info
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get platform info: {str(e)}")

@router.post("/atomize/export")
async def export_atomization_result(result_id: str, output_file: Optional[str] = None):
    """Export atomization result to file"""
    try:
        service = get_atomizer_service()
        # Note: This would need to be implemented to retrieve result by ID
        # For now, returning a placeholder
        return {
            "success": True,
            "message": "Export functionality to be implemented"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

# ============================================================================
# MARKET ANALYSIS ROUTES
# ============================================================================

class CompetitorAnalysisRequest(BaseModel):
    competitor_name: str = Field(..., description="Competitor name")
    urls: List[str] = Field(..., description="Competitor URLs to analyze")
    content_types: Optional[List[str]] = Field(None, description="Content types to analyze")
    max_concurrent: int = Field(default=3, description="Maximum concurrent requests")

class MultipleCompetitorsRequest(BaseModel):
    competitors: Dict[str, List[str]] = Field(..., description="Competitor name to URLs mapping")
    max_concurrent_per_competitor: int = Field(default=3, description="Max concurrent per competitor")

class MarketInsightsRequest(BaseModel):
    insight_types: Optional[List[str]] = Field(None, description="Types of insights to generate")
    min_confidence: float = Field(default=0.7, description="Minimum confidence score")

class CompetitorSearchRequest(BaseModel):
    query: str = Field(..., description="Search query")
    competitor_name: Optional[str] = Field(None, description="Filter by competitor")
    content_type: Optional[str] = Field(None, description="Filter by content type")
    n_results: int = Field(default=10, description="Number of results")

@router.post("/market/analyze-competitor")
async def analyze_competitor_endpoint(request: CompetitorAnalysisRequest):
    """Analyze a single competitor"""
    try:
        result = await analyze_competitor(
            competitor_name=request.competitor_name,
            urls=request.urls
        )
        return {
            "success": True,
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Competitor analysis failed: {str(e)}")

@router.post("/market/analyze-competitors")
async def analyze_multiple_competitors_endpoint(request: MultipleCompetitorsRequest):
    """Analyze multiple competitors"""
    try:
        result = await analyze_competitors(competitors=request.competitors)
        return {
            "success": True,
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Multiple competitors analysis failed: {str(e)}")

@router.post("/market/generate-insights")
async def generate_market_insights_endpoint(request: MarketInsightsRequest):
    """Generate market insights from analyzed data"""
    try:
        service = get_market_analyzer()
        insights = await service.generate_market_insights(
            insight_types=request.insight_types,
            min_confidence=request.min_confidence
        )
        return {
            "success": True,
            "insights": [insight.to_dict() for insight in insights]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Insight generation failed: {str(e)}")

@router.post("/market/search-content")
async def search_competitor_content_endpoint(request: CompetitorSearchRequest):
    """Search competitor content"""
    try:
        service = get_market_analyzer()
        results = service.search_competitor_content(
            query=request.query,
            competitor_name=request.competitor_name,
            content_type=request.content_type,
            n_results=request.n_results
        )
        return {
            "success": True,
            "results": [result.to_dict() for result in results]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Content search failed: {str(e)}")

@router.get("/market/competitor-analytics")
async def get_competitor_analytics(competitor_name: Optional[str] = None):
    """Get competitor analytics"""
    try:
        service = get_market_analyzer()
        analytics = service.get_competitor_analytics(competitor_name=competitor_name)
        return {
            "success": True,
            "analytics": analytics
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get analytics: {str(e)}")

@router.post("/market/export-analysis")
async def export_market_analysis(output_file: Optional[str] = None, include_insights: bool = True):
    """Export market analysis data"""
    try:
        service = get_market_analyzer()
        result = service.export_analysis(output_file=output_file, include_insights=include_insights)
        return {
            "success": True,
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

# ============================================================================
# AUTOMATED SCHEDULER ROUTES
# ============================================================================

class CompetitorMonitoringRequest(BaseModel):
    name: str = Field(..., description="Competitor name")
    urls: List[str] = Field(..., description="URLs to monitor")
    content_types: Optional[List[str]] = Field(None, description="Content types to monitor")
    frequency: str = Field(default="daily", description="Monitoring frequency")

class DailyMonitoringRequest(BaseModel):
    hour: int = Field(default=9, description="Hour to run monitoring")
    minute: int = Field(default=0, description="Minute to run monitoring")

class ManualMonitoringRequest(BaseModel):
    competitor_name: Optional[str] = Field(None, description="Specific competitor to monitor")

@router.post("/scheduler/add-competitor")
async def add_competitor_monitoring(request: CompetitorMonitoringRequest):
    """Add a competitor for automated monitoring"""
    try:
        success = add_competitor_for_monitoring(
            name=request.name,
            urls=request.urls,
            content_types=request.content_types,
            frequency=request.frequency
        )
        return {
            "success": success,
            "message": "Competitor added successfully" if success else "Failed to add competitor"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add competitor: {str(e)}")

@router.post("/scheduler/schedule-daily")
async def schedule_daily_monitoring_endpoint(request: DailyMonitoringRequest):
    """Schedule daily monitoring"""
    try:
        success = schedule_daily_monitoring(hour=request.hour, minute=request.minute)
        return {
            "success": success,
            "message": "Daily monitoring scheduled successfully" if success else "Failed to schedule monitoring"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to schedule monitoring: {str(e)}")

@router.post("/scheduler/run-manual")
async def run_manual_monitoring_endpoint(request: ManualMonitoringRequest):
    """Run manual monitoring"""
    try:
        result = run_manual_monitoring(competitor_name=request.competitor_name)
        return {
            "success": True,
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Manual monitoring failed: {str(e)}")

@router.get("/scheduler/status")
async def get_scheduler_status():
    """Get scheduler status and job information"""
    try:
        service = get_automated_scheduler()
        status = service.get_job_status()
        return {
            "success": True,
            "status": status
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")

@router.get("/scheduler/history")
async def get_monitoring_history(limit: int = 50):
    """Get monitoring job history"""
    try:
        service = get_automated_scheduler()
        history = service.get_monitoring_history(limit=limit)
        return {
            "success": True,
            "history": [job.to_dict() for job in history]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get history: {str(e)}")

@router.post("/scheduler/export")
async def export_monitoring_data(output_file: Optional[str] = None):
    """Export monitoring data"""
    try:
        service = get_automated_scheduler()
        result = service.export_monitoring_data(output_file=output_file)
        return {
            "success": True,
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

@router.delete("/scheduler/remove-competitor")
async def remove_competitor_monitoring(competitor_name: str):
    """Remove a competitor from monitoring"""
    try:
        service = get_automated_scheduler()
        success = service.remove_competitor(competitor_name)
        return {
            "success": success,
            "message": "Competitor removed successfully" if success else "Failed to remove competitor"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to remove competitor: {str(e)}")

# ============================================================================
# CONTENT ANALYSIS ROUTES (from existing main.py)
# ============================================================================

class ContentAnalysisRequest(BaseModel):
    content: str = Field(..., description="Content to analyze")
    analysis_type: str = Field(default="comprehensive", description="Type of analysis")
    target_summary_length: int = Field(default=150, description="Target summary length in words")
    include_metadata: bool = Field(default=True, description="Include additional metadata")

class BatchAnalysisRequest(BaseModel):
    content_list: List[str] = Field(..., description="List of content to analyze")
    analysis_type: str = Field(default="comprehensive", description="Type of analysis")
    target_summary_length: int = Field(default=150, description="Target summary length in words")

class ThemeAnalysisRequest(BaseModel):
    content: str = Field(..., description="Content to analyze for themes")

@router.post("/analyze/content")
async def analyze_content_endpoint(request: ContentAnalysisRequest):
    """Analyze content for summarization and theme identification"""
    try:
        from ..services.content_analyzer import ContentSummary
        summary = analyze_content(
            content=request.content,
            analysis_type=request.analysis_type,
            target_summary_length=request.target_summary_length
        )
        
        return {
            "success": True,
            "summary": {
                "id": summary.id,
                "summary": summary.summary,
                "key_themes": summary.key_themes,
                "sentiment": summary.sentiment,
                "tone": summary.tone,
                "word_count": summary.word_count,
                "summary_length": summary.summary_length,
                "processing_time": summary.processing_time,
                "metadata": summary.metadata
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Content analysis failed: {str(e)}")

@router.post("/analyze/themes")
async def extract_themes_endpoint(request: ThemeAnalysisRequest):
    """Extract themes from content"""
    try:
        from ..services.content_analyzer import ThemeAnalysis
        theme_analysis = extract_themes(request.content)
        
        return {
            "success": True,
            "themes": {
                "themes": theme_analysis.themes,
                "primary_theme": theme_analysis.primary_theme,
                "theme_confidence": theme_analysis.theme_confidence,
                "related_concepts": theme_analysis.related_concepts,
                "content_categories": theme_analysis.content_categories
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Theme extraction failed: {str(e)}")

@router.post("/analyze/batch")
async def batch_analyze_endpoint(request: BatchAnalysisRequest):
    """Analyze multiple content pieces in batch"""
    try:
        summaries = batch_analyze(
            content_list=request.content_list,
            analysis_type=request.analysis_type
        )
        
        # Convert summaries to response format
        results = []
        success_count = 0
        failed_count = 0
        total_processing_time = 0
        
        for summary in summaries:
            if "error" not in summary.metadata:
                results.append({
                    "id": summary.id,
                    "summary": summary.summary,
                    "key_themes": summary.key_themes,
                    "sentiment": summary.sentiment,
                    "tone": summary.tone,
                    "word_count": summary.word_count,
                    "summary_length": summary.summary_length,
                    "processing_time": summary.processing_time,
                    "metadata": summary.metadata
                })
                success_count += 1
            else:
                failed_count += 1
            
            total_processing_time += summary.processing_time
        
        return {
            "success": True,
            "results": results,
            "total_processing_time": total_processing_time,
            "success_count": success_count,
            "failed_count": failed_count
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch analysis failed: {str(e)}")

# ============================================================================
# HEALTH AND UTILITY ROUTES
# ============================================================================

@router.get("/health")
async def health_check():
    """Check the health status of all services"""
    try:
        services_status = {}
        
        # Check brand learner
        try:
            brand_learner = get_brand_learner()
            services_status["brand_learner"] = "initialized"
        except:
            services_status["brand_learner"] = "not_initialized"
        
        # Check drafter
        try:
            drafter = get_drafter_service()
            services_status["drafter"] = "initialized"
        except:
            services_status["drafter"] = "not_initialized"
        
        # Check atomizer
        try:
            atomizer = get_atomizer_service()
            services_status["atomizer"] = "initialized"
        except:
            services_status["atomizer"] = "not_initialized"
        
        # Check market analyzer
        try:
            market_analyzer = get_market_analyzer()
            services_status["market_analyzer"] = "initialized"
        except:
            services_status["market_analyzer"] = "not_initialized"
        
        # Check scheduler
        try:
            scheduler = get_automated_scheduler()
            services_status["scheduler"] = "initialized"
        except:
            services_status["scheduler"] = "not_initialized"
        
        # Check content analyzer
        try:
            content_analyzer = get_content_analyzer()
            services_status["content_analyzer"] = "initialized"
        except:
            services_status["content_analyzer"] = "not_initialized"
        
        return {
            "status": "healthy",
            "services": services_status,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@router.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Content Catalyst AI API",
        "version": "1.0.0",
        "services": {
            "brand_learning": "/learn-brand/*",
            "content_drafting": "/draft/*",
            "content_atomization": "/atomize/*",
            "market_analysis": "/market/*",
            "automated_scheduling": "/scheduler/*",
            "content_analysis": "/analyze/*"
        },
        "documentation": "/docs"
    }
