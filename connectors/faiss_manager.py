
"""
FAISS Vector Store Manager for Agentic RAG BDD Test Generator
Handles document processing, embedding, and similarity search
"""

import os
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
import logging
from pathlib import Path
import json
import pickle
from datetime import datetime

# Optional imports with fallbacks
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    faiss = None

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    fitz = None

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    Document = None

try:
    import openpyxl
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False
    openpyxl = None

try:
    from pptx import Presentation
    PPTX_AVAILABLE = True
except ImportError:
    PPTX_AVAILABLE = False
    Presentation = None

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None

logger = logging.getLogger(__name__)


class FAISSManager:
    """FAISS vector store manager with document processing capabilities"""
    
    def __init__(self, index_path: str = "faiss_index", model_name: str = "all-MiniLM-L6-v2"):
        self.index_path = Path(index_path)
        self.index_path.mkdir(exist_ok=True)
        self.model_name = model_name
        self.model = None
        self.index = None
        self.documents = []
        self.metadata = []
        self.dimension = 384  # Default for all-MiniLM-L6-v2
        
        # Check if required dependencies are available
        if not FAISS_AVAILABLE:
            logger.warning("FAISS not available. Please install with: pip install faiss-cpu")
            return
        
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            logger.warning("sentence-transformers not available. Please install with: pip install sentence-transformers")
            return
        
        self._load_model()
        self._load_or_create_index()
    
    def _load_model(self):
        """Load sentence transformer model"""
        try:
            self.model = SentenceTransformer(self.model_name)
            self.dimension = self.model.get_sentence_embedding_dimension()
            logger.info(f"Loaded embedding model: {self.model_name} (dimension: {self.dimension})")
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            raise
    
    def _load_or_create_index(self):
        """Load existing FAISS index or create new one"""
        index_file = self.index_path / "faiss.index"
        metadata_file = self.index_path / "metadata.pkl"
        documents_file = self.index_path / "documents.pkl"
        
        if index_file.exists() and metadata_file.exists() and documents_file.exists():
            try:
                self.index = faiss.read_index(str(index_file))
                with open(metadata_file, 'rb') as f:
                    self.metadata = pickle.load(f)
                with open(documents_file, 'rb') as f:
                    self.documents = pickle.load(f)
                logger.info(f"Loaded existing FAISS index with {len(self.documents)} documents")
            except Exception as e:
                logger.warning(f"Error loading existing index: {e}. Creating new index.")
                self._create_new_index()
        else:
            self._create_new_index()
    
    def _create_new_index(self):
        """Create new FAISS index"""
        self.index = faiss.IndexFlatIP(self.dimension)  # Inner product for cosine similarity
        self.documents = []
        self.metadata = []
        logger.info("Created new FAISS index")
    
    def save_index(self):
        """Save FAISS index and metadata to disk"""
        try:
            index_file = self.index_path / "faiss.index"
            metadata_file = self.index_path / "metadata.pkl"
            documents_file = self.index_path / "documents.pkl"
            
            faiss.write_index(self.index, str(index_file))
            with open(metadata_file, 'wb') as f:
                pickle.dump(self.metadata, f)
            with open(documents_file, 'wb') as f:
                pickle.dump(self.documents, f)
            
            logger.info("FAISS index saved successfully")
        except Exception as e:
            logger.error(f"Error saving index: {e}")
    
    def process_document(self, file_path: str) -> List[Dict[str, Any]]:
        """Process document and extract text chunks"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            return []
        
        try:
            if file_path.suffix.lower() == '.pdf':
                return self._process_pdf(file_path)
            elif file_path.suffix.lower() in ['.docx', '.doc']:
                return self._process_word(file_path)
            elif file_path.suffix.lower() in ['.xlsx', '.xls']:
                return self._process_excel(file_path)
            elif file_path.suffix.lower() in ['.pptx', '.ppt']:
                return self._process_powerpoint(file_path)
            elif file_path.suffix.lower() in ['.txt', '.md']:
                return self._process_text(file_path)
            elif file_path.suffix.lower() == '.json':
                return self._process_json(file_path)
            elif file_path.suffix.lower() == '.csv':
                return self._process_csv(file_path)
            else:
                logger.warning(f"Unsupported file type: {file_path.suffix}")
                return []
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")
            return []
    
    def _process_pdf(self, file_path: Path) -> List[Dict[str, Any]]:
        """Process PDF file"""
        chunks = []
        doc = fitz.open(file_path)
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text = page.get_text()
            
            if text.strip():
                chunks.extend(self._chunk_text(text, {
                    'source': str(file_path),
                    'type': 'pdf',
                    'page': page_num + 1,
                    'processed_at': datetime.now().isoformat()
                }))
        
        doc.close()
        return chunks
    
    def _process_word(self, file_path: Path) -> List[Dict[str, Any]]:
        """Process Word document"""
        doc = Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        
        return self._chunk_text(text, {
            'source': str(file_path),
            'type': 'word',
            'processed_at': datetime.now().isoformat()
        })
    
    def _process_excel(self, file_path: Path) -> List[Dict[str, Any]]:
        """Process Excel file"""
        chunks = []
        workbook = openpyxl.load_workbook(file_path, data_only=True)
        
        for sheet_name in workbook.sheetnames:
            sheet = workbook[sheet_name]
            
            # Extract headers and data
            data = []
            for row in sheet.iter_rows(values_only=True):
                if any(cell is not None for cell in row):
                    data.append([str(cell) if cell is not None else '' for cell in row])
            
            if data:
                # Convert to text format
                text = f"Sheet: {sheet_name}\n"
                if data:
                    headers = data[0]
                    text += "Headers: " + " | ".join(headers) + "\n\n"
                    
                    for row in data[1:]:
                        row_text = " | ".join(row)
                        text += row_text + "\n"
                
                chunks.extend(self._chunk_text(text, {
                    'source': str(file_path),
                    'type': 'excel',
                    'sheet': sheet_name,
                    'processed_at': datetime.now().isoformat()
                }))
        
        return chunks
    
    def _process_powerpoint(self, file_path: Path) -> List[Dict[str, Any]]:
        """Process PowerPoint file"""
        chunks = []
        prs = Presentation(file_path)
        
        for slide_num, slide in enumerate(prs.slides):
            text_content = []
            
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    text_content.append(shape.text)
            
            if text_content:
                text = "\n".join(text_content)
                chunks.extend(self._chunk_text(text, {
                    'source': str(file_path),
                    'type': 'powerpoint',
                    'slide': slide_num + 1,
                    'processed_at': datetime.now().isoformat()
                }))
        
        return chunks
    
    def _process_text(self, file_path: Path) -> List[Dict[str, Any]]:
        """Process text/markdown file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        return self._chunk_text(text, {
            'source': str(file_path),
            'type': file_path.suffix[1:],
            'processed_at': datetime.now().isoformat()
        })
    
    def _process_json(self, file_path: Path) -> List[Dict[str, Any]]:
        """Process JSON file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Convert JSON to readable text
        text = json.dumps(data, indent=2, ensure_ascii=False)
        
        return self._chunk_text(text, {
            'source': str(file_path),
            'type': 'json',
            'processed_at': datetime.now().isoformat()
        })
    
    def _process_csv(self, file_path: Path) -> List[Dict[str, Any]]:
        """Process CSV file"""
        df = pd.read_csv(file_path)
        
        # Convert DataFrame to text
        text = f"CSV File: {file_path.name}\n"
        text += f"Columns: {', '.join(df.columns)}\n\n"
        text += df.to_string(index=False)
        
        return self._chunk_text(text, {
            'source': str(file_path),
            'type': 'csv',
            'rows': len(df),
            'columns': list(df.columns),
            'processed_at': datetime.now().isoformat()
        })
    
    def _chunk_text(self, text: str, metadata: Dict[str, Any], 
                   chunk_size: int = 1000, overlap: int = 200) -> List[Dict[str, Any]]:
        """Split text into overlapping chunks"""
        chunks = []
        text = text.strip()
        
        if not text:
            return chunks
        
        start = 0
        chunk_id = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Try to break at sentence or paragraph boundary
            if end < len(text):
                # Look for sentence endings
                for i in range(end, max(start + chunk_size // 2, end - 200), -1):
                    if text[i] in '.!?\n':
                        end = i + 1
                        break
            
            chunk_text = text[start:end].strip()
            
            if chunk_text:
                chunk_metadata = metadata.copy()
                chunk_metadata.update({
                    'chunk_id': chunk_id,
                    'start_pos': start,
                    'end_pos': end,
                    'chunk_length': len(chunk_text)
                })
                
                chunks.append({
                    'text': chunk_text,
                    'metadata': chunk_metadata
                })
                
                chunk_id += 1
            
            start = max(start + chunk_size - overlap, end)
        
        return chunks
    
    def add_documents(self, file_paths: List[str]) -> int:
        """Add documents to the vector store"""
        added_count = 0
        
        for file_path in file_paths:
            logger.info(f"Processing document: {file_path}")
            chunks = self.process_document(file_path)
            
            if chunks:
                texts = [chunk['text'] for chunk in chunks]
                embeddings = self.model.encode(texts, normalize_embeddings=True)
                
                # Add to FAISS index
                self.index.add(embeddings.astype('float32'))
                
                # Store documents and metadata
                self.documents.extend(texts)
                self.metadata.extend([chunk['metadata'] for chunk in chunks])
                
                added_count += len(chunks)
                logger.info(f"Added {len(chunks)} chunks from {file_path}")
        
        if added_count > 0:
            self.save_index()
            logger.info(f"Total documents added: {added_count}")
        
        return added_count
    
    def search(self, query: str, k: int = 10, score_threshold: float = 0.5) -> List[Dict[str, Any]]:
        """Search for similar documents"""
        if not self.documents:
            logger.warning("No documents in index")
            return []
        
        try:
            # Encode query
            query_embedding = self.model.encode([query], normalize_embeddings=True)
            
            # Search
            scores, indices = self.index.search(query_embedding.astype('float32'), k)
            
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx != -1 and score >= score_threshold:
                    results.append({
                        'text': self.documents[idx],
                        'metadata': self.metadata[idx],
                        'score': float(score)
                    })
            
            logger.info(f"Found {len(results)} relevant documents for query")
            return results
            
        except Exception as e:
            logger.error(f"Error during search: {e}")
            return []
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store"""
        if not self.documents:
            return {'total_documents': 0, 'total_chunks': 0}
        
        # Count documents by type
        type_counts = {}
        source_counts = {}
        
        for meta in self.metadata:
            doc_type = meta.get('type', 'unknown')
            source = meta.get('source', 'unknown')
            
            type_counts[doc_type] = type_counts.get(doc_type, 0) + 1
            source_counts[source] = source_counts.get(source, 0) + 1
        
        return {
            'total_documents': len(set(meta.get('source', '') for meta in self.metadata)),
            'total_chunks': len(self.documents),
            'types': type_counts,
            'sources': list(source_counts.keys())[:10],  # Top 10 sources
            'index_dimension': self.dimension,
            'model_name': self.model_name
        }
