"""
Drafter Service for Content Catalyst AI
Implements RAG pipeline for content generation using ChromaDB and Phi-3-mini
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
from rich.table import Table
from rich.panel import Panel

from ..core.config import settings, PromptTemplates
from ..utils.llm_client import Phi3Client, GenerationConfig, LLMResponse, get_phi3_client
from .brand_learner import get_brand_learner, BrandLearningService

console = Console()

@dataclass
class ContentRequest:
    """Represents a content generation request"""
    content_type: str  # blog, social, email, product, etc.
    topic: str
    target_length: int
    tone: str = "professional"  # professional, casual, friendly, authoritative
    style: str = "informative"  # informative, persuasive, educational, entertaining
    keywords: List[str] = None
    brand_voice: str = None
    additional_context: str = None
    
    def __post_init__(self):
        if self.keywords is None:
            self.keywords = []
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "content_type": self.content_type,
            "topic": self.topic,
            "target_length": self.target_length,
            "tone": self.tone,
            "style": self.style,
            "keywords": self.keywords,
            "brand_voice": self.brand_voice,
            "additional_context": self.additional_context
        }

@dataclass
class RAGContext:
    """Represents RAG context with retrieved knowledge"""
    query: str
    retrieved_documents: List[Dict[str, Any]]
    relevant_snippets: List[str]
    confidence_score: float
    retrieval_time: float
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "retrieved_documents": self.retrieved_documents,
            "relevant_snippets": self.relevant_snippets,
            "confidence_score": self.confidence_score,
            "retrieval_time": self.retrieval_time,
            "metadata": self.metadata
        }

@dataclass
class GeneratedContent:
    """Represents generated content with metadata"""
    id: str
    content: str
    content_type: str
    topic: str
    word_count: int
    generation_time: float
    rag_context: RAGContext
    request: ContentRequest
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
            "content": self.content,
            "content_type": self.content_type,
            "topic": self.topic,
            "word_count": self.word_count,
            "generation_time": self.generation_time,
            "rag_context": self.rag_context.to_dict(),
            "request": self.request.to_dict(),
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat()
        }

class DrafterService:
    """
    RAG-powered content generation service using ChromaDB and Phi-3-mini
    """
    
    def __init__(self):
        self.llm_client = get_phi3_client()
        self.brand_learner = get_brand_learner()
        self.is_initialized = False
        
        # RAG configuration
        self.rag_config = {
            "max_retrieved_docs": 5,
            "min_confidence": 0.3,
            "context_window": 2000,
            "chunk_overlap": 100
        }
        
        # Content generation templates
        self.templates = {
            "blog": PromptTemplates.ARTICLE_GENERATION,
            "social": PromptTemplates.SOCIAL_ATOMIZATION,
            "email": """
            Write a professional email about {topic} based on the following brand knowledge:
            
            Brand Knowledge:
            {context}
            
            Requirements:
            - Tone: {tone}
            - Style: {style}
            - Target length: {target_length} words
            - Include keywords: {keywords}
            
            Email:
            """,
            "product": """
            Create a product description for {topic} using the following brand knowledge:
            
            Brand Knowledge:
            {context}
            
            Requirements:
            - Tone: {tone}
            - Style: {style}
            - Target length: {target_length} words
            - Include keywords: {keywords}
            
            Product Description:
            """
        }
        
        console.print("📝 Drafter Service initialized")
    
    def initialize(self) -> bool:
        """Initialize the drafter service"""
        try:
            console.print("🔄 Initializing Drafter Service...")
            
            # Initialize brand learner
            if not self.brand_learner.initialize_database():
                console.print("❌ Failed to initialize brand learner")
                return False
            
            # Initialize LLM client
            if not self.llm_client.load_model():
                console.print("❌ Failed to load Phi-3 model")
                return False
            
            self.is_initialized = True
            console.print("✅ Drafter Service initialized successfully")
            return True
            
        except Exception as e:
            console.print(f"❌ Drafter Service initialization failed: {e}")
            return False
    
    def generate_content(self, request: ContentRequest) -> GeneratedContent:
        """Generate content using RAG pipeline"""
        if not self.is_initialized:
            raise RuntimeError("Drafter Service not initialized. Call initialize() first.")
        
        start_time = time.time()
        
        try:
            console.print(f"🔄 Generating {request.content_type} content about: {request.topic}")
            
            # Step 1: Retrieve relevant knowledge from ChromaDB
            rag_context = self._retrieve_knowledge(request)
            
            # Step 2: Generate content using Phi-3-mini
            content = self._generate_with_rag(request, rag_context)
            
            # Step 3: Create and return generated content
            generation_time = time.time() - start_time
            
            # Calculate word count safely
            word_count = len(content.split()) if content else 0
            
            generated_content = GeneratedContent(
                id=str(uuid.uuid4()),
                content=content,
                content_type=request.content_type,
                topic=request.topic,
                word_count=word_count,
                generation_time=generation_time,
                rag_context=rag_context,
                request=request
            )
            
            console.print(f"✅ Generated {request.content_type} content ({generated_content.word_count} words)")
            return generated_content
            
        except Exception as e:
            console.print(f"❌ Content generation failed: {e}")
            raise
    
    def generate_multiple_content(
        self,
        requests: List[ContentRequest],
        max_concurrent: int = 3
    ) -> List[GeneratedContent]:
        """Generate multiple content pieces"""
        if not self.is_initialized:
            raise RuntimeError("Drafter Service not initialized. Call initialize() first.")
        
        console.print(f"🔄 Generating {len(requests)} content pieces...")
        
        results = []
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            
            task = progress.add_task("Generating content...", total=len(requests))
            
            for request in requests:
                try:
                    content = self.generate_content(request)
                    results.append(content)
                    progress.update(task, advance=1)
                except Exception as e:
                    console.print(f"❌ Failed to generate content for {request.topic}: {e}")
                    progress.update(task, advance=1)
        
        console.print(f"✅ Generated {len(results)} content pieces successfully")
        return results
    
    def _retrieve_knowledge(self, request: ContentRequest) -> RAGContext:
        """Retrieve relevant knowledge from ChromaDB"""
        start_time = time.time()
        
        # Build query from request
        query = self._build_query(request)
        
        # Search ChromaDB for relevant knowledge
        retrieved_docs = self.brand_learner.search_brand_knowledge(
            query=query,
            n_results=self.rag_config["max_retrieved_docs"]
        )
        
        # Filter by confidence
        relevant_docs = [
            doc for doc in retrieved_docs 
            if doc.get("distance", 1.0) < (1 - self.rag_config["min_confidence"])
        ]
        
        # Extract relevant snippets
        relevant_snippets = []
        for doc in relevant_docs:
            content = doc.get("content", "")
            if content:
                # Truncate to fit context window
                if len(content) > self.rag_config["context_window"]:
                    content = content[:self.rag_config["context_window"]] + "..."
                relevant_snippets.append(content)
        
        # Calculate confidence score
        confidence_score = 0.0
        if relevant_docs:
            avg_distance = sum(doc.get("distance", 1.0) for doc in relevant_docs) / len(relevant_docs)
            confidence_score = 1.0 - avg_distance
        
        retrieval_time = time.time() - start_time
        
        return RAGContext(
            query=query,
            retrieved_documents=relevant_docs,
            relevant_snippets=relevant_snippets,
            confidence_score=confidence_score,
            retrieval_time=retrieval_time,
            metadata={
                "total_docs_retrieved": len(retrieved_docs),
                "relevant_docs": len(relevant_docs),
                "query_type": "content_generation"
            }
        )
    
    def _build_query(self, request: ContentRequest) -> str:
        """Build search query from content request"""
        query_parts = [request.topic]
        
        # Add keywords
        if request.keywords:
            query_parts.extend(request.keywords)
        
        # Add content type context
        if request.content_type == "blog":
            query_parts.extend(["blog", "article", "content"])
        elif request.content_type == "social":
            query_parts.extend(["social media", "post", "engagement"])
        elif request.content_type == "email":
            query_parts.extend(["email", "communication", "professional"])
        elif request.content_type == "product":
            query_parts.extend(["product", "features", "benefits"])
        
        # Add tone and style context
        query_parts.extend([request.tone, request.style])
        
        # Add brand voice if specified
        if request.brand_voice:
            query_parts.append(request.brand_voice)
        
        return " ".join(query_parts)
    
    def _generate_with_rag(self, request: ContentRequest, rag_context: RAGContext) -> str:
        """Generate content using RAG context and Phi-3-mini"""
        
        # Get template for content type
        template = self.templates.get(request.content_type, self.templates["blog"])
        
        # Prepare context from retrieved knowledge
        context = "\n\n".join(rag_context.relevant_snippets)
        if not context.strip():
            context = "No specific brand knowledge available for this topic."
        
        # Format prompt with all required variables
        prompt = template.format(
            topic=request.topic,
            context=context,
            tone=request.tone,
            style=request.style,
            target_length=request.target_length,
            word_count=request.target_length,  # Add word_count for compatibility
            keywords=", ".join(request.keywords) if request.keywords else "none specified",
            audience="general audience",  # Default audience
            brand_voice=request.brand_voice or "professional",  # Use provided brand voice or default
            key_points=", ".join(request.keywords) if request.keywords else "main topic points",  # Use keywords as key points
            article_content=context,  # For social atomization template
            text=context  # For brand voice analysis template
        )
        
        # Add additional context if provided
        if request.additional_context:
            prompt += f"\n\nAdditional Context: {request.additional_context}"
        
        # Configure generation parameters
        config = GenerationConfig(
            max_tokens=request.target_length * 2,  # Approximate token count
            temperature=0.7 if request.style == "creative" else 0.5,
            top_p=0.9,
            top_k=40,
            repeat_penalty=1.1
        )
        
        # Generate content
        with self.llm_client.ensure_loaded():
            response = self.llm_client.generate(prompt, config)
        
        # Clean and format the response
        content = self._clean_generated_content(response.text, request)
        
        return content
    
    def _clean_generated_content(self, text: str, request: ContentRequest) -> str:
        """Clean and format generated content"""
        # Remove any system prompts or artifacts
        text = text.strip()
        
        # Remove common LLM artifacts
        artifacts = [
            "Assistant:", "Human:", "User:", "AI:", "Bot:",
            "<|end|>", "</s>", "<|endoftext|>",
            "Here's the", "Here is the", "I'll create", "I will create"
        ]
        
        for artifact in artifacts:
            if text.startswith(artifact):
                text = text[len(artifact):].strip()
        
        # Ensure proper formatting for content type
        if request.content_type == "email":
            # Ensure email has proper structure
            if not text.startswith("Subject:"):
                text = f"Subject: {request.topic}\n\n{text}"
        
        elif request.content_type == "social":
            # Ensure social media content is concise
            if len(text) > 280:  # Twitter-like limit
                text = text[:277] + "..."
        
        return text
    
    def search_and_generate(
        self,
        query: str,
        content_type: str = "blog",
        target_length: int = 500,
        **kwargs
    ) -> GeneratedContent:
        """Quick search and generate content from a query"""
        request = ContentRequest(
            content_type=content_type,
            topic=query,
            target_length=target_length,
            **kwargs
        )
        
        return self.generate_content(request)
    
    def get_generation_stats(self) -> Dict[str, Any]:
        """Get generation statistics"""
        return {
            "service_initialized": self.is_initialized,
            "model_loaded": self.llm_client.is_loaded,
            "brand_learner_ready": self.brand_learner.collection is not None,
            "rag_config": self.rag_config,
            "available_templates": list(self.templates.keys())
        }
    
    def update_rag_config(self, **kwargs) -> bool:
        """Update RAG configuration"""
        try:
            for key, value in kwargs.items():
                if key in self.rag_config:
                    self.rag_config[key] = value
            
            console.print("✅ RAG configuration updated")
            return True
            
        except Exception as e:
            console.print(f"❌ Failed to update RAG config: {e}")
            return False
    
    def export_generated_content(
        self,
        content_list: List[GeneratedContent],
        output_file: str = None
    ) -> Dict[str, Any]:
        """Export generated content to file"""
        try:
            if not output_file:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = f"generated_content_{timestamp}.json"
            
            # Convert to dictionary format
            export_data = {
                "export_timestamp": datetime.now().isoformat(),
                "total_content": len(content_list),
                "content": [content.to_dict() for content in content_list]
            }
            
            # Save to file
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, default=str)
            
            console.print(f"✅ Generated content exported to {output_file}")
            return {"success": True, "file": output_file}
            
        except Exception as e:
            console.print(f"❌ Export failed: {e}")
            return {"error": str(e)}

# Global service instance
_drafter_service: Optional[DrafterService] = None

def get_drafter_service() -> DrafterService:
    """Get or create the global drafter service instance"""
    global _drafter_service
    if _drafter_service is None:
        _drafter_service = DrafterService()
    return _drafter_service

def initialize_drafter() -> bool:
    """Initialize the drafter service"""
    service = get_drafter_service()
    return service.initialize()

# Convenience functions
def generate_content(
    content_type: str,
    topic: str,
    target_length: int = 500,
    tone: str = "professional",
    style: str = "informative",
    keywords: List[str] = None,
    **kwargs
) -> GeneratedContent:
    """Generate content with simple parameters"""
    service = get_drafter_service()
    request = ContentRequest(
        content_type=content_type,
        topic=topic,
        target_length=target_length,
        tone=tone,
        style=style,
        keywords=keywords or [],
        **kwargs
    )
    return service.generate_content(request)

def search_and_generate(
    query: str,
    content_type: str = "blog",
    target_length: int = 500,
    **kwargs
) -> GeneratedContent:
    """Quick search and generate content"""
    service = get_drafter_service()
    return service.search_and_generate(query, content_type, target_length, **kwargs)

def generate_multiple_content(requests: List[ContentRequest]) -> List[GeneratedContent]:
    """Generate multiple content pieces"""
    service = get_drafter_service()
    return service.generate_multiple_content(requests)
