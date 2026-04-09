from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import requests, os, sqlite3, base64, io, random, smtplib, hashlib, jwt, secrets
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import PyPDF2
from datetime import datetime, timedelta
from typing import Optional

# ================= INIT =================
app = FastAPI()
load_dotenv()

# ================= CORS =================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ================= BASE PATH =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ================= STATIC (FIXED) =================
static_path = os.path.join(BASE_DIR, "static")
app.mount("/static", StaticFiles(directory=static_path), name="static")

# ================= API KEYS =================
GROQ_KEY = os.getenv("GROQ_API_KEY")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY")
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY")
STABILITY_KEY = os.getenv("STABILITY_API_KEY")
ELEVENLABS_KEY = os.getenv("ELEVENLABS_API_KEY")

# ================= EMAIL & JWT =================
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
JWT_SECRET = os.getenv("JWT_SECRET", secrets.token_urlsafe(32))

# ================= DATABASE =================
DB_PATH = os.path.join(BASE_DIR, "knowledge.db")
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS knowledge (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT,
    answer TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE,
    password_hash TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS cloud_chats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    title TEXT,
    messages TEXT,
    share_token TEXT UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    filename TEXT,
    content TEXT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS otp_codes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT,
    otp_code TEXT,
    expires_at TIMESTAMP,
    verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS user_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE,
    first_name TEXT,
    last_name TEXT,
    avatar_url TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS user_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    token TEXT UNIQUE,
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")

conn.commit()

# ================= SAFE FILE SERVE =================
def safe_file(path):
    if os.path.exists(path):
        return FileResponse(path)
    return JSONResponse({"error": f"{os.path.basename(path)} not found"})

# ================= PAGES (FIXED ROUTES) =================
@app.get("/")
def landing():
    return safe_file(os.path.join(static_path, "landing.html"))

@app.get("/get-started")
def get_started():
    return safe_file(os.path.join(static_path, "signup.html"))

@app.get("/home.html")
def home():
    return safe_file(os.path.join(static_path, "home.html"))

@app.get("/admin")
def admin():
    return safe_file(os.path.join(BASE_DIR, "admin.html"))

@app.get("/shared/{token}")
def shared_chat(token: str):
    return safe_file(os.path.join(BASE_DIR, "shared.html"))

@app.get("/login")
def login_page():
    return safe_file(os.path.join(static_path, "login.html"))

@app.get("/signup")
def signup_page():
    return safe_file(os.path.join(static_path, "signup.html"))

@app.get("/profile")
def profile_page():
    return safe_file(os.path.join(static_path, "profile.html"))

# ================= KNOWLEDGE =================
@app.post("/add-knowledge")
async def add_knowledge(question: str = Form(...), answer: str = Form(...)):
    cursor.execute(
        "INSERT INTO knowledge (question, answer) VALUES (?, ?)",
        (question.lower(), answer)
    )
    conn.commit()
    return {"status": "added"}

@app.get("/get-knowledge")
def get_knowledge():
    cursor.execute("SELECT * FROM knowledge")
    rows = cursor.fetchall()
    return {"data": rows}

@app.post("/delete-knowledge")
async def delete_knowledge(id: int = Form(...)):
    cursor.execute("DELETE FROM knowledge WHERE id=?", (id,))
    conn.commit()
    return {"status": "deleted"}

def search_knowledge(user_input):
    cursor.execute("SELECT question, answer FROM knowledge")
    rows = cursor.fetchall()

    for q, a in rows:
        if q in user_input:
            return a
    return None

# ================= LOCATION =================
def get_location():
    try:
        res = requests.get("https://ipapi.co/json/", timeout=5).json()
        return (
            res.get("city"),
            res.get("country_name"),
            res.get("latitude"),
            res.get("longitude")
        )
    except:
        return "Unknown", "Unknown", None, None

# ================= WEATHER =================
def get_weather(lat, lon):
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        res = requests.get(url, timeout=5).json()
        w = res.get("current_weather", {})
        return f"🌦 {w.get('temperature')}°C | Wind {w.get('windspeed')} km/h"
    except:
        return "Weather unavailable"

# ================= PDF PARSER =================
def parse_pdf(file_bytes: bytes) -> str:
    try:
        pdf_file = io.BytesIO(file_bytes)
        reader = PyPDF2.PdfReader(pdf_file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()
    except Exception as e:
        return f"PDF parse error: {str(e)}"

# ================= DOCUMENT UPLOAD =================
@app.post("/upload-document")
async def upload_document(file: UploadFile, user_id: Optional[int] = Form(None)):
    try:
        content = ""
        if file.filename.endswith(".pdf"):
            file_bytes = await file.read()
            content = parse_pdf(file_bytes)
        else:
            content = (await file.read()).decode("utf-8")

        cursor.execute(
            "INSERT INTO documents (user_id, filename, content) VALUES (?, ?, ?)",
            (user_id, file.filename, content)
        )
        conn.commit()
        return {"status": "uploaded", "filename": file.filename}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)

# ================= SEARCH DOCUMENTS =================
def search_documents(query: str, limit: int = 3):
    cursor.execute("SELECT content, filename FROM documents")
    docs = cursor.fetchall()

    results = []
    query_lower = query.lower()
    for content, filename in docs:
        if query_lower in content.lower():
            # Return relevant chunk
            chunks = content.split("\n")
            for chunk in chunks:
                if query_lower in chunk.lower() and len(chunk) > 50:
                    results.append(f"[From {filename}]: {chunk.strip()}")
                    if len(results) >= limit:
                        return "\n".join(results)
    return None

# ================= CLAUDE API =================
def call_claude(system_prompt: str, user_prompt: str):
    headers = {
        "x-api-key": ANTHROPIC_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json"
    }
    payload = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 2048,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}]
    }
    res = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers=headers,
        json=payload,
        timeout=20
    )
    return res.json()["content"][0]["text"]

# ================= IMAGE GENERATION =================
@app.post("/generate-image")
async def generate_image(prompt: str = Form(...), style: str = Form("default")):
    if not STABILITY_KEY or STABILITY_KEY == "sk-...":
        return JSONResponse({"error": "Image generation not configured. Please add a valid STABILITY_API_KEY to your .env file."})

    try:
        res = requests.post(
            "https://api.stability.ai/v2beta/stable-image/generate/core",
            headers={
                "Authorization": f"Bearer {STABILITY_KEY}",
                "Accept": "image/*"
            },
            files={"none": ""},
            data={
                "prompt": prompt,
                "output_format": "png",
            },
            timeout=30
        )
        if res.status_code == 200:
            img_base64 = base64.b64encode(res.content).decode()
            return {"image": f"data:image/png;base64,{img_base64}"}
        else:
            try:
                error_msg = res.json().get("message", "Generation failed")
            except:
                error_msg = f"Generation failed with status {res.status_code}"
            return JSONResponse({"error": error_msg}, status_code=400)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

# ================= CHAT EXPORT =================
@app.post("/export-chat")
async def export_chat(messages: str = Form(...), title: str = Form(...)):
    import json, secrets
    share_token = secrets.token_urlsafe(12)
    cursor.execute(
        "INSERT INTO cloud_chats (user_id, title, messages, share_token) VALUES (?, ?, ?, ?)",
        (None, title, messages, share_token)
    )
    conn.commit()
    return {"share_url": f"/shared/{share_token}", "token": share_token}

@app.get("/api/shared/{token}")
def get_shared_chat(token: str):
    cursor.execute("SELECT title, messages FROM cloud_chats WHERE share_token=?", (token,))
    row = cursor.fetchone()
    if row:
        return {"title": row[0], "messages": row[1]}
    return JSONResponse({"error": "Chat not found"}, status_code=404)

# ================= CHAT (UPDATED) =================
@app.post("/chat")
async def chat(
    text: str = Form(...),
    model: str = Form(...),
    files: list[UploadFile] = File(None)
):
    user_input = text.lower()
    today = datetime.now().strftime("%A, %B %d, %Y")
    time_now = datetime.now().strftime("%I:%M %p")
    city, country, lat, lon = get_location()

    # DATABASE FIRST
    db_answer = search_knowledge(user_input)
    if db_answer:
        return JSONResponse({"response": db_answer})

    # DOCUMENT SEARCH (RAG)
    doc_context = search_documents(user_input)

    # FILE UPLOAD ANALYSIS - Extract content from uploaded files
    file_context = ""
    if files:
        for file in files:
            try:
                content = ""
                if file.filename.endswith(".pdf"):
                    file_bytes = await file.read()
                    content = parse_pdf(file_bytes)
                elif file.filename.endswith((".txt", ".md", ".js", ".py", ".html", ".css", ".json")):
                    content = (await file.read()).decode("utf-8")
                elif file.filename.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp")):
                    # For images, we'll describe them
                    content = f"[Image uploaded: {file.filename}]"
                else:
                    content = f"[File uploaded: {file.filename}]"

                if content:
                    file_context += f"\n\n--- FILE: {file.filename} ---\n{content[:8000]}\n--- END FILE ---\n"
            except Exception as e:
                file_context += f"\n[Error reading {file.filename}: {str(e)}]\n"

    # Build system prompt
    if doc_context or file_context:
        system_prompt = f"""You are Ira AI, an intelligent assistant.
You have access to uploaded files and documents. Analyze them carefully and answer questions based on their content.
- Answer based on the provided documents/files
- If information isn't in the documents, say "I don't see that information in the uploaded files"
- Be thorough in your analysis
- For code files, explain what the code does and identify any issues

Date: {today}
Time: {time_now}
Location: {city}, {country}

DOCUMENT CONTEXT:
{doc_context or 'No documents indexed'}

UPLOADED FILES:
{file_context or 'No files uploaded'}
"""
    else:
        system_prompt = f"""
You are Ira AI, an intelligent assistant.
- Do not guess
- Use known facts
- If unsure say "I don't know"

Date: {today}
Time: {time_now}
Location: {city}, {country}
"""

    if "date" in user_input:
        return JSONResponse({"response": f"📅 Today is {today}"})
    if "time" in user_input:
        return JSONResponse({"response": f"⏰ Time is {time_now}"})
    if "location" in user_input:
        return JSONResponse({"response": f"📍 {city}, {country}"})
    if "weather" in user_input and lat:
        return JSONResponse({"response": get_weather(lat, lon)})

    user_prompt = text

    try:
        # CLAUDE
        if "claude" in model:
            if not ANTHROPIC_KEY or ANTHROPIC_KEY == "sk-ant-api03-...":
                return JSONResponse({"response": "Error: Anthropic API key not configured. Please add a valid ANTHROPIC_API_KEY to your .env file."})
            reply = call_claude(system_prompt, user_prompt)

        # LLAMA (GROQ)
        elif "llama" in model:
            if not GROQ_KEY:
                return JSONResponse({"response": "Error: Groq API key not configured. Please add a valid GROQ_API_KEY to your .env file."})
            res = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {GROQ_KEY}"},
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ]
                },
                timeout=20
            ).json()
            if "error" in res:
                reply = f"Error from Groq: {res['error'].get('message', 'Unknown error')}"
            else:
                reply = res["choices"][0]["message"]["content"]

        # GEMINI
        elif "gemini" in model:
            if not GEMINI_KEY:
                return JSONResponse({"response": "Error: Gemini API key not configured. Please add a valid GEMINI_API_KEY to your .env file."})
            # Determine which Gemini model to use
            model_name = "gemini-2.0-flash"
            if "lite" in model.lower():
                model_name = "gemini-2.0-flash-lite"
            elif "pro" in model.lower():
                model_name = "gemini-1.5-pro"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_KEY}"
            res = requests.post(url, json={
                "contents": [{"parts": [{"text": system_prompt + "\n\n" + user_prompt}]}]
            }, timeout=20).json()
            if "error" in res:
                reply = f"Error from Gemini: {res['error'].get('message', 'Unknown error')}"
            elif "candidates" in res and len(res["candidates"]) > 0:
                reply = res["candidates"][0]["content"]["parts"][0]["text"]
            else:
                reply = "Error: Unexpected response from Gemini API"

        # OTHER (OPENROUTER)
        else:
            if not OPENROUTER_KEY:
                return JSONResponse({"response": "Error: OpenRouter API key not configured. Please add a valid OPENROUTER_API_KEY to your .env file."})
            res = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": f"Bearer {OPENROUTER_KEY}"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ]
                },
                timeout=20
            ).json()
            if "error" in res:
                reply = f"Error from OpenRouter: {res['error'].get('message', 'Unknown error')}"
            else:
                reply = res["choices"][0]["message"]["content"]

        return JSONResponse({"response": reply})

    except Exception as e:
        return JSONResponse({"response": f"Error: {str(e)}"})

# ================= AUTHENTICATION =================
from pydantic import BaseModel
import hashlib

class SignupRequest(BaseModel):
    first_name: str
    last_name: str
    email: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

# ================= OTP FUNCTIONS =================
def generate_otp() -> str:
    return str(random.randint(100000, 999999))

def send_email_otp(email: str) -> bool:
    """Send OTP to user's email"""
    try:
        otp_code = generate_otp()
        expires_at = datetime.now() + timedelta(minutes=10)

        # Store OTP in database
        cursor.execute(
            "INSERT INTO otp_codes (email, otp_code, expires_at) VALUES (?, ?, ?)",
            (email.lower(), otp_code, expires_at)
        )
        conn.commit()

        # Send email (only if SMTP configured)
        if SMTP_USER and SMTP_PASS:
            msg = MIMEMultipart()
            msg['From'] = SMTP_USER
            msg['To'] = email
            msg['Subject'] = 'Your Ira AI Verification Code'

            body = f"""
            <html>
            <body style="font-family: Arial, sans-serif; background: #0b0c10; color: #ececf1; padding: 40px;">
                <div style="max-width: 400px; margin: 0 auto; background: #1c1d24; padding: 30px; border-radius: 16px;">
                    <h2 style="color: #a78bfa; margin-bottom: 10px;">IRA AI</h2>
                    <p>Your verification code is:</p>
                    <h1 style="background: linear-gradient(135deg, #a78bfa, #22d3ee); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: 48px; letter-spacing: 8px; text-align: center; margin: 30px 0;">{otp_code}</h1>
                    <p style="color: #8e8ea0;">This code expires in 10 minutes.</p>
                    <p style="color: #8e8ea0; font-size: 12px; margin-top: 20px;">If you didn't request this code, please ignore this email.</p>
                </div>
            </body>
            </html>
            """
            msg.attach(MIMEText(body, 'html'))

            server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
            server.quit()

        return True
    except Exception as e:
        print(f"OTP send error: {e}")
        # For development: OTP still stored in DB even if email fails
        return True

def verify_otp(email: str, otp_code: str) -> tuple:
    """Verify OTP code"""
    try:
        cursor.execute(
            "SELECT id, expires_at, verified FROM otp_codes WHERE email = ? AND otp_code = ? ORDER BY created_at DESC LIMIT 1",
            (email.lower(), otp_code)
        )
        row = cursor.fetchone()

        if not row:
            return False, "Invalid OTP code"

        if row[2]:  # Already verified
            return False, "OTP already used"

        if datetime.fromisoformat(row[1]) < datetime.now():
            return False, "OTP expired"

        # Mark as verified
        cursor.execute("UPDATE otp_codes SET verified = TRUE WHERE id = ?", (row[0],))
        conn.commit()

        return True, "Verified"
    except Exception as e:
        return False, str(e)

def create_jwt_token(user_id: int) -> str:
    """Create JWT token for user session"""
    expires = datetime.now() + timedelta(days=7)
    payload = {
        "user_id": user_id,
        "exp": expires,
        "iat": datetime.now()
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def verify_jwt_token(token: str) -> Optional[int]:
    """Verify JWT token and return user_id"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return payload.get("user_id")
    except:
        return None

# ================= OTP AUTH ENDPOINTS =================
@app.post("/send-otp")
async def send_otp(email: str = Form(...)):
    """Send OTP to user's email for login/signup"""
    try:
        # Check if email is provided
        if not email or '@' not in email:
            return JSONResponse({"success": False, "error": "Invalid email address"}, status_code=400)

        # Send OTP
        if send_email_otp(email.lower()):
            return JSONResponse({
                "success": True,
                "message": "OTP sent to your email",
                "email": email
            })
        else:
            return JSONResponse({"success": False, "error": "Failed to send OTP"}, status_code=500)
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.post("/verify-otp")
async def verify_otp_endpoint(email: str = Form(...), otp_code: str = Form(...), first_name: str = Form(None), last_name: str = Form(None)):
    """Verify OTP and create/login user"""
    try:
        # Verify OTP
        verified, message = verify_otp(email, otp_code)

        if not verified:
            return JSONResponse({"success": False, "error": message}, status_code=400)

        # Check if user exists
        cursor.execute("SELECT id, email FROM users WHERE email = ?", (email.lower(),))
        user = cursor.fetchone()

        if user:
            # Existing user - login
            token = create_jwt_token(user[0])

            # Get profile info
            cursor.execute("SELECT first_name, last_name FROM user_profiles WHERE user_id = ?", (user[0],))
            profile = cursor.fetchone()

            return JSONResponse({
                "success": True,
                "message": "Welcome back!",
                "user": {
                    "id": user[0],
                    "email": user[1],
                    "firstName": profile[0] if profile else email.split('@')[0],
                    "lastName": profile[1] if profile else ""
                },
                "token": token
            })
        else:
            # New user - need to collect name first
            if not first_name:
                return JSONResponse({
                    "success": True,
                    "verified": True,
                    "email": email,
                    "message": "Please enter your name to complete signup"
                })

            # Create new user
            cursor.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (email.lower(), "otp_auth")  # Password hash for OTP users
            )
            user_id = cursor.lastrowid

            # Create profile
            cursor.execute(
                "INSERT INTO user_profiles (user_id, first_name, last_name) VALUES (?, ?, ?)",
                (user_id, first_name, last_name or "")
            )
            conn.commit()

            token = create_jwt_token(user_id)

            return JSONResponse({
                "success": True,
                "message": "Account created!",
                "user": {
                    "id": user_id,
                    "email": email,
                    "firstName": first_name,
                    "lastName": last_name or ""
                },
                "token": token
            })

    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.post("/signup")
async def signup(first_name: str = Form(...), last_name: str = Form(...), email: str = Form(...), password: str = Form(...)):
    try:
        # Check if user already exists
        cursor.execute("SELECT id FROM users WHERE email = ?", (email.lower(),))
        if cursor.fetchone():
            return JSONResponse({"success": False, "error": "Email already registered"}, status_code=400)

        # Hash password and create user
        password_hash = hash_password(password)
        cursor.execute(
            "INSERT INTO users (email, password_hash) VALUES (?, ?)",
            (email.lower(), password_hash)
        )
        user_id = cursor.lastrowid

        # Create profile
        cursor.execute(
            "INSERT INTO user_profiles (user_id, first_name, last_name) VALUES (?, ?, ?)",
            (user_id, first_name, last_name)
        )
        conn.commit()

        token = create_jwt_token(user_id)

        return JSONResponse({
            "success": True,
            "user": {
                "id": user_id,
                "firstName": first_name,
                "lastName": last_name,
                "email": email
            },
            "token": token
        })
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.post("/login")
async def login(email: str = Form(...), password: str = Form(...)):
    try:
        password_hash = hash_password(password)
        cursor.execute(
            "SELECT id, email FROM users WHERE email = ? AND password_hash = ?",
            (email.lower(), password_hash)
        )
        user = cursor.fetchone()

        if user:
            token = create_jwt_token(user[0])

            # Get profile
            cursor.execute("SELECT first_name, last_name FROM user_profiles WHERE user_id = ?", (user[0],))
            profile = cursor.fetchone()

            return JSONResponse({
                "success": True,
                "user": {
                    "id": user[0],
                    "email": user[1],
                    "firstName": profile[0] if profile else email.split('@')[0],
                    "lastName": profile[1] if profile[1] else ""
                },
                "token": token
            })
        else:
            return JSONResponse({"success": False, "error": "Invalid email or password"}, status_code=401)
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.post("/otp-login")
async def otp_login(email: str = Form(...)):
    """Initiate OTP login flow - sends OTP to existing user"""
    try:
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE email = ?", (email.lower(),))
        user = cursor.fetchone()

        if not user:
            return JSONResponse({"success": False, "error": "No account found with this email"}, status_code=404)

        # Send OTP
        if send_email_otp(email.lower()):
            return JSONResponse({
                "success": True,
                "message": "OTP sent to your email",
                "email": email,
                "requires_otp": True
            })
        else:
            return JSONResponse({"success": False, "error": "Failed to send OTP"}, status_code=500)
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.post("/verify-otp-login")
async def verify_otp_login(email: str = Form(...), otp_code: str = Form(...)):
    """Complete OTP login after verification"""
    try:
        # Verify OTP
        verified, message = verify_otp(email, otp_code)

        if not verified:
            return JSONResponse({"success": False, "error": message}, status_code=400)

        # Get user
        cursor.execute("SELECT id, email FROM users WHERE email = ?", (email.lower(),))
        user = cursor.fetchone()

        if not user:
            return JSONResponse({"success": False, "error": "User not found"}, status_code=404)

        # Get profile
        cursor.execute("SELECT first_name, last_name FROM user_profiles WHERE user_id = ?", (user[0],))
        profile = cursor.fetchone()

        token = create_jwt_token(user[0])

        return JSONResponse({
            "success": True,
            "message": "Login successful!",
            "user": {
                "id": user[0],
                "email": user[1],
                "firstName": profile[0] if profile else email.split('@')[0],
                "lastName": profile[1] if profile else ""
            },
            "token": token
        })
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.get("/verify-token")
async def verify_token(token: str):
    """Verify JWT token and return user info"""
    user_id = verify_jwt_token(token)
    if not user_id:
        return JSONResponse({"valid": False})

    cursor.execute("SELECT email FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()

    if not user:
        return JSONResponse({"valid": False})

    cursor.execute("SELECT first_name, last_name FROM user_profiles WHERE user_id = ?", (user_id,))
    profile = cursor.fetchone()

    return JSONResponse({
        "valid": True,
        "user": {
            "id": user_id,
            "email": user[0],
            "firstName": profile[0] if profile else "",
            "lastName": profile[1] if profile else ""
        }
    })

@app.post("/logout")
async def logout(token: str = Form(...)):
    """Invalidate token (client-side: just remove token)"""
    # For stateless JWT, we just confirm logout
    # Client should remove token from localStorage
    return JSONResponse({"success": True, "message": "Logged out"})

# ================= HEALTH =================
@app.get("/health")
def health():
    return {"status": "ok"}

# ================= RUN =================
if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run(app, host="0.0.0.0", port=port)