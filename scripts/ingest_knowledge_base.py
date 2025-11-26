"""Script to ingest documents into knowledge base."""
import asyncio
import logging
import argparse
import json
import os
from pathlib import Path
from typing import List, Dict, Any
import uuid

from backend.knowledge.azure_search import AzureSearchClient
from backend.knowledge.embeddings import EmbeddingGenerator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class KnowledgeBaseIngester:
    """Ingest documents into Azure AI Search."""
    
    def __init__(self):
        """Initialize ingester."""
        self.search_client = AzureSearchClient()
        self.embedding_generator = EmbeddingGenerator()
    
    async def ingest_directory(self, source_dir: str, category: str = "general"):
        """
        Ingest all text files from a directory.
        
        Args:
            source_dir: Path to directory containing documents
            category: Category for the documents
        """
        logger.info(f"Ingesting documents from: {source_dir}")
        
        path = Path(source_dir)
        files = list(path.glob("**/*.txt")) + list(path.glob("**/*.md"))
        
        logger.info(f"Found {len(files)} files to process")
        
        documents = []
        for file_path in files:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                
                # Generate embedding
                embedding = await self.embedding_generator.generate_embedding(content)
                
                doc = {
                    "id": str(uuid.uuid4()),
                    "title": file_path.stem,
                    "content": content,
                    "embedding": embedding,
                    "source": str(file_path),
                    "category": category,
                    "metadata": json.dumps({
                        "file_size": len(content),
                        "file_type": file_path.suffix
                    })
                }
                
                documents.append(doc)
                logger.info(f"Processed: {file_path.name}")
            
            except Exception as e:
                logger.error(f"Error processing {file_path}: {str(e)}")
        
        # Upload in batches
        batch_size = 100
        for i in range(0, len(documents), batch_size):
            batch = documents[i:i + batch_size]
            await self.search_client.upload_documents(batch)
            logger.info(f"Uploaded batch {i//batch_size + 1}")
        
        logger.info(f"Ingestion complete: {len(documents)} documents")
    
    async def ingest_json(self, json_file: str):
        """
        Ingest documents from JSON file.
        
        JSON format:
        [
            {
                "title": "Document Title",
                "content": "Document content...",
                "category": "FAQ",
                "source": "faq.txt"
            },
            ...
        ]
        """
        logger.info(f"Ingesting from JSON: {json_file}")
        
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        documents = []
        for item in data:
            embedding = await self.embedding_generator.generate_embedding(item["content"])
            
            doc = {
                "id": str(uuid.uuid4()),
                "title": item["title"],
                "content": item["content"],
                "embedding": embedding,
                "source": item.get("source", "unknown"),
                "category": item.get("category", "general"),
                "metadata": json.dumps(item.get("metadata", {}))
            }
            
            documents.append(doc)
        
        await self.search_client.upload_documents(documents)
        logger.info(f"Ingestion complete: {len(documents)} documents")


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Ingest documents into knowledge base")
    parser.add_argument("--source", required=True, help="Source directory or JSON file")
    parser.add_argument("--category", default="general", help="Document category")
    parser.add_argument("--create-index", action="store_true", help="Create index first")
    
    args = parser.parse_args()
    
    ingester = KnowledgeBaseIngester()
    
    # Create index if requested
    if args.create_index:
        logger.info("Creating search index...")
        ingester.search_client.create_index()
    
    # Ingest documents
    if args.source.endswith(".json"):
        await ingester.ingest_json(args.source)
    else:
        await ingester.ingest_directory(args.source, args.category)


if __name__ == "__main__":
    asyncio.run(main())
