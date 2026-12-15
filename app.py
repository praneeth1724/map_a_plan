import os
import json
import math
import hashlib
import sqlite3
from typing import List, Literal
from dotenv import load_dotenv
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

load_dotenv()

# ==============================================================================
# PAGE CONFIG & BLUE/BLACK CYBER-GAME THEME
# ==============================================================================
st.set_page_config(
    page_title="QuestMap AI | Gamified Study Roadmap",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    /* Global Black & Deep Navy Background */
    .stApp {
        background: radial-gradient(circle at 15% 15%, #0a1633 0%, #050811 55%, #02040a 100%);
        color: #e2e8f0;
    }

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #060b19 0%, #09132b 100%);
        border-right: 1px solid #1e3a8a;
    }
    section[data-testid="stSidebar"] * {
        color: #e2e8f0 !important;
    }

    /* Cards & Containers */
    .cyber-card {
        background: rgba(11, 19, 43, 0.88);
        border: 1px solid #1d4ed8;
        border-radius: 14px;
        padding: 22px;
        box-shadow: 0 0 24px rgba(29, 78, 216, 0.22);
        margin-bottom: 16px;
    }
    .cyber-header {
        background: linear-gradient(90deg, #0f172a 0%, #172554 50%, #0f172a 100%);
        border: 1px solid #2563eb;
        border-radius: 14px;
        padding: 18px 24px;
        margin-bottom: 18px;
        box-shadow: 0 4px 20px rgba(37, 99, 235, 0.25);
    }
    .level-card-unlocked {
        background: linear-gradient(135deg, #0c1938 0%, #102454 100%);
        border: 1px solid #3b82f6;
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 10px;
        box-shadow: 0 0 14px rgba(59, 130, 246, 0.25);
    }
    .level-card-completed {
        background: linear-gradient(135deg, #071e26 0%, #0c2e3d 100%);
        border: 1px solid #06b6d4;
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 10px;
    }
    .level-card-locked {
        background: rgba(9, 13, 26, 0.75);
        border: 1px dashed #1e3a8a;
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 10px;
        opacity: 0.85;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(90deg, #1d4ed8 0%, #2563eb 100%);
        color: #ffffff !important;
        border: 1px solid #60a5fa;
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    .stButton > button:hover {
        background: linear-gradient(90deg, #2563eb 0%, #3b82f6 100%);
        box-shadow: 0 0 15px rgba(59, 130, 246, 0.6);
        border-color: #93c5fd;
    }

    /* Inputs */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stSelectbox > div > div > div,
    .stTextArea > div > div > textarea {
        background-color: #070d1f !important;
        color: #f8fafc !important;
        border: 1px solid #1e40af !important;
        border-radius: 8px !important;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #070d1f;
        padding: 6px;
        border-radius: 10px;
        border: 1px solid #1e3a8a;
    }
    .stTabs [data-baseweb="tab"] {
        color: #93c5fd;
        border-radius: 8px;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1d4ed8 !important;
        color: #ffffff !important;
    }

    /* Metrics */
    div[data-testid="stMetric"] {
        background: rgba(11, 19, 43, 0.9);
        border: 1px solid #1d4ed8;
        padding: 14px 18px;
        border-radius: 12px;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

DB_PATH = "questmap.db"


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
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                full_name TEXT DEFAULT '',
                age INTEGER DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS study_maps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL,
                goal TEXT NOT NULL,
                current_level TEXT NOT NULL,
                timeline TEXT NOT NULL,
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
                FOREIGN KEY (level_id) REFERENCES levels(id) ON DELETE CASCADE
            );
            """
        )


init_db()


def hash_password(password: str, salt: str = None) -> tuple[str, str]:
    if salt is None:
        salt = os.urandom(16).hex()
    pwd_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 100_000
    ).hex()
    return pwd_hash, salt


def register_user(username: str, password: str) -> tuple[bool, str]:
    username = username.strip().lower()
    if len(username) < 3 or len(password) < 4:
        return False, "Username must be at least 3 chars and password at least 4 chars."
    pwd_hash, salt = hash_password(password)
    try:
        with get_conn() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
                (username, pwd_hash, salt),
            )
        return True, "Account created! Please log in."
    except sqlite3.IntegrityError:
        return False, "Username already exists."


def authenticate_user(username: str, password: str):
    username = username.strip().lower()
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    if not user:
        return None
    check_hash, _ = hash_password(password, user["salt"])
    return dict(user) if check_hash == user["password_hash"] else None


def get_user_by_id(user_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def get_active_map(user_id: int):
    with get_conn() as conn:
        smap = conn.execute("SELECT * FROM study_maps WHERE user_id = ?", (user_id,)).fetchone()
        if not smap:
            return None, []
        levels = conn.execute(
            "SELECT * FROM levels WHERE map_id = ? ORDER BY level_number ASC", (smap["id"],)
        ).fetchall()
    return dict(smap), [dict(l) for l in levels]


def delete_user_map(user_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM study_maps WHERE user_id = ?", (user_id,))


def is_level_unlocked(levels: list[dict], level_number: int) -> bool:
    if level_number == 1:
        return True
    prev = next((l for l in levels if l["level_number"] == level_number - 1), None)
    return bool(prev and prev["is_completed"] == 1)


# ==============================================================================
# GEMINI AI STRUCTURED SCHEMAS & GENERATION
# ==============================================================================
class LevelOutline(BaseModel):
    level_number: int
    title: str
    short_description: str = Field(description="2-3 concise sentences previewing the topics covered in this level.")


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


class LevelModule(BaseModel):
    study_content: str = Field(
        description="Comprehensive, structured study guide in Markdown with clear headings, core explanations, practical examples, and key takeaways."
    )
    questions: List[QuizItem] = Field(
        min_length=16,
        max_length=20,
        description="18 challenging multiple-choice questions testing understanding of this level's topic.",
    )


def get_gemini_api_key() -> str:
    if st.session_state.get("user_api_key"):
        return st.session_state["user_api_key"].strip()
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"].strip()
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "").strip()


def call_gemini_structured(prompt: str, schema_cls):
    api_key = get_gemini_api_key()
    if not api_key:
        raise ValueError("Missing Gemini API Key. Enter it in the top-left sidebar or set GEMINI_API_KEY.")
    client = genai.Client(api_key=api_key)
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
    raise RuntimeError(f"Gemini API request failed: {last_err}")


def generate_and_save_roadmap(user_id: int, full_name: str, age: int, goal: str, current_level: str, timeline: str):
    prompt = f"""
    Create a progressive, game-style learning roadmap for a student:
    - Student Name: {full_name}
    - Age: {age}
    - Study Goal / Exam / Subject: {goal}
    - Current Skill Level: {current_level}
    - Target Timeline: {timeline}

    Design 8 to 10 sequential game levels starting from foundational concepts (Level 1) to mastery/boss-level synthesis (Final Level).
    Each level must have a clear title and a concise 2-sentence preview of the exact topics inside that level.
    """
    plan = call_gemini_structured(prompt, RoadmapPlan)

    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET full_name = ?, age = ? WHERE id = ?",
            (full_name.strip(), int(age), user_id),
        )
        conn.execute("DELETE FROM study_maps WHERE user_id = ?", (user_id,))
        cur = conn.execute(
            "INSERT INTO study_maps (user_id, goal, current_level, timeline) VALUES (?, ?, ?, ?)",
            (user_id, goal.strip(), current_level, timeline.strip()),
        )
        map_id = cur.lastrowid
        for idx, lvl in enumerate(plan.levels, start=1):
            conn.execute(
                """
                INSERT INTO levels (map_id, level_number, title, short_description)
                VALUES (?, ?, ?, ?)
                """,
                (map_id, idx, lvl.title, lvl.short_description),
            )


def ensure_level_content_and_quiz(level: dict, goal: str, current_level: str):
    if level["is_content_generated"] == 1:
        with get_conn() as conn:
            qs = conn.execute(
                "SELECT * FROM quiz_questions WHERE level_id = ? ORDER BY id ASC", (level["id"],)
            ).fetchall()
        if len(qs) >= 15:
            return level["study_content"], [dict(q) for q in qs]

    prompt = f"""
    You are an expert tutor building Level {level['level_number']} of a learning game for:
    - Overall Goal: {goal} ({current_level} learner)
    - Level {level['level_number']} Title: {level['title']}
    - Topics Covered: {level['short_description']}

    1. Write a thorough, easy-to-follow Markdown study guide covering every concept in this level with clear explanations, examples, and a quick-review summary.
    2. Generate 18 multiple-choice questions (4 options: A, B, C, D) directly testing the material in this level, with the exact correct option letter and a helpful explanation for each answer.
    """
    module = call_gemini_structured(prompt, LevelModule)

    with get_conn() as conn:
        conn.execute(
            "UPDATE levels SET study_content = ?, is_content_generated = 1 WHERE id = ?",
            (module.study_content, level["id"]),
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

    return module.study_content, [dict(q) for q in qs]


# ==============================================================================
# INTERACTIVE SVG GAME MAP RENDERER
# ==============================================================================
def render_game_map_svg(levels: list[dict], selected_level_num: int | None) -> str:
    n = len(levels)
    width = 1000
    row_height = 135
    height = max(360, ((n + 1) // 2) * row_height + 120)

    # Zig-zag game board coordinates (2 nodes per row for crisp readability)
    coords = []
    for i in range(n):
        row = i // 2
        col = i % 2
        if row % 2 == 1:
            col = 1 - col  # Snake/winding path
        x = 260 if col == 0 else 740
        y = 85 + row * row_height
        coords.append((x, y))

    svg_parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" style="background: radial-gradient(circle at 50% 30%, #0d1d42 0%, #050914 100%); border: 1px solid #1d4ed8; border-radius: 16px; box-shadow: 0 0 30px rgba(29, 78, 216, 0.3);">',
        """
        <defs>
            <pattern id="cyberGrid" width="40" height="40" patternUnits="userSpaceOnUse">
                <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#1e3a8a" stroke-width="0.6" stroke-opacity="0.35"/>
            </pattern>
            <filter id="blueGlow" x="-40%" y="-40%" width="180%" height="180%">
                <feGaussianBlur stdDeviation="6" result="blur" />
                <feComposite in="SourceGraphic" in2="blur" operator="over" />
            </filter>
        </defs>
        <rect width="100%" height="100%" fill="url(#cyberGrid)" />
        """,
    ]

    # Draw connecting paths between levels
    for i in range(n - 1):
        x1, y1 = coords[i]
        x2, y2 = coords[i + 1]
        mid_y = (y1 + y2) / 2
        next_unlocked = is_level_unlocked(levels, levels[i + 1]["level_number"])
        stroke_color = "#06b6d4" if levels[i]["is_completed"] else ("#3b82f6" if next_unlocked else "#1e3a8a")
        dash = "" if levels[i]["is_completed"] else 'stroke-dasharray="10,8"'
        svg_parts.append(
            f'<path d="M {x1} {y1} C {x1} {mid_y}, {x2} {mid_y}, {x2} {y2}" '
            f'fill="none" stroke="{stroke_color}" stroke-width="5" {dash} stroke-linecap="round" />'
        )

    # Draw level nodes & topic badges
    for i, lvl in enumerate(levels):
        x, y = coords[i]
        unlocked = is_level_unlocked(levels, lvl["level_number"])
        completed = lvl["is_completed"] == 1
        is_selected = selected_level_num == lvl["level_number"]

        if completed:
            fill = "#083344"
            stroke = "#22d3ee"
            badge = "✓"
            status_txt = f"COMPLETED • {lvl['best_quiz_score']:.0f}%"
        elif unlocked:
            fill = "#172554"
            stroke = "#60a5fa"
            badge = str(lvl["level_number"])
            status_txt = "ACTIVE QUEST"
        else:
            fill = "#090d1a"
            stroke = "#1e3a8a"
            badge = "🔒"
            status_txt = "LOCKED"

        ring = (
            f'<circle cx="{x}" cy="{y}" r="36" fill="none" stroke="#93c5fd" stroke-width="2.5" stroke-dasharray="5,4" />'
            if is_selected
            else ""
        )
        glow_attr = 'filter="url(#blueGlow)"' if (unlocked or completed) else ""

        short_title = lvl["title"] if len(lvl["title"]) <= 34 else lvl["title"][:31] + "..."
        safe_title = (
            short_title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        )

        svg_parts.append(
            f"""
            <g {glow_attr}>
                {ring}
                <circle cx="{x}" cy="{y}" r="28" fill="{fill}" stroke="{stroke}" stroke-width="3.5" />
                <text x="{x}" y="{y + 6}" text-anchor="middle" fill="#ffffff" font-size="17" font-weight="bold" font-family="sans-serif">{badge}</text>
                <rect x="{x - 165}" y="{y + 36}" width="330" height="44" rx="8" fill="#070d1f" stroke="{stroke}" stroke-width="1.2" opacity="0.95" />
                <text x="{x}" y="{y + 54}" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="bold" font-family="sans-serif">L{lvl['level_number']}: {safe_title}</text>
                <text x="{x}" y="{y + 71}" text-anchor="middle" fill="{stroke}" font-size="10.5" font-weight="bold" font-family="monospace">{status_txt}</text>
            </g>
            """
        )

    svg_parts.append("</svg>")
    return "\n".join(svg_parts)


def render_onboarding_backdrop_svg() -> str:
    return """
    <svg viewBox="0 0 1000 190" width="100%" style="background: radial-gradient(circle at 50% 50%, #0f2557 0%, #050811 100%); border: 1px solid #1d4ed8; border-radius: 14px; margin-bottom: 16px;">
        <defs>
            <pattern id="onboardGrid" width="35" height="35" patternUnits="userSpaceOnUse">
                <path d="M 35 0 L 0 0 0 35" fill="none" stroke="#2563eb" stroke-width="0.6" stroke-opacity="0.3"/>
            </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#onboardGrid)" />
        <path d="M 90 130 Q 260 40, 440 110 T 760 75 T 920 115" fill="none" stroke="#3b82f6" stroke-width="4" stroke-dasharray="10,7" />
        <circle cx="90" cy="130" r="16" fill="#1d4ed8" stroke="#93c5fd" stroke-width="3" />
        <text x="90" y="135" text-anchor="middle" fill="#fff" font-size="12" font-weight="bold">1</text>
        <circle cx="440" cy="110" r="16" fill="#0f172a" stroke="#3b82f6" stroke-width="2.5" />
        <text x="440" y="115" text-anchor="middle" fill="#93c5fd" font-size="12" font-weight="bold">2</text>
        <circle cx="760" cy="75" r="16" fill="#0f172a" stroke="#1e40af" stroke-width="2" />
        <text x="760" y="80" text-anchor="middle" fill="#64748b" font-size="12">🔒</text>
        <circle cx="920" cy="115" r="20" fill="#09132b" stroke="#22d3ee" stroke-width="2.5" />
        <text x="920" y="121" text-anchor="middle" fill="#22d3ee" font-size="14">🏆</text>
        <text x="500" y="42" text-anchor="middle" fill="#f8fafc" font-size="22" font-weight="bold" font-family="sans-serif">CREATE A MAP OF YOUR PLAN</text>
        <text x="500" y="168" text-anchor="middle" fill="#93c5fd" font-size="13" font-family="sans-serif">Turn any exam, skill, or syllabus into an interactive AI-powered quest campaign</text>
    </svg>
    """


# ==============================================================================
# AUTHENTICATION VIEW (BLUE & BLACK LOGIN / REGISTER)
# ==============================================================================
def render_auth_page():
    col_l, col_c, col_r = st.columns([1, 1.35, 1])
    with col_c:
        st.markdown(
            """
            <div class="cyber-header" style="text-align:center; margin-top: 24px;">
                <h1 style="margin:0; color:#60a5fa; letter-spacing:1px;">🗺️ QUESTMAP AI</h1>
                <p style="margin:6px 0 0 0; color:#93c5fd; font-size:0.95rem;">
                    Level Up Your Learning • AI-Generated Study Worlds & Boss Quizzes
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        tab_login, tab_register = st.tabs(["🔐 Player Login", "✨ New Account"])

        with tab_login:
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Enter your username")
                password = st.text_input("Password", type="password", placeholder="Enter your password")
                submitted = st.form_submit_button("Enter Study World →", use_container_width=True)
                if submitted:
                    user = authenticate_user(username, password)
                    if user:
                        st.session_state["user_id"] = user["id"]
                        st.session_state["nav_page"] = "Game Map"
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

        with tab_register:
            with st.form("register_form"):
                new_user = st.text_input("Choose Username", placeholder="e.g. cyber_knight")
                new_pass = st.text_input("Choose Password", type="password", placeholder="Min 4 characters")
                confirm_pass = st.text_input("Confirm Password", type="password")
                reg_submit = st.form_submit_button("Create Account", use_container_width=True)
                if reg_submit:
                    if new_pass != confirm_pass:
                        st.error("Passwords do not match.")
                    else:
                        ok, msg = register_user(new_user, new_pass)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)


# ==============================================================================
# TOP-LEFT SIDEBAR MENU (☰)
# ==============================================================================
def render_sidebar(user: dict, study_map: dict | None):
    with st.sidebar:
        st.markdown(
            """
            <div style="padding: 8px 4px 12px 4px; border-bottom: 1px solid #1e3a8a; margin-bottom: 14px;">
                <h2 style="margin:0; font-size:1.25rem; color:#60a5fa;">☰ QUESTMAP MENU</h2>
                <span style="font-size:0.8rem; color:#93c5fd;">Player: <b>{}</b></span>
            </div>
            """.format(user["full_name"] or user["username"]),
            unsafe_allow_html=True,
        )

        # Navigation Buttons
        if st.button("🗺️  Game Map", use_container_width=True):
            st.session_state["nav_page"] = "Game Map"
            st.rerun()

        if st.button("📊  Status & Analytics", use_container_width=True):
            st.session_state["nav_page"] = "Status"
            st.rerun()

        if st.button("👤  Account Details", use_container_width=True):
            st.session_state["nav_page"] = "Account"
            st.rerun()

        st.markdown("---")

        # Delete existing map to create a new one
        st.markdown("**Map Controls**")
        if study_map:
            if st.button("🗑️  Delete Existing Map to Create", use_container_width=True):
                st.session_state["confirm_delete_map"] = True

            if st.session_state.get("confirm_delete_map"):
                st.warning("Delete your current roadmap and all level progress?")
                c1, c2 = st.columns(2)
                if c1.button("Yes, Delete", use_container_width=True):
                    delete_user_map(user["id"])
                    st.session_state["confirm_delete_map"] = False
                    st.session_state["selected_level"] = None
                    st.session_state["nav_page"] = "Game Map"
                    st.rerun()
                if c2.button("Cancel", use_container_width=True):
                    st.session_state["confirm_delete_map"] = False
                    st.rerun()
        else:
            st.caption("No active map yet. Fill out the planner to generate one.")

        st.markdown("---")

        # Gemini API Key override (handy if deploying without .env)
        if not get_gemini_api_key():
            api_input = st.text_input("🔑 Gemini API Key", type="password", placeholder="Paste AIza... key")
            if api_input:
                st.session_state["user_api_key"] = api_input
                st.rerun()
        else:
            st.caption("🟢 Gemini AI Connected")

        if st.button("🚪  Logout", use_container_width=True):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()


# ==============================================================================
# ONBOARDING: CREATE A MAP OF YOUR PLAN
# ==============================================================================
def render_create_map_page(user: dict):
    st.markdown(render_onboarding_backdrop_svg(), unsafe_allow_html=True)

    col1, col2, col3 = st.columns([0.6, 2.2, 0.6])
    with col2:
        st.markdown('<div class="cyber-card">', unsafe_allow_html=True)
        st.subheader("🧭 Configure Your Learning Quest")
        st.caption("Tell the AI about yourself and your target goal so it can generate your game levels.")

        with st.form("create_map_form"):
            c_a, c_b = st.columns([2, 1])
            full_name = c_a.text_input("Your Name", value=user["full_name"] or "", placeholder="e.g. Praneeth")
            age = c_b.number_input("Your Age", min_value=8, max_value=100, value=user["age"] or 19)

            goal = st.text_input(
                "What plan / exam / skill are you preparing for?",
                placeholder="e.g. Cisco CCNA Networking, Python Data Structures & Algorithms, Cyber Security Basics...",
            )

            c_c, c_d = st.columns(2)
            current_level = c_c.selectbox("Current Experience Level", ["Beginner", "Intermediate", "Advanced"])
            timeline = c_d.text_input("Target Timeline", placeholder="e.g. 4 Weeks, 2 Months, 60 Days")

            submit_map = st.form_submit_button("⚡ Generate My Interactive Game Map", use_container_width=True)

            if submit_map:
                if not full_name.strip() or not goal.strip() or not timeline.strip():
                    st.error("Please fill in your Name, Study Plan/Goal, and Target Timeline.")
                else:
                    with st.spinner("🤖 Gemini AI is designing your custom game world and levels..."):
                        try:
                            generate_and_save_roadmap(
                                user_id=user["id"],
                                full_name=full_name,
                                age=age,
                                goal=goal,
                                current_level=current_level,
                                timeline=timeline,
                            )
                            st.session_state["selected_level"] = 1
                            st.rerun()
                        except Exception as e:
                            st.error(f"Could not generate map: {e}")

        st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# MAIN GAME MAP + LEVEL QUEST ARENA (STUDY NOTES + 18-Q QUIZ + 70% LOCK)
# ==============================================================================
def render_game_map_page(user: dict, study_map: dict, levels: list[dict]):
    completed_count = sum(1 for l in levels if l["is_completed"] == 1)
    total_count = len(levels)

    st.markdown(
        f"""
        <div class="cyber-header">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                <div>
                    <h2 style="margin:0; color:#60a5fa;">🗺️ {study_map['goal']}</h2>
                    <p style="margin:4px 0 0 0; color:#93c5fd; font-size:0.9rem;">
                        Player: <b>{user['full_name'] or user['username']}</b> • Rank: <b>{study_map['current_level']}</b> • Timeline: <b>{study_map['timeline']}</b>
                    </p>
                </div>
                <div style="text-align:right;">
                    <span style="background:#1d4ed8; color:#fff; padding:6px 14px; border-radius:20px; font-weight:bold; font-size:0.9rem;">
                        Progress: {completed_count} / {total_count} Levels
                    </span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.get("selected_level") is None:
        first_active = next((l["level_number"] for l in levels if l["is_completed"] == 0), 1)
        st.session_state["selected_level"] = first_active

    selected_num = st.session_state["selected_level"]

    # 1. Interactive SVG Game World Map
    st.markdown(render_game_map_svg(levels, selected_num), unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # 2. Level Stage Selector & Topic Preview Grid (All future level topics visible!)
    st.subheader("🎮 Campaign Stages (Select an Unlocked Level)")
    cols = st.columns(2)
    for idx, lvl in enumerate(levels):
        unlocked = is_level_unlocked(levels, lvl["level_number"])
        completed = lvl["is_completed"] == 1
        card_cls = "level-card-completed" if completed else ("level-card-unlocked" if unlocked else "level-card-locked")
        status_icon = "✅" if completed else ("🔵" if unlocked else "🔒")

        with cols[idx % 2]:
            st.markdown(
                f"""
                <div class="{card_cls}">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <strong style="color:#f8fafc; font-size:1.02rem;">{status_icon} Level {lvl['level_number']}: {lvl['title']}</strong>
                        <span style="color:#60a5fa; font-size:0.82rem; font-family:monospace;">Best Quiz: {lvl['best_quiz_score']:.0f}%</span>
                    </div>
                    <p style="margin:6px 0 0 0; color:#cbd5e1; font-size:0.88rem;">{lvl['short_description']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if unlocked:
                btn_label = f"▶ Enter Level {lvl['level_number']}" if selected_num != lvl["level_number"] else f"📍 Viewing Level {lvl['level_number']}"
                if st.button(btn_label, key=f"sel_lvl_{lvl['level_number']}", use_container_width=True):
                    st.session_state["selected_level"] = lvl["level_number"]
                    st.rerun()
            else:
                st.button(
                    f"🔒 Complete Level {lvl['level_number'] - 1} to Unlock",
                    key=f"lock_lvl_{lvl['level_number']}",
                    disabled=True,
                    use_container_width=True,
                )

    # 3. Active Level Arena (AI Study Notes + 18-Question Quiz + 70% Gated Completion)
    active_lvl = next((l for l in levels if l["level_number"] == selected_num), None)
    if active_lvl and is_level_unlocked(levels, active_lvl["level_number"]):
        st.markdown("---")
        st.markdown(
            f"## ⚔️ Level {active_lvl['level_number']} Arena: {active_lvl['title']}"
        )

        with st.spinner("🤖 Loading AI Study Guide & 18-Question Boss Quiz from Gemini..."):
            try:
                study_notes, questions = ensure_level_content_and_quiz(
                    active_lvl, study_map["goal"], study_map["current_level"]
                )
            except Exception as e:
                st.error(f"Error generating level module: {e}")
                return

        tab_notes, tab_quiz = st.tabs([
            "📖 Study Briefing (AI Notes)",
            f"📝 Level Quiz ({len(questions)} Questions • 70% Required)",
        ])

        with tab_notes:
            st.markdown('<div class="cyber-card">', unsafe_allow_html=True)
            st.markdown(study_notes)
            st.markdown("</div>", unsafe_allow_html=True)

        with tab_quiz:
            st.info(
                f"Score **70% or higher** on this {len(questions)}-question quiz to unlock the **Mark Level Completed** toggle. "
                f"Your current best score: **{active_lvl['best_quiz_score']:.1f}%**"
            )

            with st.form(key=f"quiz_form_{active_lvl['id']}"):
                user_answers = {}
                for idx, q in enumerate(questions, start=1):
                    st.markdown(f"**Q{idx}. {q['question_text']}**")
                    options_map = {
                        "A": f"A) {q['option_a']}",
                        "B": f"B) {q['option_b']}",
                        "C": f"C) {q['option_c']}",
                        "D": f"D) {q['option_d']}",
                    }
                    choice = st.radio(
                        f"Select answer for Q{idx}",
                        options=list(options_map.keys()),
                        format_func=lambda k, m=options_map: m[k],
                        index=None,
                        key=f"q_{active_lvl['id']}_{q['id']}",
                        label_visibility="collapsed",
                    )
                    user_answers[q["id"]] = choice
                    st.markdown("<hr style='border-color:#1e3a8a; opacity:0.35;'>", unsafe_allow_html=True)

                submit_quiz = st.form_submit_button("🎯 Submit Quiz & Evaluate Score", use_container_width=True)

            if submit_quiz:
                unanswered = sum(1 for v in user_answers.values() if v is None)
                if unanswered > 0:
                    st.warning(f"Please answer all questions before submitting ({unanswered} remaining).")
                else:
                    correct_hits = 0
                    results_detail = []
                    for idx, q in enumerate(questions, start=1):
                        picked = user_answers[q["id"]]
                        is_right = picked == q["correct_option"]
                        if is_right:
                            correct_hits += 1
                        results_detail.append((idx, q, picked, is_right))

                    score_pct = round((correct_hits / len(questions)) * 100.0, 1)
                    new_best = max(active_lvl["best_quiz_score"], score_pct)
                    passed = 1 if new_best >= 70.0 else 0

                    with get_conn() as conn:
                        conn.execute(
                            "UPDATE levels SET best_quiz_score = ?, quiz_passed = ? WHERE id = ?",
                            (new_best, passed, active_lvl["id"]),
                        )

                    st.session_state[f"last_quiz_results_{active_lvl['id']}"] = {
                        "score": score_pct,
                        "correct": correct_hits,
                        "total": len(questions),
                        "details": results_detail,
                    }
                    st.rerun()

            # Show latest quiz review if available
            last_res = st.session_state.get(f"last_quiz_results_{active_lvl['id']}")
            if last_res:
                if last_res["score"] >= 70.0:
                    st.success(
                        f"🎉 Passed! You scored **{last_res['score']}%** ({last_res['correct']}/{last_res['total']}). "
                        "The 'Mark Completed' toggle below is now UNLOCKED!"
                    )
                else:
                    st.error(
                        f"You scored **{last_res['score']}%** ({last_res['correct']}/{last_res['total']}). "
                        "You need at least **70%** to unlock completion. Review the explanations below and retry!"
                    )

                with st.expander("🔍 Review Question-by-Question Answers & Explanations", expanded=False):
                    for idx, q, picked, is_right in last_res["details"]:
                        icon = "✅" if is_right else "❌"
                        st.markdown(
                            f"{icon} **Q{idx}:** Your answer: `{picked}` | Correct: `{q['correct_option']}` — *{q['explanation']}*"
                        )

        # 4. Completion Toggle (Strictly Locked until Quiz Score >= 70%)
        st.markdown("### 🏁 Level Completion Gate")
        can_complete = active_lvl["quiz_passed"] == 1 or active_lvl["best_quiz_score"] >= 70.0

        if not can_complete:
            st.checkbox(
                f"🔒 Mark Level {active_lvl['level_number']} as Completed (Locked — Pass quiz with 70%+ first | Best: {active_lvl['best_quiz_score']:.0f}%)",
                value=False,
                disabled=True,
                key=f"locked_chk_{active_lvl['id']}",
            )
        else:
            checked = st.checkbox(
                f"✅ Mark Level {active_lvl['level_number']} as Completed (Unlocks Level {active_lvl['level_number'] + 1})",
                value=bool(active_lvl["is_completed"]),
                key=f"unlocked_chk_{active_lvl['id']}",
            )
            if checked != bool(active_lvl["is_completed"]):
                with get_conn() as conn:
                    conn.execute(
                        "UPDATE levels SET is_completed = ? WHERE id = ?",
                        (1 if checked else 0, active_lvl["id"]),
                    )
                if checked and active_lvl["level_number"] < len(levels):
                    st.session_state["selected_level"] = active_lvl["level_number"] + 1
                st.rerun()


# ==============================================================================
# STATUS & PLOTLY ANALYTICS PAGE
# ==============================================================================
def render_status_page(user: dict, study_map: dict | None, levels: list[dict]):
    st.markdown(
        """
        <div class="cyber-header">
            <h2 style="margin:0; color:#60a5fa;">📊 Player Status & Performance Analytics</h2>
            <p style="margin:4px 0 0 0; color:#93c5fd;">Live analysis of your completed levels and quiz mastery</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not study_map or not levels:
        st.info("No active study map found. Create a roadmap first to view your analytics!")
        return

    total_levels = len(levels)
    completed_levels = sum(1 for l in levels if l["is_completed"] == 1)
    passed_quizzes = sum(1 for l in levels if l["best_quiz_score"] >= 70.0)
    attempted_scores = [l["best_quiz_score"] for l in levels if l["best_quiz_score"] > 0]
    avg_score = sum(attempted_scores) / len(attempted_scores) if attempted_scores else 0.0
    completion_pct = (completed_levels / total_levels) * 100.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Levels Completed", f"{completed_levels} / {total_levels}")
    m2.metric("Campaign Completion", f"{completion_pct:.1f}%")
    m3.metric("Avg Quiz Score", f"{avg_score:.1f}%")
    m4.metric("Quizzes Passed (≥70%)", f"{passed_quizzes} / {total_levels}")

    st.markdown("<br>", unsafe_allow_html=True)

    level_labels = [f"L{l['level_number']}: {l['title'][:18]}" for l in levels]
    scores = [l["best_quiz_score"] for l in levels]
    comp_status = [100 if l["is_completed"] == 1 else 0 for l in levels]
    bar_colors = [
        "#22d3ee" if l["is_completed"] == 1 else ("#3b82f6" if l["best_quiz_score"] >= 70 else "#1e3a8a")
        for l in levels
    ]

    fig = make_subplots(
        rows=1,
        cols=2,
        column_widths=[0.68, 0.32],
        subplot_titles=("Quiz Score (%) & Completion by Level", "Overall Map Completion"),
        specs=[[{"type": "xy"}, {"type": "domain"}]],
    )

    # Bar chart of Quiz Scores per Level
    fig.add_trace(
        go.Bar(
            x=level_labels,
            y=scores,
            name="Best Quiz Score (%)",
            marker_color=bar_colors,
            text=[f"{s:.0f}%" for s in scores],
            textposition="outside",
        ),
        row=1,
        col=1,
    )

    # Line showing Completed Levels (100% = Done, 0% = Pending)
    fig.add_trace(
        go.Scatter(
            x=level_labels,
            y=comp_status,
            mode="lines+markers",
            name="Level Completed (100=Yes)",
            line=dict(color="#60a5fa", width=3),
            marker=dict(size=9, color="#93c5fd"),
        ),
        row=1,
        col=1,
    )

    # 70% Pass Threshold Line
    fig.add_hline(
        y=70,
        line_dash="dash",
        line_color="#f59e0b",
        annotation_text="70% Unlock Threshold",
        annotation_position="top left",
        row=1,
        col=1,
    )

    # Donut Chart of Completed vs Remaining Levels
    fig.add_trace(
        go.Pie(
            labels=["Completed", "Remaining"],
            values=[completed_levels, max(0, total_levels - completed_levels)],
            hole=0.62,
            marker=dict(colors=["#2563eb", "#0f172a"], line=dict(color="#3b82f6", width=2)),
            textinfo="label+percent",
        ),
        row=1,
        col=2,
    )

    fig.update_layout(
        paper_bgcolor="#070d1f",
        plot_bgcolor="#0b132b",
        font=dict(color="#e2e8f0"),
        height=440,
        margin=dict(t=55, b=40, l=40, r=30),
        legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.35),
        yaxis=dict(range=[0, 115], gridcolor="#1e3a8a"),
    )

    st.plotly_chart(fig, use_container_width=True)


# ==============================================================================
# ACCOUNT DETAILS PAGE
# ==============================================================================
def render_account_page(user: dict, study_map: dict | None, levels: list[dict]):
    st.markdown(
        """
        <div class="cyber-header">
            <h2 style="margin:0; color:#60a5fa;">👤 Player Account Details</h2>
            <p style="margin:4px 0 0 0; color:#93c5fd;">Profile credentials and active study campaign summary</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns([1.3, 1])
    with col1:
        st.markdown('<div class="cyber-card">', unsafe_allow_html=True)
        st.subheader("Basic Profile Information")
        st.markdown(f"**Username:** `{user['username']}`")
        st.markdown(f"**Full Name:** {user['full_name'] or 'Not set yet'}")
        st.markdown(f"**Age:** {user['age'] if user['age'] else 'Not set yet'}")
        st.markdown(f"**Member Since:** {user['created_at']}")

        if study_map:
            done = sum(1 for l in levels if l["is_completed"] == 1)
            st.markdown("---")
            st.markdown(f"**Active Study Plan:** {study_map['goal']}")
            st.markdown(f"**Skill Tier:** {study_map['current_level']} | **Timeline:** {study_map['timeline']}")
            st.markdown(f"**Levels Cleared:** {done} / {len(levels)}")

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🚪 Logout of Account", use_container_width=True):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# MAIN ROUTER
# ==============================================================================
def main():
    user_id = st.session_state.get("user_id")
    if not user_id:
        render_auth_page()
        return

    user = get_user_by_id(user_id)
    if not user:
        st.session_state.clear()
        st.rerun()
        return

    study_map, levels = get_active_map(user["id"])
    render_sidebar(user, study_map)

    nav_page = st.session_state.get("nav_page", "Game Map")

    if nav_page == "Status":
        render_status_page(user, study_map, levels)
    elif nav_page == "Account":
        render_account_page(user, study_map, levels)
    else:
        if not study_map:
            render_create_map_page(user)
        else:
            render_game_map_page(user, study_map, levels)


if __name__ == "__main__":
    main()
