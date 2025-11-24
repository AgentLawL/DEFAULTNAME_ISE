"""
Vector Store - Chroma database wrapper
"""
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Optional
from ... import config
from .embedding_service import EmbeddingService

class VectorStore:
    """Chroma vector database for RAG"""

    def __init__(self):
        # Initialize Chroma client with persistent storage
        self.client = chromadb.PersistentClient(
            path=str(config.CHROMA_DIR),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        # Initialize embedding service
        self.embedding_service = EmbeddingService()

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="ise_documents",
            metadata={"description": "ISE document embeddings"}
        )

        print(f"Chroma initialized. Documents in store: {self.collection.count()}")

    def add_documents(
        self,
        texts: List[str],
        metadatas: Optional[List[Dict]] = None,
        ids: Optional[List[str]] = None
    ):
        """
        Add documents to vector store

        Args:
            texts: List of document texts
            metadatas: Optional metadata for each document
            ids: Optional custom IDs (auto-generated if None)
        """
        # Generate embeddings
        embeddings = self.embedding_service.embed_batch(texts)

        # Auto-generate IDs if not provided
        if ids is None:
            start_id = self.collection.count()
            ids = [f"doc_{start_id + i}" for i in range(len(texts))]

        # Add to Chroma
        self.collection.add(
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
            ids=ids
        )

        print(f"Added {len(texts)} documents. Total: {self.collection.count()}")

    def search(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Search for relevant documents

        Args:
            query: Search query
            top_k: Number of results to return
            filter_metadata: Optional metadata filter

        Returns:
            List[Dict]: Search results with text, metadata, and score
        """
        # Generate query embedding
        query_embedding = self.embedding_service.embed_text(query)

        # Search in Chroma
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=filter_metadata
        )

        # Format results
        formatted_results = []
        for i in range(len(results['ids'][0])):
            formatted_results.append({
                "id": results['ids'][0][i],
                "text": results['documents'][0][i],
                "metadata": results['metadatas'][0][i] if results['metadatas'][0] else {},
                "distance": results['distances'][0][i]
            })

        return formatted_results

    def delete_all(self):
        """Clear all documents from the collection"""
        # Delete and recreate collection
        self.client.delete_collection("ise_documents")
        self.collection = self.client.get_or_create_collection(
            name="ise_documents",
            metadata={"description": "ISE document embeddings"}
        )
        print("All documents deleted")

    def get_count(self) -> int:
        """Get total document count"""
        return self.collection.count()
