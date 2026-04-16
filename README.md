# StudyHelper - Email AI Pipeline

Automated email-based AI assistant that processes emails with questions/attachments and returns AI-generated responses.

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env with your credentials
```

### 3. Gmail Setup
1. Enable 2-Factor Authentication on your Gmail account
2. Go to https://myaccount.google.com/projectpasswords
3. Generate an App Password for "Mail"
4. Put the app password in `.env` as `GMAIL_APP_PASSWORD`

### 4. LLM API Keys
Add your API keys to `.env`:
- `GEMINI_API_KEY` - Google AI Studio
- `ANTHROPIC_API_KEY` - Anthropic (Claude)
- `OLLAMA_BASE_URL` - Local Ollama (default: http://localhost:11434)

## Usage

### Run Once (manual check)
```bash
python scheduler.py --once
```

### Run Continuously (auto-poll)
```bash
python scheduler.py
```

### Custom Interval
```bash
python scheduler.py --interval 60
```

## How It Works

1. **Email Received** - Pipeline polls Gmail every 30 seconds (configurable)
2. **Trigger Detection** - Checks for emails with subject matching `TRIGGER_SUBJECT` (default: "HELP")
3. **Content Extraction** - Parses email body and all attachments
4. **Topic Detection** - Analyzes content to build specialized system prompt
5. **LLM Processing** - Routes to available LLM providers (fallback if one fails)
6. **Response Delivery** - Sends formatted response back to sender via email

## Attachment Support

| Type | Processing |
|------|------------|
| Images (PNG/JPG/GIF) | Base64 encoded + image dimension metadata |
| PDF | Text extraction via PyPDF2 |
| DOCX | Text extraction via python-docx |
| CSV | Tabular data preview |
| JSON | Formatted JSON preview |
| Other | Raw text fallback |

## System Prompt Auto-Detection

The pipeline automatically detects topic from email content and adjusts the LLM system prompt:

- `oop` - Object-Oriented Programming focus
- `python` - Python best practices
- `networking` - Network protocols and troubleshooting
- `database` - SQL and database design
- `docker` - Containerization
- `linux` - Bash and system administration
- `data_science` - ML/AI topics
- ... and more

## Project Structure

```
.
├── .env                 # API keys and configuration
├── config.py            # Config loader
├── email_client.py      # Gmail IMAP + SMTP
├── attachment_handler.py # Multi-format attachment processing
├── llm_router.py       # Multi-provider LLM routing
├── system_prompt_builder.py # Dynamic prompt engineering
├── response_builder.py  # Email response formatting
├── pipeline.py         # Main processing pipeline
├── scheduler.py        # Polling scheduler
└── requirements.txt
```