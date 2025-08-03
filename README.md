# Content Catalyst AI

**Intelligent Content Generation & Management Platform**

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.25+-red.svg)](https://streamlit.io)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 🚀 Overview

Content Catalyst AI is a comprehensive platform that combines artificial intelligence with content management to revolutionize how businesses create, optimize, and distribute content. Built with modern Python technologies, it provides intelligent content generation, brand voice learning, market analysis, and continuous model improvement through user feedback.

## ✨ Key Features

### 🤖 **AI-Powered Content Generation**
- **Multi-format Support**: Articles, blogs, social media posts, emails
- **Brand Voice Integration**: Learn and apply your unique brand voice
- **Smart Optimization**: SEO, readability, and engagement optimization
- **Content Atomization**: Break down long-form content into platform-specific pieces

### 🎯 **Brand Voice Learning**
- **Website Analysis**: Automatically learn brand voice from company websites
- **Voice Characteristics**: Tone, style, themes, and messaging patterns
- **Continuous Learning**: Improve brand voice understanding over time
- **Multi-brand Support**: Manage multiple brand profiles

### 📊 **Market Intelligence**
- **Competitor Analysis**: Monitor and analyze competitor content strategies
- **Trend Detection**: Identify emerging market trends and opportunities
- **Automated Monitoring**: Set up continuous competitor tracking
- **Insight Generation**: AI-powered market insights and recommendations

### 🔄 **Continuous Learning**
- **LoRA Fine-tuning**: Parameter-efficient model adaptation
- **User Feedback Integration**: Learn from content edits and improvements
- **Model Versioning**: Track and manage model improvements
- **Performance Monitoring**: Real-time model performance tracking

### 🖥️ **Rich CLI Interface**
- **Comprehensive Commands**: Full system control from command line
- **Interactive Mode**: User-friendly interactive interface
- **Live Dashboard**: Real-time monitoring and analytics
- **Automation Ready**: Perfect for scripts and CI/CD pipelines

## 🚀 Quick Start

### 1. Installation

```bash
# Clone the repository
git clone https://github.com/thesathwik/content-catalyst.git
cd content-catalyst

# Quick setup (recommended)
python setup.py

# Or manual setup
pip install -r requirements.txt
python scripts/setup_models.py
```

### 2. Start Services

```bash
# Start API server
make run-api

# Start dashboard (in another terminal)
make run-dashboard

# Or use CLI
python cli/launcher.py status
```

### 3. Generate Your First Content

```bash
# Using CLI
python cli/launcher.py content generate -t "AI in Marketing" -y article -l 800

# Using interactive mode
python cli/launcher.py interactive
```

## 🖥️ CLI Commands

### Quick Commands
```bash
# System status
python cli/launcher.py status

# Interactive mode
python cli/launcher.py interactive

# Help
python cli/launcher.py help
```

### Content Generation
```bash
# Generate article
python cli/launcher.py content generate -t "Topic" -y article -l 800

# Atomize content
python cli/launcher.py content atomize article.txt -p twitter linkedin
```

### Brand Learning
```bash
# Learn brand voice
python cli/launcher.py brand learn -n "Company" -u "https://company.com"

# List brands
python cli/launcher.py brand list
```

### Market Analysis
```bash
# Analyze competitor
python cli/launcher.py market analyze -c "Competitor" -u "https://competitor.com"

# Get insights
python cli/launcher.py market insights -d 7
```

### Retraining
```bash
# Start training
python cli/launcher.py retrain train --config standard --days 30 --evaluate

# Check status
python cli/launcher.py retrain status
```

### Monitoring
```bash
# Show dashboard
python cli/launcher.py dashboard show

# Live dashboard
python cli/launcher.py dashboard live -r 30

# System health
python cli/launcher.py dashboard system-health
```

## 🔧 Makefile Commands

### Development
```bash
make install          # Install dependencies
make install-ml       # Install ML dependencies
make setup-models     # Download AI models
make dev-setup        # Complete development setup
```

### Services
```bash
make run-api          # Start API server
make run-dashboard    # Start dashboard
make run-both         # Start both services
```

### CLI Operations
```bash
make cli-help         # Show CLI help
make cli-status       # System status
make cli-interactive  # Interactive mode
```

### Content Operations
```bash
make content-generate # Generate sample content
make content-atomize  # Atomize content
make brand-learn      # Learn brand voice
make market-analyze   # Analyze competitor
```

### Retraining
```bash
make retrain          # Standard training
make retrain-quick    # Quick training
make retrain-status   # Check status
```

### Dashboard
```bash
make dashboard-show   # Show dashboard
make dashboard-live   # Live dashboard
make dashboard-analytics # Analytics
make dashboard-health # Health check
```

## 🏗️ Project Structure

```
content-catalyst/
├── 📁 app/                    # Main application
│   ├── 📁 api/               # FastAPI endpoints
│   ├── 📁 core/              # Core functionality
│   ├── 📁 services/          # AI services
│   └── 📁 utils/             # Utilities
├── 📁 cli/                   # Command-line interface
│   ├── main_cli.py          # Main CLI
│   ├── retrain_cli.py       # Retraining CLI
│   ├── dashboard_cli.py     # Dashboard CLI
│   └── launcher.py          # Unified launcher
├── 📁 scripts/               # Scripts and utilities
│   ├── retrain.py           # Retraining script
│   └── setup_models.py      # Model setup
├── 📁 ui/                    # Streamlit dashboard
├── 📁 config/                # Configuration files
├── 📁 models/                # AI models
├── 📁 logs/                  # Application logs
└── 📁 chroma_db/            # Vector database
```

## 🔧 Configuration

### Environment Variables
```bash
# Application
APP_NAME="Content Catalyst AI"
ENVIRONMENT="production"
DEBUG=false

# Database
DATABASE_URL="sqlite:///./contentai.db"

# Models
MODELS_DIR="models"
PHI3_MODEL="phi3-mini-4k-instruct-q4.gguf"

# API
API_HOST="0.0.0.0"
API_PORT=8000

# Dashboard
DASHBOARD_PORT=8501
```

### Configuration Files
- `config/retraining_config.json` - LoRA training configuration
- `competitor_configs.json` - Competitor monitoring settings
- `.env` - Environment variables (create from `.env.example`)

## 🚀 Deployment

### Production
```bash
# Production deployment
make prod-deploy

# Or manual steps
pip install -r requirements.txt
make setup-models
python start_api.py &
python start_dashboard.py &
```

### Docker (Coming Soon)
```bash
# Build and run with Docker
docker build -t content-catalyst-ai .
docker run -p 8000:8000 -p 8501:8501 content-catalyst-ai
```

## 📊 Performance

### Benchmarks
- **Content Generation**: ~2-5 seconds per article
- **Brand Learning**: ~30-60 seconds per website
- **Market Analysis**: ~1-3 minutes per competitor
- **LoRA Training**: ~10-30 minutes (depending on data size)

### Scalability
- **Concurrent Users**: 100+ simultaneous users
- **Database**: SQLite for development, PostgreSQL for production
- **Caching**: Redis integration for improved performance
- **Load Balancing**: Horizontal scaling support

## 🔒 Security

### Security Features
- **Input Validation**: Comprehensive request validation
- **SQL Injection Protection**: Parameterized queries
- **XSS Protection**: Content sanitization
- **Rate Limiting**: API rate limiting (configurable)
- **Authentication**: JWT-based authentication (optional)

## 📈 Monitoring

### Health Checks
```bash
# API health
curl http://localhost:8000/api/v1/health

# System status
python cli/launcher.py status

# Dashboard health
python cli/launcher.py dashboard system-health
```

### Logging
- **Application Logs**: `logs/app.log`
- **Error Logs**: `logs/error.log`
- **Access Logs**: `logs/access.log`
- **Training Logs**: `logs/training.log`

## 🆘 Support

### Getting Help
1. **CLI Help**: `python cli/launcher.py help`
2. **Interactive Mode**: `python cli/launcher.py interactive`
3. **System Status**: `python cli/launcher.py status`
4. **Issues**: Create an issue on GitHub

### Troubleshooting
```bash
# Check system status
python cli/launcher.py status

# Verify database
python cli/launcher.py db stats

# Test configuration
python cli/launcher.py config

# Run diagnostics
python cli/launcher.py dashboard system-health
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Microsoft Phi-3**: Base language model
- **FastAPI**: Modern web framework
- **Streamlit**: Rapid web app development
- **SQLModel**: Modern database ORM
- **PEFT**: Parameter-efficient fine-tuning
- **Rich**: Beautiful terminal output

## 📞 Contact

- **Project**: [GitHub Repository](https://github.com/thesathwik/content-catalyst)
- **Issues**: [GitHub Issues](https://github.com/thesathwik/content-catalyst/issues)
- **Discussions**: [GitHub Discussions](https://github.com/thesathwik/content-catalyst/discussions)

---

**Content Catalyst AI** - Revolutionizing content creation with AI 🚀
