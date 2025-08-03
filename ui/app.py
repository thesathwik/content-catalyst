"""
Content Catalyst AI - Streamlit Dashboard
Main application with navigation and integration to FastAPI backend
"""

import streamlit as st
import requests
import json
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, List, Any, Optional
import time

# Configuration
API_BASE_URL = "http://127.0.0.1:8000/api/v1"

# Page configuration
st.set_page_config(
    page_title="Content Catalyst AI",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .status-indicator {
        display: inline-block;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        margin-right: 8px;
    }
    .status-healthy { background-color: #28a745; }
    .status-warning { background-color: #ffc107; }
    .status-error { background-color: #dc3545; }
    .sidebar .sidebar-content {
        background-color: #f8f9fa;
    }
</style>
""", unsafe_allow_html=True)

class APIClient:
    """Client for interacting with the Content Catalyst AI API"""
    
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.mount('http://', requests.adapters.HTTPAdapter(max_retries=3))
    
    def health_check(self) -> Dict[str, Any]:
        """Check API health status"""
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                return {"status": "error", "message": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def get_market_analytics(self) -> Dict[str, Any]:
        """Get market analytics data"""
        try:
            response = self.session.get(f"{self.base_url}/market/competitor-analytics", timeout=30)
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_scheduler_status(self) -> Dict[str, Any]:
        """Get scheduler status"""
        try:
            response = self.session.get(f"{self.base_url}/scheduler/status", timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def analyze_competitor(self, competitor_name: str, urls: List[str]) -> Dict[str, Any]:
        """Analyze a competitor"""
        try:
            payload = {
                "competitor_name": competitor_name,
                "urls": urls,
                "content_types": ["blog", "product", "company"],
                "max_concurrent": 3
            }
            response = self.session.post(f"{self.base_url}/market/analyze-competitor", 
                                       json=payload, timeout=60)
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def generate_market_insights(self, insight_types: List[str] = None) -> Dict[str, Any]:
        """Generate market insights"""
        try:
            payload = {
                "insight_types": insight_types or ["trend", "opportunity", "threat"],
                "min_confidence": 0.7
            }
            response = self.session.post(f"{self.base_url}/market/generate-insights", 
                                       json=payload, timeout=60)
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def generate_content(self, content_type: str, topic: str, target_length: int = 500,
                        tone: str = "professional", style: str = "informative",
                        keywords: List[str] = None, brand_voice: str = None,
                        additional_context: str = None) -> Dict[str, Any]:
        """Generate content using the drafter service"""
        try:
            payload = {
                "content_type": content_type,
                "topic": topic,
                "target_length": target_length,
                "tone": tone,
                "style": style,
                "keywords": keywords or [],
                "brand_voice": brand_voice,
                "additional_context": additional_context
            }
            response = self.session.post(f"{self.base_url}/draft/content", 
                                       json=payload, timeout=120)
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def atomize_content(self, content: str, source_type: str = "blog",
                       target_platforms: List[str] = None, brand_voice: str = None,
                       tone: str = "professional", style: str = "informative") -> Dict[str, Any]:
        """Atomize content into social media posts"""
        try:
            payload = {
                "content": content,
                "source_type": source_type,
                "target_platforms": target_platforms or ["twitter", "linkedin"],
                "brand_voice": brand_voice,
                "tone": tone,
                "style": style
            }
            response = self.session.post(f"{self.base_url}/atomize/content", 
                                       json=payload, timeout=120)
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def atomize_from_drafter(self, content_request: Dict[str, Any],
                           target_platforms: List[str] = None) -> Dict[str, Any]:
        """Generate content and atomize it in one step"""
        try:
            payload = {
                "content_request": content_request,
                "target_platforms": target_platforms or ["twitter", "linkedin"]
            }
            response = self.session.post(f"{self.base_url}/atomize/from-drafter", 
                                       json=payload, timeout=180)
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_platforms_info(self) -> Dict[str, Any]:
        """Get information about supported platforms"""
        try:
            response = self.session.get(f"{self.base_url}/atomize/platforms", timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

def main():
    """Main application"""
    
    # Initialize API client
    api_client = APIClient(API_BASE_URL)
    
    # Sidebar navigation
    st.sidebar.title("🚀 Content Catalyst AI")
    
    # Health status in sidebar
    with st.sidebar:
        st.subheader("System Status")
        health_data = api_client.health_check()
        
        if health_data.get("status") == "healthy":
            st.success("✅ API Healthy")
            services = health_data.get("services", {})
            for service, status in services.items():
                status_class = "status-healthy" if status == "initialized" else "status-warning"
                st.markdown(f'<span class="status-indicator {status_class}"></span>{service.replace("_", " ").title()}', 
                           unsafe_allow_html=True)
        else:
            st.error("❌ API Unavailable")
            st.info("Make sure the API server is running: `python start_api.py`")
    
    # Main navigation
    page = st.sidebar.selectbox(
        "Navigation",
        ["Dashboard", "Market Signals", "Content Studio", "Brand Learning", "Analytics"]
    )
    
    # Page routing
    if page == "Dashboard":
        show_dashboard(api_client)
    elif page == "Market Signals":
        show_market_signals(api_client)
    elif page == "Content Studio":
        show_content_studio(api_client)
    elif page == "Brand Learning":
        show_brand_learning(api_client)
    elif page == "Analytics":
        show_analytics(api_client)

def show_dashboard(api_client: APIClient):
    """Show main dashboard"""
    
    st.markdown('<h1 class="main-header">Content Catalyst AI Dashboard</h1>', unsafe_allow_html=True)
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="API Status",
            value="Healthy" if api_client.health_check().get("status") == "healthy" else "Unavailable",
            delta="✅" if api_client.health_check().get("status") == "healthy" else "❌"
        )
    
    with col2:
        st.metric(
            label="Services Running",
            value=len([s for s in api_client.health_check().get("services", {}).values() if s == "initialized"]),
            delta="6/6"
        )
    
    with col3:
        st.metric(
            label="Last Updated",
            value=datetime.now().strftime("%H:%M:%S"),
            delta="Live"
        )
    
    with col4:
        st.metric(
            label="System Uptime",
            value="Running",
            delta="🟢"
        )
    
    # Quick actions
    st.subheader("🚀 Quick Actions")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📊 Generate Market Insights", use_container_width=True):
            with st.spinner("Generating insights..."):
                insights = api_client.generate_market_insights()
                if insights.get("success"):
                    st.success("Insights generated successfully!")
                else:
                    st.error(f"Failed to generate insights: {insights.get('error')}")
    
    with col2:
        if st.button("🔍 Analyze Competitor", use_container_width=True):
            st.info("Use the Market Signals page for detailed competitor analysis")
    
    with col3:
        if st.button("📈 View Analytics", use_container_width=True):
            st.info("Navigate to the Analytics page for detailed metrics")
    
    # Recent activity
    st.subheader("📋 Recent Activity")
    
    # Placeholder for recent activity
    activity_data = [
        {"time": "2 minutes ago", "action": "Market insights generated", "status": "✅"},
        {"time": "5 minutes ago", "action": "Competitor analysis completed", "status": "✅"},
        {"time": "10 minutes ago", "action": "Content atomization finished", "status": "✅"},
        {"time": "15 minutes ago", "action": "Brand learning updated", "status": "✅"},
    ]
    
    for activity in activity_data:
        st.markdown(f"**{activity['time']}** - {activity['action']} {activity['status']}")

def show_market_signals(api_client: APIClient):
    """Show market signals page"""
    
    st.markdown('<h1 class="main-header">📊 Market Signals Dashboard</h1>', unsafe_allow_html=True)
    
    # Tabs for different market analysis features
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Market Overview", "🔍 Competitor Analysis", "💡 Market Insights", "⚙️ Monitoring Setup"])
    
    with tab1:
        show_market_overview(api_client)
    
    with tab2:
        show_competitor_analysis(api_client)
    
    with tab3:
        show_market_insights(api_client)
    
    with tab4:
        show_monitoring_setup(api_client)

def show_market_overview(api_client: APIClient):
    """Show market overview"""
    
    st.subheader("📈 Market Overview")
    
    # Get market analytics
    with st.spinner("Loading market analytics..."):
        analytics = api_client.get_market_analytics()
    
    if analytics.get("success"):
        data = analytics.get("analytics", {})
        
        # Key metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                label="Competitors Tracked",
                value=data.get("total_competitors", 0),
                delta="+2 this week"
            )
        
        with col2:
            st.metric(
                label="Content Analyzed",
                value=data.get("total_content", 0),
                delta="+15 today"
            )
        
        with col3:
            st.metric(
                label="Insights Generated",
                value=data.get("total_insights", 0),
                delta="+5 this week"
            )
        
        with col4:
            st.metric(
                label="Market Trends",
                value=data.get("trends_identified", 0),
                delta="+3 new"
            )
        
        # Market trends chart
        st.subheader("📊 Market Trends")
        
        # Sample trend data
        trend_data = {
            "Trend": ["AI in Marketing", "Video Content", "Personalization", "Voice Search", "Sustainability"],
            "Growth": [85, 72, 68, 45, 38],
            "Impact": ["High", "High", "Medium", "Medium", "Low"]
        }
        
        df_trends = pd.DataFrame(trend_data)
        
        fig = px.bar(df_trends, x="Trend", y="Growth", color="Impact",
                    title="Market Trend Growth Rates",
                    color_discrete_map={"High": "#28a745", "Medium": "#ffc107", "Low": "#dc3545"})
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Competitor activity timeline
        st.subheader("📅 Recent Competitor Activity")
        
        # Sample timeline data
        timeline_data = {
            "Competitor": ["TechCorp", "InnovateInc", "FutureTech", "TechCorp", "InnovateInc"],
            "Action": ["Blog Post", "Product Launch", "Case Study", "Social Campaign", "Webinar"],
            "Date": ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"],
            "Impact": ["Medium", "High", "Low", "Medium", "High"]
        }
        
        df_timeline = pd.DataFrame(timeline_data)
        st.dataframe(df_timeline, use_container_width=True)
        
    else:
        st.error(f"Failed to load market analytics: {analytics.get('error')}")

def show_competitor_analysis(api_client: APIClient):
    """Show competitor analysis"""
    
    st.subheader("🔍 Competitor Analysis")
    
    # Competitor analysis form
    with st.form("competitor_analysis"):
        st.write("Analyze a competitor's content and strategy")
        
        competitor_name = st.text_input("Competitor Name", placeholder="e.g., TechCorp")
        
        urls_input = st.text_area(
            "Competitor URLs (one per line)",
            placeholder="https://techcorp.com/blog\nhttps://techcorp.com/about\nhttps://techcorp.com/products",
            height=100
        )
        
        content_types = st.multiselect(
            "Content Types to Analyze",
            ["blog", "product", "company", "social", "case_studies"],
            default=["blog", "product"]
        )
        
        submitted = st.form_submit_button("🚀 Analyze Competitor")
        
        if submitted and competitor_name and urls_input:
            urls = [url.strip() for url in urls_input.split('\n') if url.strip()]
            
            with st.spinner(f"Analyzing {competitor_name}..."):
                result = api_client.analyze_competitor(competitor_name, urls)
                
                if result.get("success"):
                    st.success(f"✅ Analysis completed for {competitor_name}")
                    
                    # Display results
                    data = result.get("result", {})
                    
                    # Summary metrics
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.metric("Content Analyzed", data.get("total_content", 0))
                    
                    with col2:
                        st.metric("Word Count", data.get("total_words", 0))
                    
                    with col3:
                        st.metric("Processing Time", f"{data.get('processing_time', 0):.1f}s")
                    
                    # Content breakdown
                    if "content_breakdown" in data:
                        st.subheader("📊 Content Breakdown")
                        breakdown = data["content_breakdown"]
                        
                        fig = px.pie(
                            values=list(breakdown.values()),
                            names=list(breakdown.keys()),
                            title="Content Type Distribution"
                        )
                        st.plotly_chart(fig, use_container_width=True)
                    
                    # Key themes
                    if "key_themes" in data:
                        st.subheader("🎯 Key Themes Identified")
                        themes = data["key_themes"]
                        
                        for i, theme in enumerate(themes[:10], 1):
                            st.markdown(f"{i}. **{theme}**")
                    
                else:
                    st.error(f"❌ Analysis failed: {result.get('error')}")
    
    # Quick competitor analysis
    st.subheader("⚡ Quick Analysis")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🔍 Analyze TechCorp", use_container_width=True):
            st.info("This would trigger a quick analysis of TechCorp's recent content")
    
    with col2:
        if st.button("🔍 Analyze InnovateInc", use_container_width=True):
            st.info("This would trigger a quick analysis of InnovateInc's recent content")

def show_market_insights(api_client: APIClient):
    """Show market insights"""
    
    st.subheader("💡 Market Insights")
    
    # Generate insights button
    if st.button("🚀 Generate New Insights", type="primary"):
        with st.spinner("Generating market insights..."):
            insights = api_client.generate_market_insights()
            
            if insights.get("success"):
                st.success("✅ Insights generated successfully!")
                
                # Display insights
                insights_data = insights.get("insights", [])
                
                for i, insight in enumerate(insights_data, 1):
                    with st.expander(f"💡 Insight {i}: {insight.get('title', 'Untitled')}"):
                        st.write(f"**Type:** {insight.get('insight_type', 'Unknown')}")
                        st.write(f"**Confidence:** {insight.get('confidence_score', 0):.2f}")
                        st.write(f"**Description:** {insight.get('description', 'No description')}")
                        
                        if insight.get('source_competitors'):
                            st.write(f"**Sources:** {', '.join(insight['source_competitors'])}")
                        
                        if insight.get('tags'):
                            st.write(f"**Tags:** {', '.join(insight['tags'])}")
            else:
                st.error(f"❌ Failed to generate insights: {insights.get('error')}")
    
    # Sample insights display
    st.subheader("📋 Recent Insights")
    
    sample_insights = [
        {
            "title": "AI-Powered Personalization Trend",
            "type": "trend",
            "confidence": 0.92,
            "description": "Competitors are increasingly adopting AI for personalized content delivery",
            "impact": "High",
            "date": "2024-01-01"
        },
        {
            "title": "Video Content Opportunity",
            "type": "opportunity",
            "confidence": 0.85,
            "description": "Market gap identified in educational video content",
            "impact": "Medium",
            "date": "2024-01-02"
        },
        {
            "title": "Voice Search Threat",
            "type": "threat",
            "confidence": 0.78,
            "description": "Competitors are optimizing for voice search ahead of us",
            "impact": "High",
            "date": "2024-01-03"
        }
    ]
    
    for insight in sample_insights:
        with st.expander(f"💡 {insight['title']} ({insight['type'].title()})"):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.write(f"**Description:** {insight['description']}")
                st.write(f"**Date:** {insight['date']}")
            
            with col2:
                st.metric("Confidence", f"{insight['confidence']:.2f}")
                st.metric("Impact", insight['impact'])

def show_monitoring_setup(api_client: APIClient):
    """Show monitoring setup"""
    
    st.subheader("⚙️ Monitoring Setup")
    
    # Get scheduler status
    scheduler_status = api_client.get_scheduler_status()
    
    if scheduler_status.get("success"):
        status_data = scheduler_status.get("status", {})
        
        # Current monitoring status
        st.subheader("📊 Current Monitoring Status")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Active Jobs",
                status_data.get("active_jobs", 0),
                delta="Running"
            )
        
        with col2:
            st.metric(
                "Competitors Monitored",
                status_data.get("competitors_monitored", 0),
                delta="+2 this week"
            )
        
        with col3:
            st.metric(
                "Last Run",
                status_data.get("last_run", "Never"),
                delta="2 hours ago"
            )
        
        # Add new competitor monitoring
        st.subheader("➕ Add Competitor Monitoring")
        
        with st.form("add_monitoring"):
            name = st.text_input("Competitor Name")
            urls = st.text_area("URLs to Monitor (one per line)")
            frequency = st.selectbox("Monitoring Frequency", ["daily", "weekly", "monthly"])
            
            if st.form_submit_button("Add Monitoring"):
                st.success(f"✅ Added monitoring for {name}")
    
    else:
        st.error(f"Failed to get scheduler status: {scheduler_status.get('error')}")

def show_content_studio(api_client: APIClient):
    """Show content studio page"""
    st.markdown('<h1 class="main-header">✍️ Content Studio</h1>', unsafe_allow_html=True)
    
    # Tabs for different content creation features
    tab1, tab2, tab3, tab4 = st.tabs(["✍️ Draft Editor", "🔪 Content Atomizer", "📝 Multiple Content", "📊 Content Analytics"])
    
    with tab1:
        show_draft_editor(api_client)
    
    with tab2:
        show_content_atomizer(api_client)
    
    with tab3:
        show_multiple_content(api_client)
    
    with tab4:
        show_content_analytics(api_client)

def show_brand_learning(api_client: APIClient):
    """Show brand learning page"""
    st.markdown('<h1 class="main-header">🧠 Brand Learning</h1>', unsafe_allow_html=True)
    st.info("Brand Learning page - Coming soon!")

def show_analytics(api_client: APIClient):
    """Show analytics page"""
    st.markdown('<h1 class="main-header">📈 Analytics</h1>', unsafe_allow_html=True)
    st.info("Analytics page - Coming soon!")

def show_draft_editor(api_client: APIClient):
    """Show draft editor with human-in-the-loop workflow"""
    st.subheader("✍️ AI-Powered Content Drafting with Human-in-the-Loop")
    
    # Initialize session state for workflow management
    if 'draft_workflow' not in st.session_state:
        st.session_state.draft_workflow = {
            'current_draft': None,
            'draft_history': [],
            'current_step': 'create',
            'reviewers': [],
            'comments': [],
            'approval_status': 'pending'
        }
    
    # Workflow navigation
    st.markdown("### 🔄 Workflow Status")
    workflow_steps = ['create', 'review', 'edit', 'approve', 'finalize']
    current_step_idx = workflow_steps.index(st.session_state.draft_workflow['current_step'])
    
    # Create workflow progress bar
    cols = st.columns(len(workflow_steps))
    for i, step in enumerate(workflow_steps):
        with cols[i]:
            if i < current_step_idx:
                st.markdown(f"✅ **{step.title()}**")
            elif i == current_step_idx:
                st.markdown(f"🔄 **{step.title()}**")
            else:
                st.markdown(f"⏳ {step.title()}")
    
    # Step 1: Content Creation
    if st.session_state.draft_workflow['current_step'] == 'create':
        show_content_creation_step(api_client)
    
    # Step 2: Draft Review
    elif st.session_state.draft_workflow['current_step'] == 'review':
        show_draft_review_step(api_client)
    
    # Step 3: Content Editing
    elif st.session_state.draft_workflow['current_step'] == 'edit':
        show_content_editing_step(api_client)
    
    # Step 4: Approval
    elif st.session_state.draft_workflow['current_step'] == 'approve':
        show_approval_step(api_client)
    
    # Step 5: Finalize
    elif st.session_state.draft_workflow['current_step'] == 'finalize':
        show_finalize_step(api_client)

def show_content_creation_step(api_client: APIClient):
    """Show content creation step"""
    st.markdown("### 📝 Step 1: Create Initial Draft")
    
    # Content creation form
    with st.form("content_drafting"):
        col1, col2 = st.columns(2)
        
        with col1:
            content_type = st.selectbox(
                "Content Type",
                ["blog", "social", "email", "product", "case_study", "whitepaper", "newsletter"],
                help="Select the type of content you want to create"
            )
            
            topic = st.text_input(
                "Topic/Title",
                placeholder="e.g., The Future of AI in Content Marketing",
                help="Enter the main topic or title for your content"
            )
            
            target_length = st.slider(
                "Target Word Count",
                min_value=100,
                max_value=2000,
                value=500,
                step=50,
                help="Set the target length for your content"
            )
            
            tone = st.selectbox(
                "Tone",
                ["professional", "casual", "friendly", "authoritative", "conversational", "formal"],
                help="Choose the tone that best fits your audience"
            )
        
        with col2:
            style = st.selectbox(
                "Style",
                ["informative", "persuasive", "educational", "entertaining", "analytical", "storytelling"],
                help="Select the writing style for your content"
            )
            
            keywords = st.text_input(
                "Keywords (comma-separated)",
                placeholder="AI, content marketing, automation",
                help="Enter relevant keywords to include in your content"
            )
            
            brand_voice = st.text_area(
                "Brand Voice (optional)",
                placeholder="Describe your brand's voice and personality...",
                height=80,
                help="Describe your brand's unique voice and personality"
            )
            
            additional_context = st.text_area(
                "Additional Context (optional)",
                placeholder="Any additional context, target audience, or specific requirements...",
                height=80,
                help="Provide additional context for better content generation"
            )
        
        submitted = st.form_submit_button("🚀 Generate Initial Draft", type="primary")
        
        if submitted and topic:
            # Process keywords
            keyword_list = [k.strip() for k in keywords.split(',')] if keywords else []
            
            with st.spinner("🤖 AI is crafting your initial draft..."):
                result = api_client.generate_content(
                    content_type=content_type,
                    topic=topic,
                    target_length=target_length,
                    tone=tone,
                    style=style,
                    keywords=keyword_list,
                    brand_voice=brand_voice if brand_voice else None,
                    additional_context=additional_context if additional_context else None
                )
                
                if result.get("success"):
                    content_data = result.get("content", {})
                    
                    # Create draft object
                    draft = {
                        'id': f"draft_{int(time.time())}",
                        'version': 1,
                        'content': content_data.get("content", ""),
                        'metadata': {
                            'content_type': content_type,
                            'topic': topic,
                            'target_length': target_length,
                            'tone': tone,
                            'style': style,
                            'keywords': keyword_list,
                            'brand_voice': brand_voice,
                            'additional_context': additional_context,
                            'word_count': content_data.get("word_count", 0),
                            'generation_time': content_data.get("generation_time", 0),
                            'created_at': datetime.now().isoformat(),
                            'created_by': 'AI Assistant'
                        },
                        'status': 'draft',
                        'reviewers': [],
                        'comments': [],
                        'approval_status': 'pending'
                    }
                    
                    # Store in session state
                    st.session_state.draft_workflow['current_draft'] = draft
                    st.session_state.draft_workflow['draft_history'].append(draft.copy())
                    st.session_state.draft_workflow['current_step'] = 'review'
                    
                    st.success("✅ Initial draft created successfully!")
                    st.rerun()
                
                else:
                    st.error(f"❌ Content generation failed: {result.get('error')}")
    
    # Quick content templates
    st.subheader("⚡ Quick Templates")
    
    templates = [
        {
            "name": "Blog Post",
            "type": "blog",
            "topic": "The Impact of AI on Digital Marketing",
            "length": 800,
            "tone": "professional",
            "style": "informative"
        },
        {
            "name": "Social Media Post",
            "type": "social",
            "topic": "5 Tips for Better Content Marketing",
            "length": 200,
            "tone": "casual",
            "style": "entertaining"
        },
        {
            "name": "Email Newsletter",
            "type": "email",
            "topic": "Weekly Industry Insights",
            "length": 400,
            "tone": "friendly",
            "style": "conversational"
        }
    ]
    
    cols = st.columns(3)
    for i, template in enumerate(templates):
        with cols[i]:
            if st.button(f"📝 {template['name']}", use_container_width=True):
                st.info(f"Template: {template['topic']}")

def show_draft_review_step(api_client: APIClient):
    """Show draft review step"""
    st.markdown("### 👀 Step 2: Review Initial Draft")
    
    draft = st.session_state.draft_workflow['current_draft']
    if not draft:
        st.error("No draft available for review")
        st.session_state.draft_workflow['current_step'] = 'create'
        st.rerun()
    
    # Display draft information
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Word Count", draft['metadata']['word_count'])
    
    with col2:
        st.metric("Generation Time", f"{draft['metadata']['generation_time']:.1f}s")
    
    with col3:
        st.metric("Content Type", draft['metadata']['content_type'].title())
    
    with col4:
        st.metric("Version", f"v{draft['version']}")
    
    # Display the draft content
    st.subheader("📄 Draft Content")
    st.text_area(
        "Generated Content:",
        value=draft['content'],
        height=300,
        disabled=True,
        help="This is the AI-generated content for review"
    )
    
    # Review and feedback section
    st.subheader("💬 Review & Feedback")
    
    # Add reviewer
    col1, col2 = st.columns([2, 1])
    with col1:
        reviewer_name = st.text_input("Reviewer Name", placeholder="Enter your name")
    with col2:
        if st.button("➕ Add Reviewer", use_container_width=True):
            if reviewer_name and reviewer_name not in draft['reviewers']:
                draft['reviewers'].append(reviewer_name)
                st.success(f"Added reviewer: {reviewer_name}")
                st.rerun()
    
    # Display current reviewers
    if draft['reviewers']:
        st.write("**Current Reviewers:**", ", ".join(draft['reviewers']))
    
    # Add comments
    with st.form("add_comment"):
        comment_text = st.text_area(
            "Add Comment/Feedback",
            placeholder="Provide feedback, suggestions, or comments about this draft...",
            height=100
        )
        
        comment_type = st.selectbox(
            "Comment Type",
            ["general", "suggestion", "correction", "praise", "concern"]
        )
        
        col1, col2 = st.columns(2)
        with col1:
            submit_comment = st.form_submit_button("💬 Add Comment", use_container_width=True)
        with col2:
            if st.form_submit_button("✅ Approve Draft", use_container_width=True):
                draft['approval_status'] = 'approved'
                st.session_state.draft_workflow['current_step'] = 'edit'
                st.success("Draft approved! Moving to editing step.")
                st.rerun()
        
        if submit_comment and comment_text:
            comment = {
                'id': f"comment_{int(time.time())}",
                'text': comment_text,
                'type': comment_type,
                'reviewer': reviewer_name or 'Anonymous',
                'timestamp': datetime.now().isoformat()
            }
            draft['comments'].append(comment)
            st.success("Comment added successfully!")
            st.rerun()
    
    # Display existing comments
    if draft['comments']:
        st.subheader("📋 Comments & Feedback")
        for comment in draft['comments']:
            with st.expander(f"💬 {comment['reviewer']} - {comment['type'].title()} ({comment['timestamp'][:19]})"):
                st.write(comment['text'])
    
    # Navigation buttons
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("⬅️ Back to Creation", use_container_width=True):
            st.session_state.draft_workflow['current_step'] = 'create'
            st.rerun()
    
    with col2:
        if st.button("🔄 Regenerate Draft", use_container_width=True):
            st.session_state.draft_workflow['current_step'] = 'create'
            st.rerun()
    
    with col3:
        if st.button("✏️ Proceed to Edit", use_container_width=True):
            st.session_state.draft_workflow['current_step'] = 'edit'
            st.rerun()

def show_content_editing_step(api_client: APIClient):
    """Show content editing step"""
    st.markdown("### ✏️ Step 3: Edit & Refine Content")
    
    draft = st.session_state.draft_workflow['current_draft']
    if not draft:
        st.error("No draft available for editing")
        st.session_state.draft_workflow['current_step'] = 'create'
        st.rerun()
    
    # Display current version info
    st.info(f"📝 Editing Draft v{draft['version']} - {draft['metadata']['topic']}")
    
    # Show original content for reference
    with st.expander("📄 Original Draft (for reference)"):
        st.text_area(
            "Original Content:",
            value=draft['content'],
            height=200,
            disabled=True
        )
    
    # Editing interface
    st.subheader("✏️ Edit Content")
    
    # Enhanced editing with AI assistance
    col1, col2 = st.columns([3, 1])
    
    with col1:
        edited_content = st.text_area(
            "Edit your content:",
            value=draft['content'],
            height=400,
            help="Make your edits to the content here"
        )
    
    with col2:
        st.markdown("### 🤖 AI Assistance")
        
        # AI-powered editing suggestions
        if st.button("🔍 Analyze Content", use_container_width=True):
            with st.spinner("Analyzing content..."):
                # This would call the content analyzer service
                st.info("Content analysis would be performed here")
        
        if st.button("✨ Improve Writing", use_container_width=True):
            with st.spinner("Generating improvements..."):
                # This would call the AI to suggest improvements
                st.info("AI writing improvements would be generated here")
        
        if st.button("📊 Check Readability", use_container_width=True):
            with st.spinner("Checking readability..."):
                # This would analyze readability metrics
                st.info("Readability analysis would be performed here")
        
        if st.button("🎯 Optimize for SEO", use_container_width=True):
            with st.spinner("Optimizing for SEO..."):
                # This would suggest SEO improvements
                st.info("SEO optimization suggestions would be generated here")
    
    # Track changes
    if edited_content != draft['content']:
        st.warning("⚠️ Content has been modified")
        
        # Show diff (simplified)
        original_words = draft['content'].split()
        edited_words = edited_content.split()
        
        if len(original_words) != len(edited_words):
            st.info(f"Word count changed: {len(original_words)} → {len(edited_words)} words")
    
    # Save changes
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("💾 Save Changes", use_container_width=True):
            # Create new version
            new_draft = draft.copy()
            new_draft['version'] = draft['version'] + 1
            new_draft['content'] = edited_content
            new_draft['metadata']['edited_at'] = datetime.now().isoformat()
            new_draft['metadata']['edited_by'] = 'Human Editor'
            new_draft['status'] = 'edited'
            
            st.session_state.draft_workflow['current_draft'] = new_draft
            st.session_state.draft_workflow['draft_history'].append(new_draft.copy())
            
            st.success(f"✅ Changes saved as version {new_draft['version']}")
            st.rerun()
    
    with col2:
        if st.button("⬅️ Back to Review", use_container_width=True):
            st.session_state.draft_workflow['current_step'] = 'review'
            st.rerun()
    
    with col3:
        if st.button("✅ Proceed to Approval", use_container_width=True):
            st.session_state.draft_workflow['current_step'] = 'approve'
            st.rerun()

def show_approval_step(api_client: APIClient):
    """Show approval step"""
    st.markdown("### ✅ Step 4: Final Approval")
    
    draft = st.session_state.draft_workflow['current_draft']
    if not draft:
        st.error("No draft available for approval")
        st.session_state.draft_workflow['current_step'] = 'create'
        st.rerun()
    
    # Display final content
    st.subheader("📄 Final Content for Approval")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Version", f"v{draft['version']}")
    
    with col2:
        st.metric("Word Count", len(draft['content'].split()))
    
    with col3:
        st.metric("Reviewers", len(draft['reviewers']))
    
    with col4:
        st.metric("Comments", len(draft['comments']))
    
    # Show the content
    st.text_area(
        "Content to Approve:",
        value=draft['content'],
        height=300,
        disabled=True
    )
    
    # Approval interface
    st.subheader("✅ Approval Decision")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("✅ Approve & Finalize", type="primary", use_container_width=True):
            draft['approval_status'] = 'approved'
            draft['status'] = 'finalized'
            draft['metadata']['approved_at'] = datetime.now().isoformat()
            draft['metadata']['approved_by'] = 'Human Approver'
            st.session_state.draft_workflow['current_step'] = 'finalize'
            st.success("✅ Content approved! Moving to finalization.")
            st.rerun()
    
    with col2:
        if st.button("❌ Reject", use_container_width=True):
            draft['approval_status'] = 'rejected'
            draft['status'] = 'rejected'
            draft['metadata']['rejected_at'] = datetime.now().isoformat()
            draft['metadata']['rejected_by'] = 'Human Approver'
            st.error("❌ Content rejected. You can go back to editing.")
    
    with col3:
        if st.button("⬅️ Back to Edit", use_container_width=True):
            st.session_state.draft_workflow['current_step'] = 'edit'
            st.rerun()
    
    # Show approval history
    if draft['metadata'].get('approved_at') or draft['metadata'].get('rejected_at'):
        st.subheader("📋 Approval History")
        
        if draft['metadata'].get('approved_at'):
            st.success(f"✅ Approved by {draft['metadata']['approved_by']} at {draft['metadata']['approved_at'][:19]}")
        
        if draft['metadata'].get('rejected_at'):
            st.error(f"❌ Rejected by {draft['metadata']['rejected_by']} at {draft['metadata']['rejected_at'][:19]}")

def show_finalize_step(api_client: APIClient):
    """Show finalization step"""
    st.markdown("### 🎉 Step 5: Finalize & Export")
    
    draft = st.session_state.draft_workflow['current_draft']
    if not draft:
        st.error("No draft available for finalization")
        st.session_state.draft_workflow['current_step'] = 'create'
        st.rerun()
    
    st.success("🎉 Congratulations! Your content has been approved and is ready for finalization.")
    
    # Display final content summary
    st.subheader("📋 Final Content Summary")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"""
        **Content Details:**
        - **Type:** {draft['metadata']['content_type'].title()}
        - **Topic:** {draft['metadata']['topic']}
        - **Version:** v{draft['version']}
        - **Word Count:** {len(draft['content'].split())}
        - **Tone:** {draft['metadata']['tone']}
        - **Style:** {draft['metadata']['style']}
        """)
    
    with col2:
        st.markdown(f"""
        **Workflow Details:**
        - **Status:** {draft['status']}
        - **Reviewers:** {len(draft['reviewers'])}
        - **Comments:** {len(draft['comments'])}
        - **Created:** {draft['metadata']['created_at'][:19]}
        - **Approved:** {draft['metadata']['approved_at'][:19]}
        """)
    
    # Show final content
    st.subheader("📄 Final Content")
    st.text_area(
        "Final Approved Content:",
        value=draft['content'],
        height=300,
        disabled=True
    )
    
    # Export options
    st.subheader("📤 Export Options")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("📄 Export as TXT", use_container_width=True):
            st.download_button(
                label="Download TXT",
                data=draft['content'],
                file_name=f"{draft['metadata']['content_type']}_{draft['metadata']['topic'][:30]}_v{draft['version']}.txt",
                mime="text/plain"
            )
    
    with col2:
        if st.button("📊 Export as JSON", use_container_width=True):
            export_data = {
                'content': draft['content'],
                'metadata': draft['metadata'],
                'workflow_data': {
                    'reviewers': draft['reviewers'],
                    'comments': draft['comments'],
                    'approval_status': draft['approval_status']
                }
            }
            st.download_button(
                label="Download JSON",
                data=json.dumps(export_data, indent=2),
                file_name=f"{draft['metadata']['content_type']}_{draft['metadata']['topic'][:30]}_v{draft['version']}.json",
                mime="application/json"
            )
    
    with col3:
        if st.button("🔪 Atomize to Social", use_container_width=True):
            st.session_state.content_to_atomize = draft['content']
            st.session_state.content_type_for_atomize = draft['metadata']['content_type']
            st.success("Content ready for atomization!")
    
    with col4:
        if st.button("🔄 Start New Draft", use_container_width=True):
            # Reset workflow
            st.session_state.draft_workflow = {
                'current_draft': None,
                'draft_history': [],
                'current_step': 'create',
                'reviewers': [],
                'comments': [],
                'approval_status': 'pending'
            }
            st.success("Workflow reset! Ready for new draft.")
            st.rerun()
    
    # Workflow history
    if st.session_state.draft_workflow['draft_history']:
        st.subheader("📚 Workflow History")
        
        for i, historical_draft in enumerate(st.session_state.draft_workflow['draft_history']):
            with st.expander(f"Version {historical_draft['version']} - {historical_draft['metadata']['created_at'][:19]}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Status:** {historical_draft['status']}")
                    st.write(f"**Word Count:** {len(historical_draft['content'].split())}")
                    st.write(f"**Created By:** {historical_draft['metadata']['created_by']}")
                
                with col2:
                    if historical_draft['metadata'].get('edited_by'):
                        st.write(f"**Edited By:** {historical_draft['metadata']['edited_by']}")
                    if historical_draft['metadata'].get('approved_by'):
                        st.write(f"**Approved By:** {historical_draft['metadata']['approved_by']}")
                    st.write(f"**Comments:** {len(historical_draft['comments'])}")
                
                st.text_area(
                    f"Content v{historical_draft['version']}:",
                    value=historical_draft['content'],
                    height=150,
                    disabled=True
                )

def show_content_atomizer(api_client: APIClient):
    """Show content atomizer"""
    st.subheader("🔪 Content Atomization")
    
    # Check if we have content to atomize from draft editor
    if hasattr(st.session_state, 'content_to_atomize'):
        st.info("Content from draft editor ready for atomization!")
        content_to_atomize = st.session_state.content_to_atomize
        content_type = st.session_state.content_type_for_atomize
        del st.session_state.content_to_atomize
        del st.session_state.content_type_for_atomize
    else:
        content_to_atomize = ""
        content_type = "blog"
    
    # Atomization form
    with st.form("content_atomization"):
        col1, col2 = st.columns(2)
        
        with col1:
            content = st.text_area(
                "Content to Atomize",
                value=content_to_atomize,
                height=200,
                placeholder="Paste your content here to convert it into social media posts...",
                help="Enter the content you want to atomize into social media posts"
            )
            
            source_type = st.selectbox(
                "Source Content Type",
                ["blog", "article", "email", "whitepaper", "case_study", "newsletter"],
                index=0 if content_type == "blog" else 0,
                help="Select the type of content you're atomizing"
            )
        
        with col2:
            target_platforms = st.multiselect(
                "Target Platforms",
                ["twitter", "linkedin", "facebook", "instagram", "tiktok"],
                default=["twitter", "linkedin"],
                help="Select the social media platforms you want to create posts for"
            )
            
            tone = st.selectbox(
                "Tone",
                ["professional", "casual", "friendly", "authoritative", "conversational"],
                help="Choose the tone for your social media posts"
            )
            
            style = st.selectbox(
                "Style",
                ["informative", "persuasive", "educational", "entertaining", "engaging"],
                help="Select the style for your social media posts"
            )
            
            brand_voice = st.text_area(
                "Brand Voice (optional)",
                placeholder="Describe your brand's voice...",
                height=80,
                help="Describe your brand's unique voice and personality"
            )
        
        submitted = st.form_submit_button("🔪 Atomize Content", type="primary")
        
        if submitted and content:
            with st.spinner("🔪 Converting content to social media posts..."):
                result = api_client.atomize_content(
                    content=content,
                    source_type=source_type,
                    target_platforms=target_platforms,
                    brand_voice=brand_voice if brand_voice else None,
                    tone=tone,
                    style=style
                )
                
                if result.get("success"):
                    atomization_data = result.get("result", {})
                    
                    st.success("✅ Content atomized successfully!")
                    
                    # Display metrics
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Total Posts", atomization_data.get("total_posts", 0))
                    
                    with col2:
                        st.metric("Platforms", len(atomization_data.get("platforms", [])))
                    
                    with col3:
                        st.metric("Chunks Processed", atomization_data.get("total_chunks", 0))
                    
                    with col4:
                        st.metric("Processing Time", f"{atomization_data.get('atomization_time', 0):.1f}s")
                    
                    # Display generated posts
                    st.subheader("📱 Generated Social Media Posts")
                    
                    posts = atomization_data.get("posts", [])
                    
                    for i, post in enumerate(posts, 1):
                        with st.expander(f"📱 {post.get('platform', 'Unknown')} - Post {i}"):
                            col1, col2 = st.columns([3, 1])
                            
                            with col1:
                                st.write("**Content:**")
                                st.write(post.get("content", "No content"))
                                
                                if post.get("hashtags"):
                                    st.write("**Hashtags:**")
                                    st.write(", ".join(post.get("hashtags", [])))
                                
                                if post.get("call_to_action"):
                                    st.write("**Call to Action:**")
                                    st.write(post.get("call_to_action"))
                            
                            with col2:
                                st.metric("Characters", post.get("character_count", 0))
                                st.metric("Words", post.get("word_count", 0))
                                st.metric("Engagement", f"{post.get('engagement_score', 0):.2f}")
                                st.metric("Sentiment", post.get("sentiment", "Unknown"))
                    
                    # Export options
                    st.subheader("📤 Export Options")
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        if st.button("📄 Export as JSON", use_container_width=True):
                            st.download_button(
                                label="Download JSON",
                                data=json.dumps(atomization_data, indent=2),
                                file_name=f"atomized_content_{source_type}.json",
                                mime="application/json"
                            )
                    
                    with col2:
                        if st.button("📊 Export as CSV", use_container_width=True):
                            # Convert posts to CSV format
                            csv_data = []
                            for post in posts:
                                csv_data.append({
                                    "Platform": post.get("platform", ""),
                                    "Content": post.get("content", ""),
                                    "Hashtags": ", ".join(post.get("hashtags", [])),
                                    "Character Count": post.get("character_count", 0),
                                    "Word Count": post.get("word_count", 0),
                                    "Engagement Score": post.get("engagement_score", 0),
                                    "Sentiment": post.get("sentiment", "")
                                })
                            
                            df = pd.DataFrame(csv_data)
                            csv_string = df.to_csv(index=False)
                            st.download_button(
                                label="Download CSV",
                                data=csv_string,
                                file_name=f"atomized_content_{source_type}.csv",
                                mime="text/csv"
                            )
                    
                    with col3:
                        if st.button("📋 Copy All Posts", use_container_width=True):
                            all_posts = ""
                            for i, post in enumerate(posts, 1):
                                all_posts += f"=== {post.get('platform', 'Unknown')} - Post {i} ===\n"
                                all_posts += f"{post.get('content', '')}\n"
                                if post.get("hashtags"):
                                    all_posts += f"Hashtags: {', '.join(post.get('hashtags', []))}\n"
                                all_posts += "\n"
                            
                            st.text_area("Copy all posts:", value=all_posts, height=200)
                
                else:
                    st.error(f"❌ Atomization failed: {result.get('error')}")
    
    # Platform information
    st.subheader("📱 Supported Platforms")
    
    platforms_info = api_client.get_platforms_info()
    if platforms_info.get("success"):
        platforms = platforms_info.get("platforms", {})
        
        for platform_name, platform_data in platforms.items():
            with st.expander(f"📱 {platform_name.title()}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Max Characters:** {platform_data.get('max_chars', 'N/A')}")
                    st.write(f"**Hashtag Limit:** {platform_data.get('hashtag_limit', 'N/A')}")
                    st.write(f"**Image Support:** {'✅' if platform_data.get('image_support') else '❌'}")
                
                with col2:
                    st.write(f"**Video Support:** {'✅' if platform_data.get('video_support') else '❌'}")
                    st.write(f"**Link Support:** {'✅' if platform_data.get('link_support') else '❌'}")
                    st.write(f"**Features:** {', '.join(platform_data.get('features', []))}")
    else:
        st.info("Platform information not available")

def show_multiple_content(api_client: APIClient):
    """Show multiple content generation"""
    st.subheader("📝 Multiple Content Generation")
    st.info("Generate multiple content pieces at once - Coming soon!")

def show_content_analytics(api_client: APIClient):
    """Show content analytics"""
    st.subheader("📊 Content Analytics")
    st.info("Content performance analytics and insights - Coming soon!")

if __name__ == "__main__":
    main()
