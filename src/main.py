"""
FastAPI Main Server for Intelligent Search Engine
"""
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import time

from . import config
from .app.services.rag_service import RAGService
from .app.services.external_api_service import ExternalAPIService
from .app.services.llm_service import LLMService
from .app.services.maps_api import MapsAPI
from .app.services.transportation_api import TransportationAPI
from .app.services.weather_api import WeatherAPI
from .app.agents.planning_agent import PlanningAgent
from .app.agents.search_agent import SearchAgent
from .app.agents.navigation_agent import NavigationAgent
from .app.agents.data_processing_agent import DataProcessingAgent
from .app.agents.synthesis_agent import SynthesisAgent
from .app.agents.financial_data_agent import FinancialDataAgent
from .app.agents.weather_agent import WeatherAgent
from .app.orchestrator import AgentOrchestrator
from pathlib import Path
import shutil
import os

app = FastAPI(
    title="Intelligent Search Engine",
    description="NLP-powered search with RAG, API integration, and multimodal support",
    version="1.0.0"
)

# Mount static files
STATIC_DIR = Path(__file__).parent.parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# CORS Middleware (adjust origins for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
rag_service = RAGService()
api_service = ExternalAPIService()
llm_service = LLMService()

# Initialize Agentic RAG System
print("🤖 Initializing Agentic RAG System...")
maps_api = MapsAPI()
transportation_api = TransportationAPI()
weather_api = WeatherAPI()

# Initialize all agents
planning_agent = PlanningAgent(llm_service, {})
search_agent = SearchAgent(api_service)
navigation_agent = NavigationAgent(maps_api, transportation_api)
data_processing_agent = DataProcessingAgent()
synthesis_agent = SynthesisAgent(llm_service)
financial_data_agent = FinancialDataAgent()
weather_agent = WeatherAgent(weather_api)

# Initialize orchestrator
agent_orchestrator = AgentOrchestrator(
    planning_agent=planning_agent,
    search_agent=search_agent,
    navigation_agent=navigation_agent,
    data_processing_agent=data_processing_agent,
    synthesis_agent=synthesis_agent,
    financial_data_agent=financial_data_agent,
    weather_agent=weather_agent
)
print("✅ Agentic RAG System initialized")

# Request/Response Models
class SearchQuery(BaseModel):
    query: str
    use_rag: Optional[bool] = None  # Auto-detect if None
    max_results: Optional[int] = 5
    llm_model: Optional[str] = "cerebras"  # Default to Cerebras

class SearchResponse(BaseModel):
    query: str
    source: str  # "rag", "api", "web"
    answer: str  # LLM-generated answer
    results: List[dict]  # Source references
    search_time: float

@app.get("/")
async def root():
    """Serve the main UI"""
    index_path = STATIC_DIR / "index.html"
    return FileResponse(str(index_path))

@app.get("/health")
async def health_check():
    return {"status": "healthy", "chroma_path": str(config.CHROMA_DIR)}


# Agentic RAG Endpoint - NEW PRIMARY SEARCH METHOD
@app.post("/agentic-search")
async def agentic_search(query: SearchQuery):
    """
    🤖 Agentic RAG Search - Autonomous Multi-Agent System

    The Planning Agent analyzes the query and creates an execution plan,
    then orchestrates multiple specialized agents to answer the query:

    - SearchAgent: Web search with real APIs (DuckDuckGo, SerpAPI, Bing)
    - NavigationAgent: Google Maps place search and navigation
    - DataProcessingAgent: Compare, rank, filter, aggregate data
    - SynthesisAgent: Generate natural language response with sources

    Examples:
    - "Compare NVIDIA and AMD stock prices"
    - "Find coffee shops near Times Square and navigate to highest rated"
    - "What's the weather in New York?"

    CRITICAL: All data from real APIs, NO mock data, all errors displayed
    """
    start_time = time.time()

    try:
        # Execute query through agentic system
        # Returns (final_response, search_time) where search_time is before SynthesisAgent
        final_response, search_time = await agent_orchestrator.execute_query(
            query=query.query,
            conversation_history=[],
            start_time=start_time,
            llm_model=query.llm_model
        )

        # Calculate total time (including SynthesisAgent)
        total_time = time.time() - start_time

        # Add times to response
        # search_time: from query to search completion (before LLM answer generation)
        # total_time: including LLM answer generation
        final_response["search_time"] = round(search_time, 3) if search_time else 0
        final_response["total_time"] = round(total_time, 3)

        # Ensure compatibility with test script expectations
        # Convert 'sources' to 'results' for backward compatibility
        if "sources" in final_response and "results" not in final_response:
            final_response["results"] = final_response["sources"]
        
        # Add 'source' field if not present (for agentic system, use "agentic")
        if "source" not in final_response:
            final_response["source"] = "agentic"

        return final_response

    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"❌ Agentic search error: {error_traceback}")

        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "traceback": error_traceback,
                "message": "Agentic search failed - see error details"
            }
        )

# Legacy Search Endpoint - Redirects to Agentic System
@app.post("/search")
async def search(query: SearchQuery):
    """
    Legacy endpoint - redirects to new agentic RAG system
    Maintained for backward compatibility
    """
    # Redirect to agentic search
    return await agentic_search(query)

# Query with Files - Multi-step workflow with web/image search
@app.post("/query-with-files")
async def query_with_files(
    query: str = Form(...),
    files: List[UploadFile] = File(...),
    llm_model: Optional[str] = Form("cerebras")
):
    """
    Multi-step workflow:
    For images:
        1. Upload image → Google Image Search (reverse image search)
        2. Image + Image search results + Query → Claude final answer
    For text files:
        1. File + Query → Claude generates search query
        2. Generated query → Web search
        3. File + Original query + Search results → Claude final answer
    """
    start_time = time.time()

    try:
        # Process all uploaded files
        file_contents = []
        file_names = []
        image_files = []
        text_files = []

        # Image extensions
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp'}

        for file in files:
            # Save file temporarily
            upload_path = config.UPLOADS_DIR / file.filename
            config.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

            with open(upload_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            file_ext = Path(file.filename).suffix.lower()

            # Check if file is an image
            if file_ext in image_extensions:
                image_files.append((file.filename, str(upload_path)))
                file_names.append(file.filename)
                file_contents.append(f"=== Image File: {file.filename} ===\n[Image file - will be searched using Google Image Search]")
            else:
                # Read text file content
                try:
                    with open(upload_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read(5000)  # Read up to 5000 chars per file
                        file_contents.append(f"=== File: {file.filename} ===\n{content}")
                        file_names.append(file.filename)
                        text_files.append((file.filename, content))
                except Exception as e:
                    file_contents.append(f"=== File: {file.filename} ===\n[Error reading file: {str(e)}]")
                    file_names.append(file.filename)

            # Also ingest into RAG for future queries (skip images)
            if file_ext not in image_extensions:
                try:
                    rag_service.ingest_document(
                        str(upload_path),
                        metadata={"filename": file.filename}
                    )
                except Exception as e:
                    print(f"RAG ingestion failed for {file.filename}: {e}")

        # Combine all file contents
        combined_content = "\n\n".join(file_contents)

        # Different workflow for images vs text files
        if image_files:
            # IMAGE WORKFLOW: Upload to imgbb + Google Lens via SerpAPI for reverse image search
            print(f"Processing {len(image_files)} image file(s) with Google Lens via SerpAPI")

            image_search_results = []
            for _, img_path in image_files:
                results = api_service.web_search.search_image_google(img_path, max_results=5)
                image_search_results.extend(results)

            # Format image search results
            search_results_text = ""
            if image_search_results:
                search_results_text = "\n\n=== Google Lens Image Search Results ===\n"
                for idx, result in enumerate(image_search_results, 1):
                    result_type = result.get('type', 'unknown')
                    title = result.get('title', 'No title')
                    snippet = result.get('snippet', 'No snippet')
                    url = result.get('url', '')

                    # Format based on result type
                    if result_type in ['labels', 'web_entities', 'objects', 'text']:
                        # These don't have URLs, just show the analysis
                        search_results_text += f"\n[{idx}] {title}\n{snippet}\n"
                    else:
                        # matching_page and similar_image have URLs
                        search_results_text += f"\n[{idx}] {title}\n{snippet}\n"
                        if url:
                            search_results_text += f"URL: {url}\n"

            # Generate final answer with image + search results
            final_prompt = f"""Synthesize image analysis for: "{query}"

Images uploaded: {', '.join([name for name, _ in image_files])}

Data:
{search_results_text}

FORMAT:
## 🖼️ Image Analysis for [Query]

### 🔍 Visual Identification
> [Icon] **[Main Subject/Object]** - [Brief description]

### 📊 Key Information
- **Type:** [Category/Classification]
- **Context:** [What the image shows]
- **Details:** [Specific details from image analysis]

### 🌐 Related Findings
[List relevant information from visual matches and web entities]

> 📌 **Summary:** [Brief conclusion based on analysis]

RULES:
- **Bold** all key terms and facts
- Use emojis: 🖼️ image, 🔍 search, 📊 data, 🌐 web, ✅ confirmed
- NO source citations (sources shown separately)
- Use only provided Google Lens data"""

            llm_answer = llm_service.chat(
                final_prompt,
                temperature=0.7,
                max_tokens=2000,
                model_provider=llm_model
            )

            # Don't add sources to answer - frontend will display them separately
            search_time = time.time() - start_time
            return {
                "query": query,
                "files_processed": file_names,
                "search_type": "image_search",
                "search_query": None,  # No text search query for images
                "search_results": image_search_results,
                "answer": llm_answer,  # Just the LLM answer without sources
                "search_time": round(search_time, 3),
                "status": "success"
            }

        else:
            # TEXT FILE WORKFLOW: Generate search query from content
            # STEP 1: Generate search query from file content + user query
            search_query_prompt = f"""You are a helpful AI assistant. The user has uploaded file(s) and asked a question.

Files uploaded:
{combined_content}

User's question: {query}

Based on the file content and the user's question, generate an optimized web search query that will help find relevant information to answer the user's question. The search query should be concise and specific.

Respond with ONLY the search query, nothing else."""

            # Get search query from LLM
            generated_search_query = llm_service.chat(
                search_query_prompt,
                temperature=0.3,
                max_tokens=100,
                model_provider=llm_model
            ).strip()

            print(f"Generated search query: {generated_search_query}")

            # STEP 2: Perform web search with generated query
            search_results = api_service.handle_web_search(
                generated_search_query,
                max_results=5
            )

            # Format search results for the final prompt
            search_results_text = ""
            if search_results:
                search_results_text = "\n\n=== Web Search Results ===\n"
                for idx, result in enumerate(search_results, 1):
                    title = result.get('title', 'No title')
                    snippet = result.get('snippet', 'No snippet')
                    url = result.get('url', 'No URL')
                    search_results_text += f"\n[{idx}] {title}\n{snippet}\nSource: {url}\n"

            # STEP 3: Generate final answer with file + original query + search results
            final_prompt = f"""You are a helpful AI assistant. The user has uploaded file(s) and asked a question. You have access to the file content and web search results.

Files uploaded:
{combined_content}

User's question: {query}

{search_results_text}

Please provide a comprehensive answer to the user's question by combining information from:
1. The uploaded file(s)
2. The web search results

Reference specific sources when relevant. Be clear about which information comes from the files vs. the web search."""

            # Generate final answer
            final_answer = llm_service.chat(
                final_prompt,
                temperature=0.7,
                max_tokens=2000,
                model_provider=llm_model
            )

            search_time = time.time() - start_time
            return {
                "query": query,
                "files_processed": file_names,
                "search_type": "web_search",
                "search_query": generated_search_query,
                "search_results": search_results,
                "answer": final_answer,
                "search_time": round(search_time, 3),
                "status": "success"
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query with files failed: {str(e)}")

# Document Upload for RAG
@app.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    llm_model: Optional[str] = Form("cerebras")
):
    """
    Upload PDF/TXT for local RAG ingestion
    """
    # Accept all file types (removed restriction)
    file_ext = Path(file.filename).suffix.lower()

    # Save uploaded file temporarily
    upload_path = config.UPLOADS_DIR / file.filename
    config.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

    try:
        with open(upload_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Ingest into RAG
        chunks_added = rag_service.ingest_document(
            str(upload_path),
            metadata={"filename": file.filename}
        )

        # Generate file summary using specified LLM model
        file_summary = None
        try:
            # Read file content for analysis
            with open(upload_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(2000)  # First 2000 chars

            file_summary = llm_service.process_uploaded_file(
                file.filename,
                content,
                file_ext,
                llm_model=llm_model
            )
        except Exception as e:
            print(f"File analysis failed: {e}")

        response_data = {
            "status": "success",
            "filename": file.filename,
            "chunks_added": chunks_added,
            "total_documents": rag_service.get_stats()["total_documents"]
        }

        if file_summary:
            response_data["summary"] = file_summary

        return response_data

    except Exception as e:
        # Clean up on failure
        if upload_path.exists():
            upload_path.unlink()
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

# RAG Management
@app.get("/rag/status")
async def rag_status():
    """
    Get RAG vector store statistics
    """
    return rag_service.get_stats()

@app.delete("/rag/clear")
async def clear_rag():
    """
    Clear all documents from RAG store
    """
    try:
        rag_service.clear_all()
        return {"status": "success", "message": "All documents deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Clear failed: {str(e)}")

# Image Search Endpoint - Perplexica-style parallel image search
class ImageSearchRequest(BaseModel):
    query: str

@app.post("/api/images")
async def search_images(request: ImageSearchRequest):
    """
    Search for images based on text query

    Similar to Perplexica - parallel/async image search that doesn't block main query response
    Uses SerpAPI Google Images search

    Args:
        request: {query: str}

    Returns:
        {images: [{img_src, url, title}, ...]}
    """
    try:
        print(f"🖼️  Image search request: {request.query}")

        # Use web search service's new search_images method
        images = api_service.web_search.search_images(request.query, max_results=10)

        print(f"✅ Returning {len(images)} image results")

        return {"images": images}

    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"❌ Image search error: {error_traceback}")

        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "message": "Image search failed"
            }
        )

if __name__ == "__main__":
    # 如果启用 reload，必须使用导入字符串
    if config.DEBUG:
        uvicorn.run(
            "src.main:app",
            host=config.HOST,
            port=config.PORT,
            reload=True
        )
    else:
        uvicorn.run(
            app,
            host=config.HOST,
            port=config.PORT,
            reload=False
        )
