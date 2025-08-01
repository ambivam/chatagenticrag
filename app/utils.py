
"""
Utility functions for Agentic RAG BDD Test Generator
"""

import os
import re
import json
import hashlib
from typing import List, Dict, Any, Optional, Union
from pathlib import Path
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


def sanitize_filename(filename: str) -> str:
    """Sanitize filename by removing invalid characters"""
    # Remove invalid characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove multiple underscores
    sanitized = re.sub(r'_+', '_', sanitized)
    
    # Trim and ensure it's not empty
    sanitized = sanitized.strip('_')
    if not sanitized:
        sanitized = 'untitled'
    
    # Limit length
    if len(sanitized) > 100:
        sanitized = sanitized[:100]
    
    return sanitized


def generate_session_id(prefix: str = "session") -> str:
    """Generate a unique session ID"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"{prefix}_{timestamp}"


def extract_keywords(text: str, min_length: int = 3, max_keywords: int = 20) -> List[str]:
    """Extract keywords from text"""
    # Simple keyword extraction
    words = re.findall(r'\b\w+\b', text.lower())
    
    # Filter out common stop words
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through', 'during',
        'before', 'after', 'above', 'below', 'between', 'among', 'is', 'are',
        'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does',
        'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can',
        'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they'
    }
    
    # Filter and deduplicate
    keywords = []
    seen = set()
    
    for word in words:
        if (len(word) >= min_length and 
            word not in stop_words and 
            word not in seen and
            word.isalpha()):
            keywords.append(word)
            seen.add(word)
            
            if len(keywords) >= max_keywords:
                break
    
    return keywords


def calculate_text_similarity(text1: str, text2: str) -> float:
    """Calculate simple text similarity using Jaccard similarity"""
    if not text1 or not text2:
        return 0.0
    
    # Extract words
    words1 = set(extract_keywords(text1))
    words2 = set(extract_keywords(text2))
    
    if not words1 or not words2:
        return 0.0
    
    # Calculate Jaccard similarity
    intersection = len(words1.intersection(words2))
    union = len(words1.union(words2))
    
    return intersection / union if union > 0 else 0.0


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"


def validate_file_type(file_path: str, allowed_extensions: List[str]) -> bool:
    """Validate if file type is allowed"""
    file_ext = Path(file_path).suffix.lower()
    return file_ext in [ext.lower() for ext in allowed_extensions]


def clean_text(text: str) -> str:
    """Clean and normalize text"""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters but keep basic punctuation
    text = re.sub(r'[^\w\s.,!?;:()\-]', '', text)
    
    # Trim
    text = text.strip()
    
    return text


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> List[Dict[str, Any]]:
    """Split text into overlapping chunks"""
    if not text:
        return []
    
    chunks = []
    start = 0
    chunk_id = 0
    
    while start < len(text):
        end = start + chunk_size
        
        # Try to break at sentence boundary
        if end < len(text):
            # Look for sentence endings
            for i in range(end, max(start + chunk_size // 2, end - 200), -1):
                if text[i] in '.!?\n':
                    end = i + 1
                    break
        
        chunk_text = text[start:end].strip()
        
        if chunk_text:
            chunks.append({
                'id': chunk_id,
                'text': chunk_text,
                'start': start,
                'end': end,
                'length': len(chunk_text)
            })
            chunk_id += 1
        
        start = max(start + chunk_size - overlap, end)
    
    return chunks


def hash_content(content: str) -> str:
    """Generate hash for content"""
    return hashlib.md5(content.encode('utf-8')).hexdigest()


def format_timestamp(timestamp: Union[str, datetime], format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format timestamp for display"""
    if isinstance(timestamp, str):
        try:
            # Try to parse ISO format
            dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        except ValueError:
            return timestamp
    elif isinstance(timestamp, datetime):
        dt = timestamp
    else:
        return str(timestamp)
    
    return dt.strftime(format_str)


def parse_bdd_scenario(scenario_text: str) -> Dict[str, Any]:
    """Parse BDD scenario text and extract components"""
    lines = scenario_text.strip().split('\n')
    
    result = {
        'feature': '',
        'scenario': '',
        'given': [],
        'when': [],
        'then': [],
        'and': [],
        'but': []
    }
    
    current_section = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Check for keywords
        if line.lower().startswith('feature:'):
            result['feature'] = line[8:].strip()
        elif line.lower().startswith('scenario:'):
            result['scenario'] = line[9:].strip()
            current_section = 'scenario'
        elif line.lower().startswith('given'):
            result['given'].append(line[5:].strip())
            current_section = 'given'
        elif line.lower().startswith('when'):
            result['when'].append(line[4:].strip())
            current_section = 'when'
        elif line.lower().startswith('then'):
            result['then'].append(line[4:].strip())
            current_section = 'then'
        elif line.lower().startswith('and'):
            if current_section:
                result[current_section].append(line[3:].strip())
        elif line.lower().startswith('but'):
            result['but'].append(line[3:].strip())
    
    return result


def validate_bdd_scenario(scenario_text: str) -> Dict[str, Any]:
    """Validate BDD scenario structure"""
    parsed = parse_bdd_scenario(scenario_text)
    
    errors = []
    warnings = []
    
    # Check required components
    if not parsed['feature']:
        errors.append("Missing Feature declaration")
    
    if not parsed['scenario']:
        errors.append("Missing Scenario declaration")
    
    if not parsed['given']:
        warnings.append("No Given steps found")
    
    if not parsed['when']:
        warnings.append("No When steps found")
    
    if not parsed['then']:
        warnings.append("No Then steps found")
    
    return {
        'valid': len(errors) == 0,
        'errors': errors,
        'warnings': warnings,
        'parsed': parsed
    }


def create_backup(file_path: str, backup_dir: str = "backups") -> Optional[str]:
    """Create backup of a file"""
    try:
        source_path = Path(file_path)
        if not source_path.exists():
            return None
        
        backup_path = Path(backup_dir)
        backup_path.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"{source_path.stem}_{timestamp}{source_path.suffix}"
        backup_file = backup_path / backup_filename
        
        # Copy file
        import shutil
        shutil.copy2(source_path, backup_file)
        
        logger.info(f"Created backup: {backup_file}")
        return str(backup_file)
        
    except Exception as e:
        logger.error(f"Failed to create backup: {e}")
        return None


def cleanup_old_files(directory: str, days_old: int = 30, pattern: str = "*") -> int:
    """Clean up old files in directory"""
    try:
        dir_path = Path(directory)
        if not dir_path.exists():
            return 0
        
        cutoff_date = datetime.now() - timedelta(days=days_old)
        deleted_count = 0
        
        for file_path in dir_path.glob(pattern):
            if file_path.is_file():
                file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                if file_time < cutoff_date:
                    try:
                        file_path.unlink()
                        deleted_count += 1
                        logger.debug(f"Deleted old file: {file_path}")
                    except Exception as e:
                        logger.warning(f"Failed to delete {file_path}: {e}")
        
        logger.info(f"Cleaned up {deleted_count} old files from {directory}")
        return deleted_count
        
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")
        return 0


def ensure_directory(directory: str) -> bool:
    """Ensure directory exists, create if it doesn't"""
    try:
        Path(directory).mkdir(parents=True, exist_ok=True)
        return True
    except Exception as e:
        logger.error(f"Failed to create directory {directory}: {e}")
        return False


def load_json_file(file_path: str) -> Optional[Dict[str, Any]]:
    """Load JSON file safely"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load JSON file {file_path}: {e}")
        return None


def save_json_file(data: Dict[str, Any], file_path: str) -> bool:
    """Save data to JSON file safely"""
    try:
        # Ensure directory exists
        ensure_directory(str(Path(file_path).parent))
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        return True
    except Exception as e:
        logger.error(f"Failed to save JSON file {file_path}: {e}")
        return False


def get_file_info(file_path: str) -> Dict[str, Any]:
    """Get comprehensive file information"""
    try:
        path = Path(file_path)
        if not path.exists():
            return {'exists': False}
        
        stat = path.stat()
        
        return {
            'exists': True,
            'name': path.name,
            'stem': path.stem,
            'suffix': path.suffix,
            'size': stat.st_size,
            'size_formatted': format_file_size(stat.st_size),
            'created': datetime.fromtimestamp(stat.st_ctime),
            'modified': datetime.fromtimestamp(stat.st_mtime),
            'is_file': path.is_file(),
            'is_dir': path.is_dir(),
            'parent': str(path.parent)
        }
        
    except Exception as e:
        logger.error(f"Error getting file info for {file_path}: {e}")
        return {'exists': False, 'error': str(e)}


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to specified length"""
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def normalize_whitespace(text: str) -> str:
    """Normalize whitespace in text"""
    if not text:
        return ""
    
    # Replace multiple whitespace with single space
    text = re.sub(r'\s+', ' ', text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text


def extract_urls(text: str) -> List[str]:
    """Extract URLs from text"""
    url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
    return re.findall(url_pattern, text)


def mask_sensitive_data(text: str, patterns: List[str] = None) -> str:
    """Mask sensitive data in text"""
    if not text:
        return text
    
    if patterns is None:
        patterns = [
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
            r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',  # Credit card
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
            r'\b(?:\d{1,3}\.){3}\d{1,3}\b'  # IP address
        ]
    
    masked_text = text
    for pattern in patterns:
        masked_text = re.sub(pattern, '[MASKED]', masked_text)
    
    return masked_text
