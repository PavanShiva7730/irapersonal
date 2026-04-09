# Ira AI

Multi-model AI chatbot with advanced features built with FastAPI and modern JavaScript.

## Features

### AI Models
- **Claude Sonnet** - Anthropic's most intelligent model
- **Gemini Flash/Lite** - Google's fast, capable models
- **Groq Llama** - Blazing fast open-source model
- **OpenRouter** - Access to GPT-3.5, Mistral, and more

### Advanced Features
- **Document Q&A** - Upload PDFs and chat about their content (RAG)
- **Image Generation** - Generate images from text prompts using Stability AI
- **Text-to-Speech** - Read responses aloud using ElevenLabs
- **Chat Export/Share** - Export conversations as JSON or share via link
- **Cloud Sync** - Store chats in database with shareable links
- **Voice Input** - Speech-to-text input support

### UI Features
- Dark theme with custom branding
- Model switching with visual indicators
- Syntax highlighting for code blocks
- Run HTML/CSS/JS code inline
- Responsive design (mobile + desktop)
- Chat history with localStorage

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure API keys
Edit `.env` with your keys:
```
GEMINI_API_KEY=...
GROQ_API_KEY=...
OPENROUTER_API_KEY=...
ANTHROPIC_API_KEY=...    # For Claude
STABILITY_API_KEY=...    # For image generation
ELEVENLABS_API_KEY=...   # For text-to-speech
```

### 3. Run the server
```bash
python main.py
```

Visit `http://localhost:10000` to start chatting.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/chat` | POST | Send message, get AI response |
| `/generate-image` | POST | Generate image from prompt |
| `/text-to-speech` | POST | Convert text to audio |
| `/upload-document` | POST | Upload PDF/txt for RAG |
| `/export-chat` | POST | Create shareable chat link |
| `/shared/{token}` | GET | View shared conversation |
| `/add-knowledge` | POST | Add Q&A to knowledge base |
| `/get-knowledge` | GET | Retrieve knowledge base |

## Project Structure

```
ai chat bot/
├── main.py          # FastAPI backend
├── static/
│   ├── home.html    # Chat interface
│   ├── landing.html # Landing page
│   ├── style.css    # Dark theme styles
│   └── script.js    # Frontend logic
├── admin.html       # Admin panel for knowledge base
├── shared.html      # Shared chat view
├── knowledge.db     # SQLite knowledge base
├── .env             # API keys (do not commit!)
└── requirements.txt # Python dependencies
```

## Tech Stack

- **Backend**: FastAPI, SQLite, PyPDF2
- **Frontend**: Vanilla JS, CSS3, Highlight.js
- **AI APIs**: Anthropic, Google Gemini, Groq, OpenRouter
- **Image**: Stability AI
- **Voice**: ElevenLabs (TTS), Web Speech API (STT)

---

Built with ❤️ by Vanapalli Gowtham Sai
