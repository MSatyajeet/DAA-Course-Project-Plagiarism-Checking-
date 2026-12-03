"""File Upload and Text Extraction Router."""

from fastapi import APIRouter, UploadFile, File
from ..schemas import FileExtractResponse
from ..services.file_service import extract_text_from_file

router = APIRouter(prefix="/tools", tags=["File Extraction"])


@router.post("/extract-text", response_model=FileExtractResponse)
async def upload_file_extract_text(file: UploadFile = File(...)):
    """
    Safely extracts text from uploaded .txt, .docx, or .pdf files.
    Enforces file size <= 5MB and word count <= 1,000 words.
    """
    text, word_count, char_count, file_type = await extract_text_from_file(file)
    return FileExtractResponse(
        filename=file.filename or "uploaded_file",
        text=text,
        word_count=word_count,
        char_count=char_count,
        file_type=file_type
    )
