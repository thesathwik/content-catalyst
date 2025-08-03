"""
Text chunking and embedding pipeline for Content Catalyst AI
Uses sentence-transformers for high-quality embeddings
"""

import re
import hashlib
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    print("❌ sentence-transformers not installed. Run: pip install sentence-transformers")
    raise

from ..core.config import settings
from rich.console import Console

console = Console()

@dataclass
class TextChunk:
    """Represents a chunk of text with metadata"""
    id: str
    text: str
    chunk_index: int
    start_char: int
    end_char: int
    word_count: int
    source_section: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        
        # Generate ID if not provided
        if not self.id:
            self.id = self._generate_id()
    
    def _generate_id(self) -> str:
        """Generate unique ID for the chunk"""
        content_hash = hashlib.md5(self.text.encode()).hexdigest()[:8]
        return f"chunk_{self.chunk_index}_{content_hash}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage"""
        return {
            "id": self.id,
            "text": self.text,
            "chunk_index": self.chunk_index,
            "start_char": self.start_char,
            "end_char": self.end_char,
            "word_count": self.word_count,
            "source_section": self.source_section,
            "metadata": self.metadata
        }

@dataclass
class EmbeddingResult:
    """Result of embedding generation"""
    chunk: TextChunk
    embedding: np.ndarray
    embedding_model: str
    created_at: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary (without numpy array)"""
        return {
            "chunk": self.chunk.to_dict(),
            "embedding_shape": self.embedding.shape,
            "embedding_model": self.embedding_model,
            "created_at": self.created_at.isoformat()
        }

class TextChunker:
    """
    Advanced text chunking with multiple strategies
    """
    
    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None,
        min_chunk_size: int = 50
    ):
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap
        self.min_chunk_size = min_chunk_size
        
        console.print(f"📝 Text chunker initialized (size: {self.chunk_size}, overlap: {self.chunk_overlap})")
    
    def chunk_text(
        self,
        text: str,
        strategy: str = "semantic",
        source_section: str = None
    ) -> List[TextChunk]:
        """
        Chunk text using specified strategy
        
        Args:
            text: Text to chunk
            strategy: Chunking strategy ('semantic', 'sliding_window', 'paragraph')
            source_section: Optional section identifier
            
        Returns:
            List of TextChunk objects
        """
        if not text or len(text.strip()) < self.min_chunk_size:
            return []
        
        # Clean text first
        text = self._clean_text(text)
        
        if strategy == "semantic":
            chunks = self._semantic_chunking(text)
        elif strategy == "sliding_window":
            chunks = self._sliding_window_chunking(text)
        elif strategy == "paragraph":
            chunks = self._paragraph_chunking(text)
        else:
            raise ValueError(f"Unknown chunking strategy: {strategy}")
        
        # Add metadata to chunks
        for chunk in chunks:
            chunk.source_section = source_section
            chunk.metadata["strategy"] = strategy
            chunk.metadata["original_length"] = len(text)
        
        console.print(f"✂️  Created {len(chunks)} chunks from {len(text)} characters")
        return chunks
    
    def _semantic_chunking(self, text: str) -> List[TextChunk]:
        """
        Semantic chunking based on sentence boundaries and topics
        """
        # Split into sentences
        sentences = self._split_sentences(text)
        if not sentences:
            return []
        
        chunks = []
        current_chunk = ""
        current_start = 0
        chunk_index = 0
        
        for i, sentence in enumerate(sentences):
            # Check if adding this sentence would exceed chunk size
            potential_chunk = current_chunk + " " + sentence if current_chunk else sentence
            
            if len(potential_chunk) > self.chunk_size and current_chunk:
                # Save current chunk
                chunk = self._create_chunk(
                    current_chunk.strip(),
                    chunk_index,
                    current_start,
                    current_start + len(current_chunk)
                )
                chunks.append(chunk)
                
                # Start new chunk with overlap
                overlap_text = self._get_overlap_text(current_chunk, self.chunk_overlap)
                current_chunk = overlap_text + " " + sentence if overlap_text else sentence
                current_start = current_start + len(current_chunk) - len(overlap_text) - len(sentence)
                chunk_index += 1
            else:
                current_chunk = potential_chunk
        
        # Add final chunk
        if current_chunk.strip():
            chunk = self._create_chunk(
                current_chunk.strip(),
                chunk_index,
                current_start,
                current_start + len(current_chunk)
            )
            chunks.append(chunk)
        
        return chunks
    
    def _sliding_window_chunking(self, text: str) -> List[TextChunk]:
        """
        Simple sliding window chunking with overlap
        """
        chunks = []
        chunk_index = 0
        
        # Calculate step size (chunk_size - overlap)
        step_size = max(self.chunk_size - self.chunk_overlap, self.min_chunk_size)
        
        for start in range(0, len(text), step_size):
            end = min(start + self.chunk_size, len(text))
            chunk_text = text[start:end].strip()
            
            if len(chunk_text) >= self.min_chunk_size:
                chunk = self._create_chunk(chunk_text, chunk_index, start, end)
                chunks.append(chunk)
                chunk_index += 1
        
        return chunks
    
    def _paragraph_chunking(self, text: str) -> List[TextChunk]:
        """
        Chunk by paragraphs, combining small ones
        """
        # Split by paragraphs
        paragraphs = re.split(r'\n\s*\n', text)
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
        
        chunks = []
        current_chunk = ""
        current_start = 0
        chunk_index = 0
        char_position = 0
        
        for paragraph in paragraphs:
            potential_chunk = current_chunk + "\n\n" + paragraph if current_chunk else paragraph
            
            if len(potential_chunk) > self.chunk_size and current_chunk:
                # Save current chunk
                chunk = self._create_chunk(
                    current_chunk.strip(),
                    chunk_index,
                    current_start,
                    current_start + len(current_chunk)
                )
                chunks.append(chunk)
                
                # Start new chunk
                current_chunk = paragraph
                current_start = char_position
                chunk_index += 1
            else:
                current_chunk = potential_chunk
                if not current_chunk or current_chunk == paragraph:
                    current_start = char_position
            
            char_position += len(paragraph) + 2  # +2 for \n\n
        
        # Add final chunk
        if current_chunk.strip():
            chunk = self._create_chunk(
                current_chunk.strip(),
                chunk_index,
                current_start,
                current_start + len(current_chunk)
            )
            chunks.append(chunk)
        
        return chunks
    
    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        # Simple sentence splitting (can be improved with nltk/spacy)
        sentence_pattern = r'(?<=[.!?])\s+'
        sentences = re.split(sentence_pattern, text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _get_overlap_text(self, text: str, overlap_size: int) -> str:
        """Get overlap text from the end of current chunk"""
        if len(text) <= overlap_size:
            return text
        
        # Try to get overlap at word boundary
        overlap_text = text[-overlap_size:]
        space_index = overlap_text.find(' ')
        
        if space_index > 0:
            return overlap_text[space_index:].strip()
        return overlap_text
    
    def _create_chunk(self, text: str, index: int, start: int, end: int) -> TextChunk:
        """Create TextChunk object"""
        return TextChunk(
            id="",  # Will be generated
            text=text,
            chunk_index=index,
            start_char=start,
            end_char=end,
            word_count=len(text.split())
        )
    
    def _clean_text(self, text: str) -> str:
        """Clean text for chunking"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove empty lines
        text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)
        
        return text.strip()

class EmbeddingGenerator:
    """
    Generate embeddings using sentence-transformers
    """
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.embedding_model
        self.model: Optional[SentenceTransformer] = None
        self.is_loaded = False
        
        console.print(f"🧠 Embedding generator initialized with model: {self.model_name}")
    
    def load_model(self) -> bool:
        """Load the embedding model"""
        if self.is_loaded:
            console.print("✅ Embedding model already loaded")
            return True
        
        try:
            console.print(f"🔄 Loading embedding model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            self.is_loaded = True
            console.print("✅ Embedding model loaded successfully")
            return True
            
        except Exception as e:
            console.print(f"❌ Failed to load embedding model: {e}")
            self.model = None
            self.is_loaded = False
            return False
    
    def generate_embeddings(
        self,
        chunks: List[TextChunk],
        batch_size: int = 32,
        show_progress: bool = True
    ) -> List[EmbeddingResult]:
        """
        Generate embeddings for text chunks
        
        Args:
            chunks: List of TextChunk objects
            batch_size: Batch size for processing
            show_progress: Whether to show progress
            
        Returns:
            List of EmbeddingResult objects
        """
        if not self.is_loaded:
            if not self.load_model():
                raise RuntimeError("Failed to load embedding model")
        
        if not chunks:
            return []
        
        console.print(f"🧠 Generating embeddings for {len(chunks)} chunks...")
        
        # Extract texts
        texts = [chunk.text for chunk in chunks]
        
        # Generate embeddings
        try:
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=show_progress,
                convert_to_numpy=True
            )
            
            # Create results
            results = []
            for chunk, embedding in zip(chunks, embeddings):
                result = EmbeddingResult(
                    chunk=chunk,
                    embedding=embedding,
                    embedding_model=self.model_name,
                    created_at=datetime.utcnow()
                )
                results.append(result)
            
            console.print(f"✅ Generated {len(results)} embeddings (shape: {embeddings.shape})")
            return results
            
        except Exception as e:
            console.print(f"❌ Failed to generate embeddings: {e}")
            raise
    
    def generate_single_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for a single text"""
        if not self.is_loaded:
            if not self.load_model():
                raise RuntimeError("Failed to load embedding model")
        
        return self.model.encode([text], convert_to_numpy=True)[0]
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get embedding model information"""
        return {
            "model_name": self.model_name,
            "is_loaded": self.is_loaded,
            "embedding_dimension": settings.embedding_dimension,
            "max_sequence_length": getattr(self.model, 'max_seq_length', 'unknown') if self.model else 'unknown'
        }

class EmbeddingPipeline:
    """
    Complete pipeline for text chunking and embedding
    """
    
    def __init__(
        self,
        chunker: TextChunker = None,
        embedder: EmbeddingGenerator = None
    ):
        self.chunker = chunker or TextChunker()
        self.embedder = embedder or EmbeddingGenerator()
        
        console.print("🚀 Embedding pipeline initialized")
    
    def process_text(
        self,
        text: str,
        chunking_strategy: str = "semantic",
        source_section: str = None,
        batch_size: int = 32
    ) -> List[EmbeddingResult]:
        """
        Complete pipeline: chunk text and generate embeddings
        
        Args:
            text: Input text to process
            chunking_strategy: Strategy for chunking
            source_section: Source section identifier
            batch_size: Batch size for embedding generation
            
        Returns:
            List of EmbeddingResult objects
        """
        console.print(f"⚙️  Processing text: {len(text)} characters")
        
        # Step 1: Chunk text
        chunks = self.chunker.chunk_text(text, chunking_strategy, source_section)
        
        if not chunks:
            console.print("⚠️  No chunks created from text")
            return []
        
        # Step 2: Generate embeddings
        results = self.embedder.generate_embeddings(chunks, batch_size)
        
        console.print(f"✅ Pipeline complete: {len(results)} embedded chunks")
        return results
    
    def process_multiple_texts(
        self,
        texts: List[Tuple[str, str]],  # (text, source_section)
        chunking_strategy: str = "semantic",
        batch_size: int = 32
    ) -> List[EmbeddingResult]:
        """Process multiple texts through the pipeline"""
        all_results = []
        
        for text, source_section in texts:
            results = self.process_text(text, chunking_strategy, source_section, batch_size)
            all_results.extend(results)
        
        return all_results

# Global instances
_chunker: Optional[TextChunker] = None
_embedder: Optional[EmbeddingGenerator] = None
_pipeline: Optional[EmbeddingPipeline] = None

def get_chunker() -> TextChunker:
    """Get or create global chunker instance"""
    global _chunker
    if _chunker is None:
        _chunker = TextChunker()
    return _chunker

def get_embedder() -> EmbeddingGenerator:
    """Get or create global embedder instance"""
    global _embedder
    if _embedder is None:
        _embedder = EmbeddingGenerator()
    return _embedder

def get_pipeline() -> EmbeddingPipeline:
    """Get or create global pipeline instance"""
    global _pipeline
    if _pipeline is None:
        _pipeline = EmbeddingPipeline()
    return _pipeline

# Convenience functions
def chunk_text(text: str, strategy: str = "semantic", source_section: str = None) -> List[TextChunk]:
    """Simple text chunking function"""
    chunker = get_chunker()
    return chunker.chunk_text(text, strategy, source_section)

def generate_embeddings(chunks: List[TextChunk]) -> List[EmbeddingResult]:
    """Simple embedding generation function"""
    embedder = get_embedder()
    return embedder.generate_embeddings(chunks)

def process_text_pipeline(text: str, strategy: str = "semantic") -> List[EmbeddingResult]:
    """Simple pipeline function"""
    pipeline = get_pipeline()
    return pipeline.process_text(text, strategy)