"""File handling and text extraction service for TXT, DOCX, and PDF."""

import io
import re
from typing import Tuple
from fastapi import UploadFile, HTTPException
import docx
import pypdf

from ..config import settings


def count_words(text: str) -> int:
    """Accurately counts words in a text string consistently across backend & frontend."""
    if not text:
        return 0
    words = re.findall(r"\b\w+(?:'\w+)?\b", text)
    return len(words)


def validate_word_limit(text: str, max_words: int = 1000) -> int:
    """Validates that text does not exceed word limit. Returns word count."""
    count = count_words(text)
    if count > max_words:
        raise HTTPException(
            status_code=400,
            detail=f"Word limit exceeded. Submitted text contains {count} words; maximum allowed is {max_words} words."
        )
    return count


async def extract_text_from_file(file: UploadFile) -> Tuple[str, int, int, str]:
    """
    Safely extracts text from uploaded TXT, DOCX, or PDF file.
    
    Returns:
        extracted_text: str
        word_count: int
        char_count: int
        file_type: str
    """
    filename = file.filename or "unknown"
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    
    content_bytes = await file.read()
    
    # Check file size
    if len(content_bytes) > settings.MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_BYTES // (1024*1024)}MB."
        )
        
    extracted_text = ""
    
    if ext == "txt":
        try:
            extracted_text = content_bytes.decode("utf-8")
        except UnicodeDecodeError:
            try:
                extracted_text = content_bytes.decode("latin-1")
            except Exception as e:
                raise HTTPException(status_code=400, detail="Failed to decode text file. Ensure it is valid UTF-8.")
                
    elif ext == "docx":
        try:
            doc_stream = io.BytesIO(content_bytes)
            doc = docx.Document(doc_stream)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            extracted_text = "\n\n".join(paragraphs)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to parse DOCX document: {str(e)}")
            
    elif ext == "pdf":
        try:
            pdf_stream = io.BytesIO(content_bytes)
            reader = pypdf.PdfReader(pdf_stream)
            extracted_parts = []
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    extracted_parts.append(page_text.strip())
            extracted_text = "\n\n".join(extracted_parts)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to parse PDF document: {str(e)}")
            
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Supported formats: .txt, .docx, .pdf"
        )
        
    extracted_text = extracted_text.strip()
    if not extracted_text:
        raise HTTPException(status_code=400, detail="The uploaded file contains no readable text.")
        
    w_count = count_words(extracted_text)
    if w_count > settings.MAX_WORD_LIMIT:
        raise HTTPException(
            status_code=400,
            detail=f"The uploaded document contains {w_count} words, which exceeds the limit of {settings.MAX_WORD_LIMIT} words."
        )
        
    return extracted_text, w_count, len(extracted_text), ext
