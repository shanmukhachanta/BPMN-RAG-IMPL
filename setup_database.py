"""
Setup Script - Index Camunda Documentation into ChromaDB
Run this once to populate the database with your documentation
"""

from camunda_chunker import CamundaDocumentChunker
from chromadb_manager import CamundaChromaDBManager
import sys


def setup_database(
    json_files: list,
    persist_directory: str = "./chroma_db",
    embedding_model: str = "nomic-embed-text",
    collection_name: str = "camunda_docs",
    reset: bool = False
):
    """
    Setup ChromaDB with Camunda documentation
    
    Args:
        json_files: List of JSON documentation files
        persist_directory: Where to store ChromaDB
        embedding_model: Ollama embedding model
        collection_name: ChromaDB collection name
        reset: Whether to delete existing collection first
    """
    print("=" * 60)
    print("Camunda Documentation Indexing")
    print("=" * 60)
    
    # Step 1: Chunk the documentation
    print("\nStep 1: Chunking documentation files...")
    chunker = CamundaDocumentChunker()
    all_chunks_by_file = chunker.process_multiple_files(json_files)
    
    # Flatten chunks
    all_chunks = []
    for file_name, chunks in all_chunks_by_file.items():
        all_chunks.extend(chunks)
    
    print(f"\nTotal chunks created: {len(all_chunks)}")
    
    # Show statistics
    print("\n" + "-" * 60)
    print("Chunk Statistics:")
    print("-" * 60)
    stats = chunker.get_chunk_statistics(all_chunks)
    for key, value in stats.items():
        print(f"{key}: {value}")
    
    # Step 2: Initialize ChromaDB
    print("\n" + "=" * 60)
    print("Step 2: Initializing ChromaDB...")
    print("=" * 60)
    
    db_manager = CamundaChromaDBManager(
        persist_directory=persist_directory,
        embedding_model=embedding_model,
        collection_name=collection_name
    )
    
    # Reset if requested
    if reset:
        print("\nResetting collection (deleting existing data)...")
        db_manager.delete_collection()
    
    # Step 3: Add chunks to ChromaDB
    print("\n" + "=" * 60)
    print("Step 3: Generating embeddings and indexing...")
    print("=" * 60)
    print("\nThis may take a few minutes depending on the number of chunks...")
    print("Embedding model will be downloaded if not already present.\n")
    
    try:
        db_manager.add_chunks(all_chunks, show_progress=True)
    except Exception as e:
        print(f"\nError during indexing: {e}")
        print("\nTroubleshooting:")
        print("1. Ensure Ollama is running: ollama serve")
        print(f"2. Ensure embedding model is available: ollama pull {embedding_model}")
        sys.exit(1)
    
    # Step 4: Verify
    print("\n" + "=" * 60)
    print("Step 4: Verification")
    print("=" * 60)
    
    stats = db_manager.get_collection_stats()
    print("\nCollection Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Test query
    print("\n" + "-" * 60)
    print("Test Query: 'user task with form'")
    print("-" * 60)
    
    try:
        results = db_manager.query("user task with form", n_results=3)
        
        if results['documents'] and results['documents'][0]:
            print(f"\nFound {len(results['documents'][0])} results:")
            for i, (doc, metadata) in enumerate(zip(
                results['documents'][0],
                results['metadatas'][0]
            )):
                print(f"\n{i+1}. {metadata.get('doc_id', 'unknown')}")
                print(f"   Element: {metadata.get('element_type', 'unknown')}")
                print(f"   Category: {metadata.get('doc_category', 'unknown')}")
                print(f"   Preview: {doc[:150]}...")
        else:
            print("No results found")
    except Exception as e:
        print(f"Error during test query: {e}")
    
    print("\n" + "=" * 60)
    print("Setup Complete!")
    print("=" * 60)
    print(f"\nDatabase location: {persist_directory}")
    print(f"Collection: {collection_name}")
    print(f"Total documents: {stats.get('total_documents', 0)}")
    print("\nYou can now run the workflow generator!")


if __name__ == "__main__":
    # Configuration
    JSON_FILES = [
        "data/userTask.json",
        "data/serviceTask.json",
         "data/bpmnDiagram.json"
    ]
    
    PERSIST_DIR = "./chroma_db"
    EMBEDDING_MODEL = "nomic-embed-text"  # Best embedding model for Ollama
    COLLECTION_NAME = "camunda_docs"
    
    # Check if reset flag is provided
    reset = "--reset" in sys.argv
    
    if reset:
        print("\n⚠️  WARNING: This will delete the existing collection!")
        response = input("Continue? (yes/no): ")
        if response.lower() != 'yes':
            print("Aborted.")
            sys.exit(0)
    
    # Run setup
    setup_database(
        json_files=JSON_FILES,
        persist_directory=PERSIST_DIR,
        embedding_model=EMBEDDING_MODEL,
        collection_name=COLLECTION_NAME,
        reset=reset
    )
