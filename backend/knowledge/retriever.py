"""Document retriever combining Azure Search and embeddings."""
import logging
from typing import List, Dict, Any, Optional

from backend.knowledge.azure_search import AzureSearchClient
from backend.knowledge.embeddings import EmbeddingGenerator
from backend.models.schemas import SearchResult

logger = logging.getLogger(__name__)


class DocumentRetriever:
    """Retrieve relevant documents from knowledge base."""
    
    def __init__(self):
        """Initialize retriever components."""
        self.search_client = AzureSearchClient()
        self.embedding_generator = EmbeddingGenerator()
        
        logger.info("Document retriever initialized")
    
    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        category_filter: Optional[str] = None,
        min_score: float = 0.5
    ) -> List[SearchResult]:
        """
        Retrieve relevant documents for a query.
        
        Args:
            query: User query
            top_k: Number of documents to retrieve
            category_filter: Optional category to filter by
            min_score: Minimum relevance score threshold
        
        Returns:
            List of SearchResult objects
        """
        try:
            # Generate query embedding
            query_embedding = await self.embedding_generator.generate_embedding(query)
            
            # Build filter if category specified
            filters = None
            if category_filter:
                filters = f"category eq '{category_filter}'"
            
            # Perform hybrid search
            raw_results = await self.search_client.hybrid_search(
                query=query,
                query_vector=query_embedding,
                top_k=top_k,
                filters=filters
            )
            
            # Convert to SearchResult models
            results = []
            for doc in raw_results:
                # Use reranker score if available, otherwise search score
                score = doc.get("reranker_score", doc.get("score", 0))
                
                if score >= min_score:
                    # Parse metadata if it's a string
                    metadata = doc.get("metadata", {})
                    if isinstance(metadata, str):
                        import json
                        try:
                            metadata = json.loads(metadata)
                        except:
                            metadata = {}
                    
                    results.append(SearchResult(
                        doc_id=doc["id"],
                        title=doc["title"],
                        content=doc["content"],
                        score=score,
                        source=doc["source"],
                        metadata=metadata
                    ))
            
            logger.info(f"Retrieved {len(results)} documents above threshold {min_score}")
            return results
        
        except Exception as e:
            logger.error(f"Error retrieving documents: {str(e)}", exc_info=True)
            raise
    
    async def retrieve_by_id(self, doc_id: str) -> Optional[SearchResult]:
        """
        Retrieve a specific document by ID.
        
        Args:
            doc_id: Document identifier
        
        Returns:
            SearchResult or None if not found
        """
        try:
            doc = self.search_client.search_client.get_document(key=doc_id)
            
            if doc:
                return SearchResult(
                    doc_id=doc["id"],
                    title=doc.get("title", ""),
                    content=doc.get("content", ""),
                    score=1.0,
                    source=doc.get("source", ""),
                    metadata=doc.get("metadata", {})
                )
            
            return None
        
        except Exception as e:
            logger.error(f"Error retrieving document by ID: {str(e)}", exc_info=True)
            return None
    
    def format_context(self, results: List[SearchResult], max_tokens: int = 2000) -> str:
        """
        Format retrieved documents as context for LLM.
        
        Args:
            results: List of SearchResult objects
            max_tokens: Maximum tokens for context (rough estimate)
        
        Returns:
            Formatted context string
        """
        context_parts = []
        total_chars = 0
        max_chars = max_tokens * 4  # Rough estimate: 1 token ≈ 4 chars
        
        for i, result in enumerate(results, 1):
            # Format: [Source] Title\nContent
            doc_text = f"[{result.source}] {result.title}\n{result.content}\n\n"
            
            if total_chars + len(doc_text) > max_chars:
                logger.info(f"Context truncated at {i-1} documents ({total_chars} chars)")
                break
            
            context_parts.append(doc_text)
            total_chars += len(doc_text)
        
        context = "".join(context_parts)
        return context.strip()
