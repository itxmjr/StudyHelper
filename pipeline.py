import logging
import time
import smtplib
from typing import List, Optional, Tuple
from dataclasses import dataclass

from email_client import EmailClient, EmailMessage, EmailAttachment
from attachment_handler import AttachmentHandler, ProcessedAttachment
from llm_router import LLMRouter
from system_prompt_builder import SystemPromptBuilder
from response_builder import ResponseBuilder

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


@dataclass
class PipelineResult:
    email: EmailMessage
    success: bool
    response: Optional[str]
    error: Optional[str] = None


class Pipeline:
    def __init__(self):
        self.email_client = EmailClient()
        self.attachment_handler = AttachmentHandler()
        self.llm_router = LLMRouter()
        self.prompt_builder = SystemPromptBuilder()
        self.response_builder = ResponseBuilder()

    def process_email(self, email: EmailMessage) -> PipelineResult:
        try:
            logger.info(f"Processing email from {email.sender}")

            lines = email.body.strip().split("\n")
            first_line = lines[0] if lines else ""

            processed_attachments = self.attachment_handler.process(email.attachments)

            text_parts = [email.body]
            for att in processed_attachments:
                text_parts.append(f"\n--- Attachment: {att.filename} ---\n{att.text_content}")

            full_content = "\n".join(text_parts)

            images = [att.base64_image for att in processed_attachments if att.base64_image]

            system_prompt = self.prompt_builder.build(full_content, first_line)

            logger.info(f"Calling LLM for {email.sender}")
            response = self.llm_router.get_response(full_content, system_prompt, images)

            self._send_reply(email.sender, response, processed_attachments)

            logger.info(f"Successfully processed email from {email.sender}")
            return PipelineResult(email=email, success=True, response=response)

        except Exception as e:
            logger.error(f"Failed to process email from {email.sender}: {e}")
            return PipelineResult(email=email, success=False, response=None, error=str(e))

    def _send_reply(self, to_email: str, response: str, attachments: List[ProcessedAttachment]):
        inline_images = []
        for att in attachments:
            if att.base64_image:
                import base64
                img_bytes = base64.b64decode(att.base64_image)
                inline_images.append((att.filename, img_bytes, att.content_type))

        msg = self.response_builder.build_email(to_email, response, inline_images)

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(self.email_client.sender_email, self.email_client.password)
            server.sendmail(self.email_client.sender_email, to_email, msg.as_string())

        logger.info(f"Sent reply to {to_email}")

    def run(self):
        emails = self.email_client.fetch_new_emails()
        results = []
        for email in emails:
            result = self.process_email(email)
            results.append(result)
        return results


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        pipeline = Pipeline()
        try:
            pipeline.email_client.connect()
            results = pipeline.run()
            print(f"Processed {len(results)} emails")
            for r in results:
                status = "OK" if r.success else f"FAILED: {r.error}"
                print(f"  {r.email.sender}: {status}")
        finally:
            pipeline.email_client.disconnect()
    else:
        print("Run with --once for single execution or setup scheduler for continuous polling")