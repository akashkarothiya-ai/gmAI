# gmAI Setup and Usage Guide

## Overview
gmAI is a local-first email intelligence system that processes your Gmail inbox and generates a daily briefing. It uses local AI (via Ollama) by default to keep your data private.

## Prerequisites

1. **Python 3.8+** installed
2. **Gmail Account** with App Password enabled
3. **Ollama** (for local AI) - OR configure OpenAI/Anthropic

---

## Step 1: Install Python Dependencies

```powershell
pip install -r requirements.txt
```

This will install:
- `pydantic[email]` - Data validation
- `pydantic-settings` - Configuration management

---

## Step 2: Set Up Gmail App Password

Since gmAI uses IMAP/SMTP, you need a Gmail App Password (not your regular password):

1. Go to your Google Account: https://myaccount.google.com/
2. Navigate to **Security** → **2-Step Verification** (enable if not already)
3. Go to **App passwords**: https://myaccount.google.com/apppasswords
4. Create a new app password for "Mail"
5. Copy the 16-character password (you'll need it for the .env file)

---

## Step 3: Install Ollama (for Local AI)

**Option A: Using Ollama (Recommended - Local & Private)**

1. Download and install Ollama from: https://ollama.ai
2. Pull the default model:
   ```powershell
   ollama pull mistral
   ```

**Option B: Using OpenAI or Anthropic**

If you prefer cloud-based AI, you'll need to modify the code (OpenAI/Anthropic providers are not yet fully implemented in this version).

---

## Step 4: Create Environment Configuration

Create a `.env` file in the project root with your Gmail credentials:

```env
GMAIL_EMAIL=your.email@gmail.com
GMAIL_PASSWORD=your_16_char_app_password

# Optional: LLM Configuration
LLM_PROVIDER=ollama
LLM_MODEL_NAME=mistral

# Optional: Email Fetch Settings
DAYS_TO_FETCH=1
MAX_EMAILS_TO_FETCH=100
ENVIRONMENT=development
```

**Important:** 
- Replace `your.email@gmail.com` with your actual Gmail address
- Replace `your_16_char_app_password` with the app password from Step 2
- The `.env` file is already in `.gitignore`, so it won't be committed

---

## Step 5: Run gmAI

Execute the main script:

```powershell
python scripts/main.py
```

### What it does:

1. **Connects** to your Gmail account via IMAP
2. **Fetches** emails from the last day (configurable)
3. **Cleans** each email (removes HTML, extracts links, etc.)
4. **Classifies** emails into categories (using rules + AI)
5. **Generates** a daily briefing
6. **Sends** the briefing back to your Gmail inbox

---

## Configuration Options

You can customize behavior by editing the `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `GMAIL_EMAIL` | Required | Your Gmail address |
| `GMAIL_PASSWORD` | Required | Gmail app password |
| `LLM_PROVIDER` | `ollama` | AI provider: `ollama`, `openai`, `anthropic` |
| `LLM_MODEL_NAME` | `mistral` | Model name (for Ollama) |
| `DAYS_TO_FETCH` | `1` | How many days back to fetch emails |
| `MAX_EMAILS_TO_FETCH` | `100` | Maximum emails to process |
| `ENVIRONMENT` | `development` | Environment: `development`, `staging`, `production` |

---

## Troubleshooting

### "Failed to connect to Gmail"
- Verify your Gmail email and app password are correct
- Ensure 2-Step Verification is enabled
- Check that "Less secure app access" is not needed (use App Password instead)

### "Ollama CLI not found"
- Install Ollama from https://ollama.ai
- Verify it's in your PATH: `ollama --version`
- Pull the model: `ollama pull mistral`

### "No new emails to process"
- Check your inbox - it only fetches emails from the last day by default
- Adjust `DAYS_TO_FETCH` in `.env` if needed

### Import Errors
- Make sure you're in the project root directory
- Verify all dependencies are installed: `pip list`
- Try: `pip install --upgrade -r requirements.txt`

---

## Project Structure

```
gmAI/
├── core/           # Configuration and data models
├── llm/            # LLM provider abstractions (Ollama, OpenAI, etc.)
├── mail/           # Gmail IMAP/SMTP client
├── processing/     # Email cleaning, classification, briefing generation
├── scripts/        # Main entry point
├── .env            # Your credentials (create this)
└── requirements.txt
```

---

## How It Works

1. **Mail Layer**: Connects to Gmail via IMAP, fetches emails
2. **Cleaning Pipeline**: Strips HTML, removes noise, extracts links
3. **Classification**: Uses rule-based patterns first, then AI for ambiguous cases
4. **Briefing Generator**: Groups emails by category, creates a readable summary
5. **Output**: Sends a single daily briefing email to your inbox

---

## Next Steps

- Customize the briefing format in `processing/generate.py`
- Adjust classification rules in `processing/classification.py`
- Add more email categories as needed
- Set up a cron job/scheduled task to run daily

---

## Security Notes

- Your `.env` file contains sensitive credentials - never commit it
- All processing happens locally (with Ollama)
- No email data is sent to third-party services by default
- The system only reads from and sends to your own Gmail account

