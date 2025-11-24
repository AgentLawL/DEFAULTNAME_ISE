"""
Document Parser - Extract text from PDF/TXT/DOCX files
"""
from pathlib import Path
from typing import List, Tuple
import PyPDF2
from PIL import Image
import io

class DocumentParser:
    """Parse various document formats"""

    @staticmethod
    def parse_file(file_path: str) -> Tuple[str, str]:
        """
        Parse document and extract text

        Args:
            file_path: Path to document

        Returns:
            Tuple[str, str]: (full_text, file_type)
        """
        path = Path(file_path)
        suffix = path.suffix.lower()

        try:
            if suffix == '.pdf':
                return DocumentParser._parse_pdf(file_path), 'pdf'
            elif suffix in ['.txt', '.md', '.csv', '.json', '.xml', '.html', '.css', '.js',
                           '.py', '.java', '.cpp', '.c', '.h', '.sh', '.yml', '.yaml', '.log',
                           '.rst', '.tex', '.sql', '.r', '.rb', '.go', '.rs', '.kt', '.swift']:
                # Text-based files
                return DocumentParser._parse_txt(file_path), 'text'
            elif suffix in ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp']:
                return DocumentParser._parse_image(file_path), 'image'
            else:
                # Fallback: try to parse as text for any other file type
                try:
                    text = DocumentParser._parse_txt(file_path)
                    if text.strip():
                        return text, 'text'
                    else:
                        return f"[Empty file: {path.name}]", 'empty'
                except UnicodeDecodeError:
                    # Binary file that can't be read as text
                    return f"[Binary file: {path.name}, Size: {path.stat().st_size} bytes]", 'binary'
        except Exception as e:
            # If all parsing fails, return metadata
            return f"[File: {path.name}, Type: {suffix}, Error: {str(e)}]", 'error'

    @staticmethod
    def _parse_pdf(file_path: str) -> str:
        """Extract text from PDF using PyPDF2"""
        text_parts = []

        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)

            for page_num, page in enumerate(pdf_reader.pages):
                page_text = page.extract_text()
                if page_text.strip():
                    text_parts.append(f"[Page {page_num + 1}]\n{page_text}")

        return "\n\n".join(text_parts)

    @staticmethod
    def _parse_txt(file_path: str) -> str:
        """Read plain text file"""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            return file.read()

    @staticmethod
    def _parse_image(file_path: str) -> str:
        """
        Parse image file (returns metadata for now)
        TODO: Add OCR support with pytesseract if needed
        """
        img = Image.open(file_path)
        return f"[Image: {img.format}, Size: {img.size}, Mode: {img.mode}]"

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """
        Split text into overlapping chunks for better retrieval

        Args:
            text: Input text
            chunk_size: Maximum characters per chunk
            overlap: Overlap between chunks

        Returns:
            List[str]: Text chunks
        """
        if len(text) <= chunk_size:
            return [text]

        chunks = []
        start = 0

        while start < len(text):
            end = start + chunk_size

            # Try to break at sentence boundary
            if end < len(text):
                # Look for period, question mark, or exclamation within last 100 chars
                break_point = text.rfind('.', start, end)
                if break_point == -1:
                    break_point = text.rfind('?', start, end)
                if break_point == -1:
                    break_point = text.rfind('!', start, end)

                if break_point != -1 and break_point > start + chunk_size // 2:
                    end = break_point + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - overlap

        return chunks
