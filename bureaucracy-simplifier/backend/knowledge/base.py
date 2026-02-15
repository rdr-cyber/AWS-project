import json
import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

@dataclass
class DocumentChunk:
    id: str
    content: str
    metadata: Dict[str, str]
    embedding: Optional[List[float]] = None

class KnowledgeBase:
    def __init__(self):
        self.chunks: List[DocumentChunk] = []
        self.documents: Dict[str, Dict] = {}
    
    def add_document(self, doc_id: str, content: str, metadata: Dict[str, str]):
        """Add a document to the knowledge base"""
        # Add to documents dict
        self.documents[doc_id] = {
            "content": content,
            "metadata": metadata
        }
        
        # Chunk the document
        chunks = self._chunk_document(content, doc_id, metadata)
        
        # Add chunks to storage
        for chunk in chunks:
            self.chunks.append(chunk)
    
    def _chunk_document(self, content: str, doc_id: str, metadata: Dict[str, str]) -> List[DocumentChunk]:
        """Split document into chunks of appropriate size"""
        # Split by paragraphs first
        paragraphs = content.split('\n\n')
        
        chunks = []
        current_chunk = ""
        chunk_id = 0
        
        for paragraph in paragraphs:
            # If adding this paragraph would exceed our token limit (approximated by character count)
            if len(current_chunk) + len(paragraph) > 1500:  # Approximate 300-500 tokens
                if current_chunk.strip():
                    chunks.append(DocumentChunk(
                        id=f"{doc_id}_chunk_{chunk_id}",
                        content=current_chunk.strip(),
                        metadata=metadata.copy()
                    ))
                    chunk_id += 1
                    current_chunk = paragraph
                else:
                    # If the single paragraph is too long, split it by sentences
                    sentences = self._split_long_paragraph(paragraph)
                    for sentence in sentences:
                        if len(sentence) <= 1500:
                            chunks.append(DocumentChunk(
                                id=f"{doc_id}_chunk_{chunk_id}",
                                content=sentence,
                                metadata=metadata.copy()
                            ))
                            chunk_id += 1
                        else:
                            # If sentence is too long, force split by character count
                            sub_chunks = self._force_split_sentence(sentence, 1500)
                            for sub_chunk in sub_chunks:
                                chunks.append(DocumentChunk(
                                    id=f"{doc_id}_chunk_{chunk_id}",
                                    content=sub_chunk,
                                    metadata=metadata.copy()
                                ))
                                chunk_id += 1
            else:
                current_chunk += "\n\n" + paragraph
        
        # Add the last chunk if it exists
        if current_chunk.strip():
            chunks.append(DocumentChunk(
                id=f"{doc_id}_chunk_{chunk_id}",
                content=current_chunk.strip(),
                metadata=metadata.copy()
            ))
        
        return chunks
    
    def _split_long_paragraph(self, paragraph: str) -> List[str]:
        """Split a long paragraph into sentences"""
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+', paragraph)
        return [s.strip() for s in sentences if s.strip()]
    
    def _force_split_sentence(self, sentence: str, max_length: int) -> List[str]:
        """Force split a sentence if it's too long"""
        if len(sentence) <= max_length:
            return [sentence]
        
        chunks = []
        for i in range(0, len(sentence), max_length):
            chunks.append(sentence[i:i+max_length])
        return chunks
    
    def search(self, query: str, top_k: int = 3) -> List[DocumentChunk]:
        """Simple keyword-based search (in production, use vector similarity)"""
        # For simplicity, using keyword matching
        # In production, this would use vector embeddings and cosine similarity
        query_lower = query.lower()
        scored_chunks = []
        
        for chunk in self.chunks:
            score = 0
            content_lower = chunk.content.lower()
            
            # Score based on query term presence
            query_terms = query_lower.split()
            for term in query_terms:
                if term in content_lower:
                    score += 1
            
            scored_chunks.append((score, chunk))
        
        # Sort by score descending
        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        
        # Return top_k chunks
        return [chunk for _, chunk in scored_chunks[:top_k]]