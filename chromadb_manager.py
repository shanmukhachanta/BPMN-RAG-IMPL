"""
ChromaDB Manager with Ollama Embeddings
Handles vector storage and retrieval for Camunda documentation
"""

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
import ollama


class CamundaChromaDBManager:
    """
    Manages ChromaDB operations with Ollama embeddings for Camunda documentation
    """
    
    def __init__(
        self,
        persist_directory: str = "./chroma_db",
        embedding_model: str = "nomic-embed-text",
        collection_name: str = "camunda_docs"
    ):
        """
        Initialize ChromaDB manager with Ollama embeddings
        
        Args:
            persist_directory: Directory to persist ChromaDB data
            embedding_model: Ollama embedding model to use
            collection_name: Name of the ChromaDB collection
        """
        self.persist_directory = persist_directory
        self.embedding_model = embedding_model
        self.collection_name = collection_name
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        
        print(f"Initialized ChromaDB at: {persist_directory}")
        print(f"Using embedding model: {embedding_model}")
    
    def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding using Ollama
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        try:
            response = ollama.embeddings(
                model=self.embedding_model,
                prompt=text
            )
            return response['embedding']
        except Exception as e:
            print(f"Error generating embedding: {e}")
            raise
    
    def create_or_get_collection(self) -> chromadb.Collection:
        """
        Create or get the Camunda documentation collection
        
        Returns:
            ChromaDB collection object
        """
        try:
            # Try to get existing collection
            collection = self.client.get_collection(name=self.collection_name)
            print(f"Using existing collection: {self.collection_name}")
        except:
            # Create new collection if it doesn't exist
            collection = self.client.create_collection(
                name=self.collection_name,
                metadata={
                    "description": "Camunda 8.5 BPMN Documentation",
                    "embedding_model": self.embedding_model
                }
            )
            print(f"Created new collection: {self.collection_name}")
        
        return collection
    
    def delete_collection(self):
        """Delete the collection (useful for re-indexing)"""
        try:
            self.client.delete_collection(name=self.collection_name)
            print(f"Deleted collection: {self.collection_name}")
        except Exception as e:
            print(f"Error deleting collection: {e}")
    
    def add_chunks(
        self,
        chunks: List[Dict[str, Any]],
        show_progress: bool = True
    ):
        """
        Add chunks to ChromaDB with embeddings
        
        Args:
            chunks: List of chunk dictionaries with 'id', 'content', and 'metadata'
            show_progress: Whether to show progress messages
        """
        collection = self.create_or_get_collection()
        
        documents = []
        embeddings = []
        metadatas = []
        ids = []
        
        total = len(chunks)
        
        for i, chunk in enumerate(chunks):
            if show_progress and (i + 1) % 5 == 0:
                print(f"Processing chunk {i + 1}/{total}...")
            
            # Extract chunk data
            chunk_id = chunk['id']
            content = chunk['content']
            metadata = chunk['metadata']
            
            # Generate embedding
            embedding = self._generate_embedding(content)
            
            # Prepare data
            documents.append(content)
            embeddings.append(embedding)
            metadatas.append(metadata)
            ids.append(chunk_id)
        
        # Add to collection
        collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        
        print(f"\nAdded {len(chunks)} chunks to collection '{self.collection_name}'")
    
    def query(
        self,
        query_text: str,
        n_results: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Query the collection using semantic search
        
        Args:
            query_text: Query text
            n_results: Number of results to return
            filter_metadata: Optional metadata filter
            
        Returns:
            Query results with documents, metadatas, and distances
        """
        collection = self.create_or_get_collection()
        
        # Generate query embedding
        query_embedding = self._generate_embedding(query_text)
        
        # Query collection
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=filter_metadata
        )
        
        return results
    
    def query_by_element_type(
        self,
        query_text: str,
        element_type: str,
        n_results: int = 5
    ) -> Dict[str, Any]:
        """
        Query filtered by element type (e.g., 'user_task', 'service_task')
        
        Args:
            query_text: Query text
            element_type: BPMN element type to filter by
            n_results: Number of results to return
            
        Returns:
            Query results
        """
        return self.query(
            query_text=query_text,
            n_results=n_results,
            filter_metadata={"element_type": element_type}
        )
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the collection
        
        Returns:
            Dictionary with collection statistics
        """
        try:
            collection = self.create_or_get_collection()
            count = collection.count()
            
            # Get sample to analyze metadata
            if count > 0:
                sample = collection.get(limit=min(count, 100))
                
                # Count element types
                element_types = {}
                doc_categories = {}
                
                for metadata in sample['metadatas']:
                    elem_type = metadata.get('element_type', 'unknown')
                    element_types[elem_type] = element_types.get(elem_type, 0) + 1
                    
                    doc_cat = metadata.get('doc_category', 'unknown')
                    doc_categories[doc_cat] = doc_categories.get(doc_cat, 0) + 1
                
                return {
                    'total_documents': count,
                    'element_types': element_types,
                    'doc_categories': doc_categories,
                    'collection_name': self.collection_name,
                    'embedding_model': self.embedding_model
                }
            else:
                return {
                    'total_documents': 0,
                    'collection_name': self.collection_name,
                    'embedding_model': self.embedding_model
                }
        except Exception as e:
            return {'error': str(e)}


if __name__ == "__main__":
    # Test the ChromaDB manager
    manager = CamundaChromaDBManager()
    
    # Get stats
    stats = manager.get_collection_stats()
    print("\n" + "=" * 60)
    print("Collection Statistics")
    print("=" * 60)
    for key, value in stats.items():
        print(f"{key}: {value}")
