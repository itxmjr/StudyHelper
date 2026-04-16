import pytest
from unittest.mock import Mock, patch, MagicMock
from email_client import EmailClient, EmailMessage, EmailAttachment
from attachment_handler import AttachmentHandler, ProcessedAttachment
from system_prompt_builder import SystemPromptBuilder


class TestEmailClient:
    def test_decode_str_none(self):
        client = EmailClient()
        assert client._parse_email(b"") is not None

    def test_email_attachment_dataclass(self):
        att = EmailAttachment(
            filename="test.pdf",
            content=b"fake content",
            content_type="application/pdf"
        )
        assert att.filename == "test.pdf"
        assert att.content == b"fake content"


class TestAttachmentHandler:
    def setup_method(self):
        self.handler = AttachmentHandler()

    def test_supported_types(self):
        assert ".png" in self.handler.supported_images
        assert ".pdf" in self.handler.supported_docs
        assert ".csv" in self.handler.supported_data

    def test_process_empty_list(self):
        results = self.handler.process([])
        assert results == []

    def test_process_single_text_attachment(self):
        att = Mock()
        att.filename = "readme.txt"
        att.content_type = "text/plain"
        att.content = b"Hello, World!"
        att.content.decode = lambda *args, **kwargs: "Hello, World!"

        results = self.handler.process([att])
        assert len(results) == 1
        assert results[0].filename == "readme.txt"


class TestSystemPromptBuilder:
    def setup_method(self):
        self.builder = SystemPromptBuilder()

    def test_detect_oop(self):
        text = "Course: OOP\n\nHow does inheritance work?"
        topic = self.builder._detect_topic(text)
        assert topic == "oop"

    def test_detect_python(self):
        text = "I'm writing a Python script that uses pandas"
        topic = self.builder._detect_topic(text)
        assert topic == "python"

    def test_detect_networking(self):
        text = "How do I configure TCP/IP settings on my router?"
        topic = self.builder._detect_topic(text)
        assert topic == "networking"

    def test_build_with_hint(self):
        prompt = self.builder.build("OOP question", first_line_hint="Course: OOP")
        assert "OOP" in prompt or "Object-Oriented" in prompt

    def test_build_without_topic(self):
        prompt = self.builder.build("Generic question about life")
        assert "helpful" in prompt.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])