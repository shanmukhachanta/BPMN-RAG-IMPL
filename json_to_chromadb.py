"""
JSON to ChromaDB - Chunk JSON files and store them in ChromaDB
"""

import json
import os
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings
from langchain.text_splitter import RecursiveCharacterTextSplitter


class JSONChunker:
    """Handles chunking of JSON data for storage in ChromaDB"""
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        """
        Initialize the JSONChunker
        
        Args:
            chunk_size: Maximum size of each chunk in characters
            chunk_overlap: Number of characters to overlap between chunks
        """
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
    
    def load_json_file(self, file_path: str) -> Dict[str, Any]:
        """Load a JSON file and return its contents"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def extract_text_from_json(self, data: Dict[str, Any]) -> str:
        """
        Extract text content from JSON data
        Focuses on the 'content' field but includes other relevant text
        """
        text_parts = []
        
        # Add title if present
        if 'title' in data:
            text_parts.append(f"Title: {data['title']}")
        
        # Add author if present
        if 'author' in data:
            text_parts.append(f"Author: {data['author']}")
        
        # Add main content
        if 'content' in data:
            text_parts.append(f"\n{data['content']}")
        
        # Add tags if present
        if 'tags' in data and isinstance(data['tags'], list):
            text_parts.append(f"\nTags: {', '.join(data['tags'])}")
        
        return "\n".join(text_parts)
    
    def chunk_json_file(self, file_path: str) -> tuple[List[str], Dict[str, Any]]:
        """
        Load and chunk a JSON file
        
        Returns:
            Tuple of (list of text chunks, original metadata)
        """
        data = self.load_json_file(file_path)
        text = self.extract_text_from_json(data)
        chunks = self.text_splitter.split_text(text)
        
        # Extract metadata (everything except content)
        metadata = {k: v for k, v in data.items() if k != 'content'}
        
        return chunks, metadata


class ChromaDBManager:
    """Manages ChromaDB operations"""
    
    def __init__(self, persist_directory: str = "./chroma_db"):
        """
        Initialize ChromaDB client
        
        Args:
            persist_directory: Directory to persist the ChromaDB data
        """
        self.persist_directory = persist_directory
        self.client = chromadb.Client(Settings(
            persist_directory=persist_directory,
            anonymized_telemetry=False
        ))
    
    def create_or_get_collection(self, collection_name: str = "json_documents"):
        """Create or get a ChromaDB collection"""
        try:
            # Try to get existing collection
            collection = self.client.get_collection(name=collection_name)
            print(f"Using existing collection: {collection_name}")
        except:
            # Create new collection if it doesn't exist
            collection = self.client.create_collection(
                name=collection_name,
                metadata={"description": "Collection for chunked JSON documents"}
            )
            print(f"Created new collection: {collection_name}")
        
        return collection
    
    def add_chunks_to_collection(
        self,
        collection,
        chunks: List[str],
        metadata: Dict[str, Any],
        source_file: str
    ):
        """
        Add chunks to ChromaDB collection
        
        Args:
            collection: ChromaDB collection object
            chunks: List of text chunks
            metadata: Metadata from the original JSON
            source_file: Name of the source file
        """
        documents = []
        metadatas = []
        ids = []
        
        for i, chunk in enumerate(chunks):
            documents.append(chunk)
            
            # Create metadata for each chunk
            chunk_metadata = {
                "source": source_file,
                "chunk_index": i,
                "total_chunks": len(chunks)
            }
            
            # Add relevant metadata from original JSON
            if 'title' in metadata:
                chunk_metadata['title'] = metadata['title']
            if 'author' in metadata:
                chunk_metadata['author'] = metadata['author']
            if 'category' in metadata:
                chunk_metadata['category'] = metadata['category']
            if 'publication_date' in metadata:
                chunk_metadata['publication_date'] = metadata['publication_date']
            
            metadatas.append(chunk_metadata)
            
            # Create unique ID for each chunk
            ids.append(f"{source_file}_chunk_{i}")
        
        # Add to collection
        collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        
        print(f"Added {len(chunks)} chunks from {source_file} to collection")


def main():
    """Main function to process JSON files and store in ChromaDB"""
    
    # Configuration
    JSON_FILES = [
        "data/sample1.json",
        "data/sample2.json"
    ]
    CHUNK_SIZE = 500
    CHUNK_OVERLAP = 50
    COLLECTION_NAME = "json_documents"
    PERSIST_DIR = "./chroma_db"
    
    print("=" * 60)
    print("JSON to ChromaDB - Processing Pipeline")
    print("=" * 60)
    
    # Initialize chunker and ChromaDB manager
    chunker = JSONChunker(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    db_manager = ChromaDBManager(persist_directory=PERSIST_DIR)
    
    # Create or get collection
    collection = db_manager.create_or_get_collection(collection_name=COLLECTION_NAME)
    
    # Process each JSON file
    for json_file in JSON_FILES:
        if not os.path.exists(json_file):
            print(f"Warning: File not found - {json_file}")
            continue
        
        print(f"\nProcessing: {json_file}")
        print("-" * 60)
        
        # Chunk the JSON file
        chunks, metadata = chunker.chunk_json_file(json_file)
        print(f"Created {len(chunks)} chunks")
        
        # Add to ChromaDB
        db_manager.add_chunks_to_collection(
            collection=collection,
            chunks=chunks,
            metadata=metadata,
            source_file=os.path.basename(json_file)
        )
    
    # Display collection stats
    print("\n" + "=" * 60)
    print("Processing Complete!")
    print("=" * 60)
    print(f"Collection: {COLLECTION_NAME}")
    print(f"Total documents in collection: {collection.count()}")
    print(f"Persist directory: {PERSIST_DIR}")
    
    # Example query
    print("\n" + "=" * 60)
    print("Example Query - Searching for 'machine learning'")
    print("=" * 60)
    results = collection.query(
        query_texts=["machine learning"],
        n_results=2
    )
    
    if results['documents'] and results['documents'][0]:
        for i, doc in enumerate(results['documents'][0]):
            print(f"\nResult {i+1}:")
            print(f"Document: {doc[:200]}...")
            print(f"Metadata: {results['metadatas'][0][i]}")
    else:
        print("No results found")


if __name__ == "__main__":
    main()
