"""
Brand Learning Service for Content Catalyst AI
Builds and manages Chroma vector database for brand knowledge
"""

import asyncio
import hashlib
import json
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import uuid

import chromadb
from chromadb.config import Settings as ChromaSettings
import numpy as np
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from ..core.config import settings, ModelPaths
from ..utils.scraper import WebScraper, ScrapedContent
from ..utils.embeddings import TextChunker, EmbeddingGenerator, EmbeddingPipeline, TextChunk, EmbeddingResult

console = Console()

class BrandKnowledge:
    """Represents a piece of brand knowledge with metadata"""
    
    def __init__(
        self,
        content: str,
        source_url: str = None,
        source_type: str = "web",
        brand_id: str = None,
        metadata: Dict[str, Any] = None
    ):
        self.id = str(uuid.uuid4())
        self.content = content
        self.source_url = source_url
        self.source_type = source_type  # web, manual, api, etc.
        self.brand_id = brand_id
        self.metadata = metadata or {}
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        
        # Generate content hash for deduplication
        self.content_hash = self._generate_content_hash()
    
    def _generate_content_hash(self) -> str:
        """Generate hash for content deduplication"""
        return hashlib.md5(self.content.encode()).hexdigest()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "content": self.content,
            "source_url": self.source_url,
            "source_type": self.source_type,
            "brand_id": self.brand_id,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "content_hash": self.content_hash
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BrandKnowledge':
        """Create from dictionary"""
        instance = cls(
            content=data["content"],
            source_url=data.get("source_url"),
            source_type=data.get("source_type", "web"),
            brand_id=data.get("brand_id"),
            metadata=data.get("metadata", {})
        )
        instance.id = data["id"]
        instance.created_at = datetime.fromisoformat(data["created_at"])
        instance.updated_at = datetime.fromisoformat(data["updated_at"])
        instance.content_hash = data["content_hash"]
        return instance

class BrandLearningService:
    """
    Service for building and managing brand knowledge in Chroma vector database
    """
    
    def __init__(self, collection_name: str = None):
        self.collection_name = collection_name or settings.chroma_collection_name
        self.chroma_client = None
        self.collection = None
        
        # Initialize components
        self.scraper = WebScraper()
        self.chunker = TextChunker()
        self.embedder = EmbeddingGenerator()
        self.pipeline = EmbeddingPipeline(self.chunker, self.embedder)
        
        # Track processed content
        self.processed_urls = set()
        self.processed_hashes = set()
        
        console.print(f"🧠 Brand Learning Service initialized for collection: {self.collection_name}")
    
    def initialize_database(self) -> bool:
        """Initialize Chroma database and collection"""
        try:
            # Get Chroma directory
            chroma_dir = ModelPaths.get_chroma_directory()
            
            # Initialize Chroma client
            self.chroma_client = chromadb.PersistentClient(
                path=str(chroma_dir),
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Create or get collection without default embedding function
            self.collection = self.chroma_client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "Brand voice and content knowledge base"}
            )
            
            console.print(f"✅ Chroma database initialized at {chroma_dir}")
            console.print(f"📊 Collection '{self.collection_name}' ready")
            
            return True
            
        except Exception as e:
            console.print(f"❌ Failed to initialize Chroma database: {e}")
            return False
    
    async def learn_from_urls(
        self,
        urls: List[str],
        brand_id: str = None,
        max_concurrent: int = 5,
        chunking_strategy: str = "semantic"
    ) -> Dict[str, Any]:
        """
        Learn brand knowledge from a list of URLs
        
        Args:
            urls: List of URLs to scrape and learn from
            brand_id: Optional brand identifier
            max_concurrent: Maximum concurrent scraping requests
            chunking_strategy: Strategy for text chunking
            
        Returns:
            Summary of learning results
        """
        if not self.collection:
            if not self.initialize_database():
                raise RuntimeError("Failed to initialize Chroma database")
        
        console.print(f"🎓 Starting brand learning from {len(urls)} URLs")
        
        # Filter out already processed URLs
        new_urls = [url for url in urls if url not in self.processed_urls]
        if not new_urls:
            console.print("ℹ️  All URLs have already been processed")
            return {"status": "no_new_urls", "processed": 0}
        
        console.print(f"📝 Processing {len(new_urls)} new URLs")
        
        # Scrape URLs
        scraped_contents = await self.scraper.scrape_multiple_urls(
            new_urls, 
            max_concurrent=max_concurrent
        )
        
        # Process scraped content
        results = []
        total_chunks = 0
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            
            task = progress.add_task("Processing content...", total=len(scraped_contents))
            
            for i, content in enumerate(scraped_contents):
                if content is None:
                    progress.advance(task)
                    continue
                
                # Create brand knowledge
                knowledge = BrandKnowledge(
                    content=content.content,
                    source_url=content.url,
                    source_type="web",
                    brand_id=brand_id,
                    metadata={
                        "title": content.title,
                        "word_count": content.word_count,
                        "headings": content.headings,
                        "meta_description": content.meta_description,
                        "scraped_at": content.scraped_at.isoformat()
                    }
                )
                
                # Check for duplicates
                if knowledge.content_hash in self.processed_hashes:
                    progress.advance(task)
                    continue
                
                # Process through embedding pipeline
                embedding_results = self.pipeline.process_text(
                    knowledge.content,
                    chunking_strategy=chunking_strategy,
                    source_section=f"url_{i}"
                )
                
                if embedding_results:
                    # Store in Chroma
                    self._store_embeddings(embedding_results, knowledge)
                    total_chunks += len(embedding_results)
                    
                    # Track processed content
                    self.processed_urls.add(content.url)
                    self.processed_hashes.add(knowledge.content_hash)
                    
                    results.append({
                        "url": content.url,
                        "title": content.title,
                        "chunks": len(embedding_results),
                        "word_count": content.word_count
                    })
                
                progress.advance(task)
        
        console.print(f"✅ Brand learning complete: {len(results)} URLs processed, {total_chunks} chunks stored")
        
        return {
            "status": "success",
            "processed_urls": len(results),
            "total_chunks": total_chunks,
            "results": results
        }
    
    def learn_from_text(
        self,
        text: str,
        source_name: str = "manual",
        brand_id: str = None,
        chunking_strategy: str = "semantic"
    ) -> Dict[str, Any]:
        """
        Learn brand knowledge from raw text
        
        Args:
            text: Text content to learn from
            source_name: Name/identifier for the source
            brand_id: Optional brand identifier
            chunking_strategy: Strategy for text chunking
            
        Returns:
            Summary of learning results
        """
        if not self.collection:
            if not self.initialize_database():
                raise RuntimeError("Failed to initialize Chroma database")
        
        console.print(f"📝 Learning from text source: {source_name}")
        
        # Create brand knowledge
        knowledge = BrandKnowledge(
            content=text,
            source_type="manual",
            brand_id=brand_id,
            metadata={"source_name": source_name}
        )
        
        # Check for duplicates
        if knowledge.content_hash in self.processed_hashes:
            console.print("ℹ️  Content already processed (duplicate detected)")
            return {"status": "duplicate", "processed": 0}
        
        # Process through embedding pipeline
        embedding_results = self.pipeline.process_text(
            knowledge.content,
            chunking_strategy=chunking_strategy,
            source_section=source_name
        )
        
        if not embedding_results:
            console.print("⚠️  No chunks created from text")
            return {"status": "no_chunks", "processed": 0}
        
        # Store in Chroma
        self._store_embeddings(embedding_results, knowledge)
        
        # Track processed content
        self.processed_hashes.add(knowledge.content_hash)
        
        console.print(f"✅ Text learning complete: {len(embedding_results)} chunks stored")
        
        return {
            "status": "success",
            "chunks_stored": len(embedding_results),
            "source_name": source_name
        }
    
    def search_brand_knowledge(
        self,
        query: str,
        n_results: int = 10,
        filter_metadata: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Search brand knowledge using semantic similarity
        
        Args:
            query: Search query
            n_results: Number of results to return
            filter_metadata: Optional metadata filters
            
        Returns:
            List of search results with content and metadata
        """
        if not self.collection:
            console.print("❌ Chroma database not initialized")
            return []
        
        try:
            # Prepare where clause for filtering
            where_clause = None
            if filter_metadata:
                where_clause = filter_metadata
            
            # Search in Chroma
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where_clause,
                include=["metadatas", "documents", "distances"]
            )
            
            # Format results
            formatted_results = []
            if results["documents"] and results["documents"][0]:
                for i, (doc, metadata, distance) in enumerate(zip(
                    results["documents"][0],
                    results["metadatas"][0],
                    results["distances"][0]
                )):
                    formatted_results.append({
                        "content": doc,
                        "metadata": metadata,
                        "similarity_score": 1 - distance,  # Convert distance to similarity
                        "rank": i + 1
                    })
            
            console.print(f"🔍 Found {len(formatted_results)} relevant results for query: '{query}'")
            return formatted_results
            
        except Exception as e:
            console.print(f"❌ Search failed: {e}")
            return []
    
    def get_brand_insights(
        self,
        brand_id: str = None,
        limit: int = 100
    ) -> Dict[str, Any]:
        """
        Get insights about stored brand knowledge
        
        Args:
            brand_id: Optional brand identifier to filter
            limit: Maximum number of documents to analyze
            
        Returns:
            Brand insights and statistics
        """
        if not self.collection:
            console.print("❌ Chroma database not initialized")
            return {}
        
        try:
            # Get all documents
            where_clause = {"brand_id": brand_id} if brand_id else None
            
            results = self.collection.get(
                limit=limit,
                where=where_clause,
                include=["metadatas"]
            )
            
            if not results["metadatas"]:
                return {"total_documents": 0}
            
            # Analyze metadata
            sources = {}
            total_words = 0
            source_types = {}
            
            for metadata in results["metadatas"]:
                # Count by source
                source_url = metadata.get("source_url", "unknown")
                if source_url in sources:
                    sources[source_url] += 1
                else:
                    sources[source_url] = 1
                
                # Count words
                word_count = metadata.get("word_count", 0)
                if isinstance(word_count, str):
                    try:
                        word_count = int(word_count)
                    except (ValueError, TypeError):
                        word_count = 0
                elif not isinstance(word_count, int):
                    word_count = 0
                total_words += word_count
                
                # Count by source type
                source_type = metadata.get("source_type", "unknown")
                if source_type in source_types:
                    source_types[source_type] += 1
                else:
                    source_types[source_type] = 1
            
            insights = {
                "total_documents": len(results["metadatas"]),
                "total_words": total_words,
                "average_words_per_document": total_words / len(results["metadatas"]) if results["metadatas"] else 0,
                "unique_sources": len(sources),
                "source_types": source_types,
                "top_sources": sorted(sources.items(), key=lambda x: x[1], reverse=True)[:5]
            }
            
            console.print(f"📊 Brand insights: {insights['total_documents']} documents, {insights['total_words']} words")
            return insights
            
        except Exception as e:
            console.print(f"❌ Failed to get brand insights: {e}")
            return {}
    
    def _store_embeddings(
        self,
        embedding_results: List[EmbeddingResult],
        knowledge: BrandKnowledge
    ) -> bool:
        """Store embeddings in Chroma database"""
        try:
            # Prepare data for Chroma
            ids = []
            embeddings = []
            documents = []
            metadatas = []
            
            for result in embedding_results:
                # Generate unique ID
                chunk_id = f"{knowledge.id}_{result.chunk.chunk_index}"
                ids.append(chunk_id)
                
                # Convert embedding to list
                embeddings.append(result.embedding.tolist())
                
                # Store chunk text
                documents.append(result.chunk.text)
                
                # Prepare metadata (ensure all values are simple types)
                metadata = {
                    "knowledge_id": knowledge.id,
                    "chunk_index": result.chunk.chunk_index,
                    "source_url": knowledge.source_url or "",
                    "source_type": knowledge.source_type,
                    "brand_id": knowledge.brand_id or "",
                    "embedding_model": result.embedding_model,
                    "created_at": result.created_at.isoformat(),
                }
                
                # Add knowledge metadata (convert complex types to strings)
                for key, value in knowledge.metadata.items():
                    if value is None:
                        metadata[key] = ""
                    elif isinstance(value, (dict, list)):
                        metadata[key] = json.dumps(value)
                    else:
                        metadata[key] = str(value)
                
                # Add chunk metadata (convert complex types to strings)
                for key, value in result.chunk.metadata.items():
                    if value is None:
                        metadata[key] = ""
                    elif isinstance(value, (dict, list)):
                        metadata[key] = json.dumps(value)
                    else:
                        metadata[key] = str(value)
                metadatas.append(metadata)
            
            # Add to Chroma collection
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            
            return True
            
        except Exception as e:
            console.print(f"❌ Failed to store embeddings: {e}")
            return False
    
    def clear_brand_knowledge(self, brand_id: str = None) -> bool:
        """Clear brand knowledge from the database"""
        if not self.collection:
            console.print("❌ Chroma database not initialized")
            return False
        
        try:
            if brand_id:
                # Delete specific brand
                self.collection.delete(where={"brand_id": brand_id})
                console.print(f"🗑️  Cleared knowledge for brand: {brand_id}")
            else:
                # Delete all
                self.collection.delete()
                console.print("🗑️  Cleared all brand knowledge")
            
            # Reset tracking
            self.processed_urls.clear()
            self.processed_hashes.clear()
            
            return True
            
        except Exception as e:
            console.print(f"❌ Failed to clear brand knowledge: {e}")
            return False
    
    def export_brand_knowledge(
        self,
        brand_id: str = None,
        output_file: str = None
    ) -> Dict[str, Any]:
        """Export brand knowledge to JSON file"""
        if not self.collection:
            console.print("❌ Chroma database not initialized")
            return {}
        
        try:
            # Get all documents
            where_clause = {"brand_id": brand_id} if brand_id else None
            
            results = self.collection.get(
                where=where_clause,
                include=["metadatas", "documents"]
            )
            
            if not results["metadatas"]:
                console.print("ℹ️  No brand knowledge to export")
                return {"exported": 0}
            
            # Prepare export data
            export_data = {
                "exported_at": datetime.utcnow().isoformat(),
                "brand_id": brand_id,
                "total_documents": len(results["metadatas"]),
                "documents": []
            }
            
            for i, (metadata, document) in enumerate(zip(results["metadatas"], results["documents"])):
                export_data["documents"].append({
                    "id": i,
                    "content": document,
                    "metadata": metadata
                })
            
            # Save to file
            if output_file:
                output_path = Path(output_file)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, indent=2, ensure_ascii=False)
                
                console.print(f"💾 Exported {len(export_data['documents'])} documents to {output_file}")
            
            return {
                "exported": len(export_data["documents"]),
                "output_file": output_file
            }
            
        except Exception as e:
            console.print(f"❌ Failed to export brand knowledge: {e}")
            return {}

# Global service instance
_brand_learner: Optional[BrandLearningService] = None

def get_brand_learner() -> BrandLearningService:
    """Get or create global brand learner instance"""
    global _brand_learner
    if _brand_learner is None:
        _brand_learner = BrandLearningService()
    return _brand_learner

# Convenience functions
async def learn_from_urls(urls: List[str], brand_id: str = None) -> Dict[str, Any]:
    """Simple function to learn from URLs"""
    learner = get_brand_learner()
    return await learner.learn_from_urls(urls, brand_id)

def learn_from_text(text: str, source_name: str = "manual", brand_id: str = None) -> Dict[str, Any]:
    """Simple function to learn from text"""
    learner = get_brand_learner()
    return learner.learn_from_text(text, source_name, brand_id)

def search_brand_knowledge(query: str, n_results: int = 10) -> List[Dict[str, Any]]:
    """Simple function to search brand knowledge"""
    learner = get_brand_learner()
    return learner.search_brand_knowledge(query, n_results)
