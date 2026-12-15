import os
import json
import time
import secrets
import hashlib
import sqlite3
from datetime import datetime, date, timedelta
from urllib.parse import urlencode
from typing import List, Literal

import requests
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

load_dotenv()

# ==============================================================================
# PAGE CONFIG & CANVA / AMAZON INSPIRED PROFESSIONAL STUDIO UI
# ==============================================================================
st.set_page_config(
    page_title="QuestMap Studio | AI Learning & Career Roadmaps",
    page_icon="🧭",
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

/* Canva-style Clean Studio Canvas */
.stApp {
    background-color: #f4f6fb;
    color: #0f172a;
}

/* Organized Sidebar (Clean White with Indigo Accents) */
section[data-testid="stSidebar"] {
    background-color: #ffffff;
    border-right: 1px solid #e2e8f0;
}
section[data-testid="stSidebar"] * {
    color: #1e293b;
}

/* Top Banner / Amazon-style Marketplace Header */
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

/* White Elevated Cards (Amazon Product / Canva Template Card Aesthetic) */
.studio-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 22px;
    margin-bottom: 16px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
}

/* Stage Cards */
.stage-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-left: 5px solid #6366f1;
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 8px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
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

/* Badges */
.badge-pill {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.02em;
}
.badge-indigo { background: #eef2ff; color: #4338ca; border: 1px solid #c7d2fe; }
.badge-green  { background: #dcfce7; color: #15803d; border: 1px solid #86efac; }
.badge-amber  { background: #fef3c7; color: #b45309; border: 1px solid #fde68a; }
.badge-slate  { background: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; }

/* Primary Canva-Violet Buttons */
.stButton > button {
    background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%);
    color: #ffffff !important;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    padding: 0.5rem 1rem;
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

/* Google Button Link */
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

/* Inputs */
.stTextInput > div > div > input,
.stNumberInput > div > div > input,
.stSelectbox > div > div > div,
.stTextArea > div > div > textarea {
    background-color: #ffffff !important;
    color: #0f172a !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 10px !important;
}

/* Tabs */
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

/* Flashcard Box */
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

/* Metric Cards */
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

DB_PATH = "questmap_v2.db"


# ==============================================================================
# DATABASE LAYER (SQLite — Users, Sessions, Maps, Levels, Quizzes, Attempts, Flashcards, Tutor)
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
                email TEXT UNIQUE,
                password_hash TEXT,
                salt TEXT,
                recovery_code_hash TEXT,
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
# AUTHENTICATION, GOOGLE OAUTH2 & SESSION PERSISTENCE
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


def register_user(username: str, email: str, full_name: str, age: int, password: str) -> tuple[bool, str]:
    username = username.strip().lower()
    email = email.strip().lower() or None
    if len(username) < 3 or len(password) < 6:
        return False, "Username must be at least 3 characters and password at least 6 characters."

    pwd_hash, salt = hash_secret(password)
    recovery_code = secrets.token_hex(4).upper()  # 8-char recovery key e.g. A3F91C02
    rec_hash, _ = hash_secret(recovery_code, salt)
    today_str = date.today().isoformat()

    try:
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO users (username, email, password_hash, salt, recovery_code_hash, full_name, age, xp, streak_days, last_active_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, 0, 1, ?)
                """,
                (username, email, pwd_hash, salt, rec_hash, full_name.strip(), int(age), today_str),
            )
        return True, recovery_code
    except sqlite3.IntegrityError:
        return False, "Username or email is already registered."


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


def reset_user_password(identifier: str, recovery_code: str, new_password: str) -> tuple[bool, str]:
    ident = identifier.strip().lower()
    if len(new_password) < 6:
        return False, "New password must be at least 6 characters."
    with get_conn() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?", (ident, ident)
        ).fetchone()
        if not user or not user["recovery_code_hash"]:
            return False, "Account not found or recovery key not set."
        check_rec, _ = hash_secret(recovery_code.strip().upper(), user["salt"])
        if check_rec != user["recovery_code_hash"]:
            return False, "Invalid Recovery Key."

        new_hash, new_salt = hash_secret(new_password)
        new_rec_code = secrets.token_hex(4).upper()
        new_rec_hash, _ = hash_secret(new_rec_code, new_salt)
        conn.execute(
            "UPDATE users SET password_hash = ?, salt = ?, recovery_code_hash = ? WHERE id = ?",
            (new_hash, new_salt, new_rec_hash, user["id"]),
        )
    return True, new_rec_code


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
        return None, "Google OAuth credentials are not configured on the server."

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

    # Case 1: Linking Google account to an already logged-in user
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

    # Case 2: Sign in or auto-register via Google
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
# RPG PROGRESSION: XP, RANKS & DAILY STREAKS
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


# ==============================================================================
# STUDY MAPS & LEVELS DATA HELPERS
# ==============================================================================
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
# GEMINI AI ENGINE (ROADMAP, STUDY GUIDE, FLASHCARDS, 18-Q QUIZ, DOUBT TUTOR)
# ==============================================================================
class LevelOutline(BaseModel):
    level_number: int
    title: str
    short_description: str = Field(description="2 concise sentences previewing the topics covered in this stage.")


class RoadmapPlan(BaseModel):
    levels: List[LevelOutline] = Field(min_length=7, max_length=10)


class QuizItem(BaseModel):
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    correct_option: Literal["A", "B", "C", "D"]
    explanation: str


class FlashcardItem(BaseModel):
    front_text: str = Field(description="Key concept, term, or question prompt.")
    back_text: str = Field(description="Clear, memorable definition, formula, or answer.")


class LevelModule(BaseModel):
    study_content: str = Field(
        description="Structured, comprehensive Markdown study guide with clear headings, real-world examples, and a key takeaways summary."
    )
    flashcards: List[FlashcardItem] = Field(min_length=8, max_length=10)
    questions: List[QuizItem] = Field(min_length=16, max_length=20)


def get_gemini_client() -> genai.Client:
    api_key = get_config("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY. Add it in the sidebar or your server .env / Secrets.")
    return genai.Client(api_key=api_key)


def call_gemini_structured(prompt: str, schema_cls):
    client = get_gemini_client()
    models_to_try = ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.5-flash-lite"]
    last_err = None
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema_cls,
                    temperature=0.4,
                ),
            )
            return schema_cls.model_validate_json(response.text)
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError(f"Gemini generation failed: {last_err}")


def generate_and_save_roadmap(user_id: int, full_name: str, age: int, goal: str, current_level: str, timeline: str):
    prompt = f"""
    Design a structured, milestone-based learning roadmap for:
    - Learner Name: {full_name}
    - Age: {age}
    - Target Goal / Exam / Skill: {goal}
    - Current Level: {current_level}
    - Target Timeline: {timeline}

    Create 8 to 10 progressive stages from foundational basics (Level 1) to advanced mastery (Final Level).
    Each stage must have an engaging title and a 2-sentence preview of the topics inside.
    """
    plan = call_gemini_structured(prompt, RoadmapPlan)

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


def ensure_level_module(level: dict, goal: str, current_level: str):
    if level["is_content_generated"] == 1:
        with get_conn() as conn:
            qs = conn.execute(
                "SELECT * FROM quiz_questions WHERE level_id = ? ORDER BY id ASC", (level["id"],)
            ).fetchall()
            cards = conn.execute(
                "SELECT * FROM flashcards WHERE level_id = ? ORDER BY id ASC", (level["id"],)
            ).fetchall()
        if len(qs) >= 15 and len(cards) >= 6:
            return level["study_content"], [dict(c) for c in cards], [dict(q) for q in qs]

    prompt = f"""
    You are an expert curriculum designer creating Stage {level['level_number']} for:
    - Overall Goal: {goal} ({current_level} level)
    - Stage {level['level_number']} Title: {level['title']}
    - Topics Covered: {level['short_description']}

    Generate:
    1. A clear, structured Markdown study guide with explanations, practical examples, and a quick-reference summary.
    2. 8 to 10 active-recall flashcards (front prompt + concise back answer).
    3. 18 multiple-choice questions (A, B, C, D) testing deep understanding of this stage, with exact answer letters and clear explanations.
    """
    module = call_gemini_structured(prompt, LevelModule)

    with get_conn() as conn:
        conn.execute(
            "UPDATE levels SET study_content = ?, is_content_generated = 1 WHERE id = ?",
            (module.study_content, level["id"]),
        )
        conn.execute("DELETE FROM flashcards WHERE level_id = ?", (level["id"],))
        for card in module.flashcards:
            conn.execute(
                "INSERT INTO flashcards (level_id, front_text, back_text) VALUES (?, ?, ?)",
                (level["id"], card.front_text, card.back_text),
            )
        conn.execute("DELETE FROM quiz_questions WHERE level_id = ?", (level["id"],))
        for q in module.questions:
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

    return module.study_content, [dict(c) for c in cards], [dict(q) for q in qs]


def ask_ai_doubt_tutor(level: dict, goal: str, question: str) -> str:
    client = get_gemini_client()
    prompt = f"""
    You are an encouraging, crystal-clear personal AI Tutor helping a student studying '{goal}'.
    Current Stage: Level {level['level_number']} — {level['title']}
    Stage Overview: {level['short_description']}
    Reference Study Notes:
    {level['study_content'][:3500]}

    Student's Question: {question}

    Give a clear, structured, easy-to-understand explanation with a concrete example. Keep it focused and helpful.
    """
    for model_name in ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.5-flash-lite"]:
        try:
            resp = client.models.generate_content(model=model_name, contents=prompt)
            return resp.text
        except Exception:
            continue
    return "Sorry, I couldn't connect to the AI Tutor right now. Please verify your Gemini API key."


# ==============================================================================
# CLICKABLE SVG GAME MAP RENDERER (CANVA / STUDIO LIGHT CANVAS + CLICKABLE NODES)
# ==============================================================================
def render_clickable_game_map_svg(levels: list[dict], selected_level_num: int, session_token: str) -> str:
    n = len(levels)
    width = 1000
    row_height = 140
    height = max(360, ((n + 1) // 2) * row_height + 120)

    coords = []
    for i in range(n):
        row = i // 2
        col = i % 2
        if row % 2 == 1:
            col = 1 - col
        x = 260 if col == 0 else 740
        y = 85 + row * row_height
        coords.append((x, y))

    svg_parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" style="background: linear-gradient(180deg, #ffffff 0%, #eef2ff 100%); border: 1px solid #cbd5e1; border-radius: 16px; box-shadow: 0 4px 18px rgba(15, 23, 42, 0.06);">',
        '<defs>',
        '<pattern id="studioDots" width="28" height="28" patternUnits="userSpaceOnUse">',
        '<circle cx="2" cy="2" r="1.3" fill="#cbd5e1" />',
        '</pattern>',
        '<filter id="nodeShadow" x="-20%" y="-20%" width="140%" height="140%">',
        '<feDropShadow dx="0" dy="4" stdDeviation="4" flood-color="#4f46e5" flood-opacity="0.22" />',
        '</filter>',
        '</defs>',
        '<rect width="100%" height="100%" fill="url(#studioDots)" />',
        '<text x="500" y="30" text-anchor="middle" fill="#64748b" font-size="12" font-weight="700" font-family="sans-serif">CLICK ANY UNLOCKED STAGE NODE ON THE MAP TO LAUNCH ITS ARENA</text>',
    ]

    # Connecting winding curves
    for i in range(n - 1):
        x1, y1 = coords[i]
        x2, y2 = coords[i + 1]
        mid_y = (y1 + y2) / 2
        next_unlocked = is_level_unlocked(levels, levels[i + 1]["level_number"])
        stroke_color = "#10b981" if levels[i]["is_completed"] else ("#6366f1" if next_unlocked else "#cbd5e1")
        dash = "" if levels[i]["is_completed"] else 'stroke-dasharray="9,7"'
        svg_parts.append(
            f'<path d="M {x1} {y1} C {x1} {mid_y}, {x2} {mid_y}, {x2} {y2}" '
            f'fill="none" stroke="{stroke_color}" stroke-width="5" {dash} stroke-linecap="round" />'
        )

    # Interactive Clickable Nodes
    for i, lvl in enumerate(levels):
        x, y = coords[i]
        unlocked = is_level_unlocked(levels, lvl["level_number"])
        completed = lvl["is_completed"] == 1
        is_selected = selected_level_num == lvl["level_number"]

        if completed:
            fill = "#10b981"
            stroke = "#047857"
            badge = "✓"
            pill_bg = "#ecfdf5"
            pill_border = "#10b981"
            status_txt = f"COMPLETED • BEST {lvl['best_quiz_score']:.0f}%"
            status_color = "#047857"
        elif unlocked:
            fill = "#4f46e5"
            stroke = "#312e81"
            badge = str(lvl["level_number"])
            pill_bg = "#ffffff"
            pill_border = "#6366f1"
            status_txt = "CLICK TO ENTER STAGE"
            status_color = "#4338ca"
        else:
            fill = "#e2e8f0"
            stroke = "#94a3b8"
            badge = "🔒"
            pill_bg = "#f8fafc"
            pill_border = "#cbd5e1"
            status_txt = "LOCKED STAGE"
            status_color = "#64748b"

        ring = (
            f'<circle cx="{x}" cy="{y}" r="37" fill="none" stroke="#f59e0b" stroke-width="3" stroke-dasharray="6,4" />'
            if is_selected
            else ""
        )
        shadow = 'filter="url(#nodeShadow)"' if (unlocked or completed) else ""

        short_title = lvl["title"] if len(lvl["title"]) <= 34 else lvl["title"][:31] + "..."
        safe_title = short_title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        node_svg = [
            f'<g {shadow} style="cursor: {"pointer" if unlocked else "not-allowed"};">',
            ring,
            f'<circle cx="{x}" cy="{y}" r="28" fill="{fill}" stroke="{stroke}" stroke-width="3" />',
            f'<text x="{x}" y="{y + 6}" text-anchor="middle" fill="{"#ffffff" if (unlocked or completed) else "#475569"}" font-size="16" font-weight="bold" font-family="sans-serif">{badge}</text>',
            f'<rect x="{x - 168}" y="{y + 36}" width="336" height="46" rx="10" fill="{pill_bg}" stroke="{pill_border}" stroke-width="1.5" />',
            f'<text x="{x}" y="{y + 55}" text-anchor="middle" fill="#0f172a" font-size="12.5" font-weight="bold" font-family="sans-serif">L{lvl["level_number"]}: {safe_title}</text>',
            f'<text x="{x}" y="{y + 72}" text-anchor="middle" fill="{status_color}" font-size="10" font-weight="bold" font-family="sans-serif">{status_txt}</text>',
            '</g>',
        ]

        if unlocked:
            href = f"?sid={session_token}&lvl={lvl['level_number']}"
            svg_parts.append(f'<a href="{href}" target="_self" style="text-decoration:none;">')
            svg_parts.extend(node_svg)
            svg_parts.append('</a>')
        else:
            svg_parts.extend(node_svg)

    svg_parts.append("</svg>")
    return clean_html("\n".join(svg_parts))


# ==============================================================================
# AUTHENTICATION PAGE (PROFESSIONAL SAAS LOGIN + GOOGLE OAUTH + PASSWORD RESET)
# ==============================================================================
def render_auth_page():
    st.markdown(
        clean_html(
            """
            <div class="studio-banner" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                <div>
                    <span style="background:rgba(255,255,255,0.18); padding:4px 12px; border-radius:999px; font-size:0.78rem; font-weight:700;">
                        QUESTMAP STUDIO • VERSION 2.0
                    </span>
                    <h1 style="margin-top:8px; font-size:1.9rem;">Turn Any Goal Into an Interactive Learning World</h1>
                    <p style="opacity:0.92; margin-top:4px;">AI-curated study roadmaps, clickable milestone maps, active-recall flashcards, boss quizzes & analytics.</p>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    col_info, col_auth = st.columns([1.15, 1.15], gap="large")

    with col_info:
        st.markdown(
            clean_html(
                """
                <div class="studio-card">
                    <h3 style="margin-top:0; color:#1e1b4b;">Why Learners Use QuestMap Studio</h3>
                    <p style="color:#475569; font-size:0.95rem;">
                        Built like a creative design workspace combined with structured mastery tracking:
                    </p>
                    <hr style="border-color:#e2e8f0;">
                    <p><strong>🗺️ Visual Milestone Map:</strong> Click directly on stage nodes to unlock structured study guides and track progress visually.</p>
                    <p><strong>🃏 Active-Recall Flashcards & Notes:</strong> Every stage includes AI flashcards and one-click downloadable study sheets.</p>
                    <p><strong>🤖 24/7 AI Doubt-Solver Tutor:</strong> Ask questions inside any topic and get instant, contextual explanations.</p>
                    <p><strong>📊 Deep Mastery Analytics:</strong> Track every quiz attempt, speed, XP rank, and weak topics with interactive Plotly charts.</p>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    with col_auth:
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)

        # Google Sign-In Banner / Button
        google_url = build_google_auth_url(state_val="login")
        if google_url:
            st.markdown(
                clean_html(
                    f"""
                    <a href="{google_url}" target="_self" class="google-oauth-btn">
                        <img src="https://www.gstatic.com/firebasejs/ui/2.0.0/images/auth/google.svg" width="20" height="20" />
                        <span>Continue with Google</span>
                    </a>
                    <div style="text-align:center; color:#94a3b8; font-size:0.82rem; margin: 14px 0;">— OR CONTINUE WITH EMAIL / USERNAME —</div>
                    """
                ),
                unsafe_allow_html=True,
            )
        else:
            st.caption("💡 Google Sign-In ready (set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `GOOGLE_REDIRECT_URI` on your server to enable).")

        tab_login, tab_signup, tab_reset = st.tabs(["Sign In", "Create Account", "Reset Password"])

        with tab_login:
            with st.form("v2_login_form"):
                ident = st.text_input("Email or Username", placeholder="e.g. praneeth or name@gmail.com")
                pwd = st.text_input("Password", type="password", placeholder="Enter your password")
                submit_login = st.form_submit_button("Sign In to Workspace →", use_container_width=True)
                if submit_login:
                    user = authenticate_user(ident, pwd)
                    if user:
                        sid = create_session_token(user["id"])
                        st.query_params["sid"] = sid
                        st.session_state["nav_page"] = "Learning Map"
                        st.rerun()
                    else:
                        st.error("Invalid email/username or password.")

        with tab_signup:
            with st.form("v2_signup_form"):
                c1, c2 = st.columns([2, 1])
                s_name = c1.text_input("Full Name", placeholder="e.g. Mariyala Praneeth")
                s_age = c2.number_input("Age", min_value=8, max_value=100, value=19)
                s_user = st.text_input("Username", placeholder="Choose a unique username")
                s_email = st.text_input("Email Address", placeholder="you@example.com")
                s_pass = st.text_input("Password (min 6 chars)", type="password")
                s_pass2 = st.text_input("Confirm Password", type="password")
                submit_reg = st.form_submit_button("Create Free Account", use_container_width=True)

                if submit_reg:
                    if not s_name.strip() or not s_user.strip():
                        st.error("Full Name and Username are required.")
                    elif s_pass != s_pass2:
                        st.error("Passwords do not match.")
                    else:
                        ok, result = register_user(s_user, s_email, s_name, s_age, s_pass)
                        if ok:
                            st.success("Account created! Save your 8-character **Recovery Key** below in case you ever need to reset your password:")
                            st.code(result, language="text")
                        else:
                            st.error(result)

        with tab_reset:
            st.caption("Reset your password using your **Username/Email** and your **8-character Recovery Key**.")
            with st.form("v2_reset_form"):
                r_ident = st.text_input("Username or Email")
                r_key = st.text_input("8-Character Recovery Key", placeholder="e.g. A3F91C02")
                r_new_pwd = st.text_input("New Password (min 6 chars)", type="password")
                r_confirm = st.text_input("Confirm New Password", type="password")
                submit_reset = st.form_submit_button("Update Password", use_container_width=True)

                if submit_reset:
                    if r_new_pwd != r_confirm:
                        st.error("New passwords do not match.")
                    else:
                        ok, msg = reset_user_password(r_ident, r_key, r_new_pwd)
                        if ok:
                            st.success("Password updated! Your new Recovery Key (save this):")
                            st.code(msg, language="text")
                        else:
                            st.error(msg)

        st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# ORGANIZED SIDEBAR (PROFILE CARD + NAVIGATION + MULTI-MAP MANAGER + AI CONFIG)
# ==============================================================================
def render_organized_sidebar(user: dict, user_maps: list[dict], active_map: dict | None, session_token: str):
    rank_title, next_xp, next_rank_name = get_rank_info(user["xp"] or 0)

    with st.sidebar:
        # 1. Player Profile & RPG Status Card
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

        # 2. Primary Navigation
        st.markdown("##### 🧭 WORKSPACE")
        if st.button("🗺️  Learning Map", use_container_width=True):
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

        # 3. Multi-Map Switcher & Controls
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

        # 4. AI Engine & Session Controls
        st.markdown("##### ⚙️ SYSTEM")
        if not get_config("GEMINI_API_KEY"):
            key_in = st.text_input("Gemini API Key", type="password", placeholder="Paste AIza... key")
            if key_in:
                st.session_state["GEMINI_API_KEY"] = key_in
                st.rerun()
        else:
            st.caption("🟢 Gemini AI Engine Online")

        if st.button("🚪  Sign Out", use_container_width=True):
            delete_session_token(session_token)
            st.query_params.clear()
            st.session_state.clear()
            st.rerun()


# ==============================================================================
# ONBOARDING: CREATE A NEW STUDY ROADMAP
# ==============================================================================
def render_create_map_view(user: dict, has_existing_maps: bool):
    st.markdown(
        clean_html(
            """
            <div class="studio-banner">
                <h2>✨ Create a New Learning Roadmap</h2>
                <p style="margin-top:6px;">Tell QuestMap AI what you want to master, and we will build a structured stage-by-stage campaign with flashcards, quizzes, and a personal AI tutor.</p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    if has_existing_maps:
        if st.button("← Back to Active Roadmap"):
            st.session_state["creating_new_map"] = False
            st.rerun()

    col_l, col_m, col_r = st.columns([0.5, 2.2, 0.5])
    with col_m:
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        with st.form("v2_create_map_form"):
            c1, c2 = st.columns([2, 1])
            full_name = c1.text_input("Your Name", value=user["full_name"] or "")
            age = c2.number_input("Age", min_value=8, max_value=100, value=user["age"] or 19)

            goal = st.text_input(
                "What subject, certification, or skill are you preparing for?",
                placeholder="e.g. Cisco CCNA 200-301, Python Full-Stack Development, Offensive Cyber Security...",
            )

            c3, c4 = st.columns(2)
            current_level = c3.selectbox("Current Skill Level", ["Beginner", "Intermediate", "Advanced"])
            timeline = c4.text_input("Target Timeline", placeholder="e.g. 6 Weeks, 3 Months, 45 Days")

            submitted = st.form_submit_button("🚀 Generate Interactive Roadmap (+50 XP)", use_container_width=True)
            if submitted:
                if not full_name.strip() or not goal.strip() or not timeline.strip():
                    st.error("Please enter your Name, Goal, and Target Timeline.")
                else:
                    with st.spinner("🤖 Gemini AI is building your personalized curriculum map..."):
                        try:
                            generate_and_save_roadmap(user["id"], full_name, age, goal, current_level, timeline)
                            st.session_state["creating_new_map"] = False
                            st.session_state["selected_level"] = 1
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to generate roadmap: {e}")
        st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# MAIN LEARNING MAP & 4-TAB LEVEL ARENA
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
                            ACTIVE CAMPAIGN • {study_map['current_level'].upper()}
                        </span>
                        <h2 style="margin-top:6px;">{study_map['goal']}</h2>
                        <p style="font-size:0.9rem; opacity:0.9; margin-top:4px;">Target Timeline: {study_map['timeline']} • Stages Completed: {completed_count}/{total_count} ({pct}%)</p>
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

    # Check if user clicked a node via URL query param (?lvl=...)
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

    # 1. Clickable SVG Game Map
    st.markdown(render_clickable_game_map_svg(levels, selected_num, session_token), unsafe_allow_html=True)

    # 2. Stage Overview Cards (Collapsible so the Arena stays close & scannable)
    with st.expander("📋 View All Campaign Stages & Topic Previews", expanded=False):
        cols = st.columns(2)
        for idx, lvl in enumerate(levels):
            unlocked = is_level_unlocked(levels, lvl["level_number"])
            completed = lvl["is_completed"] == 1
            cls = "stage-card-completed" if completed else ("stage-card" if unlocked else "stage-card-locked")
            badge = (
                '<span class="badge-pill badge-green">COMPLETED</span>'
                if completed
                else ('<span class="badge-pill badge-indigo">UNLOCKED</span>' if unlocked else '<span class="badge-pill badge-slate">LOCKED</span>')
            )
            with cols[idx % 2]:
                st.markdown(
                    clean_html(
                        f"""
                        <div class="{cls}">
                            <div style="display:flex; justify-content:space-between; align-items:center;">
                                <strong>Stage {lvl['level_number']}: {lvl['title']}</strong>
                                {badge}
                            </div>
                            <p style="margin:6px 0 0 0; font-size:0.86rem; color:#475569;">{lvl['short_description']}</p>
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )
                if unlocked:
                    if st.button(f"Open Stage {lvl['level_number']}", key=f"open_stg_{lvl['id']}", use_container_width=True):
                        st.session_state["selected_level"] = lvl["level_number"]
                        st.rerun()

    # 3. Active Stage Arena
    active_lvl = next((l for l in levels if l["level_number"] == selected_num), levels[0])
    st.markdown("---")
    st.markdown(f"### 🎯 Stage {active_lvl['level_number']} Workspace: {active_lvl['title']}")

    with st.spinner("🤖 Preparing AI Study Guide, Flashcards & Assessment..."):
        try:
            study_notes, flashcards, questions = ensure_level_module(
                active_lvl, study_map["goal"], study_map["current_level"]
            )
        except Exception as e:
            st.error(f"AI Module Error: {e}")
            return

    tab_notes, tab_cards, tab_quiz, tab_tutor = st.tabs(
        [
            "📖 Study Guide & Export",
            f"🃏 Flashcards ({len(flashcards)})",
            f"📝 Mastery Quiz ({len(questions)} Qs)",
            "🤖 AI Doubt-Solver Tutor",
        ]
    )

    # ---------------- TAB 1: STUDY GUIDE & DOWNLOAD ----------------
    with tab_notes:
        dl_col1, dl_col2 = st.columns([3, 1])
        dl_col1.caption("Read the structured study guide below or download a copy for offline revision.")
        export_md = f"# Stage {active_lvl['level_number']}: {active_lvl['title']}\n\n{study_notes}"
        dl_col2.download_button(
            label="⬇️ Download Notes (.md)",
            data=export_md,
            file_name=f"Stage_{active_lvl['level_number']}_{active_lvl['title'][:20].replace(' ', '_')}.md",
            mime="text/markdown",
            use_container_width=True,
        )

        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        st.markdown(study_notes)
        st.markdown("</div>", unsafe_allow_html=True)

    # ---------------- TAB 2: INTERACTIVE FLASHCARDS ----------------
    with tab_cards:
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

    # ---------------- TAB 3: QUIZ ENGINE (TIMER + RETRY WRONG ONLY + 70% GATE) ----------------
    with tab_quiz:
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

        active_questions = (
            missed_qs if (quiz_mode.startswith("Retry") and len(missed_qs) > 0) else questions
        )
        if quiz_mode.startswith("Retry") and len(missed_qs) == 0:
            st.info("You have no missed questions from your last attempt! Running the Full Stage Quiz.")

        timer_start_key = f"q_start_{active_lvl['id']}"
        if timer_start_key not in st.session_state:
            st.session_state[timer_start_key] = time.time()

        if use_timer:
            elapsed = int(time.time() - st.session_state[timer_start_key])
            remaining = max(0, 15 * 60 - elapsed)
            mins, secs = divmod(remaining, 60)
            st.warning(f"⏱️ Exam Timer Active — Remaining: **{mins:02d}:{secs:02d}** (Submit before 00:00)")

        with st.form(key=f"v2_quiz_form_{active_lvl['id']}"):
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
                    key=f"v2_ans_{active_lvl['id']}_{q['id']}",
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
                    # Only update official stage best score on Full Stage Quiz (or if all questions covered)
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

                st.session_state[f"v2_last_res_{active_lvl['id']}"] = {
                    "score": score_pct,
                    "correct": correct_hits,
                    "total": len(active_questions),
                    "xp": xp_gain,
                    "rows": review_rows,
                }
                st.rerun()

        last_res = st.session_state.get(f"v2_last_res_{active_lvl['id']}")
        if last_res:
            if last_res["score"] >= 70.0:
                st.success(
                    f"🎉 Great job! Score: **{last_res['score']}%** ({last_res['correct']}/{last_res['total']}) • Earned **+{last_res['xp']} XP**!"
                )
            else:
                st.error(
                    f"Score: **{last_res['score']}%** ({last_res['correct']}/{last_res['total']}) • Earned **+{last_res['xp']} XP**. Score **70%+** on the Full Stage Quiz to unlock completion."
                )

            with st.expander("🔍 Detailed Answer Explanations", expanded=False):
                for idx, q, picked, is_ok in last_res["rows"]:
                    icon = "✅" if is_ok else "❌"
                    st.markdown(f"{icon} **Q{idx}:** Picked `{picked}` | Answer `{q['correct_option']}` — *{q['explanation']}*")

    # ---------------- TAB 4: AI DOUBT-SOLVER TUTOR ----------------
    with tab_tutor:
        st.caption(f"Ask anything about **Stage {active_lvl['level_number']}: {active_lvl['title']}**. Your conversation is saved to this stage.")
        with get_conn() as conn:
            history = conn.execute(
                "SELECT role, content FROM tutor_messages WHERE level_id = ? ORDER BY id ASC", (active_lvl["id"],)
            ).fetchall()

        for msg in history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        with st.form(key=f"tutor_form_{active_lvl['id']}", clear_on_submit=True):
            doubt_q = st.text_input("Ask your AI Tutor a question about this topic...", placeholder="e.g. Can you give me a real-world analogy for this concept?")
            send_doubt = st.form_submit_button("Ask Tutor (+15 XP)", use_container_width=True)
            if send_doubt and doubt_q.strip():
                with get_conn() as conn:
                    conn.execute(
                        "INSERT INTO tutor_messages (level_id, role, content) VALUES (?, 'user', ?)",
                        (active_lvl["id"], doubt_q.strip()),
                    )
                with st.spinner("🤖 AI Tutor is writing an explanation..."):
                    reply = ask_ai_doubt_tutor(active_lvl, study_map["goal"], doubt_q.strip())
                with get_conn() as conn:
                    conn.execute(
                        "INSERT INTO tutor_messages (level_id, role, content) VALUES (?, 'assistant', ?)",
                        (active_lvl["id"], reply),
                    )
                record_activity_and_xp(user["id"], xp_earned=15)
                st.rerun()

    # 4. Stage Completion Gate (Locked until >= 70% quiz score)
    st.markdown("---")
    st.markdown("#### 🏁 Stage Milestone Gate")
    can_complete = active_lvl["quiz_passed"] == 1 or active_lvl["best_quiz_score"] >= 70.0
    if not can_complete:
        st.checkbox(
            f"🔒 Mark Stage {active_lvl['level_number']} Completed (Locked — Pass Full Quiz with 70%+ first | Best: {active_lvl['best_quiz_score']:.0f}%)",
            value=False,
            disabled=True,
            key=f"gate_lock_{active_lvl['id']}",
        )
    else:
        checked = st.checkbox(
            f"✅ Mark Stage {active_lvl['level_number']} as Completed (+150 XP Bonus & Unlocks Stage {active_lvl['level_number'] + 1})",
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
# RICHER PLOTLY ANALYTICS & WEAK-TOPIC RADAR PAGE
# ==============================================================================
def render_analytics_view(user: dict, study_map: dict | None, levels: list[dict]):
    st.markdown(
        clean_html(
            """
            <div class="studio-banner">
                <h2>📊 Performance Analytics & Mastery Insights</h2>
                <p style="margin-top:4px;">Track quiz attempt progression, stage mastery, XP rank, and weak topics needing revision.</p>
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
    rank_title, next_xp, _ = get_rank_info(user["xp"] or 0)
    avg_score = sum(a["score_pct"] for a in attempts) / len(attempts) if attempts else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Stages Completed", f"{done_lvls} / {total_lvls}")
    k2.metric("Total Quiz Attempts", f"{len(attempts)}")
    k3.metric("Avg Attempt Score", f"{avg_score:.1f}%")
    k4.metric("Current Rank", rank_title.split(" ", 1)[1])

    st.markdown("<br>", unsafe_allow_html=True)

    # Chart Row 1: Stage Best Scores vs Completion + Pass/Fail Donut
    fig1 = make_subplots(
        rows=1,
        cols=2,
        column_widths=[0.68, 0.32],
        subplot_titles=("Best Score (%) by Stage", "Quiz Attempt Outcomes"),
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

    # Chart Row 2: Quiz Score Progression Across Attempts Over Time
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

    # Weak-Topic Identification Card
    st.markdown('<div class="studio-card">', unsafe_allow_html=True)
    st.subheader("🎯 Weak-Topic Focus Radar")
    weak_levels = [
        l for l in levels if l["best_quiz_score"] > 0 and l["best_quiz_score"] < 75.0
    ]
    if weak_levels:
        st.caption("These attempted stages scored under 75%—revisit their flashcards or use 'Retry Wrong Answers Only':")
        for wl in weak_levels:
            st.markdown(f"- **Stage {wl['level_number']}: {wl['title']}** — Best Score: `{wl['best_quiz_score']:.1f}%`")
    else:
        st.success("No weak stages detected yet! Keep conquering unlocked stages.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# ACCOUNT & SECURITY PAGE (GOOGLE ACCOUNT LINKING + PROFILE + LOGOUT)
# ==============================================================================
def render_account_view(user: dict, user_maps: list[dict], session_token: str):
    st.markdown(
        clean_html(
            """
            <div class="studio-banner">
                <h2>👤 Account, Profile & Connected Logins</h2>
                <p style="margin-top:4px;">Manage your learner profile, Google account linking, and session security.</p>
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
            new_email = st.text_input("Email", value=user["email"] or "")
            if st.form_submit_button("Save Profile Changes", use_container_width=True):
                try:
                    with get_conn() as conn:
                        conn.execute(
                            "UPDATE users SET full_name = ?, age = ?, email = ? WHERE id = ?",
                            (new_name.strip(), int(new_age), new_email.strip().lower() or None, user["id"]),
                        )
                    st.success("Profile updated!")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("That email address is already used by another account.")

        st.markdown(f"**Username:** `{user['username']}` • **Total Roadmaps:** `{len(user_maps)}` • **Joined:** `{user['created_at']}`")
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
                st.caption("Set a password before unlinking Google so you don't lose account access.")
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
                st.caption("Configure `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `GOOGLE_REDIRECT_URI` on your server to enable Google linking.")

        st.markdown("---")
        if st.button("🚪 Sign Out of QuestMap Studio", use_container_width=True):
            delete_session_token(session_token)
            st.query_params.clear()
            st.session_state.clear()
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# MAIN APPLICATION ROUTER
# ==============================================================================
def main():
    # 1. Handle Google OAuth Callback (?code=...&state=...)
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

    # 2. Authenticate via persistent URL session token (?sid=...)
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
