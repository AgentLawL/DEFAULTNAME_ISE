# Project Restructure Guide

## 📁 New Project Structure

Your ISE codebase has been reorganized into a cleaner, more professional structure with all source code in the `src/` directory.

### Before (Old Structure)
```
NLP_ISE/
├── main.py
├── config.py
├── app/
│   ├── services/
│   └── utils/
├── test_*.py (scattered in root)
├── data/
└── static/
```

### After (New Structure)
```
NLP_ISE/
├── src/                    # All source code
│   ├── __init__.py
│   ├── __main__.py        # Entry point for python -m src
│   ├── main.py            # FastAPI application
│   ├── config.py          # Configuration
│   ├── app/               # Application modules
│   │   ├── services/      # Business logic
│   │   └── utils/         # Utilities
│   └── tests/             # Test files
│       ├── test_rag.py
│       ├── test_api_integration.py
│       └── ...
├── data/                  # Data storage (persistent)
├── static/                # Frontend assets
├── Dockerfile             # Updated for new structure
├── docker-compose.yml
├── requirements.txt
└── *.md                   # Documentation
```

---

## 🚀 Running the Application

### Method 1: As a Python Module (Recommended)
```bash
# From project root
python -m src
```

This is now the standard way to run ISE!

### Method 2: Docker (Updated)
```bash
docker-compose build
docker-compose up -d
```

The Dockerfile has been updated to work with the new structure.

---

## 📝 Key Changes

### 1. **All Code in `src/`**
- ✅ Better organization
- ✅ Clear separation of source code from data/docs
- ✅ Industry standard structure
- ✅ Easier to package and distribute

### 2. **Updated Imports**
All imports now use relative imports within the src package:

**Before:**
```python
import config
from app.services.rag_service import RAGService
```

**After:**
```python
from . import config
from .app.services.rag_service import RAGService
```

### 3. **Path Resolution**
Updated paths to work from the new structure:

**config.py:**
```python
# Points to project root (one level up from src/)
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
```

**main.py:**
```python
# Static files path
STATIC_DIR = Path(__file__).parent.parent / "static"
```

### 4. **Tests Organized**
All test files moved to `src/tests/`:
- test_rag.py
- test_api_integration.py
- test_web_search.py
- test_workflow.py
- test_server.py
- test_source_selection_mock.py

### 5. **Docker Updated**
New Dockerfile structure:
```dockerfile
# Copy source code
COPY src/ ./src/
COPY static/ ./static/
COPY data/ ./data/

# Run from src package
CMD ["python", "-m", "src"]
```

---

## ✅ Testing the New Structure

### 1. Health Check
```bash
curl http://localhost:8000/health
```

**Expected:**
```json
{
  "status": "healthy",
  "chroma_path": "/Users/luowenbo/NLP_ISE/data/chroma"
}
```

### 2. UI Access
Open in browser: **http://localhost:8000**

Should see the beautiful Perplexica-inspired UI.

### 3. API Test
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Weather in Tokyo"}'
```

### 4. Run Tests
```bash
# From project root
python -m pytest src/tests/

# Or individual tests
python src/tests/test_rag.py
```

---

## 🔄 Migration Checklist

✅ **Completed:**
- [x] Created `src/` directory structure
- [x] Moved all Python files to `src/`
- [x] Updated imports (relative imports)
- [x] Fixed path resolution in config.py
- [x] Fixed static files path in main.py
- [x] Created `__init__.py` and `__main__.py`
- [x] Updated Dockerfile
- [x] Tested server startup
- [x] Verified API endpoints
- [x] Verified UI access
- [x] Verified data persistence

---

## 🎯 Benefits of New Structure

### 1. **Professional Organization**
- Standard Python package structure
- Clear separation of concerns
- Easier to navigate

### 2. **Better Imports**
- Package-based imports
- Relative imports prevent conflicts
- Clearer dependencies

### 3. **Easier Distribution**
```bash
# Can now package as a proper Python package
pip install -e .
```

### 4. **Testing Integration**
```bash
# Tests are part of the package
pytest src/tests/

# Or use coverage
coverage run -m pytest src/tests/
```

### 5. **IDE Support**
- Better autocomplete
- Proper import resolution
- Easier debugging

---

## 🐛 Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'src'"
**Solution:** Run from project root:
```bash
cd /Users/luowenbo/NLP_ISE
python -m src
```

### Issue: "No module named 'config'"
**Solution:** Check imports use relative syntax:
```python
from . import config  # ✅ Correct
import config         # ❌ Wrong
```

### Issue: Static files not loading
**Solution:** Verify paths in main.py:
```python
STATIC_DIR = Path(__file__).parent.parent / "static"
```

### Issue: Tests fail
**Solution:** Run tests as module:
```bash
python -m pytest src/tests/
# Or
cd src/tests && python test_rag.py
```

---

## 📚 Updated Documentation

The following files have been updated:
- ✅ **RESTRUCTURE_GUIDE.md** (this file)
- ✅ **Dockerfile** - New structure
- ✅ **src/__main__.py** - Entry point
- ✅ **src/config.py** - Updated paths
- ✅ **src/main.py** - Updated static paths

Files that still work without changes:
- ✅ **docker-compose.yml**
- ✅ **requirements.txt**
- ✅ **static/** directory
- ✅ **data/** directory
- ✅ All documentation (*.md files)

---

## 🔧 Development Workflow

### Starting Development
```bash
# 1. Navigate to project
cd /Users/luowenbo/NLP_ISE

# 2. Start server
python -m src

# 3. In another terminal, run tests
python -m pytest src/tests/

# 4. Access UI
open http://localhost:8000
```

### Making Changes
1. Edit files in `src/`
2. Server auto-reloads (if DEBUG=True)
3. Test your changes
4. Commit to git

### Docker Development
```bash
# Build with new structure
docker-compose build

# Run
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

---

## 📊 Directory Breakdown

### `src/` - Source Code
- **main.py** - FastAPI application (196 lines)
- **config.py** - Configuration (51 lines)
- **__init__.py** - Package marker
- **__main__.py** - Entry point for `python -m src`

### `src/app/` - Application Modules
- **services/** - Business logic (9 services)
  - rag_service.py
  - llm_service.py
  - external_api_service.py
  - workflow_service.py
  - weather_api.py
  - finance_api.py
  - transportation_api.py
  - web_search.py
  - source_selector_mock.py
- **utils/** - Helper functions
  - document_parser.py

### `src/tests/` - Test Suite
- test_rag.py
- test_api_integration.py
- test_web_search.py
- test_workflow.py
- test_server.py
- test_source_selection_mock.py

### Root Level
- **static/** - Frontend (HTML, CSS, JS)
- **data/** - Data storage (chroma, uploads)
- **Dockerfile** - Container definition
- **docker-compose.yml** - Orchestration
- **requirements.txt** - Dependencies
- ***.md** - Documentation

---

## 🎓 Best Practices

### 1. **Always Run from Project Root**
```bash
# ✅ Correct
cd /Users/luowenbo/NLP_ISE
python -m src

# ❌ Wrong
cd src
python main.py  # This won't work anymore
```

### 2. **Use Relative Imports**
```python
# In src/main.py
from . import config           # ✅
from .app.services import ...  # ✅

import config                  # ❌
from app.services import ...   # ❌
```

### 3. **Path Resolution**
```python
# Get project root
BASE_DIR = Path(__file__).parent.parent  # from src/ to project root

# Access data
DATA_DIR = BASE_DIR / "data"
```

### 4. **Running Tests**
```bash
# From project root
python -m pytest src/tests/

# Specific test
python -m pytest src/tests/test_rag.py

# With coverage
coverage run -m pytest src/tests/
coverage report
```

---

## 🚀 Next Steps

Your ISE is now properly structured! You can:

1. **Continue Development** - All features work as before
2. **Add New Features** - Place them in `src/app/services/`
3. **Write More Tests** - Add to `src/tests/`
4. **Package for Distribution** - Create setup.py for pip install
5. **Deploy to Production** - Use the updated Dockerfile

---

## 📖 Related Documentation

- **[README.md](README.md)** - Main project documentation
- **[QUICK_START.md](QUICK_START.md)** - Docker quick start
- **[UI_GUIDE.md](UI_GUIDE.md)** - Web interface guide
- **[PROJECT_COMPLETE.md](PROJECT_COMPLETE.md)** - Feature summary

---

## ✅ Verification Steps

Run these commands to verify everything works:

```bash
# 1. Start server
python -m src

# 2. In another terminal - test health
curl http://localhost:8000/health

# 3. Test search
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Weather in Tokyo"}'

# 4. Test UI
open http://localhost:8000

# 5. Run tests
python src/tests/test_rag.py
```

If all of these work, your restructure is successful! ✅

---

**🎉 Your ISE now has a professional, maintainable code structure!**

The new organization makes it easier to:
- Navigate the codebase
- Add new features
- Write tests
- Package for distribution
- Onboard new developers

**Questions?** Check the other documentation files or the inline comments in the code.
