"""
Content Catalyst AI Services
Provides various AI-powered services for content analysis and generation
"""

from .brand_learner import (
    BrandLearningService,
    BrandKnowledge,
    get_brand_learner,
    learn_from_urls,
    learn_from_text,
    search_brand_knowledge
)

from .market_analyzer import (
    MarketAnalyzer,
    get_market_analyzer,
    analyze_competitor,
    analyze_competitors,
    generate_insights
)

from .content_analyzer import (
    ContentAnalyzerService,
    ContentSummary,
    ThemeAnalysis,
    get_content_analyzer,
    initialize_content_analyzer,
    analyze_content,
    extract_themes,
    batch_analyze
)

from .scheduler import (
    AutomatedScheduler,
    CompetitorConfig,
    MonitoringJob,
    get_automated_scheduler,
    initialize_scheduler,
    shutdown_scheduler,
    add_competitor_for_monitoring,
    schedule_daily_monitoring,
    run_manual_monitoring
)

from .drafter import (
    DrafterService,
    ContentRequest,
    RAGContext,
    GeneratedContent,
    get_drafter_service,
    initialize_drafter,
    generate_content,
    search_and_generate,
    generate_multiple_content
)

from .atomizer import (
    ContentAtomizer,
    SocialPlatform,
    ContentChunk,
    SocialPost,
    AtomizationResult,
    get_atomizer_service,
    initialize_atomizer,
    atomize_content,
    atomize_from_drafter,
    get_platform_info
)

# Service initialization functions
def initialize_all_services():
    """Initialize all AI services"""
    from rich.console import Console
    console = Console()
    
    console.print("🔄 Initializing Content Catalyst AI Services...")
    
    # Initialize content analyzer
    try:
        from .content_analyzer import initialize_content_analyzer
        if initialize_content_analyzer():
            console.print("✅ Content Analyzer Service initialized")
        else:
            console.print("❌ Content Analyzer Service initialization failed")
    except Exception as e:
        console.print(f"❌ Content Analyzer Service error: {e}")
    
    # Initialize brand learner
    try:
        brand_learner = get_brand_learner()
        if brand_learner.initialize_database():
            console.print("✅ Brand Learning Service initialized")
        else:
            console.print("❌ Brand Learning Service initialization failed")
    except Exception as e:
        console.print(f"❌ Brand Learning Service error: {e}")
    
    # Initialize market analyzer
    try:
        market_analyzer = get_market_analyzer()
        console.print("✅ Market Analyzer Service initialized")
    except Exception as e:
        console.print(f"❌ Market Analyzer Service error: {e}")
    
    # Initialize automated scheduler
    try:
        if initialize_scheduler():
            console.print("✅ Automated Scheduler Service initialized")
        else:
            console.print("❌ Automated Scheduler Service initialization failed")
    except Exception as e:
        console.print(f"❌ Automated Scheduler Service error: {e}")
    
    # Initialize drafter service
    try:
        if initialize_drafter():
            console.print("✅ Drafter Service initialized")
        else:
            console.print("❌ Drafter Service initialization failed")
    except Exception as e:
        console.print(f"❌ Drafter Service error: {e}")
    
    # Initialize atomizer service
    try:
        if initialize_atomizer():
            console.print("✅ Content Atomizer Service initialized")
        else:
            console.print("❌ Content Atomizer Service initialization failed")
    except Exception as e:
        console.print(f"❌ Content Atomizer Service error: {e}")
    
    console.print("🎉 Service initialization completed!")

__all__ = [
    # Brand Learning
    "BrandLearningService",
    "BrandKnowledge", 
    "get_brand_learner",
    "learn_from_urls",
    "learn_from_text",
    "search_brand_knowledge",
    
    # Market Analysis
    "MarketAnalyzer",
    "get_market_analyzer",
    "analyze_competitor",
    "analyze_competitors",
    "generate_insights",
    
    # Content Analysis
    "ContentAnalyzerService",
    "ContentSummary",
    "ThemeAnalysis",
    "get_content_analyzer",
    "initialize_content_analyzer",
    "analyze_content",
    "extract_themes",
    "batch_analyze",
    
    # Automated Scheduler
    "AutomatedScheduler",
    "CompetitorConfig",
    "MonitoringJob",
    "get_automated_scheduler",
    "initialize_scheduler",
    "shutdown_scheduler",
    "add_competitor_for_monitoring",
    "schedule_daily_monitoring",
    "run_manual_monitoring",
    
    # Drafter Service
    "DrafterService",
    "ContentRequest",
    "RAGContext",
    "GeneratedContent",
    "get_drafter_service",
    "initialize_drafter",
    "generate_content",
    "search_and_generate",
    "generate_multiple_content",
    
    # Content Atomizer Service
    "ContentAtomizer",
    "SocialPlatform",
    "ContentChunk",
    "SocialPost",
    "AtomizationResult",
    "get_atomizer_service",
    "initialize_atomizer",
    "atomize_content",
    "atomize_from_drafter",
    "get_platform_info",
    
    # Service Management
    "initialize_all_services"
]
