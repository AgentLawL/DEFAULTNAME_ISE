"""
Reranker - CrossEncoder for improving retrieval quality
"""
from sentence_transformers import CrossEncoder
from typing import List, Dict
from ... import config

class Reranker:
    """CrossEncoder reranker for search results"""

    def __init__(self):
        print(f"Loading reranker model: {config.RERANKER_MODEL}")
        self.model = CrossEncoder(config.RERANKER_MODEL)
        print("Reranker loaded")

    def rerank(
        self,
        query: str,
        results: List[Dict],
        top_k: int = 5
    ) -> List[Dict]:
        """
        Rerank search results using CrossEncoder

        Args:
            query: Search query
            results: Initial search results (must have 'text' field)
            top_k: Number of results to return after reranking

        Returns:
            List[Dict]: Reranked results with 'rerank_score' added
        """
        if not results:
            return []

        # Prepare query-document pairs
        pairs = [[query, result['text']] for result in results]

        # Score with CrossEncoder
        scores = self.model.predict(pairs)

        # Add scores to results
        for result, score in zip(results, scores):
            result['rerank_score'] = float(score)

        # Sort by rerank score (higher is better)
        reranked = sorted(results, key=lambda x: x['rerank_score'], reverse=True)

        return reranked[:top_k]
