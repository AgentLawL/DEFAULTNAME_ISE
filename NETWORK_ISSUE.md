# Network Issue: DeepSeek API SSL Error

## Problem
TLS/SSL connection to `api.deepseek.com` fails with:
```
SSLError: [SSL] record layer failure
```

## Root Cause
Your network environment (possibly corporate proxy/firewall or Python SSL configuration) blocks direct HTTPS to DeepSeek API.

## Workaround Solutions

### Option 1: Use Mock Selector (Recommended for Testing)
Replace LLM-based selection with keyword matching:

```python
# In main.py, replace:
from app.services.source_selector import SourceSelector

# With:
from app.services.source_selector_mock import SourceSelectorMock as SourceSelector
```

**Test**: `python test_source_selection_mock.py` → ✓ 10/10 tests pass

### Option 2: Fix SSL Environment
Try these commands:
```bash
# Update CA certificates
pip install --upgrade certifi

# Or set SSL context
export REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
```

### Option 3: Use THUDM API (Chinese Alternative)
Edit [app/services/llm_service.py](app/services/llm_service.py) to use THUDM (GLM-4) instead:
```python
self.api_url = config.THUDM_API_URL
self.api_key = config.THUDM_API_KEY
self.model = config.THUDM_MODEL
```

## Current Status
✅ Source selection logic implemented
✅ Mock version tested (100% accuracy)
⚠️ LLM version blocked by network (fixable later)

## Next Steps
1. Use mock version for development
2. Continue with **Local RAG Pipeline** implementation
3. Fix network issue later (doesn't block progress)
