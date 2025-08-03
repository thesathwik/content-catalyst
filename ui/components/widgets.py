"""
Reusable UI components for Content Catalyst AI Dashboard
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

def create_metric_card(title: str, value: Any, delta: str = None, delta_color: str = "normal"):
    """Create a styled metric card"""
    with st.container():
        st.markdown(f"""
        <div class="metric-card">
            <h3>{title}</h3>
            <div style="font-size: 2rem; font-weight: bold; color: #1f77b4;">{value}</div>
            {f'<div style="color: {delta_color}; font-size: 0.9rem;">{delta}</div>' if delta else ''}
        </div>
        """, unsafe_allow_html=True)

def create_status_indicator(service_name: str, status: str):
    """Create a status indicator for services"""
    status_class = "status-healthy" if status == "initialized" else "status-warning"
    st.markdown(f'<span class="status-indicator {status_class}"></span>{service_name}', 
               unsafe_allow_html=True)

def create_trend_chart(data: Dict[str, List], title: str = "Trend Analysis"):
    """Create a trend chart using Plotly"""
    df = pd.DataFrame(data)
    
    fig = px.line(df, x=df.columns[0], y=df.columns[1], 
                  title=title,
                  markers=True)
    
    fig.update_layout(
        xaxis_title=df.columns[0],
        yaxis_title=df.columns[1],
        hovermode='x unified'
    )
    
    return fig

def create_bar_chart(data: Dict[str, List], title: str = "Bar Chart", 
                    color_column: str = None, color_map: Dict = None):
    """Create a bar chart using Plotly"""
    df = pd.DataFrame(data)
    
    if color_column and color_column in df.columns:
        fig = px.bar(df, x=df.columns[0], y=df.columns[1], 
                    color=color_column,
                    title=title,
                    color_discrete_map=color_map)
    else:
        fig = px.bar(df, x=df.columns[0], y=df.columns[1], 
                    title=title)
    
    return fig

def create_pie_chart(data: Dict[str, float], title: str = "Distribution"):
    """Create a pie chart using Plotly"""
    fig = px.pie(
        values=list(data.values()),
        names=list(data.keys()),
        title=title
    )
    
    return fig

def create_insight_card(insight: Dict[str, Any]):
    """Create an expandable insight card"""
    with st.expander(f"💡 {insight.get('title', 'Untitled')} ({insight.get('type', 'Unknown').title()})"):
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.write(f"**Description:** {insight.get('description', 'No description')}")
            if insight.get('date'):
                st.write(f"**Date:** {insight['date']}")
            if insight.get('source_competitors'):
                st.write(f"**Sources:** {', '.join(insight['source_competitors'])}")
        
        with col2:
            if insight.get('confidence'):
                st.metric("Confidence", f"{insight['confidence']:.2f}")
            if insight.get('impact'):
                st.metric("Impact", insight['impact'])

def create_competitor_analysis_form():
    """Create a form for competitor analysis"""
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
        
        return submitted, competitor_name, urls_input, content_types

def create_monitoring_setup_form():
    """Create a form for monitoring setup"""
    with st.form("add_monitoring"):
        name = st.text_input("Competitor Name")
        urls = st.text_area("URLs to Monitor (one per line)")
        frequency = st.selectbox("Monitoring Frequency", ["daily", "weekly", "monthly"])
        
        submitted = st.form_submit_button("Add Monitoring")
        
        return submitted, name, urls, frequency

def display_loading_spinner(message: str = "Loading..."):
    """Display a loading spinner with message"""
    return st.spinner(message)

def display_success_message(message: str):
    """Display a success message"""
    st.success(f"✅ {message}")

def display_error_message(message: str):
    """Display an error message"""
    st.error(f"❌ {message}")

def display_info_message(message: str):
    """Display an info message"""
    st.info(f"ℹ️ {message}")

def create_data_table(data: List[Dict[str, Any]], title: str = "Data Table"):
    """Create a data table from list of dictionaries"""
    if data:
        df = pd.DataFrame(data)
        st.subheader(title)
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No data available")

def create_timeline_chart(data: List[Dict[str, Any]], title: str = "Timeline"):
    """Create a timeline chart"""
    if data:
        df = pd.DataFrame(data)
        
        # Create a Gantt-like chart
        fig = go.Figure()
        
        for _, row in df.iterrows():
            fig.add_trace(go.Scatter(
                x=[row.get('date', 'Unknown')],
                y=[row.get('competitor', 'Unknown')],
                mode='markers+text',
                text=[row.get('action', 'Unknown')],
                textposition="top center",
                marker=dict(size=15, color='blue'),
                name=row.get('action', 'Unknown')
            ))
        
        fig.update_layout(
            title=title,
            xaxis_title="Date",
            yaxis_title="Competitor",
            showlegend=False
        )
        
        return fig
    else:
        return None

def create_metric_grid(metrics: List[Dict[str, Any]], columns: int = 4):
    """Create a grid of metric cards"""
    cols = st.columns(columns)
    
    for i, metric in enumerate(metrics):
        with cols[i % columns]:
            st.metric(
                label=metric.get('label', ''),
                value=metric.get('value', 0),
                delta=metric.get('delta', None)
            )

def create_quick_actions(actions: List[Dict[str, Any]], columns: int = 3):
    """Create quick action buttons"""
    cols = st.columns(columns)
    
    for i, action in enumerate(actions):
        with cols[i % columns]:
            if st.button(action.get('label', ''), use_container_width=True):
                if action.get('callback'):
                    action['callback']()
                else:
                    st.info(action.get('message', 'Action triggered'))

def create_navigation_tabs(tabs: List[str]):
    """Create navigation tabs"""
    return st.tabs(tabs)

def create_sidebar_navigation(options: List[str], title: str = "Navigation"):
    """Create sidebar navigation"""
    return st.sidebar.selectbox(title, options)

def create_health_status_display(health_data: Dict[str, Any]):
    """Create health status display in sidebar"""
    with st.sidebar:
        st.subheader("System Status")
        
        if health_data.get("status") == "healthy":
            st.success("✅ API Healthy")
            services = health_data.get("services", {})
            for service, status in services.items():
                create_status_indicator(service.replace("_", " ").title(), status)
        else:
            st.error("❌ API Unavailable")
            st.info("Make sure the API server is running: `python start_api.py`")

def create_recent_activity_feed(activities: List[Dict[str, str]]):
    """Create a recent activity feed"""
    st.subheader("📋 Recent Activity")
    
    for activity in activities:
        st.markdown(f"**{activity['time']}** - {activity['action']} {activity['status']}")

def create_market_trends_display(trends_data: Dict[str, List]):
    """Create market trends display"""
    st.subheader("📊 Market Trends")
    
    df_trends = pd.DataFrame(trends_data)
    
    fig = px.bar(df_trends, x="Trend", y="Growth", color="Impact",
                title="Market Trend Growth Rates",
                color_discrete_map={"High": "#28a745", "Medium": "#ffc107", "Low": "#dc3545"})
    
    st.plotly_chart(fig, use_container_width=True)

def create_competitor_activity_timeline(timeline_data: Dict[str, List]):
    """Create competitor activity timeline"""
    st.subheader("📅 Recent Competitor Activity")
    
    df_timeline = pd.DataFrame(timeline_data)
    st.dataframe(df_timeline, use_container_width=True)
