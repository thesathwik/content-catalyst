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

## 🏗️ Architecture

```
Content Catalyst AI
├── 🎨 User Interface (Streamlit)
├── 🔌 API Layer (FastAPI)
├── 🧠 AI Services
│   ├── Content Generation (Drafter)
│   ├── Brand Learning (BrandLearner)
│   ├── Market Analysis (MarketAnalyzer)
│   ├── Content Analysis (ContentAnalyzer)
│   └── Content Atomization (Atomizer)
├── 🔄 Retraining System
│   ├── LoRA Fine-tuning
│   ├── User Edit Collection
│   ├── Model Evaluation
│   └── Version Management
├── 📊 Database (SQLModel)
└── 🖥️ CLI Interface (Click + Rich)
```

## 🚀 Quick Start

### 1. Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/content-catalyst-ai.git
cd content-catalyst-ai

# Install dependencies
pip install -r requirements.txt

# Setup models
make setup-models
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

## 📖 Documentation

### 📚 **Comprehensive Guides**
- [🚀 Quick Start Guide](README_CLI.md) - Get up and running quickly
- [🖥️ CLI Documentation](cli_documentation.md) - Complete CLI reference
- [🔄 Retraining Guide](retraining_documentation.md) - LoRA fine-tuning
- [🔌 API Documentation](api_documentation.md) - REST API reference
- [🎨 Dashboard Guide](dashboard_documentation.md) - UI documentation

### 🛠️ **Service Documentation**
- [📝 Content Generation](content_drafter_service.md) - Content creation service
- [🎯 Brand Learning](brand_learning_service.md) - Brand voice analysis
- [📊 Market Analysis](market_analyzer_service.md) - Competitor monitoring
- [🔍 Content Analysis](content_analyzer_service.md) - Content optimization
- [✂️ Content Atomization](content_atomizer_service.md) - Multi-platform content
- [⏰ Automated Scheduling](automated_scheduler_service.md) - Task automation

## 🧪 Testing

### Comprehensive Test Suite

```bash
# Run all tests
make test

# Run specific test categories
make test-unit          # Unit tests
make test-integration   # Integration tests
make test-coverage      # Coverage analysis
make test-lint          # Code linting
make test-type          # Type checking
make test-security      # Security analysis
make test-performance   # Performance tests

# Quick test
make test-quick
```

### Test Coverage
- **Unit Tests**: All services, CLI, API endpoints
- **Integration Tests**: End-to-end workflows
- **Performance Tests**: Load and response time testing
- **Security Tests**: Vulnerability scanning
- **Code Quality**: Linting, type checking, coverage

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

### Testing
```bash
make test             # Run all tests
make test-unit        # Unit tests only
make test-coverage    # Coverage analysis
make test-lint        # Code linting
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
├── 📁 tests/                 # Test suite
│   ├── test_main_cli.py     # CLI tests
│   ├── test_retraining.py   # Retraining tests
│   ├── test_services.py     # Service tests
│   ├── test_api.py          # API tests
│   └── run_tests.py         # Test runner
├── 📁 docs/                  # Documentation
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
ENVIRONMENT="development"
DEBUG=true

# Database
DATABASE_URL="sqlite:///./contentai.db"

# Models
MODELS_DIR="models"
PHI3_MODEL="phi3-mini-4k-instruct-q4.gguf"

# API
API_HOST="127.0.0.1"
API_PORT=8000

# Dashboard
DASHBOARD_PORT=8501
```

### Configuration Files
- `config/retraining_config.json` - LoRA training configuration
- `competitor_configs.json` - Competitor monitoring settings
- `.env` - Environment variables (create from `.env.example`)

## 🚀 Deployment

### Development
```bash
# Complete setup
make dev-setup

# Start services
make run-both

# Run tests
make test
```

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

## 🤝 Contributing

### Development Setup
```bash
# Fork and clone
git clone https://github.com/yourusername/content-catalyst-ai.git
cd content-catalyst-ai

# Setup development environment
make dev-setup

# Run tests
make test-all

# Create feature branch
git checkout -b feature/your-feature

# Make changes and test
make test

# Commit and push
git commit -m "Add your feature"
git push origin feature/your-feature
```

### Code Quality
- Follow PEP 8 style guidelines
- Add tests for new features
- Update documentation
- Run `make test-all` before submitting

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

### Security Testing
```bash
# Run security analysis
make test-security

# Check for vulnerabilities
python -m bandit -r app/ cli/ scripts/
```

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
1. **Documentation**: Check the comprehensive docs in `docs/`
2. **CLI Help**: `python cli/launcher.py help`
3. **Interactive Mode**: `python cli/launcher.py interactive`
4. **Issues**: Create an issue on GitHub
5. **Discussions**: Use GitHub Discussions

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

- **Project**: [GitHub Repository](https://github.com/yourusername/content-catalyst-ai)
- **Issues**: [GitHub Issues](https://github.com/yourusername/content-catalyst-ai/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/content-catalyst-ai/discussions)

---

**Content Catalyst AI** - Revolutionizing content creation with AI 🚀 