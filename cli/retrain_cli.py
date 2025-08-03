#!/usr/bin/env python3
"""
Content Catalyst AI - Retraining CLI
Command-line interface for LoRA fine-tuning from user edits
"""

import click
import json
from pathlib import Path
from datetime import datetime
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from scripts.retrain import main as retrain_main, TrainingConfig
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt, Confirm
from rich import box

console = Console()

@click.group()
def cli():
    """Content Catalyst AI - Retraining CLI"""
    pass

@cli.command()
@click.option('--config', '-c', default='standard', 
              type=click.Choice(['quick', 'standard', 'extensive']),
              help='Training configuration preset')
@click.option('--days', '-d', default=30, help='Days of edits to collect')
@click.option('--evaluate', '-e', is_flag=True, help='Run evaluation after training')
@click.option('--force', '-f', is_flag=True, help='Force training even with few edits')
@click.option('--model', '-m', default='phi3_mini',
              type=click.Choice(['phi3_mini', 'phi3_small']),
              help='Base model to fine-tune')
def train(config, days, evaluate, force, model):
    """Start LoRA fine-tuning from user edits"""
    
    console.print(Panel.fit(
        f"[bold blue]Content Catalyst AI - LoRA Fine-tuning[/bold blue]\n"
        f"Configuration: {config}\n"
        f"Model: {model}\n"
        f"Days of edits: {days}",
        border_style="blue"
    ))
    
    # Load configuration
    config_path = Path(__file__).parent.parent / "config" / "retraining_config.json"
    
    if not config_path.exists():
        console.print("❌ Configuration file not found")
        return
    
    with open(config_path) as f:
        configs = json.load(f)
    
    # Get training config
    train_config = configs["retraining_configs"][config]
    model_config = configs["model_configs"][model]
    
    # Create TrainingConfig
    training_config = TrainingConfig(
        lora_r=train_config["lora_r"],
        lora_alpha=train_config["lora_alpha"],
        lora_dropout=train_config["lora_dropout"],
        learning_rate=train_config["learning_rate"],
        num_epochs=train_config["num_epochs"],
        batch_size=train_config["batch_size"],
        gradient_accumulation_steps=train_config["gradient_accumulation_steps"],
        warmup_steps=train_config["warmup_steps"],
        max_seq_length=train_config["max_seq_length"],
        min_edit_length=train_config["min_edit_length"],
        max_edit_length=train_config["max_edit_length"],
        base_model_name=model_config["base_model_name"],
        target_modules=model_config["target_modules"]
    )
    
    # Prepare arguments for retrain script
    import argparse
    args = argparse.Namespace()
    args.days = days
    args.epochs = training_config.num_epochs
    args.batch_size = training_config.batch_size
    args.learning_rate = training_config.learning_rate
    args.evaluate = evaluate
    args.force = force
    
    # Run training
    try:
        retrain_main()
    except Exception as e:
        console.print(f"❌ Training failed: {e}")
        raise

@cli.command()
def status():
    """Show retraining status and model versions"""
    
    console.print(Panel.fit(
        "[bold blue]Content Catalyst AI - Retraining Status[/bold blue]",
        border_style="blue"
    ))
    
    # Import here to avoid circular imports
    from app.core.database import get_session
    from app.core.models import ModelVersion, UserEdit
    
    with get_session() as session:
        # Get model versions
        model_versions = session.query(ModelVersion).order_by(
            ModelVersion.training_date.desc()
        ).limit(10).all()
        
        # Get edit statistics
        total_edits = session.query(UserEdit).count()
        unused_edits = session.query(UserEdit).filter(
            UserEdit.is_used_for_training == False
        ).count()
        
        # Create status table
        table = Table(title="Model Versions", box=box.ROUNDED)
        table.add_column("Version", style="cyan")
        table.add_column("Base Model", style="magenta")
        table.add_column("Training Data", style="green")
        table.add_column("Training Date", style="yellow")
        table.add_column("Status", style="bold")
        table.add_column("Performance", style="blue")
        
        for version in model_versions:
            status_style = "green" if version.is_active else "dim"
            status_text = "✅ Active" if version.is_active else "⏸️  Inactive"
            
            metrics = json.loads(version.performance_metrics or "{}")
            perf_text = f"PPL: {metrics.get('avg_perplexity', 'N/A'):.3f}" if metrics else "N/A"
            
            table.add_row(
                version.version_name,
                version.base_model,
                str(version.training_data_count),
                version.training_date.strftime("%Y-%m-%d %H:%M"),
                status_text,
                perf_text
            )
        
        console.print(table)
        
        # Edit statistics
        edit_table = Table(title="Edit Statistics", box=box.ROUNDED)
        edit_table.add_column("Metric", style="cyan")
        edit_table.add_column("Count", style="green")
        
        edit_table.add_row("Total Edits", str(total_edits))
        edit_table.add_row("Unused Edits", str(unused_edits))
        edit_table.add_row("Used Edits", str(total_edits - unused_edits))
        
        console.print(edit_table)

@cli.command()
@click.option('--version', '-v', help='Model version to activate')
def activate(version):
    """Activate a specific model version"""
    
    if not version:
        console.print("❌ Please specify a model version with --version")
        return
    
    from app.core.database import get_session
    from app.core.models import ModelVersion
    
    with get_session() as session:
        # Find the model version
        model_version = session.query(ModelVersion).filter(
            ModelVersion.version_name == version
        ).first()
        
        if not model_version:
            console.print(f"❌ Model version '{version}' not found")
            return
        
        # Deactivate current model
        session.query(ModelVersion).filter(
            ModelVersion.is_active == True
        ).update({"is_active": False})
        
        # Activate new model
        model_version.is_active = True
        session.commit()
        
        console.print(f"✅ Activated model version: {version}")

@cli.command()
@click.option('--days', '-d', default=7, help='Days to look back')
def stats(days):
    """Show retraining statistics"""
    
    from app.core.database import get_session
    from app.core.models import UserEdit, ModelVersion
    from datetime import datetime, timedelta
    
    cutoff_date = datetime.utcnow() - timedelta(days=days)
    
    with get_session() as session:
        # Recent edits
        recent_edits = session.query(UserEdit).filter(
            UserEdit.created_at >= cutoff_date
        ).count()
        
        # Recent model versions
        recent_models = session.query(ModelVersion).filter(
            ModelVersion.training_date >= cutoff_date
        ).count()
        
        # Edit types distribution
        edit_types = session.query(UserEdit.edit_type).filter(
            UserEdit.created_at >= cutoff_date
        ).all()
        
        edit_type_counts = {}
        for edit_type in edit_types:
            edit_type_counts[edit_type[0]] = edit_type_counts.get(edit_type[0], 0) + 1
        
        # Display statistics
        stats_table = Table(title=f"Retraining Statistics (Last {days} days)", box=box.ROUNDED)
        stats_table.add_column("Metric", style="cyan")
        stats_table.add_column("Value", style="green")
        
        stats_table.add_row("New Edits", str(recent_edits))
        stats_table.add_row("New Model Versions", str(recent_models))
        
        console.print(stats_table)
        
        if edit_type_counts:
            type_table = Table(title="Edit Types Distribution", box=box.ROUNDED)
            type_table.add_column("Edit Type", style="cyan")
            type_table.add_column("Count", style="green")
            
            for edit_type, count in edit_type_counts.items():
                type_table.add_row(edit_type, str(count))
            
            console.print(type_table)

@cli.command()
@click.option('--config', '-c', default='config/retraining_config.json',
              help='Configuration file path')
def validate_config(config):
    """Validate retraining configuration"""
    
    config_path = Path(config)
    if not config_path.exists():
        console.print(f"❌ Configuration file not found: {config}")
        return
    
    try:
        with open(config_path) as f:
            configs = json.load(f)
        
        # Validate structure
        required_sections = ["retraining_configs", "model_configs", "evaluation_metrics"]
        for section in required_sections:
            if section not in configs:
                console.print(f"❌ Missing required section: {section}")
                return
        
        # Validate training configs
        for config_name, config_data in configs["retraining_configs"].items():
            required_fields = ["lora_r", "lora_alpha", "learning_rate", "num_epochs"]
            for field in required_fields:
                if field not in config_data:
                    console.print(f"❌ Missing field '{field}' in config '{config_name}'")
                    return
        
        console.print("✅ Configuration file is valid!")
        
        # Show available configs
        config_table = Table(title="Available Training Configurations", box=box.ROUNDED)
        config_table.add_column("Name", style="cyan")
        config_table.add_column("Description", style="green")
        config_table.add_column("Epochs", style="yellow")
        config_table.add_column("Batch Size", style="magenta")
        
        for config_name, config_data in configs["retraining_configs"].items():
            config_table.add_row(
                config_name,
                config_data["description"],
                str(config_data["num_epochs"]),
                str(config_data["batch_size"])
            )
        
        console.print(config_table)
        
    except json.JSONDecodeError as e:
        console.print(f"❌ Invalid JSON in configuration file: {e}")
    except Exception as e:
        console.print(f"❌ Configuration validation failed: {e}")

@cli.command()
def test():
    """Test retraining components"""
    
    console.print(Panel.fit(
        "[bold blue]Testing Retraining Components[/bold blue]",
        border_style="blue"
    ))
    
    try:
        # Import test script
        from test_retraining import main as test_main
        test_main()
    except Exception as e:
        console.print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    cli() 