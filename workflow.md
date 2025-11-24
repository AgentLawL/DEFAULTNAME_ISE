# Intelligent Search Engine (ISE) - Complete Workflow

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          FastAPI Web Server                              │
│                        (src/main.py - Port 8000)                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
        ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
        │   /search    │  │/query-with-  │  │   /upload    │
        │   Endpoint   │  │   files      │  │   Endpoint   │
        └──────────────┘  └──────────────┘  └──────────────┘
```

---

## 1. Main Search Workflow (`/search`)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 1: User Query Input                                                │
│ Example: "What's the weather in Tokyo tomorrow?"                        │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 2: Source Selection (SourceSelectorMock)                           │
│ - Analyzes query keywords                                               │
│ - Classifies into: RAG / API / Web                                      │
│ - API subcategories: weather / finance / transportation                 │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
        ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
        │  RAG Source  │  │  API Source  │  │  Web Source  │
        └──────────────┘  └──────────────┘  └──────────────┘
```

### 1.1 RAG (Retrieval-Augmented Generation) Path

```
┌─────────────────────────────────────────────────────────────────────────┐
│ RAG Service (src/app/services/rag_service.py)                           │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 1: Embedding Generation                                            │
│ - Model: sentence-transformers/all-MiniLM-L6-v2                        │
│ - Converts query to 384-dim vector                                      │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 2: Vector Search (ChromaDB)                                        │
│ - Searches document chunks by semantic similarity                       │
│ - Returns top_k candidates (default: 10)                                │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 3: Reranking (Optional)                                            │
│ - Model: cross-encoder/ms-marco-MiniLM-L-6-v2                          │
│ - Reranks by relevance score                                            │
│ - Returns top 5 most relevant chunks                                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                        [Proceeds to LLM Generation]
```

### 1.2 API Path

```
┌─────────────────────────────────────────────────────────────────────────┐
│ External API Service (src/app/services/external_api_service.py)         │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
        ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
        │   Weather    │  │   Finance    │  │ Transportation│
        │     API      │  │     API      │  │     API      │
        └──────────────┘  └──────────────┘  └──────────────┘
```

#### 1.2.1 Weather API Workflow

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Query: "Weather in Tokyo tomorrow"                                      │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 1: Extract Parameters                                              │
│ - City: "Tokyo"                                                          │
│ - Date: "tomorrow" → parsed to datetime                                 │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 2: Date Classification                                             │
│ - Past date → Historical weather (mock data)                            │
│ - Future date → Forecast (OpenWeatherMap API)                           │
│ - No date → Current weather (OpenWeatherMap API)                        │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 3: API Call                                                        │
│ - Endpoint: api.openweathermap.org/data/2.5/forecast                   │
│ - Returns: temperature, humidity, description, etc.                     │
└─────────────────────────────────────────────────────────────────────────┘
```

#### 1.2.2 Finance API Workflow

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Query: "NVDA stock price"                                               │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 1: Extract Stock Symbol                                            │
│ - Symbol: "NVDA"                                                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 2: Alpha Vantage API Call                                          │
│ - Endpoint: alphavantage.co/query?function=GLOBAL_QUOTE                │
│ - Returns: price, change, volume                                        │
└─────────────────────────────────────────────────────────────────────────┘
```

### 1.3 Web Search Path

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Web Search Service (src/app/services/web_search.py)                     │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    ▼                               ▼
        ┌──────────────────┐            ┌──────────────────┐
        │   DuckDuckGo     │            │     SerpAPI      │
        │  (Free, Default) │            │  (Paid, Optional)│
        └──────────────────┘            └──────────────────┘
                    │                               │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Returns: [{title, snippet, url, source}, ...]                           │
└─────────────────────────────────────────────────────────────────────────┘
```

### 1.4 LLM Answer Generation (Final Step)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ LLM Service (src/app/services/llm_service.py)                           │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 1: Format Context                                                  │
│ - RAG: "From file.pdf: [text chunk]"                                   │
│ - API: "Weather in Tokyo: 18°C, Clear sky"                             │
│ - Web: "Title: ...\nSnippet: ...\nURL: ..."                            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 2: LLM Call (Primary: DeepSeek, Fallback: Claude)                 │
│ - Model: deepseek-chat OR claude-3-haiku                               │
│ - Temperature: 0.7                                                       │
│ - Max tokens: 1000                                                       │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 3: Return Response                                                 │
│ {                                                                        │
│   "query": "original query",                                            │
│   "source": "rag/api/web",                                              │
│   "answer": "LLM-generated answer",                                     │
│   "results": [...search results...],                                    │
│   "search_time": 1.234                                                  │
│ }                                                                        │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 2. File Upload with Query Workflow (`/query-with-files`)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ User uploads file(s) + query                                            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 1: File Type Detection                                             │
│ - Image: .png, .jpg, .jpeg, .gif, .bmp, .webp                          │
│ - Text: .txt, .md, .pdf, .csv, .json, etc.                             │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    ▼                               ▼
        ┌──────────────────┐            ┌──────────────────┐
        │  IMAGE WORKFLOW  │            │  TEXT WORKFLOW   │
        └──────────────────┘            └──────────────────┘
```

### 2.1 Image Workflow (Google Image Search)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 1: Image Upload & Processing                                       │
│ - Save to: data/uploads/image.jpg                                       │
│ - Read & encode to base64                                               │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 2: Google Image Search (SerpAPI)                                   │
│ - Engine: google_lens                                                   │
│ - Input: base64-encoded image                                           │
│ - API: serpapi.com/search?engine=google_lens                            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 3: Parse Results                                                   │
│ - Knowledge Graph (if available): main entity info                      │
│ - Visual Matches: similar images with titles/snippets                   │
│ - Returns: [{type, title, snippet, url, thumbnail, match_type}, ...]   │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 4: Claude Analysis                                                 │
│ - Prompt: "Image: [filename], Search Results: [...], Question: [query]"│
│ - Model: claude-3-haiku (use_fallback=True)                            │
│ - Output: Comprehensive answer about the image                          │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Response: {                                                              │
│   "search_type": "image_search",                                        │
│   "search_results": [image search results],                             │
│   "answer": "This image appears to be..."                               │
│ }                                                                        │
└─────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Text File Workflow (3-Step Process)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 1: File Upload & Content Extraction                                │
│ - Save to: data/uploads/document.txt                                    │
│ - Read content (up to 5000 chars)                                       │
│ - Ingest into RAG for future queries                                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 2: Generate Search Query (Claude)                                  │
│ Prompt: "File content: [...], Question: [query]"                        │
│ Task: "Generate optimized web search query"                             │
│ Output: e.g., "renewable energy policy China 2024"                      │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 3: Web Search (DuckDuckGo)                                         │
│ - Query: [generated search query]                                       │
│ - Returns: [{title, snippet, url}, ...]                                 │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 4: Final Answer Generation (Claude)                                │
│ Prompt: "File: [...], Question: [...], Web Results: [...]"             │
│ Task: "Combine file content + web results to answer question"           │
│ Output: Comprehensive answer with source attribution                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Response: {                                                              │
│   "search_type": "web_search",                                          │
│   "search_query": "generated query",                                    │
│   "search_results": [web results],                                      │
│   "answer": "Based on the file and web search..."                       │
│ }                                                                        │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Document Upload Workflow (`/upload`)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ User uploads document (PDF/TXT/etc.)                                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 1: Save File                                                       │
│ - Location: data/uploads/[filename]                                     │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 2: Document Parsing (DocumentParser)                               │
│ - PDF: Extract text with PyPDF2                                         │
│ - TXT/MD/etc.: Read as text                                             │
│ - Image: Return metadata (file info)                                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 3: Text Chunking                                                   │
│ - Chunk size: 500 characters                                            │
│ - Overlap: 50 characters                                                │
│ - Strategy: Split at sentence boundaries when possible                  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 4: Embedding Generation                                            │
│ - Model: sentence-transformers/all-MiniLM-L6-v2                        │
│ - Each chunk → 384-dim vector                                           │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 5: Store in ChromaDB                                               │
│ - Collection: "documents"                                                │
│ - Metadata: {source_file, chunk_index, filename}                        │
│ - Location: data/chroma/                                                │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 6: Optional File Analysis (Claude)                                 │
│ - Read first 2000 chars                                                 │
│ - Generate summary: main topics, key points, purpose                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Response: {                                                              │
│   "status": "success",                                                  │
│   "chunks_added": 42,                                                   │
│   "total_documents": 156,                                               │
│   "summary": "This document discusses..."                               │
│ }                                                                        │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Multi-Step Workflow Service (`/workflow`)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Complex Query: "Compare NVIDIA and AMD stock prices"                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 1: Query Decomposition (LLM)                                       │
│ - Identifies multiple sub-queries                                       │
│ - Example: ["NVDA price", "AMD price"]                                  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 2: Parallel API Calls                                              │
│ - Query 1: Finance API → NVDA data                                      │
│ - Query 2: Finance API → AMD data                                       │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 3: Result Aggregation                                              │
│ - Combines all API responses                                            │
│ - Formats for LLM consumption                                           │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Step 4: Final Answer Synthesis (LLM)                                    │
│ - Compares the data                                                     │
│ - Generates comprehensive comparison                                    │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 5. Service Layer Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Service Layer Overview                           │
└─────────────────────────────────────────────────────────────────────────┘

┌──────────────────────┐
│  SourceSelector      │  → Analyzes query keywords
│  (Mock)              │  → Returns: source_type, api_category
└──────────────────────┘

┌──────────────────────┐
│  RAGService          │  → Embedding generation
│                      │  → Vector search (ChromaDB)
│                      │  → Reranking (CrossEncoder)
└──────────────────────┘

┌──────────────────────┐
│  ExternalAPIService  │  → Routes to Weather/Finance/Transport APIs
│                      │  → Handles web search
│                      │  → Parameter extraction
└──────────────────────┘

┌──────────────────────┐
│  WeatherAPI          │  → OpenWeatherMap integration
│                      │  → Date parsing & classification
│                      │  → Current/Forecast/Historical
└──────────────────────┘

┌──────────────────────┐
│  FinanceAPI          │  → Alpha Vantage integration
│                      │  → Stock quote retrieval
└──────────────────────┘

┌──────────────────────┐
│  TransportationAPI   │  → FlightAware (mock data)
│                      │  → Flight info
└──────────────────────┘

┌──────────────────────┐
│  WebSearch           │  → DuckDuckGo (free, default)
│                      │  → SerpAPI (paid, optional)
│                      │  → Google Lens (image search)
└──────────────────────┘

┌──────────────────────┐
│  LLMService          │  → Primary: DeepSeek
│                      │  → Fallback: Claude
│                      │  → Answer generation
│                      │  → Query decomposition
└──────────────────────┘

┌──────────────────────┐
│  WorkflowService     │  → Multi-step query handling
│                      │  → Query decomposition
│                      │  → Result aggregation
└──────────────────────┘

┌──────────────────────┐
│  DocumentParser      │  → PDF parsing (PyPDF2)
│                      │  → Text extraction
│                      │  → Chunking strategy
└──────────────────────┘
```

---

## 6. Data Flow Summary

```
User Query
    │
    ├─→ /search
    │      │
    │      ├─→ Source Selection
    │      │      │
    │      │      ├─→ RAG → Embedding → ChromaDB → Reranking
    │      │      ├─→ API → Weather/Finance/Transport → API Call
    │      │      └─→ Web → DuckDuckGo/SerpAPI → Search
    │      │
    │      └─→ LLM Generation → Final Answer
    │
    ├─→ /query-with-files
    │      │
    │      ├─→ Image → Base64 → Google Lens → Claude
    │      └─→ Text → Claude (query gen) → Web → Claude (answer)
    │
    └─→ /upload
           │
           └─→ Parse → Chunk → Embed → ChromaDB → Summary
```

---

## 7. Technology Stack

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Backend Framework                                                        │
│ - FastAPI (Python web framework)                                        │
│ - Uvicorn (ASGI server)                                                 │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ Vector Database                                                          │
│ - ChromaDB (local persistent storage)                                   │
│ - Location: data/chroma/                                                │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ Embedding Models                                                         │
│ - Retrieval: sentence-transformers/all-MiniLM-L6-v2 (384 dim)          │
│ - Reranking: cross-encoder/ms-marco-MiniLM-L-6-v2                      │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ Language Models                                                          │
│ - Primary: DeepSeek (deepseek-chat)                                    │
│ - Fallback: Claude 3 Haiku                                              │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ External APIs                                                            │
│ - Weather: OpenWeatherMap                                               │
│ - Finance: Alpha Vantage                                                │
│ - Web Search: DuckDuckGo (HTML scraping)                                │
│ - Image Search: SerpAPI Google Lens                                     │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ Frontend                                                                 │
│ - HTML/CSS/JavaScript                                                   │
│ - Tailwind CSS                                                           │
│ - Location: static/                                                     │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 8. Configuration Management

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Configuration Files                                                      │
│                                                                          │
│ src/config.py                → Configuration loader (versioned in Git) │
│ .env                         → API keys and secrets (Git ignored)      │
│                                                                          │
│ Key Settings:                                                           │
│ - API Keys: DeepSeek, Claude, Weather, Finance, SerpAPI                │
│ - API Endpoints: Various service URLs                                   │
│ - Model Names: Embedding, reranking, LLM models                        │
│ - Server: Host (0.0.0.0), Port (8000), Debug mode                      │
│ - Paths: DATA_DIR, CHROMA_DIR, UPLOADS_DIR                             │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 9. Error Handling & Fallbacks

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Fallback Strategies                                                     │
│                                                                          │
│ 1. LLM Service                                                          │
│    DeepSeek fails → Claude 3 Haiku                                      │
│                                                                          │
│ 2. Weather API                                                          │
│    API error → Mock data                                                │
│                                                                          │
│ 3. Web Search                                                           │
│    SerpAPI not configured → DuckDuckGo                                  │
│    DuckDuckGo fails → Raise exception                                   │
│                                                                          │
│ 4. Image Search                                                         │
│    SerpAPI key missing → Clear error message                            │
│    API fails → Raise exception with details                             │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 10. Key Features

✅ **Intelligent Source Selection** - Automatically routes queries to best source
✅ **RAG with Reranking** - Semantic search + relevance scoring
✅ **Multi-API Integration** - Weather, finance, transportation data
✅ **Web Search** - DuckDuckGo (free) + SerpAPI (optional)
✅ **Google Image Search** - Reverse image search with Google Lens
✅ **Multi-Step Workflows** - Complex queries broken into sub-tasks
✅ **File Upload Analysis** - Images and text documents
✅ **LLM Fallback** - DeepSeek → Claude automatic failover
✅ **Date Parsing** - Natural language dates ("tomorrow", "3 days ago")
✅ **Vector Storage** - ChromaDB for persistent document storage
