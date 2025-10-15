"""
Enhanced JSON Chunker for Camunda Documentation
Optimized for BPMN element documentation with metadata preservation
"""

import json
import os
from typing import List, Dict, Any, Tuple


class CamundaDocumentChunker:
    """
    Specialized chunker for Camunda documentation
    Preserves document structure and metadata for optimal RAG retrieval
    """
    
    def __init__(self):
        """Initialize the Camunda document chunker"""
        pass
    
    def load_json_file(self, file_path: str) -> Dict[str, Any]:
        """Load a JSON file and return its contents"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def chunk_camunda_documentation(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Process Camunda documentation JSON and create chunks
        
        Each document in the JSON becomes a separate chunk with:
        - Full content preserved (no splitting)
        - All metadata preserved
        - Additional context from knowledge_base section
        
        Args:
            file_path: Path to the JSON documentation file
            
        Returns:
            List of chunk dictionaries with content and metadata
        """
        data = self.load_json_file(file_path)
        chunks = []
        
        # Extract knowledge base metadata
        kb_metadata = data.get('knowledge_base', {})
        element_type = kb_metadata.get('element', 'unknown')
        version = kb_metadata.get('version', '8.5')
        source = kb_metadata.get('source', 'Camunda Documentation')
        
        # Process each document
        documents = data.get('documents', [])
        for doc in documents:
            doc_id = doc.get('id', 'unknown')
            content = doc.get('content', '')
            doc_metadata = doc.get('metadata', {})
            
            # Create enhanced metadata
            chunk_metadata = {
                'doc_id': doc_id,
                'element_type': element_type,
                'camunda_version': version,
                'source': source,
                'source_file': os.path.basename(file_path),
                **doc_metadata  # Merge document-specific metadata
            }
            
            # Filter out list-type metadata values (ChromaDB requirement)
            filtered_metadata = {}
            for key, value in chunk_metadata.items():
                if isinstance(value, (str, int, float, bool)):
                    filtered_metadata[key] = value
                elif isinstance(value, list):
                    # Convert list to string representation
                    filtered_metadata[key] = ', '.join(str(item) for item in value)
                else:
                    # Skip other types (dict, None, etc.)
                    filtered_metadata[key] = str(value)
            
            # Create chunk
            chunk = {
                'id': doc_id,
                'content': content,
                'metadata': filtered_metadata
            }
            
            chunks.append(chunk)
        
        return chunks
    
    def process_multiple_files(self, file_paths: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Process multiple Camunda documentation files
        
        Args:
            file_paths: List of paths to JSON documentation files
            
        Returns:
            Dictionary mapping file names to their chunks
        """
        all_chunks = {}
        
        for file_path in file_paths:
            if not os.path.exists(file_path):
                print(f"Warning: File not found - {file_path}")
                continue
            
            file_name = os.path.basename(file_path)
            chunks = self.chunk_camunda_documentation(file_path)
            all_chunks[file_name] = chunks
            
            print(f"Processed {file_name}: {len(chunks)} chunks")
        
        return all_chunks
    
    def get_chunk_statistics(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Get statistics about the chunks
        
        Args:
            chunks: List of chunk dictionaries
            
        Returns:
            Dictionary with statistics
        """
        if not chunks:
            return {'total_chunks': 0}
        
        total_chunks = len(chunks)
        total_chars = sum(len(chunk['content']) for chunk in chunks)
        avg_chars = total_chars / total_chunks if total_chunks > 0 else 0
        
        # Count by document category
        categories = {}
        for chunk in chunks:
            category = chunk['metadata'].get('doc_category', 'unknown')
            categories[category] = categories.get(category, 0) + 1
        
        # Count by complexity
        complexities = {}
        for chunk in chunks:
            complexity = chunk['metadata'].get('example_complexity', 'N/A')
            complexities[complexity] = complexities.get(complexity, 0) + 1
        
        return {
            'total_chunks': total_chunks,
            'total_characters': total_chars,
            'avg_characters_per_chunk': round(avg_chars, 2),
            'categories': categories,
            'complexities': complexities
        }


if __name__ == "__main__":
    # Test the chunker
    chunker = CamundaDocumentChunker()
    
    test_files = [
        "data/userTask.json",
        "data/serviceTask.json"
    ]
    
    all_chunks = chunker.process_multiple_files(test_files)
    
    print("\n" + "=" * 60)
    print("Chunking Statistics")
    print("=" * 60)
    
    for file_name, chunks in all_chunks.items():
        print(f"\n{file_name}:")
        stats = chunker.get_chunk_statistics(chunks)
        for key, value in stats.items():
            print(f"  {key}: {value}")
