gmAI/
├── core/
│   ├── models.py          # Pydantic models (Email, ClassificationResult)
│   ├── exceptions.py      # Custom exceptions
│   └── config.py          # Settings management (pydantic-settings)
│
├── mail/
│   ├── client.py          # MailClient class
│   ├── auth/
│   │   ├── base.py        # AuthStrategy ABC
│   │   ├── imap.py        # ImapAuth
│   │   └── oauth.py       # OAuth2Auth
│   └── operations.py      # read_emails(), send_email()
│
├── processing/
│   ├── cleaning.py        # Pure functions or CleaningPipeline
│   ├── classification/
│   │   ├── base.py        # Classifier ABC
│   │   ├── rule_based.py  # RuleBasedClassifier
│   │   ├── ai_based.py    # AIClassifier
│   │   └── ensemble.py    # EnsembleClassifier
│   └── pipeline.py        # Orchestrates clean → classify
│
├── llm/
│   ├── providers/
│   │   ├── base.py        # LLMProvider ABC
│   │   ├── openai.py      # OpenAIProvider
│   │   └── anthropic.py   # AnthropicProvider
│   ├── prompts.py         # Prompt templates (Jinja2)
│   └── utils.py           # Retry logic, rate limiting
│
├── observability/
│   ├── logger.py          # Structured logging (structlog)
│   └── metrics.py         # Prometheus/CloudWatch metrics
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/          # Sample emails, mock responses
│
├── scripts/
│   ├── process_inbox.py   # CLI entry point
│   └── backfill.py        # Batch processing
│
├── pyproject.toml         # Poetry/uv dependencies
└── README.md