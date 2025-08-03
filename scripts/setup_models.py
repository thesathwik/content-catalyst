#!/usr/bin/env python3
"""
Model setup script for Content Catalyst AI
Downloads and sets up Phi-3-mini model for local inference
"""

import os
import requests
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, DownloadColumn, BarColumn, TaskProgressColumn

console = Console()

# Model configuration
PHI3_MINI_URL = "https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-gguf/resolve/main/Phi-3-mini-4k-instruct-q4.gguf"
MODEL_FILENAME = "phi3-mini-4k-instruct-q4.gguf"

def create_models_directory():
    """Create models directory if it doesn't exist"""
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    return models_dir

def download_model(url: str, filename: str, models_dir: Path):
    """Download model with progress bar"""
    model_path = models_dir / filename
    
    if model_path.exists():
        console.print(f"✅ Model already exists at: {model_path}")
        return model_path
    
    console.print(f"📥 Downloading Phi-3-mini model...")
    console.print(f"URL: {url}")
    console.print(f"Destination: {model_path}")
    
    try:
        with requests.get(url, stream=True) as response:
            response.raise_for_status()
            total_size = int(response.headers.get('content-length', 0))
            
            with Progress(
                "[progress.description]{task.description}",
                BarColumn(),
                "[progress.percentage]{task.percentage:>3.0f}%",
                DownloadColumn(),
                TaskProgressColumn(),
                console=console,
            ) as progress:
                
                download_task = progress.add_task(
                    "Downloading...", 
                    total=total_size
                )
                
                with open(model_path, 'wb') as file:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            file.write(chunk)
                            progress.update(download_task, advance=len(chunk))
        
        console.print(f"✅ Model downloaded successfully: {model_path}")
        return model_path
        
    except requests.RequestException as e:
        console.print(f"❌ Error downloading model: {e}")
        if model_path.exists():
            model_path.unlink()  # Remove partial download
        raise
    except KeyboardInterrupt:
        console.print("\n⚠️  Download interrupted by user")
        if model_path.exists():
            model_path.unlink()  # Remove partial download
        raise

def verify_model(model_path: Path):
    """Verify the downloaded model"""
    if not model_path.exists():
        raise FileNotFoundError(f"Model file not found: {model_path}")
    
    file_size = model_path.stat().st_size
    size_mb = file_size / (1024 * 1024)
    
    console.print(f"📊 Model verification:")
    console.print(f"   Path: {model_path}")
    console.print(f"   Size: {size_mb:.1f} MB")
    
    # Basic size check (Phi-3-mini Q4 should be around 2-3GB)
    if size_mb < 1000:  # Less than 1GB is suspicious
        console.print("⚠️  Warning: Model file seems too small")
    else:
        console.print("✅ Model file size looks correct")

def main():
    """Main setup function"""
    console.print("🚀 Setting up Phi-3-mini model for Content Catalyst AI")
    console.print()
    
    try:
        # Create models directory
        models_dir = create_models_directory()
        console.print(f"📁 Models directory: {models_dir.absolute()}")
        
        # Download model
        model_path = download_model(PHI3_MINI_URL, MODEL_FILENAME, models_dir)
        
        # Verify model
        verify_model(model_path)
        
        console.print()
        console.print("🎉 Model setup completed successfully!")
        console.print(f"Model location: {model_path.absolute()}")
        console.print()
        console.print("Next steps:")
        console.print("1. Run the API server: python -m app.api.main")
        console.print("2. Start the UI: streamlit run ui/app.py")
        
    except Exception as e:
        console.print(f"❌ Setup failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())