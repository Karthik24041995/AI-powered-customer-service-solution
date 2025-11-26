"""Embedding generation using Azure OpenAI."""
import logging
from typing import List, Union
from openai import AzureOpenAI

from backend.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """Generate embeddings using Azure OpenAI."""
    
    def __init__(self):
        """Initialize Azure OpenAI client for embeddings."""
        self.client = AzureOpenAI(
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
            azure_endpoint=settings.azure_openai_endpoint
        )
        
        self.deployment_name = settings.azure_openai_embedding_deployment
        self.max_tokens = 8191  # text-embedding-ada-002 limit
        
        logger.info(f"Embedding generator initialized: {self.deployment_name}")
    
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Input text
        
        Returns:
            Embedding vector (1536 dimensions for ada-002)
        """
        try:
            # Truncate if needed
            if len(text) > self.max_tokens * 4:  # rough char estimate
                text = text[:self.max_tokens * 4]
                logger.warning(f"Text truncated to {self.max_tokens * 4} characters")
            
            response = self.client.embeddings.create(
                input=text,
                model=self.deployment_name
            )
            
            embedding = response.data[0].embedding
            return embedding
        
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}", exc_info=True)
            raise
    
    async def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batch.
        
        Args:
            texts: List of input texts
        
        Returns:
            List of embedding vectors
        """
        try:
            # Process in batches to avoid API limits
            batch_size = 16
            all_embeddings = []
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                response = self.client.embeddings.create(
                    input=batch,
                    model=self.deployment_name
                )
                
                batch_embeddings = [data.embedding for data in response.data]
                all_embeddings.extend(batch_embeddings)
                
                logger.info(f"Generated embeddings for batch {i//batch_size + 1}")
            
            return all_embeddings
        
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {str(e)}", exc_info=True)
            raise
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings produced by this model."""
        return 1536  # text-embedding-ada-002 produces 1536-dimensional vectors
