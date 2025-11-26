"""Azure AI Search client for knowledge base retrieval."""
import logging
from typing import List, Dict, Any, Optional
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex,
    SimpleField,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    VectorSearch,
    HnswAlgorithmConfiguration,
    VectorSearchProfile,
    SemanticConfiguration,
    SemanticField,
    SemanticPrioritizedFields,
    SemanticSearch
)

from backend.core.config import settings

logger = logging.getLogger(__name__)


class AzureSearchClient:
    """Client for Azure AI Search operations."""
    
    def __init__(self):
        """Initialize Azure Search clients."""
        self.endpoint = settings.azure_search_endpoint
        self.api_key = settings.azure_search_api_key
        self.index_name = settings.azure_search_index_name
        
        credential = AzureKeyCredential(self.api_key)
        
        self.search_client = SearchClient(
            endpoint=self.endpoint,
            index_name=self.index_name,
            credential=credential
        )
        
        self.index_client = SearchIndexClient(
            endpoint=self.endpoint,
            credential=credential
        )
        
        logger.info(f"Azure Search client initialized: {self.index_name}")
    
    def create_index(self, vector_dimensions: int = 1536):
        """
        Create search index with vector search and semantic ranking.
        
        Args:
            vector_dimensions: Dimension of embedding vectors (default: 1536 for text-embedding-ada-002)
        """
        try:
            fields = [
                SimpleField(name="id", type=SearchFieldDataType.String, key=True),
                SearchableField(name="title", type=SearchFieldDataType.String, analyzer_name="en.microsoft"),
                SearchableField(name="content", type=SearchFieldDataType.String, analyzer_name="en.microsoft"),
                SearchField(
                    name="embedding",
                    type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                    searchable=True,
                    vector_search_dimensions=vector_dimensions,
                    vector_search_profile_name="myHnswProfile"
                ),
                SimpleField(name="source", type=SearchFieldDataType.String, filterable=True, facetable=True),
                SimpleField(name="category", type=SearchFieldDataType.String, filterable=True, facetable=True),
                SimpleField(name="metadata", type=SearchFieldDataType.String),
            ]
            
            # Configure vector search
            vector_search = VectorSearch(
                algorithms=[
                    HnswAlgorithmConfiguration(
                        name="myHnsw",
                        parameters={
                            "m": 4,
                            "efConstruction": 400,
                            "efSearch": 500,
                            "metric": "cosine"
                        }
                    )
                ],
                profiles=[
                    VectorSearchProfile(
                        name="myHnswProfile",
                        algorithm_configuration_name="myHnsw"
                    )
                ]
            )
            
            # Configure semantic search
            semantic_config = SemanticConfiguration(
                name="my-semantic-config",
                prioritized_fields=SemanticPrioritizedFields(
                    title_field=SemanticField(field_name="title"),
                    content_fields=[SemanticField(field_name="content")]
                )
            )
            
            semantic_search = SemanticSearch(configurations=[semantic_config])
            
            # Create index
            index = SearchIndex(
                name=self.index_name,
                fields=fields,
                vector_search=vector_search,
                semantic_search=semantic_search
            )
            
            result = self.index_client.create_or_update_index(index)
            logger.info(f"Index created/updated: {result.name}")
            
            return result
        
        except Exception as e:
            logger.error(f"Error creating index: {str(e)}", exc_info=True)
            raise
    
    async def hybrid_search(
        self,
        query: str,
        query_vector: List[float],
        top_k: int = 5,
        filters: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform hybrid search (vector + keyword) with semantic ranking.
        
        Args:
            query: Text query
            query_vector: Embedding vector for the query
            top_k: Number of results to return
            filters: OData filter expression
        
        Returns:
            List of search results with scores
        """
        try:
            results = self.search_client.search(
                search_text=query,
                vector_queries=[{
                    "kind": "vector",
                    "vector": query_vector,
                    "fields": "embedding",
                    "k": top_k
                }],
                filter=filters,
                top=top_k,
                query_type="semantic",
                semantic_configuration_name="my-semantic-config",
                select=["id", "title", "content", "source", "category", "metadata"]
            )
            
            documents = []
            for result in results:
                documents.append({
                    "id": result["id"],
                    "title": result.get("title", ""),
                    "content": result.get("content", ""),
                    "source": result.get("source", ""),
                    "category": result.get("category", ""),
                    "score": result["@search.score"],
                    "reranker_score": result.get("@search.reranker_score", 0),
                    "metadata": result.get("metadata", "{}")
                })
            
            logger.info(f"Retrieved {len(documents)} documents for query: {query[:50]}")
            return documents
        
        except Exception as e:
            logger.error(f"Error performing hybrid search: {str(e)}", exc_info=True)
            raise
    
    async def upload_documents(self, documents: List[Dict[str, Any]]):
        """
        Upload documents to the search index.
        
        Args:
            documents: List of documents with id, title, content, embedding, etc.
        """
        try:
            result = self.search_client.upload_documents(documents=documents)
            
            success_count = sum(1 for r in result if r.succeeded)
            logger.info(f"Uploaded {success_count}/{len(documents)} documents successfully")
            
            return result
        
        except Exception as e:
            logger.error(f"Error uploading documents: {str(e)}", exc_info=True)
            raise
    
    async def delete_document(self, document_id: str):
        """Delete a document from the index."""
        try:
            result = self.search_client.delete_documents(documents=[{"id": document_id}])
            logger.info(f"Deleted document: {document_id}")
            return result
        
        except Exception as e:
            logger.error(f"Error deleting document: {str(e)}", exc_info=True)
            raise
