import logging
import re
from typing import List, Optional, Tuple
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from email.mime.base import MIMEBase
from email import encoders
import config

logger = logging.getLogger(__name__)


class ResponseBuilder:
    def __init__(self):
        self.sender_email = config.GMAIL_USERNAME
        self.trigger_subject = config.TRIGGER_SUBJECT

    def build_email(self, to_email: str, text_response: str,
                    inline_images: Optional[List[Tuple[str, bytes, str]]] = None) -> MIMEMultipart:
        msg = MIMEMultipart("mixed")
        msg["Subject"] = f"Re: {self.trigger_subject}"
        msg["From"] = self.sender_email
        msg["To"] = to_email

        normalized_text = self._normalize_text_response(text_response)

        body_part = MIMEMultipart("alternative")
        body_part.attach(MIMEText(normalized_text, "plain", "utf-8"))
        body_part.attach(MIMEText(self._text_to_html(normalized_text), "html", "utf-8"))
        msg.attach(body_part)

        if inline_images:
            for filename, img_bytes, content_type in inline_images:
                if content_type.startswith("image/"):
                    img = MIMEImage(img_bytes)
                    img.add_header("Content-ID", f"<{filename}>")
                    img.add_header("Content-Disposition", "inline", filename=filename)
                    msg.attach(img)
                else:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(img_bytes)
                    encoders.encode_base64(part)
                    part.add_header("Content-Disposition", f"attachment; filename={filename}")
                    msg.attach(part)

        return msg

    def _text_to_html(self, text: str) -> str:
        lines = text.split("\n")
        html_lines = []
        in_code = False

        for line in lines:
            if line.strip().startswith("```"):
                if in_code:
                    html_lines.append("</pre>")
                    in_code = False
                else:
                    lang = line.strip()[3:]
                    html_lines.append(f'<pre class="code-block"><code class="language-{lang}">')
                    in_code = True
            elif in_code:
                html_lines.append(self._escape_html(line))
            elif line.strip().startswith("# "):
                html_lines.append(f"<h1>{self._escape_html(line[2:])}</h1>")
            elif line.strip().startswith("## "):
                html_lines.append(f"<h2>{self._escape_html(line[3:])}</h2>")
            elif line.strip().startswith("- "):
                html_lines.append(f"<li>{self._escape_html(line[2:])}</li>")
            elif line.strip():
                html_lines.append(f"<p>{self._escape_html(line)}</p>")
            else:
                html_lines.append("<br>")

        return f"""<!DOCTYPE html>
<html>
<head><style>
body {{ font-family: Arial, sans-serif; margin: 20px; }}
pre {{ background: #f4f4f4; padding: 10px; overflow-x: auto; }}
code {{ font-family: monospace; }}
h1, h2 {{ color: #333; }}
li {{ margin-bottom: 4px; }}
p {{ margin: 8px 0; }}
</style></head>
<body>{"".join(html_lines)}</body>
</html>"""

    def _normalize_text_response(self, text: str) -> str:
        cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
        cleaned = self._insert_breaks_between_concatenated_tokens(cleaned)
        cleaned = self._ensure_code_fence_spacing(cleaned)

        lines = [ln.rstrip() for ln in cleaned.split("\n")]
        compact = []
        prev_blank = False
        for ln in lines:
            is_blank = ln.strip() == ""
            if is_blank and prev_blank:
                continue
            compact.append(ln)
            prev_blank = is_blank

        return "\n".join(compact).strip() + "\n"

    def _insert_breaks_between_concatenated_tokens(self, text: str) -> str:
        out = text

        # Headings and CLI prompts
        out = re.sub(r"(\S)(Router>|Switch>|Server>|PC>)", r"\1\n\2", out)
        out = re.sub(r"(\S)(###\s)", r"\1\n\2", out)

        # Common command/code separators when model collapses lines
        separators = [
            "#include", "int main", "return ", "if (", "for (", "while (",
            "Router(", "Switch(", "Server(", "PC>", "show ", "ping ",
            "gcc ", "./", "HELO", "MAIL FROM:", "RCPT TO:", "DATA", "QUIT"
        ]
        for token in separators:
            out = out.replace(token, f"\n{token}")

        # Break obvious glued code tokens
        out = out.replace(";#", ";\n#")
        out = out.replace("}{", "}\n{\n")
        out = out.replace("...Client", "...\nClient")
        out = out.replace("...Server", "...\nServer")

        return out

    def _ensure_code_fence_spacing(self, text: str) -> str:
        out = text
        out = re.sub(r"```([a-zA-Z0-9_+-]*)\n([^\n])", r"```\1\n\n\2", out)
        out = re.sub(r"([^\n])\n```", r"\1\n\n```", out)
        return out

    def _escape_html(self, text: str) -> str:
        return (text.replace("&", "&amp;")
                  .replace("<", "&lt;")
                  .replace(">", "&gt;")
                  .replace('"', "&quot;"))


if __name__ == "__main__":
    builder = ResponseBuilder()
    msg = builder.build_email("test@example.com", "Hello!\n\nThis is a test response.\n\n```python\nprint('hi')\n```")
    print("Built email with subject:", msg["Subject"])
