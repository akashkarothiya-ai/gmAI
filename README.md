# gmAI

gmAI is a local-first email intelligence system that converts noisy inboxes into a single, actionable daily briefing.

It is designed for correctness, determinism, and trust — not dashboards, notifications, or AI hype.

---

## Problem

Modern inboxes are not overwhelmed by volume — they are overwhelmed by ambiguity.

Important signals (actions, deadlines, financial events) are buried inside:
- automated notifications
- newsletters
- transactional emails
- human-written messages

Most tools either:
- show everything, or
- rely entirely on probabilistic AI decisions

gmAI takes a different approach.

![img.png](img.png)

---

## Design Philosophy

gmAI is built on a few core principles:

- **Deterministic first, probabilistic last**  
  Obvious patterns are handled with rules. AI is used only where judgment is required.

- **Local-first by default**  
  Email parsing and classification run locally. No inbox data is sent to third-party services by default.

- **One calm output**  
  The system produces exactly one daily briefing. No dashboards. No notifications.

- **Trust over autonomy**  
  The system is designed to surface decisions clearly before taking actions.

---

## Architecture Overview

![Email Processing System Architecture](docs/architecture_overview.png)

The system follows a hybrid classification approach:
- **Green path**: Rule-Based Classifier (fast, deterministic, high confidence)
- **Pink path**: AI Classifier (flexible, handles edge cases)
- **Yellow checks**: Confidence threshold validation

### Data Flow

![Data Processing Pipeline](docs/data_flow_pipeline.png)

Each stage transforms the email into a more structured and reliable representation:
- **Cleaning**: MIME decode → HTML strip → Extract links → Semantic trim
- **Classification**: Rule matching (0.7-1.0 confidence) or AI fallback (0.3-0.9 confidence)
- **Validation**: Threshold check ensures quality, downgrades to FYI when uncertain

---

## Core Components

### Mail Layer
- IMAP-based Gmail client
- Explicit connection lifecycle
- RFC-compliant header and body parsing

### Cleaning Pipeline
- MIME decoding
- HTML stripping
- Noise reduction
- Link extraction
- Semantic trimming

### Classification Engine
- Rule-based classifiers for high-confidence cases
- LLM-based classifier for ambiguous intent
- Confidence scoring to prevent unsafe decisions

### LLM Abstraction
- Provider-agnostic interface
- Local models supported via Ollama
- Strict output contracts

### Briefing Generator
- Priority-ordered sections
- Collapsed noise
- Plain-text first (email-client safe)

---

## Why This Project Is Different

gmAI is not a demo of an LLM.

It is an exploration of how **real AI systems should be built**:
- hybrid (rules + models)
- deterministic where possible
- explainable by design
- safe to extend toward execution

Most AI projects stop at “insights”.
gmAI is designed to eventually support **verified actions**.

---

## Project Status

gmAI is currently a personal system under active development.

Focus areas:
- improving classification confidence
- refining daily briefing ergonomics
- building toward safe, opt-in automation

This repository reflects production-oriented design decisions rather than a polished product.

---

## Disclaimer

This project is not affiliated with Google, OpenAI, or Gmail.
