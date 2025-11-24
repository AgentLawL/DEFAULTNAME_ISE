"""
RAG Service - Document ingestion and retrieval
"""
from pathlib import Path
from typing import List, Dict
from .vector_store import VectorStore
from .reranker import Reranker
from ..utils.document_parser import DocumentParser

class RAGService:
    """Complete RAG pipeline: ingestion + retrieval + reranking"""

    def __init__(self):
        self.vector_store = VectorStore()
        self.reranker = Reranker()
        self.parser = DocumentParser()
        print("RAG Service initialized")

    def ingest_document(self, file_path: str, metadata: Dict = None) -> int:
        """
        Ingest document into RAG store

        Args:
            file_path: Path to document file
            metadata: Optional metadata (filename, upload_date, etc.)

        Returns:
            int: Number of chunks added
        """
        # Parse document
        text, file_type = self.parser.parse_file(file_path)

        if not text.strip():
            raise ValueError("Document is empty or could not be parsed")

        # Split into chunks
        chunks = self.parser.chunk_text(text, chunk_size=500, overlap=50)

        # Prepare metadata for each chunk
        if metadata is None:
            metadata = {}

        metadata['file_type'] = file_type
        metadata['source_file'] = Path(file_path).name

        chunk_metadatas = []
        for i, chunk in enumerate(chunks):
            chunk_meta = metadata.copy()
            chunk_meta['chunk_index'] = i
            chunk_meta['total_chunks'] = len(chunks)
            chunk_metadatas.append(chunk_meta)

        # Add to vector store
        self.vector_store.add_documents(
            texts=chunks,
            metadatas=chunk_metadatas
        )

        return len(chunks)

    def search(
        self,
        query: str,
        top_k: int = 5,
        use_reranking: bool = True,
        initial_k: int = 20
    ) -> List[Dict]:
        """
        Search for relevant documents

        Args:
            query: Search query
            top_k: Final number of results
            use_reranking: Whether to use CrossEncoder reranking
            initial_k: Number of candidates to retrieve before reranking

        Returns:
            List[Dict]: Search results
        """
        # Step 1: Initial retrieval from vector store
        candidates = self.vector_store.search(
            query=query,
            top_k=initial_k if use_reranking else top_k
        )

        if not candidates:
            return []

        # Step 2: Rerank (if enabled)
        if use_reranking:
            results = self.reranker.rerank(query, candidates, top_k=top_k)
        else:
            results = candidates[:top_k]

        return results

    def clear_all(self):
        """Delete all documents"""
        self.vector_store.delete_all()

    def get_stats(self) -> Dict:
        """Get RAG statistics"""
        return {
            "total_documents": self.vector_store.get_count(),
            "embedding_dimension": self.vector_store.embedding_service.dimension,
            "status": "active"
        }
