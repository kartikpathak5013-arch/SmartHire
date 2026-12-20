"""
resume_parser.py
----------------
Reads a PDF resume and returns plain text using PyMuPDF.
Everything is done in memory - the file is never saved to disk.
"""

import re

try:
    import pymupdf  # new import name (PyMuPDF >= 1.24.3)
except ImportError:  # pragma: no cover - older versions
    import fitz as pymupdf

MAX_FILE_MB = 5


def format_file_size(num_bytes):
    """Return a human readable file size such as '84.2 KB'."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def clean_text(text):
    """Remove extra blank lines and spaces from extracted text."""
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def extract_text_from_pdf(file_bytes):
    """
    Extract text from PDF bytes.

    Returns a dict:
        ok      -> True if usable text was extracted
        text    -> the extracted text ("" on failure)
        pages   -> number of pages
        error   -> short code: 'empty_file', 'too_large', 'invalid', 'encrypted', 'scanned' or None
        message -> friendly message to show the user
    """
    result = {"ok": False, "text": "", "pages": 0, "error": None, "message": ""}

    if not file_bytes:
        result.update(error="empty_file", message="The uploaded file is empty. Please upload a valid PDF.")
        return result
    if len(file_bytes) > MAX_FILE_MB * 1024 * 1024:
        result.update(error="too_large", message=f"The file is larger than {MAX_FILE_MB} MB. Please upload a smaller PDF.")
        return result

    try:
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    except Exception:
        result.update(error="invalid", message="This file could not be read as a PDF. It may be corrupted or not a real PDF.")
        return result

    try:
        if doc.needs_pass:
            result.update(error="encrypted", message="This PDF is password-protected. Remove the password and upload it again, or paste the text manually.")
            return result

        result["pages"] = doc.page_count
        if doc.page_count == 0:
            result.update(error="empty_file", message="The PDF has no pages.")
            return result

        parts = []
        for page in doc:
            parts.append(page.get_text("text"))
        text = clean_text("\n".join(parts))
    except Exception:
        result.update(error="invalid", message="Something went wrong while reading this PDF. Try another file or paste the text manually.")
        return result
    finally:
        doc.close()

    # Very little text usually means the PDF is a scanned image.
    if len(text.split()) < 10:
        result.update(error="scanned", text=text,
                      message="Almost no text could be extracted. The PDF may be a scanned image. "
                              "This tool does not use OCR, so please paste the resume text manually.")
        return result

    result.update(ok=True, text=text, message="Text extracted successfully.")
    return result
