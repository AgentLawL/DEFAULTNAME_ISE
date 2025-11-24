# Docker Quick Start Guide

## 🐳 2-Minute Docker Setup

The fastest way to run ISE is with Docker! No Python installation, no dependency management.

---

## Prerequisites

- **Docker Desktop** installed ([Download](https://www.docker.com/products/docker-desktop))
- **Docker Compose** included with Docker Desktop

---

## 🚀 Quick Start (3 Commands)

### 1. Build the Docker Image
```bash
docker-compose build
```
This takes ~2-3 minutes (only needed once).

### 2. Start the Container
```bash
docker-compose up -d
```
The `-d` flag runs it in the background (detached mode).

### 3. Open Your Browser
Visit: **http://localhost:8000**

**That's it!** Your ISE is running with:
- ✅ Beautiful web UI
- ✅ Full backend services
- ✅ Persistent data storage
- ✅ Mock data (no API keys required)

---

## 🎯 Using Your ISE

### Web UI (Recommended)
Open **http://localhost:8000** in your browser and:
- 🔍 Type any search query
- 📋 Switch to "Multi-Step" mode for complex queries
- 📁 Drag & drop files to upload documents
- ⚡ Click quick action buttons for examples

### API Access (Alternative)
```bash
# Check health
curl http://localhost:8000/health

# Search
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Weather in Tokyo"}'

# Upload document
curl -X POST http://localhost:8000/upload \
  -F "file=@your_document.pdf"

# Multi-step workflow
curl -X POST http://localhost:8000/workflow \
  -H "Content-Type: application/json" \
  -d '{"query": "Compare NVIDIA and AMD stock prices"}'
```

---

## 🛠️ Docker Commands Reference

### Start/Stop Container
```bash
# Start (in background)
docker-compose up -d

# Start (with logs visible)
docker-compose up

# Stop
docker-compose down

# Restart
docker-compose restart
```

### View Logs
```bash
# Follow logs in real-time
docker-compose logs -f

# View last 100 lines
docker-compose logs --tail=100

# View specific service logs
docker-compose logs nlp_ise
```

### Check Status
```bash
# List running containers
docker-compose ps

# Check health
curl http://localhost:8000/health
```

### Rebuild After Changes
```bash
# Rebuild and restart
docker-compose up -d --build

# Force full rebuild (no cache)
docker-compose build --no-cache
docker-compose up -d
```

### Clean Up
```bash
# Stop and remove container
docker-compose down

# Remove container + volumes (deletes all data!)
docker-compose down -v

# Remove image
docker rmi nlp_ise
```

---

## 📂 Data Persistence

Your data is automatically persisted in `./data/`:

```bash
data/
├── chroma/      # Vector database (RAG documents)
├── uploads/     # Uploaded files
└── test_docs/   # Test documents (if created)
```

**Important:**
- ✅ Data survives container restarts
- ✅ Data survives `docker-compose down`
- ⚠️ Data deleted if you run `docker-compose down -v`

---

## 🔑 Configure API Keys (Optional)

ISE works perfectly with **mock data** by default. To use real APIs:

### Option 1: Environment Variables (Recommended)
```bash
# Create .env file
cat > .env << 'EOF'
DEEPSEEK_API_KEY=your_deepseek_key
WEATHER_API_KEY=your_weather_key
FINANCE_API_KEY=your_finance_key
SERPAPI_KEY=your_serpapi_key
EOF

# Restart container to apply
docker-compose down
docker-compose up -d
```

### Option 2: Edit docker-compose.yml
Edit [docker-compose.yml](docker-compose.yml):
```yaml
environment:
  - DEEPSEEK_API_KEY=your_actual_key_here
  - WEATHER_API_KEY=your_actual_key_here
  - FINANCE_API_KEY=your_actual_key_here
  - SERPAPI_KEY=your_actual_key_here
```

Then restart:
```bash
docker-compose down
docker-compose up -d
```

### Where to Get API Keys
- **Weather:** https://openweathermap.org/api (Free - 1,000 calls/day)
- **Finance:** https://www.alphavantage.co/support/#api-key (Free - 500 calls/day)
- **DeepSeek:** https://platform.deepseek.com/ (Optional - LLM for advanced workflows)
- **SerpAPI:** https://serpapi.com/ (Optional - DuckDuckGo works without this)

---

## 🐛 Troubleshooting

### Port 8000 Already in Use
```bash
# Find what's using port 8000
lsof -i :8000

# Kill the process (replace PID)
kill -9 <PID>

# Or change port in docker-compose.yml
ports:
  - "8080:8000"  # Use port 8080 instead
```

### Container Won't Start
```bash
# Check logs for errors
docker-compose logs

# Check if Docker is running
docker ps

# Rebuild from scratch
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

### Build Fails
```bash
# Check Docker disk space
docker system df

# Clean up old images/containers
docker system prune -a

# Retry build
docker-compose build
```

### Can't Access UI
```bash
# Check container is running
docker-compose ps

# Check health endpoint
curl http://localhost:8000/health

# Check logs for startup errors
docker-compose logs nlp_ise
```

### Upload Fails
The `./data` directory is mounted as a volume. Make sure:
```bash
# Create data directory if missing
mkdir -p data/uploads data/chroma

# Check permissions
ls -la data/
```

---

## 📊 Example Usage

### 1. Weather Query
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the weather in Tokyo?"}'
```

**Response:**
```json
{
  "query": "What is the weather in Tokyo?",
  "source": "api",
  "results": [{
    "city": "Tokyo",
    "temperature": 18,
    "description": "Clear sky",
    "humidity": 65
  }],
  "search_time": 0.002
}
```

### 2. Stock Price
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "NVIDIA stock price"}'
```

### 3. Upload Document
```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@/path/to/your/document.pdf"
```

**Response:**
```json
{
  "status": "success",
  "filename": "document.pdf",
  "chunks_added": 5,
  "total_documents": 5
}
```

### 4. Search Uploaded Document
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "What is in my document?"}'
```

### 5. Multi-Step Workflow
```bash
curl -X POST http://localhost:8000/workflow \
  -H "Content-Type: application/json" \
  -d '{"query": "Compare NVIDIA and AMD stock prices"}'
```

---

## 🎨 Web UI Features

Access the beautiful Perplexica-inspired UI at **http://localhost:8000**:

### Features
- 🔍 **Smart Search** - Auto-routes to RAG/API/Web
- 📋 **Multi-Step Mode** - Complex query workflows
- 📁 **Drag & Drop Upload** - Easy document management
- ⚡ **Quick Actions** - Example queries
- 🎨 **Dark Theme** - Modern, clean interface
- 📊 **Source Badges** - Color-coded results (RAG/API/Web)
- ⏱️ **Performance Metrics** - Search time display

See [UI_GUIDE.md](UI_GUIDE.md) for detailed UI documentation.

---

## 🚢 Production Deployment

### Deploy to Cloud

#### Docker Hub
```bash
# Tag image
docker tag nlp_ise yourusername/ise:latest

# Push to Docker Hub
docker push yourusername/ise:latest

# Deploy on remote server
docker pull yourusername/ise:latest
docker run -d -p 8000:8000 --name ise yourusername/ise:latest
```

#### Cloud Platforms
- **AWS ECS:** Use docker-compose.yml
- **Google Cloud Run:** Deploy container directly
- **Azure Container Instances:** One-click deployment
- **DigitalOcean App Platform:** Git integration

### Environment Variables for Production
```bash
# Production .env
DEEPSEEK_API_KEY=prod_key_here
WEATHER_API_KEY=prod_key_here
FINANCE_API_KEY=prod_key_here
HOST=0.0.0.0
PORT=8000
DEBUG=False
```

---

## 📈 Performance

### Container Resource Usage
- **CPU:** ~0.5-1 core (during searches)
- **Memory:** ~2-3 GB (models loaded)
- **Disk:** ~2 GB (base image + models)
- **Startup Time:** ~30 seconds

### Optimize Performance
```yaml
# docker-compose.yml
services:
  nlp_ise:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G
        reservations:
          cpus: '1'
          memory: 2G
```

---

## 🔄 Update to New Version

```bash
# Pull latest code
git pull origin main

# Rebuild container
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# Verify version
curl http://localhost:8000/
```

---

## 🎯 Common Workflows

### Daily Development
```bash
# Start ISE
docker-compose up -d

# View logs
docker-compose logs -f

# Make code changes...

# Restart to apply changes
docker-compose restart

# Stop when done
docker-compose down
```

### Reset Everything
```bash
# Stop and remove all data
docker-compose down -v

# Remove image
docker rmi nlp_ise

# Fresh start
docker-compose build
docker-compose up -d
```

### Backup Data
```bash
# Backup data directory
tar -czf ise-backup-$(date +%Y%m%d).tar.gz data/

# Restore
tar -xzf ise-backup-YYYYMMDD.tar.gz
```

---

## 📚 Additional Documentation

- **[README.md](README.md)** - Complete feature overview
- **[UI_GUIDE.md](UI_GUIDE.md)** - Web interface guide
- **[API_INTEGRATION_GUIDE.md](API_INTEGRATION_GUIDE.md)** - External API setup
- **[PROJECT_COMPLETE.md](PROJECT_COMPLETE.md)** - Project summary
- **[SCREENSHOTS.md](SCREENSHOTS.md)** - Visual tour

---

## 🎉 You're All Set!

Your ISE is now running in Docker with:
- ✅ Zero Python setup required
- ✅ Isolated environment
- ✅ Persistent data storage
- ✅ Easy deployment
- ✅ Production-ready configuration

**Access your ISE:** http://localhost:8000

**Questions?** Check the documentation files or [open an issue](https://github.com/yourusername/NLP_ISE/issues).

---

## Alternative: Non-Docker Setup

If you prefer running without Docker:

```bash
# Install Python dependencies
pip install -r requirements.txt

# Start server
python main.py

# Access at http://localhost:8000
```

See the original README.md for non-Docker instructions.
