import os
import io
import base64
import logging
from typing import List, Optional
from dataclasses import dataclass
from PIL import Image
import pandas as pd
import json

logger = logging.getLogger(__name__)


@dataclass
class ProcessedAttachment:
    filename: str
    content_type: str
    text_content: str
    base64_image: Optional[str] = None


class AttachmentHandler:
    def __init__(self):
        self.supported_images = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}
        self.supported_docs = {".pdf", ".docx", ".doc", ".txt", ".md"}
        self.supported_data = {".csv", ".json", ".xml", ".xlsx"}

    def process(self, attachments: List) -> List[ProcessedAttachment]:
        results = []
        for att in attachments:
            try:
                result = self._process_single(att)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to process {att.filename}: {e}")
                results.append(ProcessedAttachment(
                    filename=att.filename,
                    content_type=att.content_type,
                    text_content=f"[Could not process file: {att.filename}]"
                ))
        return results

    def _process_single(self, att) -> ProcessedAttachment:
        ext = os.path.splitext(att.filename.lower())[1]

        if ext in self.supported_images or att.content_type.startswith("image/"):
            return self._process_image(att)
        elif ext == ".pdf" or att.content_type == "application/pdf":
            return self._process_pdf(att)
        elif ext in {".docx", ".doc"} or att.content_type in {"application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/msword"}:
            return self._process_docx(att)
        elif ext in self.supported_data:
            return self._process_data(att)
        else:
            return self._process_text(att)

    def _process_image(self, att) -> ProcessedAttachment:
        img = Image.open(io.BytesIO(att.content))

        max_size = 1024
        if max(img.size) > max_size:
            ratio = max_size / max(img.size)
            new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
            img = img.resize(new_size, Image.LANCZOS)

        buffer = io.BytesIO()
        img.save(buffer, format=img.format or "PNG")
        buffer.seek(0)
        base64_str = base64.b64encode(buffer.read()).decode("utf-8")

        text_content = f"[Image: {att.filename} ({img.size[0]}x{img.size[1]})]"

        return ProcessedAttachment(
            filename=att.filename,
            content_type=att.content_type,
            text_content=text_content,
            base64_image=base64_str
        )

    def _process_pdf(self, att) -> ProcessedAttachment:
        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(io.BytesIO(att.content))
            text_parts = []
            for page in reader.pages:
                text_parts.append(page.extract_text())
            text_content = "\n\n--- PAGE BREAK ---\n\n".join(text_parts)
        except Exception as e:
            logger.warning(f"PyPDF2 failed for {att.filename}: {e}, trying fallback")
            text_content = f"[PDF file: {att.filename} - requires OCR processing]"

        return ProcessedAttachment(
            filename=att.filename,
            content_type=att.content_type,
            text_content=text_content
        )

    def _process_docx(self, att) -> ProcessedAttachment:
        try:
            from docx import Document
            doc = Document(io.BytesIO(att.content))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            text_content = "\n".join(paragraphs)
        except Exception as e:
            logger.warning(f"python-docx failed for {att.filename}: {e}")
            text_content = f"[DOCX file: {att.filename} - could not extract text]"

        return ProcessedAttachment(
            filename=att.filename,
            content_type=att.content_type,
            text_content=text_content
        )

    def _process_data(self, att) -> ProcessedAttachment:
        ext = os.path.splitext(att.filename.lower())[1]

        try:
            if ext == ".csv":
                df = pd.read_csv(io.BytesIO(att.content))
                text_content = f"CSV Data ({df.shape[0]} rows, {df.shape[1]} columns):\n"
                text_content += df.head(20).to_string()
                if len(df) > 20:
                    text_content += f"\n... ({len(df) - 20} more rows)"
            elif ext == ".json":
                data = json.loads(att.content)
                text_content = f"JSON Data:\n{json.dumps(data, indent=2)[:2000]}"
            elif ext in {".xlsx", ".xls"}:
                df = pd.read_excel(io.BytesIO(att.content))
                text_content = f"Excel Data ({df.shape[0]} rows, {df.shape[1]} columns):\n"
                text_content += df.head(20).to_string()
            else:
                text_content = self._process_text(att)
        except Exception as e:
            logger.warning(f"Data processing failed for {att.filename}: {e}")
            text_content = self._process_text(att)

        return ProcessedAttachment(
            filename=att.filename,
            content_type=att.content_type,
            text_content=text_content
        )

    def _process_text(self, att) -> ProcessedAttachment:
        try:
            text_content = att.content.decode("utf-8", errors="replace")
            if len(text_content) > 5000:
                text_content = text_content[:5000] + "\n...[truncated]"
        except Exception:
            text_content = f"[Binary file: {att.filename}]"

        return ProcessedAttachment(
            filename=att.filename,
            content_type=att.content_type,
            text_content=text_content
        )


if __name__ == "__main__":
    pass