# Ira AI Chatbot - Major Upgrade Implementation Plan

## Overview
This document outlines the complete implementation plan for upgrading the Ira AI chatbot with all requested features.

---

## Phase 1: Core Infrastructure Updates

### 1.1 Authentication System Overhaul (Email OTP)
**Files to modify:** `main.py`, `static/login.html`, `static/signup.html`

**Changes:**
- Replace password-based auth with email OTP verification
- Add OTP generation/sending endpoint (use SMTP or API like SendGrid)
- Add OTP verification endpoint
- Update login/signup UI flows
- Add session management with JWT tokens

**New Database Table:**
```sql
CREATE TABLE IF NOT EXISTS otp_codes (
    id INTEGER PRIMARY KEY,
    email TEXT,
    otp_code TEXT,
    expires_at TIMESTAMP,
    verified BOOLEAN DEFAULT FALSE
)
```

### 1.2 Landing Page Redesign
**Files to modify:** `static/landing.html`

**Changes:**
- "Get Started" button → Opens signup flow
- "Login" button → Opens login flow
- Feature highlights section
- Updated UI/UX

### 1.3 Admin Panel Enhancement
**Files to modify:** `admin.html`, new `static/admin-dashboard.html`

**New Features:**
- User management (view, ban, delete users)
- System analytics dashboard
- Custom settings configuration
- Knowledge base management (existing + improved)
- Model configuration
- Usage statistics

---

## Phase 2: AI & Search Capabilities

### 2.1 Multi-Model Support (75+ Free Models)
**Files to modify:** `main.py`, `static/home.html`, `static/script.js`

**Implementation:**
- Integrate OpenRouter API (provides access to 75+ free models)
- Add model categories: Free, Pro, Experimental
- Update model selector UI with search/filter
- Add model comparison feature

**Model Categories:**
- **Free Tier:** Gemini Flash/Lite, Llama variants, Mistral, etc.
- **Pro Tier:** GPT-4, Claude Opus, Gemini Pro/Ultra
- **Specialized:** Code models, math models, roleplay models

### 2.2 Real-Time Search Integration
**Files to modify:** `main.py`, `static/script.js`

**Implementation:**
- Integrate web search API (Tavily, Serper, or Bing Search API)
- Add search toggle button in chat input
- Show search results with citations
- Combine search results with AI responses

**New Endpoint:**
```python
@app.post("/search")
async def web_search(query: str = Form(...))
```

### 2.3 URL-Based SEO & Content Analysis
**Files to modify:** `main.py`

**Implementation:**
- Add URL analysis endpoint
- Extract meta tags, headings, content
- Generate SEO recommendations
- Analyze content quality

**New Endpoint:**
```python
@app.post("/analyze-url")
async def analyze_url(url: str = Form(...))
```

### 2.4 Enhanced Memory System
**Files to modify:** `main.py`, database schema

**Implementation:**
- Long-term memory with vector embeddings
- Conversation summarization
- User preference storage
- Context carry-over between sessions

**New Database Tables:**
```sql
CREATE TABLE IF NOT EXISTS user_memories (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    content TEXT,
    embedding VECTOR,
    created_at TIMESTAMP
)

CREATE TABLE IF NOT EXISTS conversation_summaries (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    chat_id TEXT,
    summary TEXT,
    created_at TIMESTAMP
)
```

---

## Phase 3: Kids Mode & Learning Mode

### 3.1 Kids Mode Interface
**Files to create:** `static/kids-mode.html`, `static/kids-mode.css`, `static/kids-mode.js`

**Features:**
- Colorful, animated UI with characters
- Large, touch-friendly buttons
- Voice-first interaction (cartoon voice)
- Fun animations and sound effects
- Simple question interface
- Parental controls

**Voice Features:**
- Text-to-speech with cartoon-like voice (ElevenLabs)
- Speech-to-text for kid's questions
- Voice activity detection

### 3.2 Learning Mode Interface
**Files to create:** `static/learning-mode.html`, `static/learning-mode.css`, `static/learning-mode.js`

**Features:**
- Grade selection (1st-5th standard)
- Subject selection per grade
- Topic → Subtopic hierarchy
- Interactive AI tutoring
- Comprehension checking system

**Comprehension Flow:**
1. AI explains topic
2. AI asks "Did you understand?"
3. If NO → Simplify explanation
4. If YES → Ask quiz questions
5. Track progress per topic

**Database Schema:**
```sql
CREATE TABLE IF NOT EXISTS learning_curriculum (
    id INTEGER PRIMARY KEY,
    grade INTEGER,
    subject TEXT,
    topic TEXT,
    subtopics TEXT,
    content TEXT
)

CREATE TABLE IF NOT EXISTS student_progress (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    grade INTEGER,
    subject TEXT,
    topic TEXT,
    completed BOOLEAN,
    score INTEGER
)
```

### 3.3 Mode Toggle UI
**Files to modify:** `static/home.html`, `static/script.js`

**Implementation:**
- Add "+" icon in sidebar (left side)
- Click opens mode selector modal
- Options: Normal, Kids, Learning
- Persist mode selection per user

---

## Phase 4: Enhanced Chat Features

### 4.1 Improved Code Block Display
**Files to modify:** `static/style.css`, `static/script.js`

**Current Status:** Already implemented ✓
**Enhancements:**
- Add language detection
- Improve run button functionality
- Add code explanation feature

### 4.2 Document Upload & Analysis Enhancement
**Files to modify:** `main.py`, `static/script.js`

**Enhancements:**
- Support more file types (DOCX, PPTX, XLSX)
- Better PDF parsing with structure preservation
- Multi-file cross-referencing
- Document chat history

### 4.3 Real-Time Analytics Dashboard
**Files to create:** `static/analytics.html`

**Features:**
- Conversation statistics
- Most used models
- Response time tracking
- Token usage
- Popular topics

---

## Phase 5: Mobile Optimization

### 5.1 Responsive Design Audit
**Files to modify:** `static/style.css`, all HTML files

**Changes:**
- Media queries for all screen sizes
- Touch-optimized interactions
- Mobile-first approach
- PWA support (offline mode)

### 5.2 Mobile-Specific Features
**Files to modify:** `static/script.js`

**Features:**
- Swipe gestures for sidebar
- Pull-to-refresh
- Mobile keyboard optimizations
- Bottom sheet modals

---

## Phase 6: User Settings & Customization

### 6.1 User Settings Panel
**Files to create:** `static/settings.html`

**Customizable Settings:**
- Theme (Dark/Light/Custom colors)
- Font size and family
- Message animation speed
- Voice settings (TTS voice selection)
- Notification preferences
- Privacy settings

### 6.2 Profile Page Enhancement
**Files to modify:** `static/profile.html`

**Features:**
- Avatar upload
- Display name editing
- Usage statistics
- Subscription management

---

## Implementation Order (Recommended)

1. **Week 1-2:** Authentication (OTP), Landing Page, Admin Panel
2. **Week 3-4:** Multi-Model Support, Real-Time Search
3. **Week 5-6:** Kids Mode, Learning Mode
4. **Week 7:** Memory System, Analytics
5. **Week 8:** Mobile Optimization, Settings

---

## API Keys Needed

| Service | Purpose | Free Tier |
|---------|---------|-----------|
| OpenRouter | 75+ AI models | Yes, limited |
| Tavily/Serper | Web search | Yes, limited |
| ElevenLabs | Voice TTS | Yes, limited |
| SendGrid/Resend | Email OTP | Yes, limited |
| Stability AI | Image generation | Yes, limited |

---

## Next Steps

To begin implementation, I recommend starting with:
1. **Authentication overhaul** (foundation for everything)
2. **Model expansion** (immediate value add)
3. **Kids/Learning mode** (differentiating feature)

Would you like me to start implementing these features? I can begin with any phase you prefer.
