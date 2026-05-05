# 🍳 Hawkins Cooker WhatsApp Chatbot (AI Assistant)

**WhatsApp chatbot that helps Hawkins cooker users with recipes, maintenance, safety, and troubleshooting using AI + semantic search.**

---

## Introduction

A smart WhatsApp bot for Hawkins pressure cooker customers. Users ask questions like "How to cook rice?" or "My cooker won't whistle" and get instant, helpful answers in under 4 seconds. The bot pulls real info from a knowledge base of Hawkins documentation and uses AI to chat naturally.

---

## How It Works

```
User asks on WhatsApp 
    ↓ 
Twilio receives message
    ↓
FastAPI searches knowledge base for relevant info
    ↓
AI generates natural response
    ↓
Bot replies on WhatsApp ✅
```

**Real Example:**
- User: "How to cook rice?"  
- Bot: "Just rinse it, add water (1:2), heat until whistle, then 4-6 min on low 🍚✨"

---

## 📱 Live Demo Screenshots

Here's how the bot works in real WhatsApp conversations:

<p align="center">
  <img src="assets/whatsapp-demo-1.jpeg" width="200" alt="Demo 1 - Cooking Query" />
  <img src="assets/whatsapp-demo-2.jpeg" width="200" alt="Demo 2 - Troubleshooting" />
</p>

<p align="center">
  <img src="assets/whatsapp-demo-3.jpeg" width="200" alt="Demo 3 - Maintenance" />
  <img src="assets/whatsapp-demo-4.jpeg" width="200" alt="Demo 4 - Product Info" />
</p>

*Screenshots showing real user interactions - cooking questions, troubleshooting, maintenance advice, and product information with instant responses in under 4 seconds.*

---

## 🏗️ Architecture Diagram

```mermaid
graph LR
    A["📱 User WhatsApp"] -->|Message| B["Twilio API"]
    B -->|Webhook| C["⚡ FastAPI Server"]
    C -->|Search| D["🔍 Qdrant<br/>Vector DB<br/>100 Chunks"]
    C -->|History| E["🗂️ Neo4j<br/>Memory"]
    C -->|Generate| F["🧠 OpenAI<br/>GPT-4o-mini"]
    D --> G["Context Builder"]
    E --> G
    F --> G
    G -->|Response| B
    B -->|Reply| A
    
    style A fill:#25D366,stroke:#128C7E,stroke-width:2px
    style C fill:#009688,stroke:#00796B,stroke-width:2px
    style D fill:#FF6B35,stroke:#D84315,stroke-width:2px
    style E fill:#FF6B35,stroke:#D84315,stroke-width:2px
    style F fill:#00A67E,stroke:#00695C,stroke-width:2px
```

---

## 💻 Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Backend** | FastAPI, Python 3.11 | Web server & API orchestration |
| **AI/LLM** | OpenAI GPT-4o-mini | Response generation |
| **Embeddings** | text-embedding-3-small | Semantic search (1536-dim vectors) |
| **Vector DB** | Qdrant | Knowledge base storage (100 chunks) |
| **Graph DB** | Neo4j 5.20 | Conversation memory & user context |
| **Messaging** | Twilio WhatsApp API | User communication |
| **Public Access** | pyngrok | Local tunneling for testing |
| **Deployment** | Docker, docker-compose | Containerization |
| **Server** | Uvicorn ASGI | Production-grade server |
| **PDF Processing** | pdfplumber | Knowledge base extraction |

---

## ✨ Key Features

✅ **Real-time WhatsApp Integration** - Instant responses via preferred messaging platform  
✅ **Semantic Search** - Understands intent, not just keywords  
✅ **Conversation Memory** - Remembers user context across messages  
✅ **Fast Response** - Answers in 2-4 seconds  
✅ **Natural Language** - Casual, friendly tone with emojis  
✅ **Production Ready** - Error handling, logging, health checks  
✅ **100+ Knowledge Chunks** - Comprehensive Hawkins documentation  
✅ **Scalable Architecture** - Easy to deploy and extend  

---

## 🚀 Quick Start

```bash
# 1. Clone & setup
git clone <repo-url>
cd hawkins-whatsapp-bot
python -m venv .venv
.venv\Scripts\activate  # Windows

# 2. Install & configure
pip install -r requirements.txt
cp .env.example .env
# Add: OPENAI_API_KEY, TWILIO credentials, NEO4J_PASSWORD

# 3. Start services
docker-compose up -d
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 4. Public access
python scripts/start_ngrok.py
```

---

## 📊 Why This Project Matters

- **Customer Support Automation** - 24/7 help for Hawkins users
- **Reduced Support Load** - Handles common queries instantly
- **Knowledge Preservation** - All product knowledge in one system
- **Natural AI** - Users chat like with a human friend
- **Scalable Solution** - Can handle thousands of conversations

---

**Built for showing demo:** Hawkins Cookers Limited - Summer Internship Programme 2026
