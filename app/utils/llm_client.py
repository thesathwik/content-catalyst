"""
LLM Client wrapper for llama.cpp with Phi-3-mini integration
Handles model loading, inference, and response processing
"""

import json
import time
from typing import Dict, List, Optional, Union, Any
from pathlib import Path
from dataclasses import dataclass
from contextlib import contextmanager

try:
    from llama_cpp import Llama
except ImportError:
    print("❌ llama-cpp-python not installed. Run: pip install llama-cpp-python")
    raise

from ..core.config import settings, ModelPaths
from rich.console import Console

console = Console()

@dataclass
class GenerationConfig:
    """Configuration for text generation"""
    max_tokens: int = 512
    temperature: float = 0.7
    top_p: float = 0.9
    top_k: int = 40
    repeat_penalty: float = 1.1
    stop_sequences: List[str] = None
    
    def __post_init__(self):
        if self.stop_sequences is None:
            self.stop_sequences = ["</s>", "<|end|>", "<|endoftext|>"]

@dataclass
class LLMResponse:
    """Structured response from LLM"""
    text: str
    tokens_generated: int
    generation_time: float
    tokens_per_second: float
    finish_reason: str
    prompt_tokens: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "tokens_generated": self.tokens_generated,
            "generation_time": self.generation_time,
            "tokens_per_second": self.tokens_per_second,
            "finish_reason": self.finish_reason,
            "prompt_tokens": self.prompt_tokens
        }

class Phi3Client:
    """
    Phi-3-mini client wrapper for llama.cpp
    Handles model loading, inference, and response processing
    """
    
    def __init__(self, model_path: Optional[str] = None, **kwargs):
        self.model_path = model_path or str(ModelPaths.get_phi3_model_path())
        self.model: Optional[Llama] = None
        self.is_loaded = False
        
        # Model configuration
        self.model_config = {
            "model_path": self.model_path,
            "n_ctx": kwargs.get("n_ctx", 4096),  # Context window
            "n_batch": kwargs.get("n_batch", 512),  # Batch size
            "n_threads": kwargs.get("n_threads", -1),  # Use all CPU threads
            "n_gpu_layers": kwargs.get("n_gpu_layers", 0),  # CPU only for now
            "verbose": kwargs.get("verbose", False),
            "use_mlock": kwargs.get("use_mlock", True),  # Lock model in memory
            "use_mmap": kwargs.get("use_mmap", True),  # Memory mapping
        }
        
        # Generation defaults
        self.default_config = GenerationConfig(
            max_tokens=settings.max_tokens,
            temperature=settings.temperature
        )
        
        console.print(f"🤖 Phi-3 Client initialized with model: {Path(self.model_path).name}")
    
    def load_model(self) -> bool:
        """Load the Phi-3 model"""
        if self.is_loaded:
            console.print("✅ Model already loaded")
            return True
        
        if not Path(self.model_path).exists():
            console.print(f"❌ Model file not found: {self.model_path}")
            console.print("Run: python scripts/setup_models.py")
            return False
        
        try:
            console.print("🔄 Loading Phi-3-mini model...")
            start_time = time.time()
            
            self.model = Llama(**self.model_config)
            load_time = time.time() - start_time
            
            self.is_loaded = True
            console.print(f"✅ Model loaded successfully in {load_time:.2f}s")
            return True
            
        except Exception as e:
            console.print(f"❌ Failed to load model: {e}")
            self.model = None
            self.is_loaded = False
            return False
    
    def unload_model(self):
        """Unload the model to free memory"""
        if self.model:
            del self.model
            self.model = None
            self.is_loaded = False
            console.print("🗑️  Model unloaded")
    
    @contextmanager
    def ensure_loaded(self):
        """Context manager to ensure model is loaded"""
        if not self.is_loaded:
            if not self.load_model():
                raise RuntimeError("Failed to load model")
        yield self.model
    
    def generate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        system_prompt: Optional[str] = None
    ) -> LLMResponse:
        """
        Generate text using Phi-3-mini
        
        Args:
            prompt: The input prompt
            config: Generation configuration
            system_prompt: Optional system prompt for context
            
        Returns:
            LLMResponse with generated text and metadata
        """
        if not config:
            config = self.default_config
        
        # Format prompt for Phi-3
        formatted_prompt = self._format_prompt(prompt, system_prompt)
        
        with self.ensure_loaded() as model:
            start_time = time.time()
            
            try:
                # Generate response
                response = model(
                    formatted_prompt,
                    max_tokens=config.max_tokens,
                    temperature=config.temperature,
                    top_p=config.top_p,
                    top_k=config.top_k,
                    repeat_penalty=config.repeat_penalty,
                    stop=config.stop_sequences,
                    echo=False  # Don't include prompt in response
                )
                
                generation_time = time.time() - start_time
                
                # Extract response data
                generated_text = response["choices"][0]["text"]
                tokens_generated = response["usage"]["completion_tokens"]
                prompt_tokens = response["usage"]["prompt_tokens"]
                finish_reason = response["choices"][0]["finish_reason"]
                
                # Clean up the generated text
                generated_text = self._clean_response(generated_text)
                
                tokens_per_second = tokens_generated / generation_time if generation_time > 0 else 0
                
                return LLMResponse(
                    text=generated_text,
                    tokens_generated=tokens_generated,
                    generation_time=generation_time,
                    tokens_per_second=tokens_per_second,
                    finish_reason=finish_reason,
                    prompt_tokens=prompt_tokens
                )
                
            except Exception as e:
                console.print(f"❌ Generation failed: {e}")
                raise
    
    def generate_json(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate JSON response
        
        Args:
            prompt: The input prompt
            config: Generation configuration
            system_prompt: Optional system prompt
            
        Returns:
            Parsed JSON response as dictionary
        """
        if system_prompt:
            system_prompt += "\n\nRespond only with valid JSON format."
        else:
            system_prompt = "Respond only with valid JSON format."
        
        response = self.generate(prompt, config, system_prompt)
        
        try:
            # Try to parse JSON from response
            json_text = response.text.strip()
            
            # Extract JSON if wrapped in code blocks
            if "```json" in json_text:
                json_text = json_text.split("```json")[1].split("```")[0].strip()
            elif "```" in json_text:
                json_text = json_text.split("```")[1].split("```")[0].strip()
            
            return json.loads(json_text)
            
        except json.JSONDecodeError as e:
            console.print(f"⚠️  Failed to parse JSON: {e}")
            console.print(f"Raw response: {response.text[:200]}...")
            
            # Return structured error response
            return {
                "error": "Failed to parse JSON",
                "raw_response": response.text,
                "details": str(e)
            }
    
    def _format_prompt(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Format prompt for Phi-3 model"""
        if system_prompt:
            # Phi-3 chat format
            formatted = f"<|system|>\n{system_prompt}<|end|>\n<|user|>\n{prompt}<|end|>\n<|assistant|>\n"
        else:
            # Simple format for completion
            formatted = f"<|user|>\n{prompt}<|end|>\n<|assistant|>\n"
        
        return formatted
    
    def _clean_response(self, text: str) -> str:
        """Clean up generated response"""
        # Remove common artifacts
        text = text.strip()
        
        # Remove stop sequences that might have been included
        for stop_seq in self.default_config.stop_sequences:
            if text.endswith(stop_seq):
                text = text[:-len(stop_seq)].strip()
        
        # Remove incomplete sentences at the end
        if text and not text.endswith(('.', '!', '?', '"', "'", '}')):
            sentences = text.split('.')
            if len(sentences) > 1:
                text = '.'.join(sentences[:-1]) + '.'
        
        return text
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model"""
        return {
            "model_path": self.model_path,
            "is_loaded": self.is_loaded,
            "config": self.model_config,
            "context_size": self.model_config["n_ctx"],
            "model_exists": Path(self.model_path).exists(),
            "model_size_mb": Path(self.model_path).stat().st_size / (1024*1024) if Path(self.model_path).exists() else 0
        }
    
    def test_generation(self) -> bool:
        """Test the model with a simple prompt"""
        try:
            console.print("🧪 Testing model generation...")
            
            test_prompt = "Write a brief introduction about artificial intelligence in marketing."
            response = self.generate(
                test_prompt,
                GenerationConfig(max_tokens=100, temperature=0.3)
            )
            
            console.print(f"✅ Test successful!")
            console.print(f"Generated {response.tokens_generated} tokens in {response.generation_time:.2f}s")
            console.print(f"Speed: {response.tokens_per_second:.1f} tokens/sec")
            console.print(f"Sample output: {response.text[:100]}...")
            
            return True
            
        except Exception as e:
            console.print(f"❌ Test failed: {e}")
            return False

# Global client instance
_phi3_client: Optional[Phi3Client] = None

def get_phi3_client() -> Phi3Client:
    """Get or create the global Phi-3 client instance"""
    global _phi3_client
    if _phi3_client is None:
        _phi3_client = Phi3Client()
    return _phi3_client

def initialize_llm() -> bool:
    """Initialize the LLM client and load the model"""
    client = get_phi3_client()
    return client.load_model()

# Convenience functions
def generate_text(
    prompt: str,
    max_tokens: int = None,
    temperature: float = None,
    system_prompt: str = None
) -> str:
    """Simple text generation function"""
    client = get_phi3_client()
    
    config = GenerationConfig()
    if max_tokens:
        config.max_tokens = max_tokens
    if temperature:
        config.temperature = temperature
    
    response = client.generate(prompt, config, system_prompt)
    return response.text

def generate_json_response(
    prompt: str,
    system_prompt: str = None
) -> Dict[str, Any]:
    """Simple JSON generation function"""
    client = get_phi3_client()
    return client.generate_json(prompt, system_prompt=system_prompt)