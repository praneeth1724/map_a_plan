import os
import re
import ssl
import time
import random
import smtplib
import secrets
import hashlib
import sqlite3
from email.message import EmailMessage
from datetime import date, timedelta
from urllib.parse import urlencode
from typing import List, Literal

import requests
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from openai import OpenAI

load_dotenv()

# ==============================================================================
# PAGE CONFIG & CANVA / AMAZON INSPIRED STUDIO UI
# ==============================================================================
st.set_page_config(
    page_title="QuestMap Studio | Adventure Learning Worlds",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def clean_html(raw: str) -> str:
    """Strips leading whitespace per line so Streamlit Markdown never renders HTML/SVG as code blocks."""
    return "\n".join(line.strip() for line in raw.splitlines() if line.strip())


STUDIO_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}

.stApp {
    background-color: #f4f6fb;
    color: #0f172a;
}

section[data-testid="stSidebar"] {
    background-color: #ffffff;
    border-right: 1px solid #e2e8f0;
}
section[data-testid="stSidebar"] * {
    color: #1e293b;
}

.studio-banner {
    background: linear-gradient(120deg, #1e1b4b 0%, #312e81 45%, #4f46e5 80%, #0ea5e9 100%);
    color: #ffffff;
    border-radius: 16px;
    padding: 24px 28px;
    margin-bottom: 20px;
    box-shadow: 0 10px 25px -5px rgba(79, 70, 229, 0.25);
}
.studio-banner h1, .studio-banner h2, .studio-banner p {
    color: #ffffff !important;
    margin: 0;
}

.studio-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 24px;
    margin-bottom: 16px;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
}

.stage-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-left: 5px solid #6366f1;
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 8px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
}
.stage-card-completed {
    background: #f0fdf4;
    border: 1px solid #bbf7d0;
    border-left: 5px solid #10b981;
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 8px;
}
.stage-card-locked {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-left: 5px solid #94a3b8;
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 8px;
    opacity: 0.85;
}

.badge-pill {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 700;
}
.badge-indigo { background: #eef2ff; color: #4338ca; border: 1px solid #c7d2fe; }
.badge-green  { background: #dcfce7; color: #15803d; border: 1px solid #86efac; }
.badge-slate  { background: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; }

.stButton > button {
    background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%);
    color: #ffffff !important;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    padding: 0.55rem 1rem;
    box-shadow: 0 2px 6px rgba(79, 70, 229, 0.25);
    transition: all 0.18s ease;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #4338ca 0%, #4f46e5 100%);
    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.35);
    transform: translateY(-1px);
}
.stButton > button:disabled {
    background: #e2e8f0 !important;
    color: #64748b !important;
    box-shadow: none !important;
    transform: none !important;
}

.google-oauth-btn {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    width: 100%;
    padding: 11px 16px;
    background: #ffffff;
    color: #1e293b !important;
    border: 1.5px solid #cbd5e1;
    border-radius: 10px;
    font-weight: 700;
    font-size: 0.95rem;
    text-decoration: none !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    transition: all 0.15s ease;
}
.google-oauth-btn:hover {
    background: #f8fafc;
    border-color: #6366f1;
    box-shadow: 0 3px 10px rgba(99, 102, 241, 0.15);
}

.stTextInput > div > div > input,
.stNumberInput > div > div > input,
.stSelectbox > div > div > div,
.stTextArea > div > div > textarea {
    background-color: #ffffff !important;
    color: #0f172a !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 10px !important;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background-color: #e2e8f0;
    padding: 5px;
    border-radius: 12px;
}
.stTabs [data-baseweb="tab"] {
    color: #334155;
    border-radius: 9px;
    font-weight: 600;
}
.stTabs [aria-selected="true"] {
    background-color: #ffffff !important;
    color: #4f46e5 !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.08);
}

.flashcard-box {
    background: linear-gradient(145deg, #ffffff 0%, #eef2ff 100%);
    border: 2px solid #818cf8;
    border-radius: 18px;
    padding: 42px 32px;
    min-height: 220px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    box-shadow: 0 10px 25px rgba(99, 102, 241, 0.12);
    margin: 12px 0;
}

div[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    padding: 16px 18px;
    border-radius: 12px;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.03);
}
</style>
"""
st.markdown(clean_html(STUDIO_CSS), unsafe_allow_html=True)

DB_PATH = "questmap_studio.db"


# ==============================================================================
# DATABASE LAYER (SQLite)
# ==============================================================================
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT,
                salt TEXT,
                google_sub TEXT UNIQUE,
                google_email TEXT,
                avatar_url TEXT DEFAULT '',
                full_name TEXT DEFAULT '',
                age INTEGER DEFAULT NULL,
                xp INTEGER DEFAULT 0,
                streak_days INTEGER DEFAULT 1,
                last_active_date TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS password_otps (
                email TEXT PRIMARY KEY,
                otp_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                expires_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS study_maps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                goal TEXT NOT NULL,
                current_level TEXT NOT NULL,
                timeline TEXT NOT NULL,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS levels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                map_id INTEGER NOT NULL,
                level_number INTEGER NOT NULL,
                title TEXT NOT NULL,
                short_description TEXT NOT NULL,
                study_content TEXT DEFAULT '',
                is_content_generated INTEGER DEFAULT 0,
                best_quiz_score REAL DEFAULT 0.0,
                quiz_passed INTEGER DEFAULT 0,
                is_completed INTEGER DEFAULT 0,
                UNIQUE(map_id, level_number),
                FOREIGN KEY (map_id) REFERENCES study_maps(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS quiz_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level_id INTEGER NOT NULL,
                question_text TEXT NOT NULL,
                option_a TEXT NOT NULL,
                option_b TEXT NOT NULL,
                option_c TEXT NOT NULL,
                option_d TEXT NOT NULL,
                correct_option TEXT NOT NULL,
                explanation TEXT NOT NULL,
                last_missed INTEGER DEFAULT 0,
                FOREIGN KEY (level_id) REFERENCES levels(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                map_id INTEGER NOT NULL,
                level_id INTEGER NOT NULL,
                level_number INTEGER NOT NULL,
                level_title TEXT NOT NULL,
                mode TEXT NOT NULL,
                score_pct REAL NOT NULL,
                correct_count INTEGER NOT NULL,
                total_count INTEGER NOT NULL,
                duration_sec INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (level_id) REFERENCES levels(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS flashcards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level_id INTEGER NOT NULL,
                front_text TEXT NOT NULL,
                back_text TEXT NOT NULL,
                FOREIGN KEY (level_id) REFERENCES levels(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tutor_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (level_id) REFERENCES levels(id) ON DELETE CASCADE
            );
            """
        )


init_db()


# ==============================================================================
# CONFIGURATION, STRICT PASSWORD VALIDATION, GMAIL OTP & GOOGLE OAUTH
# ==============================================================================
def get_config(key: str, default: str = "") -> str:
    if key in st.session_state and st.session_state[key]:
        return str(st.session_state[key]).strip()
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.getenv(key, default).strip()


def validate_strict_password(password: str) -> tuple[bool, str]:
    """Enforces min 12 chars, at least 1 uppercase letter, and at least 1 special character."""
    if len(password) < 12:
        return False, "Password must be at least 12 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must include at least one uppercase letter (A–Z)."
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=\[\]\\\/~`';]", password):
        return False, "Password must include at least one special character (e.g. ! @ # $ % & *)."
    return True, "Strong password verified."


def is_valid_gmail(email: str) -> bool:
    return bool(re.match(r"^[a-zA-Z0-9._%+-]+@gmail\.com$", email.strip().lower()))


def hash_secret(secret_val: str, salt: str = None) -> tuple[str, str]:
    if salt is None:
        salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256", secret_val.encode("utf-8"), bytes.fromhex(salt), 100_000
    ).hex()
    return digest, salt


def create_session_token(user_id: int) -> str:
    token = secrets.token_urlsafe(24)
    with get_conn() as conn:
        conn.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id))
    return token


def get_user_by_session(token: str):
    if not token:
        return None
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT u.* FROM users u
            JOIN sessions s ON s.user_id = u.id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
    return dict(row) if row else None


def delete_session_token(token: str):
    if token:
        with get_conn() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def register_user_with_gmail(username: str, gmail: str, full_name: str, age: int, password: str) -> tuple[bool, str]:
    username = username.strip().lower()
    gmail = gmail.strip().lower()

    if len(username) < 3 or not re.match(r"^[a-z0-9_]+$", username):
        return False, "Username must be at least 3 characters (letters, numbers, or underscores only)."
    if not is_valid_gmail(gmail):
        return False, "Please enter a valid Gmail address ending with @gmail.com."

    valid_pwd, pwd_msg = validate_strict_password(password)
    if not valid_pwd:
        return False, pwd_msg

    pwd_hash, salt = hash_secret(password)
    today_str = date.today().isoformat()

    try:
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO users (username, email, password_hash, salt, full_name, age, xp, streak_days, last_active_date)
                VALUES (?, ?, ?, ?, ?, ?, 0, 1, ?)
                """,
                (username, gmail, pwd_hash, salt, full_name.strip(), int(age), today_str),
            )
        return True, "Account created successfully! You can now log in."
    except sqlite3.IntegrityError:
        return False, "That username or Gmail address is already registered."


def authenticate_user(identifier: str, password: str):
    ident = identifier.strip().lower()
    with get_conn() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?", (ident, ident)
        ).fetchone()
    if not user or not user["password_hash"]:
        return None
    check_hash, _ = hash_secret(password, user["salt"])
    return dict(user) if check_hash == user["password_hash"] else None


def send_gmail_otp(recipient_gmail: str) -> tuple[bool, str]:
    gmail = recipient_gmail.strip().lower()
    with get_conn() as conn:
        user = conn.execute("SELECT id, full_name FROM users WHERE email = ?", (gmail,)).fetchone()
    if not user:
        return False, "No account is registered with that Gmail address."

    sender_email = get_config("SMTP_GMAIL_USER")
    sender_app_pwd = get_config("SMTP_GMAIL_APP_PASSWORD").replace(" ", "")
    if not sender_email or not sender_app_pwd:
        return (
            False,
            "Gmail OTP SMTP is not configured yet. Set `SMTP_GMAIL_USER` and `SMTP_GMAIL_APP_PASSWORD` in Streamlit Secrets or `.env`.",
        )

    otp_code = f"{random.SystemRandom().randint(0, 999999):06d}"
    otp_hash, salt = hash_secret(otp_code)
    expires_at = int(time.time()) + 600  # 10 minutes

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO password_otps (email, otp_hash, salt, expires_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(email) DO UPDATE SET otp_hash=excluded.otp_hash, salt=excluded.salt, expires_at=excluded.expires_at
            """,
            (gmail, otp_hash, salt, expires_at),
        )

    msg = EmailMessage()
    msg["Subject"] = f"{otp_code} is your QuestMap Studio password reset code"
    msg["From"] = f"QuestMap Studio <{sender_email}>"
    msg["To"] = gmail
    msg.set_content(
        f"Hi {user['full_name'] or 'Learner'},\n\n"
        f"Your 6-digit password reset verification code is:\n\n"
        f"    {otp_code}\n\n"
        f"This OTP expires in 10 minutes. If you did not request a password reset, please ignore this email.\n\n"
        f"— QuestMap Studio"
    )

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=15) as server:
            server.login(sender_email, sender_app_pwd)
            server.send_message(msg)
        return True, f"A 6-digit OTP has been sent to {gmail}. Check your Inbox (or Spam folder)."
    except Exception as e:
        return False, f"Failed to send Gmail OTP: {e}"


def verify_otp_and_reset_password(recipient_gmail: str, otp_input: str, new_password: str) -> tuple[bool, str]:
    gmail = recipient_gmail.strip().lower()
    valid_pwd, pwd_msg = validate_strict_password(new_password)
    if not valid_pwd:
        return False, pwd_msg

    with get_conn() as conn:
        row = conn.execute("SELECT * FROM password_otps WHERE email = ?", (gmail,)).fetchone()
        if not row:
            return False, "Please request an OTP first."
        if int(time.time()) > row["expires_at"]:
            conn.execute("DELETE FROM password_otps WHERE email = ?", (gmail,))
            return False, "This OTP has expired (10-minute limit). Please request a new code."

        check_hash, _ = hash_secret(otp_input.strip(), row["salt"])
        if check_hash != row["otp_hash"]:
            return False, "Incorrect 6-digit OTP code."

        new_hash, new_salt = hash_secret(new_password)
        conn.execute(
            "UPDATE users SET password_hash = ?, salt = ? WHERE email = ?",
            (new_hash, new_salt, gmail),
        )
        conn.execute("DELETE FROM password_otps WHERE email = ?", (gmail,))

    return True, "Password reset successful! You can now log in with your new password."


def build_google_auth_url(state_val: str = "login") -> str | None:
    client_id = get_config("GOOGLE_CLIENT_ID")
    redirect_uri = get_config("GOOGLE_REDIRECT_URI")
    if not client_id or not redirect_uri:
        return None
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "select_account",
        "state": state_val,
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"


def handle_google_oauth_callback(code: str, state: str):
    client_id = get_config("GOOGLE_CLIENT_ID")
    client_secret = get_config("GOOGLE_CLIENT_SECRET")
    redirect_uri = get_config("GOOGLE_REDIRECT_URI")
    if not (client_id and client_secret and redirect_uri):
        return None, "Google OAuth credentials are not configured."

    token_resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=15,
    )
    if token_resp.status_code != 200:
        return None, f"Google token exchange failed: {token_resp.text}"

    access_token = token_resp.json().get("access_token")
    info_resp = requests.get(
        "https://www.googleapis.com/oauth2/v3/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=15,
    )
    if info_resp.status_code != 200:
        return None, "Could not fetch Google user profile."

    g_info = info_resp.json()
    g_sub = g_info.get("sub")
    g_email = (g_info.get("email") or "").lower()
    g_name = g_info.get("name") or g_email.split("@")[0]
    g_pic = g_info.get("picture") or ""

    if state.startswith("link:"):
        existing_sid = state.split("link:", 1)[1]
        current_user = get_user_by_session(existing_sid)
        if current_user:
            with get_conn() as conn:
                conflict = conn.execute(
                    "SELECT id FROM users WHERE google_sub = ? AND id != ?", (g_sub, current_user["id"])
                ).fetchone()
                if conflict:
                    return existing_sid, "That Google account is already linked to another user."
                conn.execute(
                    "UPDATE users SET google_sub = ?, google_email = ?, avatar_url = ? WHERE id = ?",
                    (g_sub, g_email, g_pic, current_user["id"]),
                )
            return existing_sid, f"Linked Google account ({g_email})!"

    with get_conn() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE google_sub = ? OR email = ?", (g_sub, g_email)
        ).fetchone()
        if user:
            conn.execute(
                "UPDATE users SET google_sub = ?, google_email = ?, avatar_url = COALESCE(NULLIF(?, ''), avatar_url) WHERE id = ?",
                (g_sub, g_email, g_pic, user["id"]),
            )
            uid = user["id"]
        else:
            base_uname = "".join(c for c in g_email.split("@")[0] if c.isalnum() or c == "_")[:16] or "learner"
            uname = base_uname
            suffix = 1
            while conn.execute("SELECT 1 FROM users WHERE username = ?", (uname,)).fetchone():
                uname = f"{base_uname}{suffix}"
                suffix += 1
            cur = conn.execute(
                """
                INSERT INTO users (username, email, google_sub, google_email, avatar_url, full_name, xp, streak_days, last_active_date)
                VALUES (?, ?, ?, ?, ?, ?, 0, 1, ?)
                """,
                (uname, g_email, g_sub, g_email, g_pic, g_name, date.today().isoformat()),
            )
            uid = cur.lastrowid

    new_sid = create_session_token(uid)
    return new_sid, None


# ==============================================================================
# RPG PROGRESSION & ROADMAP HELPERS
# ==============================================================================
def record_activity_and_xp(user_id: int, xp_earned: int = 0):
    today = date.today()
    today_str = today.isoformat()
    yesterday_str = (today - timedelta(days=1)).isoformat()

    with get_conn() as conn:
        u = conn.execute("SELECT xp, streak_days, last_active_date FROM users WHERE id = ?", (user_id,)).fetchone()
        if not u:
            return
        last_str = u["last_active_date"] or ""
        streak = u["streak_days"] or 1
        if last_str == today_str:
            new_streak = streak
        elif last_str == yesterday_str:
            new_streak = streak + 1
        else:
            new_streak = 1

        new_xp = (u["xp"] or 0) + xp_earned
        conn.execute(
            "UPDATE users SET xp = ?, streak_days = ?, last_active_date = ? WHERE id = ?",
            (new_xp, new_streak, today_str, user_id),
        )


def get_rank_info(xp: int) -> tuple[str, int, str]:
    tiers = [
        (0, 300, "🌱 Novice Explorer", "Path Seeker"),
        (300, 800, "🧭 Path Seeker", "Domain Specialist"),
        (800, 1500, "⚡ Domain Specialist", "Systems Architect"),
        (1500, 2500, "🏛️ Systems Architect", "Grandmaster"),
        (2500, 999999, "👑 Grandmaster", "Max Rank"),
    ]
    for low, high, title, nxt in tiers:
        if low <= xp < high:
            return title, high, nxt
    return "👑 Grandmaster", 2500, "Max Rank"


def get_user_maps(user_id: int) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM study_maps WHERE user_id = ? ORDER BY is_active DESC, id DESC", (user_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def set_active_map(user_id: int, map_id: int):
    with get_conn() as conn:
        conn.execute("UPDATE study_maps SET is_active = 0 WHERE user_id = ?", (user_id,))
        conn.execute("UPDATE study_maps SET is_active = 1 WHERE id = ? AND user_id = ?", (map_id, user_id))


def delete_map_by_id(user_id: int, map_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM study_maps WHERE id = ? AND user_id = ?", (map_id, user_id))
        rem = conn.execute("SELECT id FROM study_maps WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
        if rem:
            conn.execute("UPDATE study_maps SET is_active = 1 WHERE id = ?", (rem["id"],))


def get_active_map_and_levels(user_id: int):
    with get_conn() as conn:
        smap = conn.execute(
            "SELECT * FROM study_maps WHERE user_id = ? AND is_active = 1 ORDER BY id DESC LIMIT 1", (user_id,)
        ).fetchone()
        if not smap:
            smap = conn.execute(
                "SELECT * FROM study_maps WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user_id,)
            ).fetchone()
        if not smap:
            return None, []
        levels = conn.execute(
            "SELECT * FROM levels WHERE map_id = ? ORDER BY level_number ASC", (smap["id"],)
        ).fetchall()
    return dict(smap), [dict(l) for l in levels]


def is_level_unlocked(levels: list[dict], level_number: int) -> bool:
    if level_number == 1:
        return True
    prev = next((l for l in levels if l["level_number"] == level_number - 1), None)
    return bool(prev and prev["is_completed"] == 1)


# ==============================================================================
# GROQ AI ENGINE (ULTRA-FAST LPU INFERENCE + LAZY-LOADED STAGE MODULES)
# ==============================================================================
class LevelOutline(BaseModel):
    level_number: int
    title: str
    short_description: str = Field(description="2 concise sentences previewing the topics covered in this stage.")


class RoadmapPlan(BaseModel):
    levels: List[LevelOutline] = Field(min_length=7, max_length=10)


class StudyNotesOnly(BaseModel):
    study_content: str = Field(
        description="Clear, well-structured Markdown study guide with headings, bullet points, practical examples, and a quick summary."
    )


class QuizItem(BaseModel):
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    correct_option: Literal["A", "B", "C", "D"]
    explanation: str


class FlashcardItem(BaseModel):
    front_text: str
    back_text: str


class AssessmentOnly(BaseModel):
    flashcards: List[FlashcardItem] = Field(min_length=8, max_length=10)
    questions: List[QuizItem] = Field(min_length=16, max_length=18)


@st.cache_resource(show_spinner=False)
def _build_cached_groq_client(api_key: str) -> OpenAI:
    return OpenAI(base_url="https://api.groq.com/openai/v1", api_key=api_key)


def get_groq_client() -> OpenAI:
    api_key = get_config("GROQ_API_KEY")
    if not api_key:
        raise ValueError("Missing GROQ_API_KEY. Enter it in the sidebar or set it in Streamlit Secrets / `.env`.")
    return _build_cached_groq_client(api_key)


def get_groq_model_list() -> list[str]:
    choice = st.session_state.get("selected_ai_model", "Auto (Groq Fastest)")
    default_order = [
        "openai/gpt-oss-20b",
        "openai/gpt-oss-120b",
        "qwen/qwen3.8-27b",
    ]
    if choice != "Auto (Groq Fastest)" and choice in default_order:
        return [choice] + [m for m in default_order if m != choice]
    return default_order


def call_groq_structured(prompt: str, schema_cls):
    client = get_groq_client()
    schema_json = schema_cls.model_json_schema()
    sys_msg = (
        "You are an expert curriculum designer. Respond ONLY with a valid JSON object matching this exact JSON Schema:\n"
        f"{schema_json}"
    )
    errors = []

    for model_name in get_groq_model_list():
        for attempt in range(2):
            try:
                kwargs = {
                    "model": model_name,
                    "messages": [
                        {"role": "system", "content": sys_msg},
                        {"role": "user", "content": prompt},
                    ],
                    "response_format": {"type": "json_object"},
                    "temperature": 0.3,
                }
                if "gpt-oss" in model_name:
                    kwargs["reasoning_effort"] = "low"

                resp = client.chat.completions.create(**kwargs)
                raw_json = resp.choices[0].message.content
                return schema_cls.model_validate_json(raw_json)
            except Exception as e:
                err_str = str(e)
                errors.append(f"{model_name} (try {attempt + 1}): {err_str[:140]}")
                if ("429" in err_str or "503" in err_str) and attempt == 0:
                    time.sleep(1.0)
                    continue
                break

    raise RuntimeError("Groq AI request failed:\n" + "\n".join(errors))


def generate_and_save_roadmap(user_id: int, full_name: str, age: int, goal: str, current_level: str, timeline: str):
    prompt = f"""
    Design a structured, adventure-game learning roadmap for:
    - Learner Name: {full_name}
    - Age: {age}
    - Target Goal / Exam / Skill: {goal}
    - Current Level: {current_level}
    - Target Timeline: {timeline}

    Create 8 to 10 progressive stages from foundational basics (Level 1) to final mastery (Final Level).
    Each stage must have an engaging title and a 2-sentence preview of the exact topics inside.
    """
    plan = call_groq_structured(prompt, RoadmapPlan)

    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET full_name = ?, age = ? WHERE id = ?",
            (full_name.strip(), int(age), user_id),
        )
        conn.execute("UPDATE study_maps SET is_active = 0 WHERE user_id = ?", (user_id,))
        cur = conn.execute(
            "INSERT INTO study_maps (user_id, goal, current_level, timeline, is_active) VALUES (?, ?, ?, ?, 1)",
            (user_id, goal.strip(), current_level, timeline.strip()),
        )
        map_id = cur.lastrowid
        for idx, lvl in enumerate(plan.levels, start=1):
            conn.execute(
                "INSERT INTO levels (map_id, level_number, title, short_description) VALUES (?, ?, ?, ?)",
                (map_id, idx, lvl.title, lvl.short_description),
            )
    record_activity_and_xp(user_id, xp_earned=50)


def ensure_stage_notes(level: dict, goal: str, current_level: str) -> str:
    """Fast Call 1: Generates only the study guide when opening an island (~1 second on Groq)."""
    if level["is_content_generated"] == 1 and level["study_content"]:
        return level["study_content"]

    prompt = (
        f"Write a thorough, easy-to-follow Markdown study guide for Island {level['level_number']}: '{level['title']}' "
        f"(Overall Goal: {goal}, Learner Level: {current_level}). Topics covered: {level['short_description']}. "
        "Include clear section headings, intuitive explanations, 1–2 concrete practical examples, and a quick-review summary."
    )
    res = call_groq_structured(prompt, StudyNotesOnly)
    with get_conn() as conn:
        conn.execute(
            "UPDATE levels SET study_content = ?, is_content_generated = 1 WHERE id = ?",
            (res.study_content, level["id"]),
        )
    return res.study_content


def ensure_stage_assessment(level: dict, goal: str, current_level: str):
    """Fast Call 2: Generates flashcards & 16–18 quiz questions when visiting Flashcards or Quiz tabs."""
    with get_conn() as conn:
        qs = conn.execute(
            "SELECT * FROM quiz_questions WHERE level_id = ? ORDER BY id ASC", (level["id"],)
        ).fetchall()
        cards = conn.execute(
            "SELECT * FROM flashcards WHERE level_id = ? ORDER BY id ASC", (level["id"],)
        ).fetchall()
    if len(qs) >= 15 and len(cards) >= 6:
        return [dict(c) for c in cards], [dict(q) for q in qs]

    prompt = (
        f"For Island {level['level_number']}: '{level['title']}' (Goal: {goal}, Level: {current_level}, "
        f"Topics: {level['short_description']}), generate:\n"
        "1. 8 active-recall flashcards (front_text prompt and concise back_text answer).\n"
        "2. 16 to 18 multiple-choice questions (option_a, option_b, option_c, option_d, correct_option 'A'/'B'/'C'/'D', and clear 1-sentence explanation)."
    )
    res = call_groq_structured(prompt, AssessmentOnly)

    with get_conn() as conn:
        conn.execute("DELETE FROM flashcards WHERE level_id = ?", (level["id"],))
        for card in res.flashcards:
            conn.execute(
                "INSERT INTO flashcards (level_id, front_text, back_text) VALUES (?, ?, ?)",
                (level["id"], card.front_text, card.back_text),
            )
        conn.execute("DELETE FROM quiz_questions WHERE level_id = ?", (level["id"],))
        for q in res.questions:
            conn.execute(
                """
                INSERT INTO quiz_questions
                (level_id, question_text, option_a, option_b, option_c, option_d, correct_option, explanation)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    level["id"],
                    q.question_text,
                    q.option_a,
                    q.option_b,
                    q.option_c,
                    q.option_d,
                    q.correct_option,
                    q.explanation,
                ),
            )
        qs = conn.execute(
            "SELECT * FROM quiz_questions WHERE level_id = ? ORDER BY id ASC", (level["id"],)
        ).fetchall()
        cards = conn.execute(
            "SELECT * FROM flashcards WHERE level_id = ? ORDER BY id ASC", (level["id"],)
        ).fetchall()

    return [dict(c) for c in cards], [dict(q) for q in qs]


def ask_ai_doubt_tutor(level: dict, goal: str, question: str) -> str:
    client = get_groq_client()
    prompt = (
        f"You are an encouraging, crystal-clear personal AI Tutor helping a student studying '{goal}'.\n"
        f"Current Stage: Island {level['level_number']} — {level['title']}\n"
        f"Context: {level['study_content'][:2500]}\n\n"
        f"Student's Question: {question}\n"
        "Give a clear, structured explanation with one concrete real-world example."
    )
    for model_name in get_groq_model_list():
        try:
            kwargs = {
                "model": model_name,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.4,
            }
            if "gpt-oss" in model_name:
                kwargs["reasoning_effort"] = "low"

            resp = client.chat.completions.create(**kwargs)
            return resp.choices[0].message.content
        except Exception:
            continue
    return "AI Tutor is momentarily busy. Please try again in a few seconds."


# ==============================================================================
# ISOMETRIC MULTI-BIOME ADVENTURE GAME MAP SVG
# ==============================================================================
def render_isometric_adventure_map_svg(levels: list[dict], selected_level_num: int, session_token: str) -> str:
    n = len(levels)
    width = 1100
    row_height = 155
    height = max(560, ((n + 1) // 2) * row_height + 170)

    coords = []
    for i in range(n):
        row = i // 2
        col = i % 2
        if row % 2 == 1:
            col = 1 - col
        x = 290 if col == 0 else 810
        y = 145 + row * row_height
        coords.append((x, y))

    svg = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" style="border-radius:18px; border:2px solid #93c5fd; box-shadow: 0 12px 32px rgba(14, 116, 144, 0.18);">',
        '<defs>',
        '<linearGradient id="skyBackdrop" x1="0" y1="0" x2="0" y2="1">',
        '<stop offset="0%" stop-color="#bae6fd" />',
        '<stop offset="45%" stop-color="#e0f2fe" />',
        '<stop offset="100%" stop-color="#7dd3fc" />',
        '</linearGradient>',
        '<linearGradient id="waterfallGrad" x1="0" y1="0" x2="0" y2="1">',
        '<stop offset="0%" stop-color="#38bdf8" stop-opacity="0.9" />',
        '<stop offset="100%" stop-color="#e0f2fe" stop-opacity="0.1" />',
        '</linearGradient>',
        '<filter id="islandShadow" x="-20%" y="-20%" width="140%" height="150%">',
        '<feDropShadow dx="0" dy="12" stdDeviation="8" flood-color="#0f172a" flood-opacity="0.22" />',
        '</filter>',
        '</defs>',
        f'<rect width="{width}" height="{height}" fill="url(#skyBackdrop)" />',
        '<circle cx="550" cy="72" r="36" fill="#fef9c3" opacity="0.95" />',
        '<circle cx="550" cy="72" r="52" fill="#fef08a" opacity="0.35" />',
        '<polygon points="0,320 95,110 210,320" fill="#94a3b8" opacity="0.32" />',
        '<polygon points="140,340 260,145 380,340" fill="#64748b" opacity="0.25" />',
        '<polygon points="740,330 870,120 1000,330" fill="#94a3b8" opacity="0.3" />',
        '<polygon points="900,350 1020,155 1120,350" fill="#64748b" opacity="0.24" />',
        '<path d="M 40 190 Q 260 150, 480 195 T 960 175" fill="none" stroke="#ffffff" stroke-width="16" stroke-linecap="round" opacity="0.45" />',
        '<path d="M 120 420 Q 420 380, 720 430 T 1060 400" fill="none" stroke="#ffffff" stroke-width="18" stroke-linecap="round" opacity="0.4" />',
        '<path d="M 120 115 Q 130 105, 140 115 Q 150 105, 160 115" fill="none" stroke="#ffffff" stroke-width="2.5" />',
        '<path d="M 940 135 Q 950 125, 960 135 Q 970 125, 980 135" fill="none" stroke="#ffffff" stroke-width="2.5" />',
    ]

    for i in range(n - 1):
        x1, y1 = coords[i]
        x2, y2 = coords[i + 1]
        mid_y = (y1 + y2) / 2
        next_unlocked = is_level_unlocked(levels, levels[i + 1]["level_number"])
        trail_outer = "#0284c7" if levels[i]["is_completed"] else "#94a3b8"
        trail_inner = "#fde047" if levels[i]["is_completed"] else ("#a855f7" if next_unlocked else "#cbd5e1")
        svg.extend([
            f'<path d="M {x1} {y1} C {x1} {mid_y}, {x2} {mid_y}, {x2} {y2}" fill="none" stroke="{trail_outer}" stroke-width="14" stroke-linecap="round" opacity="0.45" />',
            f'<path d="M {x1} {y1} C {x1} {mid_y}, {x2} {mid_y}, {x2} {y2}" fill="none" stroke="{trail_inner}" stroke-width="6" stroke-dasharray="10,10" stroke-linecap="round" />',
        ])

    biomes = [
        {"top": "#4ade80", "cliff": "#15803d", "accent": "#facc15", "tree": "#166534", "water": True},
        {"top": "#d8b4fe", "cliff": "#7e22ce", "accent": "#f472b6", "tree": "#db2777", "water": True},
        {"top": "#fcd34d", "cliff": "#b45309", "accent": "#fb7185", "tree": "#15803d", "water": False},
        {"top": "#2dd4bf", "cliff": "#0f766e", "accent": "#38bdf8", "tree": "#065f46", "water": True},
        {"top": "#64748b", "cliff": "#1e293b", "accent": "#f97316", "tree": "#334155", "water": False},
    ]

    for i, lvl in enumerate(levels):
        x, y = coords[i]
        biome = biomes[i % len(biomes)]
        unlocked = is_level_unlocked(levels, lvl["level_number"])
        completed = lvl["is_completed"] == 1
        is_selected = selected_level_num == lvl["level_number"]

        island_group = [
            '<g filter="url(#islandShadow)">',
            (
                f'<rect x="{x - 95}" y="{y + 12}" width="24" height="78" rx="6" fill="url(#waterfallGrad)" />'
                if biome["water"]
                else ""
            ),
            f'<polygon points="{x - 165},{y + 8} {x},{y + 68} {x + 165},{y + 8} {x + 125},{y + 52} {x},{y + 88} {x - 125},{y + 52}" fill="{biome["cliff"]}" />',
            f'<polygon points="{x},{y - 46} {x + 168},{y + 8} {x},{y + 58} {x - 168},{y + 8}" fill="{biome["top"]}" stroke="#ffffff" stroke-width="2" />',
            f'<rect x="{x - 115}" y="{y - 26}" width="28" height="22" rx="3" fill="#fef3c7" stroke="#92400e" stroke-width="1.5" />',
            f'<polygon points="{x - 122},{y - 26} {x - 101},{y - 42} {x - 80},{y - 26}" fill="{biome["accent"]}" />',
            f'<circle cx="{x + 108}" cy="{y - 12}" r="14" fill="{biome["tree"]}" />',
            f'<circle cx="{x + 122}" cy="{y - 6}" r="11" fill="{biome["tree"]}" opacity="0.9" />',
            '</g>',
        ]
        svg.extend(island_group)

        if completed:
            ped_fill = "#10b981"
            ped_stroke = "#064e3b"
            badge = "★"
            banner_bg = "#ecfdf5"
            banner_border = "#10b981"
            status_txt = f"CLEARED • {lvl['best_quiz_score']:.0f}%"
            status_col = "#047857"
        elif unlocked:
            ped_fill = "#7c3aed"
            ped_stroke = "#fef08a"
            badge = str(lvl["level_number"])
            banner_bg = "#ffffff"
            banner_border = "#7c3aed"
            status_txt = "CLICK TO PLAY STAGE"
            status_col = "#6d28d9"
        else:
            ped_fill = "#334155"
            ped_stroke = "#94a3b8"
            badge = "🔒"
            banner_bg = "#f8fafc"
            banner_border = "#94a3b8"
            status_txt = "LOCKED STAGE"
            status_col = "#475569"

        active_halo = (
            f'<ellipse cx="{x}" cy="{y + 4}" rx="38" ry="26" fill="none" stroke="#facc15" stroke-width="3.5" stroke-dasharray="6,4" />'
            if is_selected
            else ""
        )

        short_title = lvl["title"] if len(lvl["title"]) <= 32 else lvl["title"][:29] + "..."
        safe_title = short_title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        node_svg = [
            f'<g style="cursor: {"pointer" if unlocked else "not-allowed"};">',
            active_halo,
            f'<ellipse cx="{x}" cy="{y + 6}" rx="28" ry="18" fill="{ped_stroke}" />',
            f'<circle cx="{x}" cy="{y - 4}" r="22" fill="{ped_fill}" stroke="#ffffff" stroke-width="3" />',
            f'<text x="{x}" y="{y + 2}" text-anchor="middle" fill="#ffffff" font-size="15" font-weight="bold" font-family="sans-serif">{badge}</text>',
            f'<rect x="{x - 155}" y="{y + 26}" width="310" height="44" rx="10" fill="{banner_bg}" stroke="{banner_border}" stroke-width="2" />',
            f'<text x="{x}" y="{y + 44}" text-anchor="middle" fill="#0f172a" font-size="12" font-weight="800" font-family="sans-serif">L{lvl["level_number"]}: {safe_title}</text>',
            f'<text x="{x}" y="{y + 61}" text-anchor="middle" fill="{status_col}" font-size="10" font-weight="800" font-family="sans-serif">{status_txt}</text>',
            '</g>',
        ]

        if unlocked:
            href = f"?sid={session_token}&lvl={lvl['level_number']}"
            svg.append(f'<a href="{href}" target="_self" style="text-decoration:none;">')
            svg.extend(node_svg)
            svg.append('</a>')
        else:
            svg.extend(node_svg)

    svg.extend([
        f'<ellipse cx="140" cy="{height - 12}" rx="170" ry="34" fill="#ffffff" opacity="0.92" />',
        f'<ellipse cx="520" cy="{height - 6}" rx="210" ry="30" fill="#ffffff" opacity="0.88" />',
        f'<ellipse cx="940" cy="{height - 10}" rx="190" ry="36" fill="#ffffff" opacity="0.92" />',
        '</svg>',
    ])
    return clean_html("\n".join(svg))


# ==============================================================================
# AUTHENTICATION FLOW: SEPARATE LOG IN, SIGN UP (GMAIL), & GMAIL OTP RESET PAGES
# ==============================================================================
def render_auth_page():
    if "auth_screen" not in st.session_state:
        st.session_state["auth_screen"] = "login"

    st.markdown(
        clean_html(
            """
            <div class="studio-banner" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
                <div>
                    <span style="background:rgba(255,255,255,0.2); padding:4px 12px; border-radius:999px; font-size:0.78rem; font-weight:700;">
                        QUESTMAP STUDIO • GROQ AI EDITION
                    </span>
                    <h1 style="margin-top:8px; font-size:1.85rem;">Explore Floating Study Worlds & Master Any Skill</h1>
                    <p style="opacity:0.92; margin-top:4px;">Interactive isometric adventure maps, instant AI study notes, flashcards, boss quizzes & analytics.</p>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    col_left, col_center, col_right = st.columns([0.85, 1.4, 0.85])
    with col_center:
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)

        screen = st.session_state["auth_screen"]

        if screen == "login":
            st.markdown("## 🔐 Log In to QuestMap")
            st.caption("Use your existing **Username** or **Gmail address** to enter your study world.")

            google_url = build_google_auth_url(state_val="login")
            if google_url:
                st.markdown(
                    clean_html(
                        f"""
                        <a href="{google_url}" target="_self" class="google-oauth-btn">
                            <img src="https://www.gstatic.com/firebasejs/ui/2.0.0/images/auth/google.svg" width="20" height="20" />
                            <span>Log In with Google</span>
                        </a>
                        <div style="text-align:center; color:#94a3b8; font-size:0.82rem; margin: 14px 0;">— OR LOG IN WITH CREDENTIALS —</div>
                        """
                    ),
                    unsafe_allow_html=True,
                )

            with st.form("v3_login_form"):
                ident = st.text_input("Username or Gmail", placeholder="e.g. praneeth or yourname@gmail.com")
                pwd = st.text_input("Password", type="password", placeholder="Enter your password")
                submit_login = st.form_submit_button("Log In →", use_container_width=True)
                if submit_login:
                    user = authenticate_user(ident, pwd)
                    if user:
                        sid = create_session_token(user["id"])
                        st.query_params["sid"] = sid
                        st.session_state["nav_page"] = "Learning Map"
                        st.rerun()
                    else:
                        st.error("Invalid Username/Gmail or password.")

            st.markdown("---")
            b1, b2 = st.columns(2)
            if b1.button("✨ Sign Up (Create Account)", use_container_width=True):
                st.session_state["auth_screen"] = "signup"
                st.rerun()
            if b2.button("🔑 Forgot Password (Gmail OTP)", use_container_width=True):
                st.session_state["auth_screen"] = "reset"
                st.rerun()

        elif screen == "signup":
            if st.button("← Back to Log In"):
                st.session_state["auth_screen"] = "login"
                st.rerun()

            st.markdown("## ✨ Create Your QuestMap Account")
            st.caption("Sign up with your **Gmail address** and a strong password.")

            google_url = build_google_auth_url(state_val="login")
            if google_url:
                st.markdown(
                    clean_html(
                        f"""
                        <a href="{google_url}" target="_self" class="google-oauth-btn">
                            <img src="https://www.gstatic.com/firebasejs/ui/2.0.0/images/auth/google.svg" width="20" height="20" />
                            <span>Sign Up Instantly with Google</span>
                        </a>
                        <div style="text-align:center; color:#94a3b8; font-size:0.82rem; margin: 14px 0;">— OR CREATE ACCOUNT WITH GMAIL —</div>
                        """
                    ),
                    unsafe_allow_html=True,
                )

            with st.form("v3_signup_form"):
                c1, c2 = st.columns([2, 1])
                s_name = c1.text_input("Full Name", placeholder="e.g. Mariyala Praneeth")
                s_age = c2.number_input("Age", min_value=8, max_value=100, value=19)
                s_user = st.text_input("Choose a Username", placeholder="e.g. praneeth_sec (letters, numbers, _)")
                s_gmail = st.text_input("Gmail Address", placeholder="yourname@gmail.com")
                s_pass = st.text_input(
                    "Create Password",
                    type="password",
                    help="Minimum 12 characters, at least 1 uppercase letter (A-Z), and at least 1 special character (!@#$...).",
                )
                s_pass2 = st.text_input("Confirm Password", type="password")

                st.info(
                    "**Password Requirements:**\n"
                    "- At least **12 characters** long\n"
                    "- At least **1 uppercase letter** (`A–Z`)\n"
                    "- At least **1 special character** (`! @ # $ % ^ & *`)"
                )

                submit_reg = st.form_submit_button("Create Account with Gmail →", use_container_width=True)
                if submit_reg:
                    if not s_name.strip():
                        st.error("Please enter your full name.")
                    elif s_pass != s_pass2:
                        st.error("Passwords do not match.")
                    else:
                        ok, msg = register_user_with_gmail(s_user, s_gmail, s_name, s_age, s_pass)
                        if ok:
                            st.success(msg)
                            st.session_state["auth_screen"] = "login"
                            time.sleep(1.2)
                            st.rerun()
                        else:
                            st.error(msg)

        elif screen == "reset":
            if st.button("← Back to Log In"):
                st.session_state["auth_screen"] = "login"
                st.rerun()

            st.markdown("## 📧 Reset Password via Gmail OTP")
            st.caption("We will send a **6-digit verification code** to your registered Gmail address.")

            with st.form("send_otp_form"):
                otp_gmail = st.text_input(
                    "Registered Gmail Address",
                    value=st.session_state.get("otp_target_gmail", ""),
                    placeholder="yourname@gmail.com",
                )
                send_btn = st.form_submit_button("📨 Send 6-Digit OTP to Gmail", use_container_width=True)
                if send_btn:
                    if not is_valid_gmail(otp_gmail):
                        st.error("Enter a valid @gmail.com address.")
                    else:
                        ok, msg = send_gmail_otp(otp_gmail)
                        if ok:
                            st.session_state["otp_target_gmail"] = otp_gmail.strip().lower()
                            st.success(msg)
                        else:
                            st.error(msg)

            st.markdown("---")
            with st.form("verify_otp_form"):
                v_gmail = st.text_input(
                    "Gmail Address",
                    value=st.session_state.get("otp_target_gmail", ""),
                    placeholder="yourname@gmail.com",
                )
                v_otp = st.text_input("Enter 6-Digit OTP from Gmail", max_chars=6, placeholder="e.g. 482910")
                v_new_pwd = st.text_input(
                    "New Password (min 12 chars, 1 uppercase, 1 special char)",
                    type="password",
                )
                v_confirm_pwd = st.text_input("Confirm New Password", type="password")
                verify_btn = st.form_submit_button("✅ Verify OTP & Update Password", use_container_width=True)

                if verify_btn:
                    if v_new_pwd != v_confirm_pwd:
                        st.error("Passwords do not match.")
                    else:
                        ok, msg = verify_otp_and_reset_password(v_gmail, v_otp, v_new_pwd)
                        if ok:
                            st.success(msg)
                            st.session_state["auth_screen"] = "login"
                            time.sleep(1.2)
                            st.rerun()
                        else:
                            st.error(msg)

        st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# ORGANIZED SIDEBAR
# ==============================================================================
def render_organized_sidebar(user: dict, user_maps: list[dict], active_map: dict | None, session_token: str):
    rank_title, _, _ = get_rank_info(user["xp"] or 0)

    with st.sidebar:
        avatar_html = (
            f'<img src="{user["avatar_url"]}" style="width:42px; height:42px; border-radius:50%; object-fit:cover; border:2px solid #6366f1;" />'
            if user.get("avatar_url")
            else f'<div style="width:42px; height:42px; border-radius:50%; background:#4f46e5; color:#fff; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:1.1rem;">{(user["full_name"] or user["username"])[0].upper()}</div>'
        )
        st.markdown(
            clean_html(
                f"""
                <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:12px; padding:12px; margin-bottom:14px;">
                    <div style="display:flex; align-items:center; gap:10px;">
                        {avatar_html}
                        <div>
                            <div style="font-weight:700; font-size:0.95rem; color:#0f172a;">{user['full_name'] or user['username']}</div>
                            <div style="font-size:0.78rem; color:#4f46e5; font-weight:700;">{rank_title}</div>
                        </div>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-top:10px; font-size:0.8rem; color:#475569; border-top:1px solid #e2e8f0; padding-top:8px;">
                        <span>⚡ <b>{user['xp'] or 0}</b> XP</span>
                        <span>🔥 <b>{user['streak_days'] or 1}d</b> Streak</span>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        st.markdown("##### 🧭 WORKSPACE")
        if st.button("🗺️  Adventure Map", use_container_width=True):
            st.session_state["nav_page"] = "Learning Map"
            st.session_state["creating_new_map"] = False
            st.rerun()

        if st.button("📊  Analytics & Progress", use_container_width=True):
            st.session_state["nav_page"] = "Analytics"
            st.rerun()

        if st.button("👤  Account & Security", use_container_width=True):
            st.session_state["nav_page"] = "Account"
            st.rerun()

        st.markdown("---")
        st.markdown("##### 🗂️ STUDY ROADMAPS")
        if user_maps:
            map_options = {m["id"]: f"{m['goal'][:28]} ({m['current_level']})" for m in user_maps}
            current_id = active_map["id"] if active_map else user_maps[0]["id"]
            selected_map_id = st.selectbox(
                "Active Roadmap",
                options=list(map_options.keys()),
                format_func=lambda mid: map_options[mid],
                index=list(map_options.keys()).index(current_id),
                label_visibility="collapsed",
            )
            if active_map and selected_map_id != active_map["id"]:
                set_active_map(user["id"], selected_map_id)
                st.session_state["selected_level"] = 1
                st.session_state["creating_new_map"] = False
                st.rerun()

            c_new, c_del = st.columns(2)
            if c_new.button("➕ New Plan", use_container_width=True):
                st.session_state["creating_new_map"] = True
                st.session_state["nav_page"] = "Learning Map"
                st.rerun()

            if c_del.button("🗑️ Delete", use_container_width=True):
                st.session_state["confirm_del_map"] = True

            if st.session_state.get("confirm_del_map") and active_map:
                st.warning(f"Delete '{active_map['goal']}'?")
                y_col, n_col = st.columns(2)
                if y_col.button("Confirm", use_container_width=True):
                    delete_map_by_id(user["id"], active_map["id"])
                    st.session_state["confirm_del_map"] = False
                    st.session_state["selected_level"] = 1
                    st.rerun()
                if n_col.button("Cancel", use_container_width=True):
                    st.session_state["confirm_del_map"] = False
                    st.rerun()
        else:
            st.caption("No study roadmaps yet.")

        st.markdown("---")
        st.markdown("##### ⚡ GROQ AI ENGINE")
        st.selectbox(
            "Model",
            options=[
                "Auto (Groq Fastest)",
                "openai/gpt-oss-20b",
                "openai/gpt-oss-120b",
                "qwen/qwen3.8-27b",
            ],
            key="selected_ai_model",
        )
        if not get_config("GROQ_API_KEY"):
            key_in = st.text_input("Groq API Key", type="password", placeholder="Paste gsk_... key")
            if key_in:
                st.session_state["GROQ_API_KEY"] = key_in
                st.rerun()
        else:
            st.caption("🟢 Groq LPU Connected")

        if st.button("🚪  Log Out", use_container_width=True):
            delete_session_token(session_token)
            st.query_params.clear()
            st.session_state.clear()
            st.rerun()


# ==============================================================================
# ONBOARDING: CREATE A NEW ADVENTURE ROADMAP
# ==============================================================================
def render_create_map_view(user: dict, has_existing_maps: bool):
    st.markdown(
        clean_html(
            """
            <div class="studio-banner">
                <h2>✨ Create a New Adventure Study World</h2>
                <p style="margin-top:6px;">Enter your learning goal and Groq AI will generate floating islands, study guides, flashcards, and boss quizzes in seconds.</p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    if has_existing_maps:
        if st.button("← Back to Active Map"):
            st.session_state["creating_new_map"] = False
            st.rerun()

    col_l, col_m, col_r = st.columns([0.5, 2.2, 0.5])
    with col_m:
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        with st.form("v3_create_map_form"):
            c1, c2 = st.columns([2, 1])
            full_name = c1.text_input("Your Name", value=user["full_name"] or "")
            age = c2.number_input("Age", min_value=8, max_value=100, value=user["age"] or 19)

            goal = st.text_input(
                "What plan, certification, or skill are you preparing for?",
                placeholder="e.g. Cisco CCNA 200-301, Python Full-Stack Development, Cyber Security...",
            )

            c3, c4 = st.columns(2)
            current_level = c3.selectbox("Current Skill Level", ["Beginner", "Intermediate", "Advanced"])
            timeline = c4.text_input("Target Timeline", placeholder="e.g. 6 Weeks, 2 Months, 45 Days")

            submitted = st.form_submit_button("🚀 Generate Isometric Adventure Map (+50 XP)", use_container_width=True)
            if submitted:
                if not full_name.strip() or not goal.strip() or not timeline.strip():
                    st.error("Please fill in your Name, Study Plan/Goal, and Target Timeline.")
                else:
                    with st.spinner("⚡ Groq AI is generating your floating island curriculum map..."):
                        try:
                            generate_and_save_roadmap(user["id"], full_name, age, goal, current_level, timeline)
                            st.session_state["creating_new_map"] = False
                            st.session_state["selected_level"] = 1
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to generate roadmap: {e}")
        st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# MAIN ADVENTURE MAP & 4-TAB STAGE ARENA (LAZY-LOADED FOR INSTANT SPEED)
# ==============================================================================
def render_learning_map_view(user: dict, study_map: dict, levels: list[dict], session_token: str):
    completed_count = sum(1 for l in levels if l["is_completed"] == 1)
    total_count = len(levels)
    pct = int((completed_count / total_count) * 100) if total_count else 0

    st.markdown(
        clean_html(
            f"""
            <div class="studio-banner">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
                    <div>
                        <span style="background:rgba(255,255,255,0.2); padding:3px 10px; border-radius:999px; font-size:0.75rem; font-weight:700;">
                            ACTIVE WORLD • {study_map['current_level'].upper()}
                        </span>
                        <h2 style="margin-top:6px;">{study_map['goal']}</h2>
                        <p style="font-size:0.9rem; opacity:0.9; margin-top:4px;">Timeline: {study_map['timeline']} • Islands Cleared: {completed_count}/{total_count} ({pct}%)</p>
                    </div>
                    <div style="background:rgba(255,255,255,0.16); padding:12px 18px; border-radius:12px; text-align:right;">
                        <div style="font-size:0.78rem; opacity:0.85;">PLAYER XP</div>
                        <div style="font-size:1.35rem; font-weight:800;">⚡ {user['xp'] or 0} XP</div>
                    </div>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    qp_lvl = st.query_params.get("lvl")
    if qp_lvl and str(qp_lvl).isdigit():
        clicked_num = int(qp_lvl)
        if 1 <= clicked_num <= total_count and is_level_unlocked(levels, clicked_num):
            st.session_state["selected_level"] = clicked_num

    if st.session_state.get("selected_level") is None:
        first_open = next((l["level_number"] for l in levels if l["is_completed"] == 0), 1)
        st.session_state["selected_level"] = first_open

    selected_num = st.session_state["selected_level"]
    if not is_level_unlocked(levels, selected_num):
        selected_num = 1
        st.session_state["selected_level"] = 1

    # 1. Isometric Floating-Island Adventure Map
    st.markdown(render_isometric_adventure_map_svg(levels, selected_num, session_token), unsafe_allow_html=True)

    # 2. All Stages Preview Drawer
    with st.expander("📋 View All Island Stages & Topic Previews", expanded=False):
        cols = st.columns(2)
        for idx, lvl in enumerate(levels):
            unlocked = is_level_unlocked(levels, lvl["level_number"])
            completed = lvl["is_completed"] == 1
            cls = "stage-card-completed" if completed else ("stage-card" if unlocked else "stage-card-locked")
            badge = (
                '<span class="badge-pill badge-green">CLEARED</span>'
                if completed
                else ('<span class="badge-pill badge-indigo">UNLOCKED</span>' if unlocked else '<span class="badge-pill badge-slate">LOCKED</span>')
            )
            with cols[idx % 2]:
                st.markdown(
                    clean_html(
                        f"""
                        <div class="{cls}">
                            <div style="display:flex; justify-content:space-between; align-items:center;">
                                <strong>Island {lvl['level_number']}: {lvl['title']}</strong>
                                {badge}
                            </div>
                            <p style="margin:6px 0 0 0; font-size:0.86rem; color:#475569;">{lvl['short_description']}</p>
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )
                if unlocked:
                    if st.button(f"Enter Island {lvl['level_number']}", key=f"open_stg_{lvl['id']}", use_container_width=True):
                        st.session_state["selected_level"] = lvl["level_number"]
                        st.rerun()

    # 3. Active Stage Workspace
    active_lvl = next((l for l in levels if l["level_number"] == selected_num), levels[0])
    st.markdown("---")
    st.markdown(f"### 🏝️ Island {active_lvl['level_number']} Arena: {active_lvl['title']}")

    with st.spinner("⚡ Loading Study Guide..."):
        try:
            study_notes = ensure_stage_notes(active_lvl, study_map["goal"], study_map["current_level"])
            active_lvl["study_content"] = study_notes
        except Exception as e:
            st.error(f"Study Guide Error: {e}")
            return

    tab_notes, tab_cards, tab_quiz, tab_tutor = st.tabs(
        [
            "📖 Study Guide & Export",
            "🃏 Flashcards",
            "📝 Boss Quiz (16–18 Qs)",
            "🤖 AI Doubt-Solver Tutor",
        ]
    )

    with tab_notes:
        dl_col1, dl_col2 = st.columns([3, 1])
        dl_col1.caption("Study the briefing below or download it as a Markdown file for offline review.")
        export_md = f"# Island {active_lvl['level_number']}: {active_lvl['title']}\n\n{study_notes}"
        dl_col2.download_button(
            label="⬇️ Download Notes (.md)",
            data=export_md,
            file_name=f"Island_{active_lvl['level_number']}_{active_lvl['title'][:20].replace(' ', '_')}.md",
            mime="text/markdown",
            use_container_width=True,
        )
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        st.markdown(study_notes)
        st.markdown("</div>", unsafe_allow_html=True)

    with tab_cards:
        with st.spinner("⚡ Loading Flashcards..."):
            try:
                flashcards, questions = ensure_stage_assessment(
                    active_lvl, study_map["goal"], study_map["current_level"]
                )
            except Exception as e:
                st.error(f"Flashcard Error: {e}")
                flashcards, questions = [], []

        if flashcards:
            idx_key = f"fc_idx_{active_lvl['id']}"
            flip_key = f"fc_flip_{active_lvl['id']}"
            if idx_key not in st.session_state:
                st.session_state[idx_key] = 0
            if flip_key not in st.session_state:
                st.session_state[flip_key] = False

            cur_idx = st.session_state[idx_key] % len(flashcards)
            card = flashcards[cur_idx]
            is_flipped = st.session_state[flip_key]

            side_label = "ANSWER / EXPLANATION" if is_flipped else "CONCEPT / PROMPT"
            card_text = card["back_text"] if is_flipped else card["front_text"]

            st.markdown(
                clean_html(
                    f"""
                    <div class="flashcard-box">
                        <span class="badge-pill badge-indigo" style="margin-bottom:14px;">CARD {cur_idx + 1} OF {len(flashcards)} • {side_label}</span>
                        <div style="font-size:1.25rem; font-weight:700; color:#1e1b4b; max-width:680px; line-height:1.5;">
                            {card_text}
                        </div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

            b1, b2, b3 = st.columns([1, 1.4, 1])
            if b1.button("⬅️ Previous", key=f"prev_fc_{active_lvl['id']}", use_container_width=True):
                st.session_state[idx_key] = (cur_idx - 1) % len(flashcards)
                st.session_state[flip_key] = False
                st.rerun()
            if b2.button("🔄 Flip Card", key=f"flip_fc_{active_lvl['id']}", use_container_width=True):
                st.session_state[flip_key] = not is_flipped
                st.rerun()
            if b3.button("Next ➡️", key=f"next_fc_{active_lvl['id']}", use_container_width=True):
                st.session_state[idx_key] = (cur_idx + 1) % len(flashcards)
                st.session_state[flip_key] = False
                st.rerun()

    with tab_quiz:
        with st.spinner("⚡ Preparing Boss Quiz..."):
            try:
                _, questions = ensure_stage_assessment(
                    active_lvl, study_map["goal"], study_map["current_level"]
                )
            except Exception as e:
                st.error(f"Quiz Error: {e}")
                questions = []

        if questions:
            missed_qs = [q for q in questions if q["last_missed"] == 1]

            m_col1, m_col2, m_col3 = st.columns([1.4, 1.2, 1])
            quiz_mode = m_col1.radio(
                "Quiz Mode",
                options=["Full Stage Quiz", f"Retry Wrong Answers Only ({len(missed_qs)})"],
                horizontal=True,
                key=f"qmode_{active_lvl['id']}",
            )
            use_timer = m_col2.checkbox("⏱️ Enable 15-Min Exam Timer", key=f"timer_chk_{active_lvl['id']}")
            m_col3.markdown(
                f"<div style='padding-top:8px; text-align:right;'><span class='badge-pill badge-indigo'>Best: {active_lvl['best_quiz_score']:.0f}% (Need 70%)</span></div>",
                unsafe_allow_html=True,
            )

            active_questions = missed_qs if (quiz_mode.startswith("Retry") and len(missed_qs) > 0) else questions
            if quiz_mode.startswith("Retry") and len(missed_qs) == 0:
                st.info("No missed questions from your last attempt! Running the Full Stage Quiz.")

            timer_start_key = f"q_start_{active_lvl['id']}"
            if timer_start_key not in st.session_state:
                st.session_state[timer_start_key] = time.time()

            if use_timer:
                elapsed = int(time.time() - st.session_state[timer_start_key])
                remaining = max(0, 15 * 60 - elapsed)
                mins, secs = divmod(remaining, 60)
                st.warning(f"⏱️ Exam Timer Active — Remaining: **{mins:02d}:{secs:02d}**")

            with st.form(key=f"v3_quiz_form_{active_lvl['id']}"):
                user_answers = {}
                for idx, q in enumerate(active_questions, start=1):
                    st.markdown(f"**Q{idx}. {q['question_text']}**")
                    opts = {
                        "A": f"A) {q['option_a']}",
                        "B": f"B) {q['option_b']}",
                        "C": f"C) {q['option_c']}",
                        "D": f"D) {q['option_d']}",
                    }
                    user_answers[q["id"]] = st.radio(
                        f"Q{idx}",
                        options=list(opts.keys()),
                        format_func=lambda k, m=opts: m[k],
                        index=None,
                        key=f"v3_ans_{active_lvl['id']}_{q['id']}",
                        label_visibility="collapsed",
                    )
                    st.markdown("<hr style='border-color:#e2e8f0; margin:10px 0;'>", unsafe_allow_html=True)

                submitted_quiz = st.form_submit_button("✅ Submit Assessment & Earn XP", use_container_width=True)

            if submitted_quiz:
                unanswered = sum(1 for v in user_answers.values() if v is None)
                if unanswered > 0:
                    st.warning(f"Please answer all {len(active_questions)} questions ({unanswered} left).")
                else:
                    duration_sec = int(time.time() - st.session_state.get(timer_start_key, time.time()))
                    st.session_state[timer_start_key] = time.time()

                    correct_hits = 0
                    review_rows = []
                    with get_conn() as conn:
                        for idx, q in enumerate(active_questions, start=1):
                            picked = user_answers[q["id"]]
                            is_ok = picked == q["correct_option"]
                            if is_ok:
                                correct_hits += 1
                            conn.execute(
                                "UPDATE quiz_questions SET last_missed = ? WHERE id = ?",
                                (0 if is_ok else 1, q["id"]),
                            )
                            review_rows.append((idx, q, picked, is_ok))

                        score_pct = round((correct_hits / len(active_questions)) * 100.0, 1)
                        new_best = (
                            max(active_lvl["best_quiz_score"], score_pct)
                            if len(active_questions) >= 15
                            else active_lvl["best_quiz_score"]
                        )
                        passed = 1 if new_best >= 70.0 else 0

                        conn.execute(
                            "UPDATE levels SET best_quiz_score = ?, quiz_passed = ? WHERE id = ?",
                            (new_best, passed, active_lvl["id"]),
                        )
                        conn.execute(
                            """
                            INSERT INTO quiz_attempts
                            (user_id, map_id, level_id, level_number, level_title, mode, score_pct, correct_count, total_count, duration_sec)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                user["id"],
                                study_map["id"],
                                active_lvl["id"],
                                active_lvl["level_number"],
                                active_lvl["title"],
                                "Retry Wrong" if quiz_mode.startswith("Retry") else "Full Quiz",
                                score_pct,
                                correct_hits,
                                len(active_questions),
                                duration_sec,
                            ),
                        )

                    xp_gain = correct_hits * 10
                    record_activity_and_xp(user["id"], xp_earned=xp_gain)

                    st.session_state[f"v3_last_res_{active_lvl['id']}"] = {
                        "score": score_pct,
                        "correct": correct_hits,
                        "total": len(active_questions),
                        "xp": xp_gain,
                        "rows": review_rows,
                    }
                    st.rerun()

            last_res = st.session_state.get(f"v3_last_res_{active_lvl['id']}")
            if last_res:
                if last_res["score"] >= 70.0:
                    st.success(
                        f"🎉 Passed! Score: **{last_res['score']}%** ({last_res['correct']}/{last_res['total']}) • Earned **+{last_res['xp']} XP**!"
                    )
                else:
                    st.error(
                        f"Score: **{last_res['score']}%** ({last_res['correct']}/{last_res['total']}) • Earned **+{last_res['xp']} XP**. Score **70%+** on the Full Stage Quiz to unlock completion."
                    )

                with st.expander("🔍 Detailed Answer Explanations", expanded=False):
                    for idx, q, picked, is_ok in last_res["rows"]:
                        icon = "✅" if is_ok else "❌"
                        st.markdown(f"{icon} **Q{idx}:** Picked `{picked}` | Answer `{q['correct_option']}` — *{q['explanation']}*")

    with tab_tutor:
        st.caption(f"Ask any doubt about **Island {active_lvl['level_number']}: {active_lvl['title']}**.")
        with get_conn() as conn:
            history = conn.execute(
                "SELECT role, content FROM tutor_messages WHERE level_id = ? ORDER BY id ASC", (active_lvl["id"],)
            ).fetchall()

        for msg in history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        with st.form(key=f"tutor_form_{active_lvl['id']}", clear_on_submit=True):
            doubt_q = st.text_input("Ask your AI Tutor...", placeholder="e.g. Explain this concept with a simple real-world example")
            send_doubt = st.form_submit_button("Ask Tutor (+15 XP)", use_container_width=True)
            if send_doubt and doubt_q.strip():
                with get_conn() as conn:
                    conn.execute(
                        "INSERT INTO tutor_messages (level_id, role, content) VALUES (?, 'user', ?)",
                        (active_lvl["id"], doubt_q.strip()),
                    )
                with st.spinner("⚡ AI Tutor is writing an explanation..."):
                    reply = ask_ai_doubt_tutor(active_lvl, study_map["goal"], doubt_q.strip())
                with get_conn() as conn:
                    conn.execute(
                        "INSERT INTO tutor_messages (level_id, role, content) VALUES (?, 'assistant', ?)",
                        (active_lvl["id"], reply),
                    )
                record_activity_and_xp(user["id"], xp_earned=15)
                st.rerun()

    # 4. Stage Completion Gate (Locked until >= 70%)
    st.markdown("---")
    st.markdown("#### 🏁 Island Completion Gate")
    can_complete = active_lvl["quiz_passed"] == 1 or active_lvl["best_quiz_score"] >= 70.0
    if not can_complete:
        st.checkbox(
            f"🔒 Mark Island {active_lvl['level_number']} Completed (Locked — Pass Full Quiz with 70%+ first | Best: {active_lvl['best_quiz_score']:.0f}%)",
            value=False,
            disabled=True,
            key=f"gate_lock_{active_lvl['id']}",
        )
    else:
        checked = st.checkbox(
            f"✅ Mark Island {active_lvl['level_number']} as Completed (+150 XP & Unlocks Island {active_lvl['level_number'] + 1})",
            value=bool(active_lvl["is_completed"]),
            key=f"gate_open_{active_lvl['id']}",
        )
        if checked != bool(active_lvl["is_completed"]):
            with get_conn() as conn:
                conn.execute(
                    "UPDATE levels SET is_completed = ? WHERE id = ?",
                    (1 if checked else 0, active_lvl["id"]),
                )
            if checked:
                record_activity_and_xp(user["id"], xp_earned=150)
                if active_lvl["level_number"] < len(levels):
                    st.session_state["selected_level"] = active_lvl["level_number"] + 1
            st.rerun()


# ==============================================================================
# PLOTLY ANALYTICS PAGE
# ==============================================================================
def render_analytics_view(user: dict, study_map: dict | None, levels: list[dict]):
    st.markdown(
        clean_html(
            """
            <div class="studio-banner">
                <h2>📊 Performance Analytics & Mastery Insights</h2>
                <p style="margin-top:4px;">Track quiz attempt progression, island mastery, XP rank, and weak topics needing revision.</p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    if not study_map or not levels:
        st.info("Create a study roadmap first to unlock performance analytics.")
        return

    with get_conn() as conn:
        attempts = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM quiz_attempts WHERE map_id = ? ORDER BY id ASC", (study_map["id"],)
            ).fetchall()
        ]

    total_lvls = len(levels)
    done_lvls = sum(1 for l in levels if l["is_completed"] == 1)
    rank_title, _, _ = get_rank_info(user["xp"] or 0)
    avg_score = sum(a["score_pct"] for a in attempts) / len(attempts) if attempts else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Islands Cleared", f"{done_lvls} / {total_lvls}")
    k2.metric("Total Quiz Attempts", f"{len(attempts)}")
    k3.metric("Avg Attempt Score", f"{avg_score:.1f}%")
    k4.metric("Current Rank", rank_title.split(" ", 1)[1])

    st.markdown("<br>", unsafe_allow_html=True)

    fig1 = make_subplots(
        rows=1,
        cols=2,
        column_widths=[0.68, 0.32],
        subplot_titles=("Best Score (%) by Island", "Quiz Attempt Outcomes"),
        specs=[[{"type": "xy"}, {"type": "domain"}]],
    )

    stage_names = [f"L{l['level_number']}: {l['title'][:16]}" for l in levels]
    best_scores = [l["best_quiz_score"] for l in levels]
    colors = [
        "#10b981" if l["is_completed"] == 1 else ("#6366f1" if l["best_quiz_score"] >= 70 else "#94a3b8")
        for l in levels
    ]

    fig1.add_trace(
        go.Bar(
            x=stage_names,
            y=best_scores,
            marker_color=colors,
            text=[f"{s:.0f}%" for s in best_scores],
            textposition="outside",
            name="Best Score",
        ),
        row=1,
        col=1,
    )
    fig1.add_hline(y=70, line_dash="dash", line_color="#f59e0b", annotation_text="70% Pass Threshold", row=1, col=1)

    passed_attempts = sum(1 for a in attempts if a["score_pct"] >= 70.0)
    failed_attempts = max(0, len(attempts) - passed_attempts)
    if attempts:
        fig1.add_trace(
            go.Pie(
                labels=["Passed (≥70%)", "Below 70%"],
                values=[passed_attempts, failed_attempts],
                hole=0.6,
                marker=dict(colors=["#10b981", "#f43f5e"]),
            ),
            row=1,
            col=2,
        )
    else:
        fig1.add_trace(
            go.Pie(labels=["No Attempts Yet"], values=[1], hole=0.6, marker=dict(colors=["#cbd5e1"])),
            row=1,
            col=2,
        )

    fig1.update_layout(
        paper_bgcolor="#ffffff",
        plot_bgcolor="#f8fafc",
        font=dict(color="#1e293b"),
        height=400,
        margin=dict(t=55, b=40, l=40, r=20),
        yaxis=dict(range=[0, 115], gridcolor="#e2e8f0"),
        showlegend=False,
    )
    st.plotly_chart(fig1, use_container_width=True)

    if attempts:
        fig2 = go.Figure()
        fig2.add_trace(
            go.Scatter(
                x=[f"#{i+1} (L{a['level_number']})" for i, a in enumerate(attempts)],
                y=[a["score_pct"] for a in attempts],
                mode="lines+markers",
                line=dict(color="#4f46e5", width=3),
                marker=dict(size=10, color="#0ea5e9"),
                text=[f"{a['level_title']} ({a['mode']})" for a in attempts],
                name="Attempt Score (%)",
            )
        )
        fig2.add_hline(y=70, line_dash="dot", line_color="#10b981", annotation_text="70% Mastery Goal")
        fig2.update_layout(
            title="Score Progression Across All Quiz Attempts",
            paper_bgcolor="#ffffff",
            plot_bgcolor="#f8fafc",
            font=dict(color="#1e293b"),
            height=340,
            yaxis=dict(range=[0, 108], title="Score (%)", gridcolor="#e2e8f0"),
            xaxis=dict(title="Chronological Attempt"),
        )
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<div class="studio-card">', unsafe_allow_html=True)
    st.subheader("🎯 Weak-Topic Focus Radar")
    weak_levels = [l for l in levels if l["best_quiz_score"] > 0 and l["best_quiz_score"] < 75.0]
    if weak_levels:
        st.caption("These attempted islands scored under 75%—revisit their flashcards or use 'Retry Wrong Answers Only':")
        for wl in weak_levels:
            st.markdown(f"- **Island {wl['level_number']}: {wl['title']}** — Best Score: `{wl['best_quiz_score']:.1f}%`")
    else:
        st.success("No weak stages detected yet! Keep conquering unlocked islands.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# ACCOUNT & SECURITY PAGE
# ==============================================================================
def render_account_view(user: dict, user_maps: list[dict], session_token: str):
    st.markdown(
        clean_html(
            """
            <div class="studio-banner">
                <h2>👤 Account, Gmail & Security Settings</h2>
                <p style="margin-top:4px;">Manage your profile, linked Gmail account, and session security.</p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([1.2, 1], gap="large")

    with c1:
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        st.subheader("Learner Profile")
        with st.form("update_profile_form"):
            new_name = st.text_input("Full Name", value=user["full_name"] or "")
            new_age = st.number_input("Age", min_value=8, max_value=100, value=user["age"] or 19)
            st.text_input("Registered Gmail", value=user["email"] or "", disabled=True)
            if st.form_submit_button("Save Profile Changes", use_container_width=True):
                with get_conn() as conn:
                    conn.execute(
                        "UPDATE users SET full_name = ?, age = ? WHERE id = ?",
                        (new_name.strip(), int(new_age), user["id"]),
                    )
                st.success("Profile updated!")
                st.rerun()

        st.markdown(f"**Username:** `{user['username']}` • **Total Maps:** `{len(user_maps)}` • **Joined:** `{user['created_at']}`")
        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        st.subheader("🔗 Google Account Linking")
        if user.get("google_email"):
            st.success(f"Connected to Google: **{user['google_email']}**")
            if user.get("password_hash"):
                if st.button("Unlink Google Account", use_container_width=True):
                    with get_conn() as conn:
                        conn.execute(
                            "UPDATE users SET google_sub = NULL, google_email = NULL WHERE id = ?", (user["id"],)
                        )
                    st.rerun()
        else:
            st.info("Link your Google account for one-click sign-in across devices.")
            link_url = build_google_auth_url(state_val=f"link:{session_token}")
            if link_url:
                st.markdown(
                    clean_html(
                        f"""
                        <a href="{link_url}" target="_self" class="google-oauth-btn">
                            <img src="https://www.gstatic.com/firebasejs/ui/2.0.0/images/auth/google.svg" width="20" height="20" />
                            <span>Link Google Account Now</span>
                        </a>
                        """
                    ),
                    unsafe_allow_html=True,
                )
            else:
                st.caption("Set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `GOOGLE_REDIRECT_URI` to enable one-click Google linking.")

        st.markdown("---")
        if st.button("🚪 Log Out of QuestMap Studio", use_container_width=True):
            delete_session_token(session_token)
            st.query_params.clear()
            st.session_state.clear()
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# MAIN ROUTER
# ==============================================================================
def main():
    oauth_code = st.query_params.get("code")
    oauth_state = st.query_params.get("state", "login")
    if oauth_code:
        sid, err = handle_google_oauth_callback(oauth_code, oauth_state)
        st.query_params.clear()
        if sid:
            st.query_params["sid"] = sid
        if err:
            st.toast(err)
        st.rerun()

    session_token = st.query_params.get("sid", "")
    user = get_user_by_session(session_token)
    if not user:
        render_auth_page()
        return

    user_maps = get_user_maps(user["id"])
    active_map, levels = get_active_map_and_levels(user["id"])

    render_organized_sidebar(user, user_maps, active_map, session_token)

    nav_page = st.session_state.get("nav_page", "Learning Map")

    if nav_page == "Analytics":
        render_analytics_view(user, active_map, levels)
    elif nav_page == "Account":
        render_account_view(user, user_maps, session_token)
    else:
        if not active_map or st.session_state.get("creating_new_map"):
            render_create_map_view(user, has_existing_maps=bool(user_maps))
        else:
            render_learning_map_view(user, active_map, levels, session_token)


if __name__ == "__main__":
    main()
