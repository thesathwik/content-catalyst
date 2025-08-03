"""
Database models for Content Catalyst AI
SQLModel-based models for brand profiles, competitor articles, and content drafts
"""

from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship
from enum import Enum

class ContentStatus(str, Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    PUBLISHED = "published"

class ContentType(str, Enum):
    ARTICLE = "article"
    TWEET = "tweet"
    LINKEDIN = "linkedin"
    SOCIAL_PACKAGE = "social_package"

# Brand Profile Models
class BrandProfile(SQLModel, table=True):
    """Stores brand voice and style information"""
    id: Optional[int] = Field(default=None, primary_key=True)
    company_name: str = Field(max_length=255)
    source_url: str = Field(max_length=500)
    brand_description: Optional[str] = None
    voice_characteristics: Optional[str] = None  # JSON string of voice traits
    tone_guidelines: Optional[str] = None
    key_messages: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = Field(default=True)
    
    # Relationships
    content_drafts: List["ContentDraft"] = Relationship(back_populates="brand_profile")

class BrandVoiceEmbedding(SQLModel, table=True):
    """Stores text chunks and their embeddings for brand voice"""
    id: Optional[int] = Field(default=None, primary_key=True)
    brand_profile_id: int = Field(foreign_key="brandprofile.id")
    text_chunk: str
    chunk_index: int
    embedding_id: str  # Reference to Chroma vector store
    source_section: Optional[str] = None  # e.g., "about", "values", "mission"
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Competitor Analysis Models
class CompetitorSite(SQLModel, table=True):
    """Stores competitor website information"""
    id: Optional[int] = Field(default=None, primary_key=True)
    company_name: str = Field(max_length=255)
    website_url: str = Field(max_length=500)
    blog_url: Optional[str] = Field(max_length=500)
    rss_feed_url: Optional[str] = Field(max_length=500)
    is_active: bool = Field(default=True)
    last_scraped: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    articles: List["CompetitorArticle"] = Relationship(back_populates="competitor_site")

class CompetitorArticle(SQLModel, table=True):
    """Stores competitor articles and analysis"""
    id: Optional[int] = Field(default=None, primary_key=True)
    competitor_site_id: int = Field(foreign_key="competitorsite.id")
    title: str = Field(max_length=500)
    url: str = Field(max_length=500, unique=True)
    content_summary: Optional[str] = None
    key_themes: Optional[str] = None  # JSON string of identified themes
    word_count: Optional[int] = None
    published_date: Optional[datetime] = None
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
    sentiment_score: Optional[float] = None
    
    # Relationships
    competitor_site: Optional[CompetitorSite] = Relationship(back_populates="articles")

class WeeklyTheme(SQLModel, table=True):
    """Weekly aggregated themes from competitor analysis"""
    id: Optional[int] = Field(default=None, primary_key=True)
    week_start: datetime
    week_end: datetime
    theme_name: str = Field(max_length=255)
    theme_description: str
    frequency_count: int = Field(default=1)
    related_articles: Optional[str] = None  # JSON array of article IDs
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Content Generation Models
class ContentIdea(SQLModel, table=True):
    """Generated content ideas and angles"""
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(max_length=500)
    angle_description: str
    target_theme: Optional[str] = Field(max_length=255)
    source_inspiration: Optional[str] = None  # competitor article or custom topic
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    is_used: bool = Field(default=False)
    
    # Relationships
    content_drafts: List["ContentDraft"] = Relationship(back_populates="content_idea")

class ContentDraft(SQLModel, table=True):
    """Main content drafts and social media posts"""
    id: Optional[int] = Field(default=None, primary_key=True)
    content_idea_id: Optional[int] = Field(foreign_key="contentidea.id")
    brand_profile_id: Optional[int] = Field(foreign_key="brandprofile.id")
    
    title: str = Field(max_length=500)
    content_type: ContentType
    original_content: str  # AI-generated content
    edited_content: Optional[str] = None  # Human-edited version
    final_content: Optional[str] = None  # Final approved version
    
    word_count: Optional[int] = None
    status: ContentStatus = Field(default=ContentStatus.DRAFT)
    
    # Metadata
    target_audience: Optional[str] = None
    key_points: Optional[str] = None  # JSON array of key points
    call_to_action: Optional[str] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    edited_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    
    # Relationships
    content_idea: Optional[ContentIdea] = Relationship(back_populates="content_drafts")
    brand_profile: Optional[BrandProfile] = Relationship(back_populates="content_drafts")
    social_posts: List["SocialMediaPost"] = Relationship(back_populates="parent_content")
    user_edits: List["UserEdit"] = Relationship(back_populates="content_draft")

class SocialMediaPost(SQLModel, table=True):
    """Atomized social media posts from main content"""
    id: Optional[int] = Field(default=None, primary_key=True)
    parent_content_id: int = Field(foreign_key="contentdraft.id")
    
    platform: str = Field(max_length=50)  # twitter, linkedin, facebook
    content: str
    hashtags: Optional[str] = None
    character_count: int
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_approved: bool = Field(default=False)
    
    # Relationships
    parent_content: Optional[ContentDraft] = Relationship(back_populates="social_posts")

# Learning and Improvement Models
class UserEdit(SQLModel, table=True):
    """Tracks user edits for model improvement"""
    id: Optional[int] = Field(default=None, primary_key=True)
    content_draft_id: int = Field(foreign_key="contentdraft.id")
    
    original_text: str
    edited_text: str
    edit_type: str = Field(max_length=50)  # tone, style, structure, facts
    section: Optional[str] = None  # intro, body, conclusion
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_used_for_training: bool = Field(default=False)
    
    # Relationships
    content_draft: Optional[ContentDraft] = Relationship(back_populates="user_edits")

class ModelVersion(SQLModel, table=True):
    """Tracks model retraining and versions"""
    model_config = {"protected_namespaces": ()}
    
    id: Optional[int] = Field(default=None, primary_key=True)
    version_name: str = Field(max_length=100)
    base_model: str = Field(max_length=100)
    training_data_count: int
    training_date: datetime = Field(default_factory=datetime.utcnow)
    model_path: str = Field(max_length=500)
    performance_metrics: Optional[str] = None  # JSON string
    is_active: bool = Field(default=False)