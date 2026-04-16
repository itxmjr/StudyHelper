# StudyHelper - Setup Guide

## What It Does

```
[Any Email] → [Gmail Account] → [Pipeline] → [LLM Processing] → [Response] → [Your Email]
```

Send an email with subject `HELP` (configurable) to your Gmail account. The pipeline:
1. Fetches the email every 30 seconds
2. Reads body + attachments (images, PDFs, DOCX, CSV, etc.)
3. Auto-detects topic (Python, OOP, Networking, etc.) and builds specialized system prompt
4. Routes to LLM providers (fallback chain: Ollama Cloud → Gemini → NVIDIA NIM → Claude)
5. Sends response back to your email address

## Prerequisites

### 1. Gmail Account

Create a new Gmail account (recommended) or use existing.

**IMAP is Always On (January 2025+):**
As of 2025, IMAP cannot be disabled - it's always enabled. No manual enabling required.

**Generate App Password:**
Gmail no longer supports password-based authentication for third-party apps. You must use an App Password:
1. Enable 2-Factor Authentication: https://myaccount.google.com/security
2. Go to https://myaccount.google.com/apppasswords
3. Create a new App Password for "Mail" (select other app, name it "StudyHelper")
4. Copy the 16-character password (spaces optional)

**Note:** If you see "Sign in with Google" offered by your email client, use that instead. For this pipeline, App Password is required.

### 2. Ollama Cloud API Key (Primary - Most Capable)

1. Go to https://console.ollama.com/
2. Sign up / Log in
3. Get your API key from dashboard
4. Model used: `minimax-m2.7` (latest, 230B params)

### 3. Gemini API Key (Free Tier)

1. Go to https://aistudio.google.com/
2. Sign up / Log in
3. Get API key from AI Studio
4. Model used: `gemini-3-flash`

### 4. NVIDIA NIM API Key (Optional - Free Tier Available)

1. Go to https://build.nvidia.com/
2. Sign in with GitHub or Google
3. Get API key
4. Model used: `minimaxai/minimax-m2.7` (free endpoint)

### 5. Anthropic API Key (Optional)

1. Go to https://console.anthropic.com/
2. Sign up / Log in
3. Get API key from dashboard
4. Model used: `claude-sonnet-4-6`

## Installation

```bash
cd /home/mjr/dev/projects/ai/StudyHelper
pip install -r requirements.txt
```

## Configuration

Edit `.env` file:

```env
# Email Settings
TRIGGER_SUBJECT=HELP
GMAIL_IMAP_HOST=imap.gmail.com
GMAIL_IMAP_PORT=993
GMAIL_USERNAME=your@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password

# LLM API Keys (at least one required)
OLLAMA_CLOUD_API_KEY=your_ollama_cloud_key
GEMINI_API_KEY=your_gemini_key
NVIDIA_NIM_API_KEY=your_nim_key
ANTHROPIC_API_KEY=your_anthropic_key

# Model Priority (tried in order until one works)
PREFERRED_MODELS=ollamacloud,gemini,nim,anthropic

# Polling interval (seconds)
POLL_INTERVAL_SECONDS=30
```

## Running

### Test Once (Manual)
```bash
python scheduler.py --once
```

### Run Continuously (Auto-poll)
```bash
python scheduler.py
```

### Custom Interval
```bash
python scheduler.py --interval 60
```

### Stop Running Scheduler
```bash
python scheduler.py --stop
```

## How to Use

1. **Send email** to your configured Gmail address
2. **Subject**: `HELP` (or your configured trigger subject)
3. **Body**: First line can specify topic:
   ```
   Course: Python
   How do I filter a pandas DataFrame?
   ```
4. **Attachments**: Attach images, PDFs, DOCX, CSV, code files
5. **Wait** ~30 seconds for polling, then receive response

## Topic Auto-Detection

The pipeline automatically detects topic from content and uses specialized system prompt:

| First Line / Keywords | Topic |
|----------------------|-------|
| `Course: OOP` | Object-Oriented Programming |
| `Course: Python` | Python |
| `Course: Networking` | Networking |
| `database`, `sql` | Database |
| `docker`, `kubernetes` | Docker/Containerization |
| `linux`, `bash` | Linux |
| `algorithm`, `data structure` | Problem Solving |
| (no match) | Generic AI Assistant |

## Attachment Support

| Type | Processing |
|------|------------|
| PNG, JPG, GIF | Base64 encoded → sent to vision-capable LLM |
| PDF | Text extraction |
| DOCX | Text extraction |
| CSV | Tabular data preview |
| JSON | Formatted preview |
| Code files | Plain text |
| Other | Best-effort text extraction |

## Architecture

```
email_client.py        - Gmail IMAP fetch + SMTP send
attachment_handler.py  - Multi-format attachment processing
llm_router.py          - Multi-provider LLM routing with fallback
system_prompt_builder.py - Dynamic topic detection + prompt
response_builder.py    - Email response formatting
pipeline.py           - Main orchestrator
scheduler.py           - Polling loop with signals
config.py              - Environment config loader
```

## Troubleshooting

### "Connection refused" or IMAP errors
- Check Gmail IMAP is enabled
- Verify username and app password are correct

### "No LLM providers configured"
- Ensure at least one API key is set in `.env`

### "All providers failed"
- Check API keys are valid
- Check internet connection
- Verify model names are correct

### Email not received
- Check spam folder
- Verify sender email matches your `.env` SENDER_EMAIL
- Check pipeline logs for errors

## Deployment Options

### Local (Your Machine)
```bash
python scheduler.py
```

### Cloud VM (AWS/GCP/Azure)
```bash
# SSH into VM
screen -S studyhelper
python scheduler.py
# Detach with Ctrl+A, D
```

### Docker
```dockerfile
FROM python:3.10-slim
COPY . /app
RUN pip install -r requirements.txt
CMD ["python", "scheduler.py"]
```

## Security Notes

- Never commit `.env` to git (already in `.gitignore`)
- App passwords are 16-character one-time passwords
- Pipeline only processes emails with matching trigger subject
- Consider using a dedicated Gmail account