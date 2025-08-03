# Content Catalyst AI - Deployment Guide

## 🚀 Quick Deployment

### Option 1: Automated Deployment (Recommended)
```bash
# Run the automated deployment script
python deploy.py
```

### Option 2: Manual Deployment
```bash
# Install dependencies
pip install -r requirements.txt

# Setup models
python scripts/setup_models.py

# Start the application
./start_all.sh
```

### Option 3: Docker Deployment
```bash
# Build and run with Docker Compose
docker-compose up -d
```

## 📋 System Requirements

- **Python**: 3.8 or higher
- **RAM**: Minimum 4GB, Recommended 8GB+
- **Storage**: 2GB+ for models and data
- **OS**: Linux, macOS, or Windows

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the project root:

```bash
# Application
APP_NAME=Content Catalyst AI
ENVIRONMENT=production
DEBUG=false

# Database
DATABASE_URL=sqlite:///./contentai.db

# Models
MODELS_DIR=models
PHI3_MODEL=phi3-mini-4k-instruct-q4.gguf

# API
API_HOST=0.0.0.0
API_PORT=8000

# Dashboard
DASHBOARD_PORT=8501

# Logging
LOG_LEVEL=INFO
```

## 🐳 Docker Deployment

### Using Docker Compose
```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Using Docker directly
```bash
# Build image
docker build -t content-catalyst-ai .

# Run container
docker run -d \
  --name content-catalyst \
  -p 8000:8000 \
  -p 8501:8501 \
  -v $(pwd)/logs:/app/logs \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/chroma_db:/app/chroma_db \
  content-catalyst-ai
```

## 🐧 Linux Systemd Deployment

### Install as a Service
```bash
# Copy service file
sudo cp content-catalyst-ai.service /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable and start service
sudo systemctl enable content-catalyst-ai
sudo systemctl start content-catalyst-ai

# Check status
sudo systemctl status content-catalyst-ai

# View logs
sudo journalctl -u content-catalyst-ai -f
```

## 🌐 Production Considerations

### Security
- Change default ports if needed
- Use HTTPS in production
- Set up proper firewall rules
- Use environment variables for sensitive data

### Performance
- Use a production database (PostgreSQL/MySQL)
- Set up Redis for caching
- Configure proper logging
- Monitor system resources

### Scaling
- Use load balancers for multiple instances
- Set up monitoring and alerting
- Configure backup strategies
- Use container orchestration (Kubernetes)

## 📊 Monitoring

### Health Checks
```bash
# API health
curl http://localhost:8000/api/v1/health

# System status
python cli/launcher.py status

# Dashboard health
python cli/launcher.py dashboard system-health
```

### Logs
- **Application**: `logs/app.log`
- **Errors**: `logs/error.log`
- **Access**: `logs/access.log`

## 🔧 Troubleshooting

### Common Issues

#### Port Already in Use
```bash
# Check what's using the port
lsof -i :8000
lsof -i :8501

# Kill process if needed
kill -9 <PID>
```

#### Permission Issues
```bash
# Make scripts executable
chmod +x start_*.sh

# Fix directory permissions
chmod -R 755 logs models chroma_db
```

#### Model Loading Issues
```bash
# Check model files
ls -la models/

# Re-download models
python scripts/setup_models.py
```

#### Database Issues
```bash
# Check database
python cli/launcher.py db stats

# Reset database (if needed)
rm contentai.db
```

## 📞 Support

For deployment issues:
1. Check the logs in `logs/` directory
2. Run `python cli/launcher.py status`
3. Verify all dependencies are installed
4. Check system resources (CPU, RAM, disk)

## 🎯 Next Steps

After successful deployment:
1. Access the dashboard at http://localhost:8501
2. Test the API at http://localhost:8000/docs
3. Try the CLI: `python cli/launcher.py help`
4. Set up your first brand profile
5. Generate your first content piece 