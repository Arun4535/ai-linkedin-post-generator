# PostCraft

PostCraft is a Streamlit web app that generates three LinkedIn post variations using the Anthropic Claude API.

## Features

- Topic input
- Tone selector: Professional, Casual, Bold, Storytelling
- Goal selector: Share a learning, Announce a project, Grow followers, Show expertise
- Claude-powered generation with `claude-sonnet-4-20250514`
- Three post cards displayed side by side
- Style badge, estimated reach badge, hashtags, and character count
- Recommended post highlighted with a gold border
- One-click copy button for each generated post
- Dark professional UI with LinkedIn blue accents

## Setup

1. Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create your environment file:

```bash
copy .env.example .env
```

4. Add your Anthropic API key to `.env`:

```env
ANTHROPIC_API_KEY=your_real_key_here
```

## Run Locally

```bash
streamlit run app.py
```

Open the local URL Streamlit prints in your terminal, usually:

```text
http://localhost:8502
```

PostCraft includes `.streamlit/config.toml`, so running from this folder uses port `8502` by default. This avoids collisions with other local Streamlit apps.

## Deploy to Streamlit Cloud

1. Push this project to a GitHub repository.
2. Go to [Streamlit Cloud](https://streamlit.io/cloud).
3. Create a new app and select your repository.
4. Set the main file path to:

```text
app.py
```

5. Add your Anthropic API key in Streamlit Cloud:
   - Open the app settings.
   - Go to Secrets.
   - Add:

```toml
ANTHROPIC_API_KEY = "your_real_key_here"
```

6. Deploy the app.

PostCraft loads `ANTHROPIC_API_KEY` from `.env` locally and from the environment in deployed environments.
