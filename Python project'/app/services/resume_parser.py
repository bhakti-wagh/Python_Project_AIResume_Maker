from pathlib import Path

import pdfplumber
from docx import Document


class ResumeParseError(ValueError):
    """Raised when a supported document has no readable text."""


def extract_text(file_path):
    """Extract text from a PDF or DOCX resume, reporting unreadable documents."""
    suffix = Path(file_path).suffix.lower()
    try:
        if suffix == ".pdf":
            with pdfplumber.open(file_path) as pdf:
                text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        elif suffix == ".docx":
            document = Document(file_path)
            parts = [paragraph.text for paragraph in document.paragraphs]
            for table in document.tables:
                parts.extend(cell.text for row in table.rows for cell in row.cells)
            text = "\n".join(parts)
        else:
            raise ResumeParseError("Only PDF and DOCX documents are supported.")
    except ResumeParseError:
        raise
    except Exception as error:
        raise ResumeParseError("The document could not be read. Please upload a valid PDF or DOCX.") from error
    text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if len(text) < 40:
        raise ResumeParseError("No readable resume text was found. Scanned PDFs need OCR before upload.")
    return text
