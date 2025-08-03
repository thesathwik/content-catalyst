#!/usr/bin/env python3
"""
Content Catalyst AI - LoRA Adapter Fine-tuning Script
Learns from user edits to improve content generation quality

This script:
1. Collects user edits from the database
2. Prepares training data in instruction format
3. Fine-tunes a LoRA adapter on the base Phi-3 model
4. Evaluates the fine-tuned model
5. Saves and manages model versions
"""

import os
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import sqlite3
import pandas as pd
import numpy as np

# ML/AI imports
try:
    import torch
    from torch.utils.data import Dataset, DataLoader
    from transformers import (
        AutoTokenizer, AutoModelForCausalLM, 
        TrainingArguments, Trainer,
        DataCollatorForLanguageModeling,
        EarlyStoppingCallback
    )
    from peft import (
        LoraConfig, get_peft_model, 
        TaskType, prepare_model_for_kbit_training
    )
    from datasets import Dataset as HFDataset
    import evaluate
except ImportError as e:
    print(f"❌ Missing required ML dependencies: {e}")
    print("Install with: pip install torch transformers peft datasets evaluate")
    exit(1)

# Local imports
import sys
sys.path.append(str(Path(__file__).parent.parent))

from app.core.config import settings, ModelPaths
from app.core.database import get_session
from app.core.models import UserEdit, ContentDraft, ModelVersion
from app.utils.llm_client import Phi3Client
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel

console = Console()

@dataclass
class TrainingConfig:
    """Configuration for LoRA fine-tuning"""
    # LoRA Configuration
    lora_r: int = 16
    lora_alpha: int = 32
    lora_dropout: float = 0.1
    target_modules: List[str] = None
    
    # Training Configuration
    learning_rate: float = 2e-4
    num_epochs: int = 3
    batch_size: int = 4
    gradient_accumulation_steps: int = 4
    warmup_steps: int = 100
    max_seq_length: int = 2048
    
    # Data Configuration
    min_edit_length: int = 10
    max_edit_length: int = 1000
    train_split: float = 0.8
    validation_split: float = 0.2
    
    # Model Configuration
    base_model_name: str = "microsoft/Phi-3-mini-4k-instruct"
    output_dir: str = "models/lora_adapters"
    
    def __post_init__(self):
        if self.target_modules is None:
            self.target_modules = ["q_proj", "v_proj", "k_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]

class UserEditDataset(Dataset):
    """Dataset for user edits with instruction formatting"""
    
    def __init__(self, data: List[Dict[str, Any]], tokenizer, max_length: int = 2048):
        self.data = data
        self.tokenizer = tokenizer
        self.max_length = max_length
    
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        item = self.data[idx]
        
        # Create instruction format
        instruction = self._create_instruction(item)
        
        # Tokenize
        encoding = self.tokenizer(
            instruction,
            truncation=True,
            max_length=self.max_length,
            padding="max_length",
            return_tensors="pt"
        )
        
        return {
            "input_ids": encoding["input_ids"].flatten(),
            "attention_mask": encoding["attention_mask"].flatten(),
            "labels": encoding["input_ids"].flatten().clone()
        }
    
    def _create_instruction(self, item: Dict[str, Any]) -> str:
        """Create instruction format for training"""
        original = item["original_text"]
        edited = item["edited_text"]
        edit_type = item["edit_type"]
        section = item.get("section", "content")
        
        instruction = f"""<|system|>
You are a content writing assistant. Improve the given text based on the user's editing preferences.
</s>
<|user|>
Please improve this {section} text. The user prefers {edit_type} changes.

Original text:
{original}

Make the requested improvements:
</s>
<|assistant|>
{edited}
</s>"""
        
        return instruction

class EditDataCollector:
    """Collects and prepares user edit data for training"""
    
    def __init__(self, min_edit_length: int = 10, max_edit_length: int = 1000):
        self.min_edit_length = min_edit_length
        self.max_edit_length = max_edit_length
    
    def collect_edits(self, days_back: int = 30) -> List[Dict[str, Any]]:
        """Collect user edits from the database"""
        console.print(f"📊 Collecting user edits from the last {days_back} days...")
        
        with get_session() as session:
            # Get edits from the last N days
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            edits = session.query(UserEdit).filter(
                UserEdit.created_at >= cutoff_date,
                UserEdit.is_used_for_training == False
            ).all()
            
            console.print(f"✅ Found {len(edits)} new edits")
            
            # Convert to training format
            training_data = []
            for edit in edits:
                if self._is_valid_edit(edit):
                    training_data.append({
                        "original_text": edit.original_text,
                        "edited_text": edit.edited_text,
                        "edit_type": edit.edit_type,
                        "section": edit.section,
                        "edit_id": edit.id
                    })
            
            console.print(f"✅ Prepared {len(training_data)} valid training examples")
            return training_data
    
    def _is_valid_edit(self, edit: UserEdit) -> bool:
        """Check if edit is valid for training"""
        if not edit.original_text or not edit.edited_text:
            return False
        
        if len(edit.original_text) < self.min_edit_length:
            return False
        
        if len(edit.edited_text) > self.max_edit_length:
            return False
        
        # Skip if original and edited are too similar
        similarity = self._calculate_similarity(edit.original_text, edit.edited_text)
        if similarity > 0.95:
            return False
        
        return True
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate simple text similarity"""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union)

class LoRATrainer:
    """Handles LoRA fine-tuning process"""
    
    def __init__(self, config: TrainingConfig):
        self.config = config
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        console.print(f"🚀 Using device: {self.device}")
        
        # Create output directory
        self.output_dir = Path(config.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def prepare_model_and_tokenizer(self):
        """Load and prepare the base model and tokenizer"""
        console.print("🔄 Loading base model and tokenizer...")
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.config.base_model_name,
            trust_remote_code=True
        )
        
        # Add padding token if not present
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        
        # Load base model
        self.model = AutoModelForCausalLM.from_pretrained(
            self.config.base_model_name,
            torch_dtype=torch.float16 if self.device.type == "cuda" else torch.float32,
            device_map="auto" if self.device.type == "cuda" else None,
            trust_remote_code=True
        )
        
        # Prepare for LoRA training
        self.model = prepare_model_for_kbit_training(self.model)
        
        # Configure LoRA
        lora_config = LoraConfig(
            r=self.config.lora_r,
            lora_alpha=self.config.lora_alpha,
            target_modules=self.config.target_modules,
            lora_dropout=self.config.lora_dropout,
            bias="none",
            task_type=TaskType.CAUSAL_LM,
        )
        
        # Apply LoRA
        self.model = get_peft_model(self.model, lora_config)
        self.model.print_trainable_parameters()
        
        console.print("✅ Model and tokenizer prepared")
    
    def prepare_datasets(self, training_data: List[Dict[str, Any]]):
        """Prepare training and validation datasets"""
        console.print("🔄 Preparing datasets...")
        
        # Split data
        np.random.shuffle(training_data)
        split_idx = int(len(training_data) * self.config.train_split)
        
        train_data = training_data[:split_idx]
        val_data = training_data[split_idx:]
        
        console.print(f"📊 Training examples: {len(train_data)}")
        console.print(f"📊 Validation examples: {len(val_data)}")
        
        # Create datasets
        self.train_dataset = UserEditDataset(
            train_data, self.tokenizer, self.config.max_seq_length
        )
        self.val_dataset = UserEditDataset(
            val_data, self.tokenizer, self.config.max_seq_length
        )
    
    def train(self):
        """Execute the training process"""
        console.print("🚀 Starting LoRA fine-tuning...")
        
        # Training arguments
        training_args = TrainingArguments(
            output_dir=str(self.output_dir),
            num_train_epochs=self.config.num_epochs,
            per_device_train_batch_size=self.config.batch_size,
            per_device_eval_batch_size=self.config.batch_size,
            gradient_accumulation_steps=self.config.gradient_accumulation_steps,
            learning_rate=self.config.learning_rate,
            warmup_steps=self.config.warmup_steps,
            logging_steps=10,
            evaluation_strategy="steps",
            eval_steps=50,
            save_steps=100,
            save_total_limit=3,
            load_best_model_at_end=True,
            metric_for_best_model="eval_loss",
            greater_is_better=False,
            report_to=None,  # Disable wandb/tensorboard
            remove_unused_columns=False,
        )
        
        # Initialize trainer
        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=self.train_dataset,
            eval_dataset=self.val_dataset,
            data_collator=DataCollatorForLanguageModeling(
                tokenizer=self.tokenizer,
                mlm=False
            ),
            callbacks=[EarlyStoppingCallback(early_stopping_patience=3)]
        )
        
        # Train
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Training...", total=None)
            trainer.train()
            progress.update(task, completed=True)
        
        # Save the model
        model_path = self.output_dir / f"lora_adapter_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        trainer.save_model(str(model_path))
        self.tokenizer.save_pretrained(str(model_path))
        
        console.print(f"✅ Training completed! Model saved to: {model_path}")
        return str(model_path)

class ModelEvaluator:
    """Evaluates the fine-tuned model"""
    
    def __init__(self, base_model_path: str, lora_adapter_path: str):
        self.base_model_path = base_model_path
        self.lora_adapter_path = lora_adapter_path
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    def evaluate(self, test_data: List[Dict[str, Any]]) -> Dict[str, float]:
        """Evaluate the model on test data"""
        console.print("🔍 Evaluating fine-tuned model...")
        
        # Load models
        tokenizer = AutoTokenizer.from_pretrained(self.lora_adapter_path)
        model = AutoModelForCausalLM.from_pretrained(
            self.lora_adapter_path,
            torch_dtype=torch.float16 if self.device.type == "cuda" else torch.float32,
            device_map="auto" if self.device.type == "cuda" else None,
            trust_remote_code=True
        )
        
        # Evaluation metrics
        metrics = {
            "perplexity": [],
            "edit_accuracy": [],
            "improvement_score": []
        }
        
        for item in test_data[:10]:  # Evaluate on subset
            # Generate with fine-tuned model
            prompt = self._create_evaluation_prompt(item)
            
            inputs = tokenizer(prompt, return_tensors="pt").to(self.device)
            
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=len(tokenizer.encode(item["edited_text"])),
                    temperature=0.7,
                    do_sample=True,
                    pad_token_id=tokenizer.eos_token_id
                )
            
            generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Calculate metrics
            metrics["perplexity"].append(self._calculate_perplexity(model, inputs))
            metrics["edit_accuracy"].append(self._calculate_edit_accuracy(
                item["edited_text"], generated_text
            ))
            metrics["improvement_score"].append(self._calculate_improvement_score(
                item["original_text"], item["edited_text"], generated_text
            ))
        
        # Aggregate metrics
        results = {
            "avg_perplexity": np.mean(metrics["perplexity"]),
            "avg_edit_accuracy": np.mean(metrics["edit_accuracy"]),
            "avg_improvement_score": np.mean(metrics["improvement_score"]),
            "num_evaluated": len(metrics["perplexity"])
        }
        
        console.print(f"📊 Evaluation Results:")
        console.print(f"   Average Perplexity: {results['avg_perplexity']:.4f}")
        console.print(f"   Edit Accuracy: {results['avg_edit_accuracy']:.4f}")
        console.print(f"   Improvement Score: {results['avg_improvement_score']:.4f}")
        
        return results
    
    def _create_evaluation_prompt(self, item: Dict[str, Any]) -> str:
        """Create prompt for evaluation"""
        return f"""<|system|>
You are a content writing assistant. Improve the given text.
</s>
<|user|>
Please improve this text:

{item['original_text']}

Make improvements:
</s>
<|assistant|>"""
    
    def _calculate_perplexity(self, model, inputs) -> float:
        """Calculate perplexity"""
        with torch.no_grad():
            outputs = model(**inputs)
            loss = outputs.loss
            return torch.exp(loss).item()
    
    def _calculate_edit_accuracy(self, target: str, generated: str) -> float:
        """Calculate edit accuracy using simple similarity"""
        target_words = set(target.lower().split())
        generated_words = set(generated.lower().split())
        
        if not target_words:
            return 0.0
        
        intersection = target_words.intersection(generated_words)
        return len(intersection) / len(target_words)
    
    def _calculate_improvement_score(self, original: str, target: str, generated: str) -> float:
        """Calculate improvement score"""
        # Simple heuristic: longer and more diverse text is better
        original_len = len(original.split())
        target_len = len(target.split())
        generated_len = len(generated.split())
        
        # Length improvement
        length_score = min(generated_len / max(original_len, 1), 2.0)
        
        # Diversity improvement (unique words)
        original_unique = len(set(original.lower().split()))
        generated_unique = len(set(generated.lower().split()))
        diversity_score = min(generated_unique / max(original_unique, 1), 2.0)
        
        return (length_score + diversity_score) / 2

class ModelManager:
    """Manages model versions and deployment"""
    
    def __init__(self):
        self.models_dir = Path(settings.models_directory)
        self.models_dir.mkdir(exist_ok=True)
    
    def save_model_version(self, model_path: str, training_data_count: int, 
                          performance_metrics: Dict[str, float]) -> str:
        """Save model version information to database"""
        version_name = f"lora_v{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        with get_session() as session:
            model_version = ModelVersion(
                version_name=version_name,
                base_model=self.config.base_model_name,
                training_data_count=training_data_count,
                model_path=model_path,
                performance_metrics=json.dumps(performance_metrics),
                is_active=False  # Will be activated if better than current
            )
            
            session.add(model_version)
            session.commit()
            
            console.print(f"✅ Model version saved: {version_name}")
            return version_name
    
    def activate_best_model(self, new_metrics: Dict[str, float]) -> bool:
        """Activate the new model if it's better than current"""
        with get_session() as session:
            current_active = session.query(ModelVersion).filter(
                ModelVersion.is_active == True
            ).first()
            
            if not current_active:
                # No active model, activate the new one
                return True
            
            # Compare metrics (lower perplexity is better)
            current_metrics = json.loads(current_active.performance_metrics or "{}")
            
            if "avg_perplexity" in new_metrics and "avg_perplexity" in current_metrics:
                if new_metrics["avg_perplexity"] < current_metrics["avg_perplexity"]:
                    console.print("🎉 New model performs better! Activating...")
                    return True
            
            console.print("📊 New model doesn't improve performance. Keeping current model.")
            return False
    
    def mark_edits_as_used(self, edit_ids: List[int]):
        """Mark edits as used for training"""
        with get_session() as session:
            session.query(UserEdit).filter(
                UserEdit.id.in_(edit_ids)
            ).update({"is_used_for_training": True})
            session.commit()
            
            console.print(f"✅ Marked {len(edit_ids)} edits as used for training")

def main():
    """Main retraining workflow"""
    parser = argparse.ArgumentParser(description="LoRA Fine-tuning from User Edits")
    parser.add_argument("--days", type=int, default=30, help="Days of edits to collect")
    parser.add_argument("--epochs", type=int, default=3, help="Training epochs")
    parser.add_argument("--batch-size", type=int, default=4, help="Batch size")
    parser.add_argument("--learning-rate", type=float, default=2e-4, help="Learning rate")
    parser.add_argument("--evaluate", action="store_true", help="Run evaluation")
    parser.add_argument("--force", action="store_true", help="Force retraining even with few edits")
    
    args = parser.parse_args()
    
    console.print(Panel.fit(
        "[bold blue]Content Catalyst AI - LoRA Fine-tuning[/bold blue]\n"
        "Learning from user edits to improve content generation",
        border_style="blue"
    ))
    
    # Configuration
    config = TrainingConfig(
        num_epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate
    )
    
    try:
        # Step 1: Collect training data
        collector = EditDataCollector()
        training_data = collector.collect_edits(days_back=args.days)
        
        if len(training_data) < 10 and not args.force:
            console.print("⚠️  Not enough training data. Use --force to proceed anyway.")
            return
        
        if len(training_data) == 0:
            console.print("❌ No training data found. Check if there are user edits in the database.")
            return
        
        # Step 2: Prepare model and datasets
        trainer = LoRATrainer(config)
        trainer.prepare_model_and_tokenizer()
        trainer.prepare_datasets(training_data)
        
        # Step 3: Train
        model_path = trainer.train()
        
        # Step 4: Evaluate (optional)
        if args.evaluate:
            evaluator = ModelEvaluator(config.base_model_name, model_path)
            metrics = evaluator.evaluate(training_data)
        else:
            metrics = {"avg_perplexity": 0.0, "avg_edit_accuracy": 0.0, "avg_improvement_score": 0.0}
        
        # Step 5: Save and manage model
        manager = ModelManager()
        version_name = manager.save_model_version(
            model_path, len(training_data), metrics
        )
        
        # Step 6: Activate if better
        if manager.activate_best_model(metrics):
            with get_session() as session:
                # Deactivate current model
                session.query(ModelVersion).filter(
                    ModelVersion.is_active == True
                ).update({"is_active": False})
                
                # Activate new model
                session.query(ModelVersion).filter(
                    ModelVersion.version_name == version_name
                ).update({"is_active": True})
                
                session.commit()
                console.print("✅ New model activated!")
        
        # Step 7: Mark edits as used
        edit_ids = [item["edit_id"] for item in training_data]
        manager.mark_edits_as_used(edit_ids)
        
        console.print(Panel.fit(
            "[bold green]🎉 Fine-tuning completed successfully![/bold green]\n"
            f"Model version: {version_name}\n"
            f"Training examples: {len(training_data)}\n"
            f"Model path: {model_path}",
            border_style="green"
        ))
        
    except Exception as e:
        console.print(f"❌ Training failed: {e}")
        raise

if __name__ == "__main__":
    main()
