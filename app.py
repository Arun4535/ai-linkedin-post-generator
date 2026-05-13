import json
import os
import re
from html import escape

import anthropic
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv


load_dotenv()

APP_TITLE = "PostCraft"
MODEL_NAME = "claude-sonnet-4-20250514"
MAX_LINKEDIN_CHARS = 3000

SYSTEM_PROMPT = (
    "You are a viral LinkedIn content strategist. Generate 3 distinct LinkedIn post "
    "variations based on the topic, tone, and goal provided. Return ONLY valid JSON "
    "with this structure: {posts: [{hook: string, body: string, cta: string, "
    "hashtags: [string], style: string, estimated_reach: string}]}. Each post must "
    "have a different style: one storytelling, one listicle, one bold insight. "
    "No markdown, no extra text, raw JSON only."
)


st.set_page_config(
    page_title="PostCraft | AI LinkedIn Post Generator",
    page_icon="PC",
    layout="wide",
    initial_sidebar_state="expanded",
)


st.markdown(
    """
    <style>
    :root {
        --postcraft-bg: #07111f;
        --postcraft-panel: #101827;
        --postcraft-panel-2: #111f33;
        --postcraft-text: #eef5ff;
        --postcraft-muted: #9fb0c5;
        --postcraft-blue: #0A66C2;
        --postcraft-blue-soft: rgba(10, 102, 194, 0.18);
        --postcraft-gold: #f4c542;
        --postcraft-red: #ff5c7a;
        --postcraft-border: rgba(255, 255, 255, 0.10);
    }

    .stApp {
        background:
            radial-gradient(circle at top left, rgba(10, 102, 194, 0.22), transparent 32rem),
            linear-gradient(135deg, #07111f 0%, #0b1322 52%, #07111f 100%);
        color: var(--postcraft-text);
    }

    [data-testid="stSidebar"] {
        background: #0a1424;
        border-right: 1px solid var(--postcraft-border);
    }

    [data-testid="stSidebar"] * {
        color: var(--postcraft-text);
    }

    .block-container {
        padding-top: 2.1rem;
        padding-bottom: 3rem;
    }

    .hero {
        border-bottom: 1px solid var(--postcraft-border);
        margin-bottom: 1.6rem;
        padding-bottom: 1.1rem;
    }

    .brand-row {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 0.45rem;
    }

    .brand-mark {
        background: linear-gradient(135deg, #0A66C2, #39a0ff);
        border-radius: 8px;
        box-shadow: 0 16px 34px rgba(10, 102, 194, 0.25);
        color: #ffffff;
        display: inline-grid;
        font-weight: 900;
        height: 44px;
        letter-spacing: 0;
        place-items: center;
        width: 44px;
    }

    .hero h1 {
        color: var(--postcraft-text);
        font-size: clamp(2.2rem, 5vw, 4.8rem);
        font-weight: 900;
        letter-spacing: 0;
        line-height: 0.95;
        margin: 0;
    }

    .hero p {
        color: var(--postcraft-muted);
        font-size: 1.08rem;
        margin: 0.55rem 0 0;
        max-width: 760px;
    }

    .stTextInput input, .stSelectbox div[data-baseweb="select"] > div {
        background: #0d1829;
        border: 1px solid var(--postcraft-border);
        border-radius: 8px;
        color: var(--postcraft-text);
    }

    .stButton > button {
        background: #0A66C2;
        border: 1px solid #2f8eee;
        border-radius: 8px;
        color: white;
        font-weight: 800;
        min-height: 3rem;
        transition: all 140ms ease;
        width: 100%;
    }

    .stButton > button:hover {
        background: #0d79e5;
        border-color: #71b7ff;
        box-shadow: 0 12px 28px rgba(10, 102, 194, 0.22);
        color: white;
    }

    .section-label {
        color: var(--postcraft-muted);
        font-size: 0.8rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        margin: 1.25rem 0 0.45rem;
        text-transform: uppercase;
    }

    .empty-state {
        background: rgba(16, 24, 39, 0.78);
        border: 1px solid var(--postcraft-border);
        border-radius: 8px;
        color: var(--postcraft-muted);
        padding: 1.35rem;
    }

    .tip-box {
        background: rgba(10, 102, 194, 0.12);
        border: 1px solid rgba(10, 102, 194, 0.32);
        border-radius: 8px;
        margin: 0.6rem 0;
        padding: 0.8rem 0.85rem;
    }

    .tip-box strong {
        color: #ffffff;
        display: block;
        margin-bottom: 0.2rem;
    }

    .tip-box span {
        color: var(--postcraft-muted);
        font-size: 0.92rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def extract_json(raw_text: str) -> dict:
    """Parse Claude's response and recover if a provider wrapper sneaks in."""
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw_text, flags=re.DOTALL)
        if not match:
            raise ValueError("Claude returned a response that was not JSON.")
        return json.loads(match.group(0))


def normalize_posts(payload: dict) -> list[dict]:
    posts = payload.get("posts")
    if not isinstance(posts, list) or len(posts) == 0:
        raise ValueError("Claude returned JSON, but it did not include a posts list.")

    normalized = []
    for post in posts[:3]:
        if not isinstance(post, dict):
            continue

        hashtags = post.get("hashtags", [])
        if isinstance(hashtags, str):
            hashtags = [tag.strip() for tag in hashtags.split() if tag.strip()]
        if not isinstance(hashtags, list):
            hashtags = []

        normalized.append(
            {
                "hook": str(post.get("hook", "")).strip(),
                "body": str(post.get("body", "")).strip(),
                "cta": str(post.get("cta", "")).strip(),
                "hashtags": [str(tag).strip() for tag in hashtags if str(tag).strip()],
                "style": str(post.get("style", "LinkedIn Post")).strip() or "LinkedIn Post",
                "estimated_reach": str(post.get("estimated_reach", "Reach estimate unavailable")).strip()
                or "Reach estimate unavailable",
            }
        )

    if len(normalized) == 0:
        raise ValueError("Claude returned posts, but they were empty.")

    return normalized


def build_user_prompt(topic: str, tone: str, goal: str) -> str:
    return (
        f"Topic: {topic}\n"
        f"Tone: {tone}\n"
        f"Goal: {goal}\n\n"
        "Generate the 3 LinkedIn post variations now."
    )


def get_api_key() -> str | None:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if api_key:
        return api_key

    try:
        return st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:
        return None


def generate_posts(topic: str, tone: str, goal: str) -> list[dict]:
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is missing. Add it to your .env file or Streamlit secrets.")

    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model=MODEL_NAME,
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": build_user_prompt(topic=topic, tone=tone, goal=goal),
            }
        ],
    )

    raw_text = "".join(
        block.text for block in message.content if getattr(block, "type", None) == "text"
    ).strip()

    if not raw_text:
        raise ValueError("Claude returned an empty response.")

    return normalize_posts(extract_json(raw_text))


def full_post_text(post: dict) -> str:
    parts = [post["hook"], post["body"], post["cta"]]
    text = "\n\n".join(part for part in parts if part)
    if post["hashtags"]:
        text = f"{text}\n\n{' '.join(post['hashtags'])}"
    return text.strip()


def recommended_index(posts: list[dict]) -> int:
    for index, post in enumerate(posts):
        style = post["style"].lower()
        if "story" in style and len(full_post_text(post)) <= MAX_LINKEDIN_CHARS:
            return index

    for index, post in enumerate(posts):
        if len(full_post_text(post)) <= MAX_LINKEDIN_CHARS:
            return index

    return 0


def copy_card(post: dict, index: int, is_recommended: bool) -> None:
    text = full_post_text(post)
    char_count = len(text)
    count_class = "danger" if char_count > MAX_LINKEDIN_CHARS else "ok"
    hashtags = " ".join(post["hashtags"]) if post["hashtags"] else "No hashtags returned"
    border_color = "#f4c542" if is_recommended else "rgba(255, 255, 255, 0.12)"
    card_shadow = "0 0 0 1px rgba(244, 197, 66, 0.35), 0 20px 44px rgba(244, 197, 66, 0.08)" if is_recommended else "none"
    recommended_badge = "<span class='recommended'>Recommended</span>" if is_recommended else ""
    safe_text = escape(text).replace("\n", "<br>")
    safe_hashtags = escape(hashtags)
    js_text = json.dumps(text)

    components.html(
        f"""
        <div class="post-card" style="border-color:{border_color}; box-shadow:{card_shadow};">
            <div class="topline">
                <span class="style-badge">{escape(post["style"])}</span>
                {recommended_badge}
            </div>
            <div class="post-text">{safe_text}</div>
            <div class="meta-row">
                <span class="reach">{escape(post["estimated_reach"])}</span>
                <span class="count {count_class}">{char_count}/{MAX_LINKEDIN_CHARS}</span>
            </div>
            <div class="hashtags">{safe_hashtags}</div>
            <button id="copy-{index}" class="copy-button" type="button">Copy post</button>
            <div id="copied-{index}" class="copied" aria-live="polite"></div>
        </div>
        <script>
        const button{index} = document.getElementById("copy-{index}");
        const copied{index} = document.getElementById("copied-{index}");
        button{index}.addEventListener("click", async () => {{
            try {{
                await navigator.clipboard.writeText({js_text});
                copied{index}.textContent = "Copied to clipboard";
                button{index}.textContent = "Copied";
                setTimeout(() => {{
                    copied{index}.textContent = "";
                    button{index}.textContent = "Copy post";
                }}, 1800);
            }} catch (error) {{
                copied{index}.textContent = "Copy failed. Select the text and copy manually.";
            }}
        }});
        </script>
        <style>
        body {{
            margin: 0;
            background: transparent;
            color: #eef5ff;
            font-family: "Source Sans Pro", Arial, sans-serif;
        }}

        .post-card {{
            background: linear-gradient(180deg, rgba(17, 31, 51, 0.98), rgba(11, 19, 34, 0.98));
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 8px;
            min-height: 620px;
            padding: 18px;
        }}

        .topline, .meta-row {{
            align-items: center;
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            justify-content: space-between;
        }}

        .style-badge {{
            background: rgba(10, 102, 194, 0.2);
            border: 1px solid rgba(10, 102, 194, 0.52);
            border-radius: 999px;
            color: #b9dcff;
            font-size: 12px;
            font-weight: 800;
            letter-spacing: 0;
            padding: 6px 10px;
        }}

        .recommended {{
            background: rgba(244, 197, 66, 0.16);
            border: 1px solid rgba(244, 197, 66, 0.58);
            border-radius: 999px;
            color: #ffe28a;
            font-size: 12px;
            font-weight: 900;
            padding: 6px 10px;
        }}

        .post-text {{
            color: #f4f8ff;
            font-size: 15px;
            line-height: 1.55;
            margin: 18px 0;
            min-height: 360px;
            overflow-wrap: anywhere;
            white-space: normal;
        }}

        .reach {{
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 999px;
            color: #d9e9ff;
            font-size: 12px;
            font-weight: 800;
            padding: 6px 10px;
        }}

        .count {{
            border-radius: 999px;
            font-size: 12px;
            font-weight: 900;
            padding: 6px 10px;
        }}

        .count.ok {{
            background: rgba(41, 204, 151, 0.14);
            border: 1px solid rgba(41, 204, 151, 0.38);
            color: #84f5cf;
        }}

        .count.danger {{
            background: rgba(255, 92, 122, 0.14);
            border: 1px solid rgba(255, 92, 122, 0.48);
            color: #ff9aae;
        }}

        .hashtags {{
            color: #9fb0c5;
            font-size: 13px;
            line-height: 1.45;
            margin: 14px 0 16px;
            min-height: 40px;
            overflow-wrap: anywhere;
        }}

        .copy-button {{
            background: #0A66C2;
            border: 1px solid #2f8eee;
            border-radius: 8px;
            color: white;
            cursor: pointer;
            font-size: 14px;
            font-weight: 900;
            min-height: 42px;
            width: 100%;
        }}

        .copy-button:hover {{
            background: #0d79e5;
        }}

        .copied {{
            color: #84f5cf;
            font-size: 12px;
            font-weight: 800;
            min-height: 18px;
            padding-top: 8px;
            text-align: center;
        }}
        </style>
        """,
        height=690,
    )


with st.sidebar:
    st.markdown("## Tips for viral posts")
    tips = [
        ("Lead with tension", "Open with a specific problem, surprise, or contrarian lesson."),
        ("Make it skimmable", "Use short paragraphs, clear rhythm, and a visible takeaway."),
        ("Add lived proof", "Concrete examples beat broad advice every time."),
        ("End with momentum", "Ask a simple question or invite a useful reply."),
    ]
    for title, body in tips:
        st.markdown(
            f"<div class='tip-box'><strong>{title}</strong><span>{body}</span></div>",
            unsafe_allow_html=True,
        )
    st.markdown("---")
    st.caption("PostCraft uses Claude to draft three strategic angles, then helps you pick and copy the strongest one.")


st.markdown(
    """
    <div class="hero">
        <div class="brand-row">
            <div class="brand-mark">PC</div>
            <h1>PostCraft</h1>
        </div>
        <p>Generate polished LinkedIn post variations built around a hook, body, CTA, hashtags, and reach estimate.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


with st.form("postcraft_form"):
    left, middle, right = st.columns([1.4, 1, 1])
    with left:
        topic = st.text_input(
            "Topic",
            placeholder="Example: What I learned building my first RAG chatbot",
        )
    with middle:
        tone = st.selectbox(
            "Tone",
            ["Professional", "Casual", "Bold", "Storytelling"],
        )
    with right:
        goal = st.selectbox(
            "Goal",
            ["Share a learning", "Announce a project", "Grow followers", "Show expertise"],
        )

    submitted = st.form_submit_button("Generate Posts", use_container_width=True)


if "posts" not in st.session_state:
    st.session_state.posts = []


if submitted:
    if not topic.strip():
        st.warning("Add a topic first so Claude has something concrete to work with.")
    else:
        with st.spinner("Crafting three LinkedIn-ready variations..."):
            try:
                st.session_state.posts = generate_posts(topic.strip(), tone, goal)
                st.success("Generated 3 post variations.")
            except anthropic.APIError as exc:
                st.session_state.posts = []
                st.error(f"Claude API error: {exc}")
            except (json.JSONDecodeError, ValueError, RuntimeError) as exc:
                st.session_state.posts = []
                st.error(str(exc))
            except Exception as exc:
                st.session_state.posts = []
                st.error(f"Something went wrong while generating posts: {exc}")


if st.session_state.posts:
    st.markdown("<div class='section-label'>Generated posts</div>", unsafe_allow_html=True)
    recommended = recommended_index(st.session_state.posts)
    columns = st.columns(3)
    for index, post in enumerate(st.session_state.posts[:3]):
        with columns[index]:
            copy_card(post, index, index == recommended)
else:
    st.markdown(
        """
        <div class="empty-state">
            Enter a topic, choose a tone and goal, then generate three distinct LinkedIn post directions.
        </div>
        """,
        unsafe_allow_html=True,
    )
