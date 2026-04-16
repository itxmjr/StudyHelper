import imaplib
import email
from email.header import decode_header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import smtplib
import base64
import os
import time
import logging
from typing import List, Optional
from dataclasses import dataclass
import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def decode_str(s):
    if s is None:
        return ""
    parts = decode_header(s)
    result = []
    for part, enc in parts:
        if isinstance(part, bytes):
            result.append(part.decode(enc or "utf-8", errors="replace"))
        else:
            result.append(part)
    return "".join(result)


@dataclass
class EmailAttachment:
    filename: str
    content: bytes
    content_type: str


@dataclass
class EmailMessage:
    sender: str
    subject: str
    body: str
    html_body: Optional[str]
    attachments: List[EmailAttachment]
    message_id: str


class EmailClient:
    def __init__(self):
        self.imap_host = config.GMAIL_IMAP_HOST
        self.imap_port = config.GMAIL_IMAP_PORT
        self.username = config.GMAIL_USERNAME
        self.password = config.GMAIL_APP_PASSWORD
        self.sender_email = config.GMAIL_USERNAME
        self.trigger_subject = config.TRIGGER_SUBJECT
        self.connection = None
        self.last_checked = None
        self.last_seen_uid = None

    def connect(self):
        self.connection = imaplib.IMAP4_SSL(self.imap_host, self.imap_port)
        self.connection.login(self.username, self.password)
        logger.info(f"Connected to {self.imap_host}")

    def disconnect(self):
        if self.connection:
            self.connection.close()
            self.connection.logout()

    def _parse_email(self, raw_email_bytes) -> EmailMessage:
        msg = email.message_from_bytes(raw_email_bytes)

        sender = decode_str(msg.get("From", ""))
        subject = decode_str(msg.get("Subject", ""))
        message_id = decode_str(msg.get("Message-ID", ""))

        body = ""
        html_body = None
        attachments = []

        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                disposition = str(part.get("Content-Disposition", ""))

                if "attachment" in disposition:
                    filename = decode_str(part.get_filename("") or "attachment")
                    content = part.get_payload(decode=True)
                    if content:
                        attachments.append(EmailAttachment(
                            filename=filename,
                            content=content,
                            content_type=content_type
                        ))
                elif content_type == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        charset = part.get_content_charset() or "utf-8"
                        body = payload.decode(charset, errors="replace")
                elif content_type == "text/html":
                    payload = part.get_payload(decode=True)
                    if payload:
                        charset = part.get_content_charset() or "utf-8"
                        html_body = payload.decode(charset, errors="replace")
        else:
            content_type = msg.get_content_type()
            payload = msg.get_payload(decode=True)
            if payload:
                charset = msg.get_content_charset() or "utf-8"
                if content_type == "text/plain":
                    body = payload.decode(charset, errors="replace")
                elif content_type == "text/html":
                    html_body = payload.decode(charset, errors="replace")

        return EmailMessage(
            sender=sender,
            subject=subject,
            body=body,
            html_body=html_body,
            attachments=attachments,
            message_id=message_id
        )

    def fetch_new_emails(self) -> List[EmailMessage]:
        if not self.connection:
            self.connect()

        self.connection.select("INBOX")
        if self.last_seen_uid is None:
            self._initialize_uid_cursor()
            logger.info("Initialized mailbox cursor; waiting for new emails")
            return []

        _, msgs = self.connection.uid("search", None, f"UID {self.last_seen_uid + 1}:* UNSEEN")

        email_ids = msgs[0].split()
        if not email_ids:
            logger.info("No new emails with trigger subject")
            return []

        emails = []
        for uid_bytes in email_ids:
            uid = int(uid_bytes.decode("utf-8"))
            _, data = self.connection.uid("fetch", str(uid), "(RFC822)")
            if data and data[0]:
                raw = data[0][1]
                email_msg = self._parse_email(raw)
                subject = (email_msg.subject or "").strip().lower()
                trigger = self.trigger_subject.strip().lower()
                if subject == trigger:
                    emails.append(email_msg)
                    logger.info(f"Fetched email from {email_msg.sender}: {email_msg.subject}")
                else:
                    logger.info(f"Skipping non-trigger subject: {email_msg.subject}")
                self.last_seen_uid = max(self.last_seen_uid, uid)

        return emails

    def _initialize_uid_cursor(self):
        _, msgs = self.connection.uid("search", None, "ALL")
        email_ids = msgs[0].split()
        if not email_ids:
            self.last_seen_uid = 0
            return
        self.last_seen_uid = int(email_ids[-1].decode("utf-8"))

    def send_reply(self, to_email: str, text_content: str, html_content: Optional[str] = None,
                   attachments: List[EmailAttachment] = None):
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"Re: {self.trigger_subject}"
        msg["From"] = self.sender_email
        msg["To"] = to_email

        msg.attach(MIMEText(text_content, "plain"))
        if html_content:
            msg.attach(MIMEText(html_content, "html"))

        if attachments:
            for att in attachments:
                msg.attach(MIMEText(att.content.decode("utf-8", errors="replace"), "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(self.sender_email, self.password)
            server.sendmail(self.sender_email, to_email, msg.as_string())
        logger.info(f"Sent reply to {to_email}")


if __name__ == "__main__":
    client = EmailClient()
    try:
        client.connect()
        emails = client.fetch_new_emails()
        for e in emails:
            print(f"From: {e.sender}")
            print(f"Subject: {e.subject}")
            print(f"Body: {e.body[:200]}")
            print(f"Attachments: {[a.filename for a in e.attachments]}")
    finally:
        client.disconnect()
