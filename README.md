SuperMail (local prototype)

Built in collaboration with GPT-5.

Quick-start

1) Install deps (in a venv recommended):
   pip install -r requirements.txt

2) Gmail OAuth setup:
   - In Google Cloud Console, create a project, enable Gmail API
   - Create OAuth client for Desktop app and download credentials.json
   - Place credentials.json in this folder

3) Configure AI provider and keys (bring your own API key):
   - Create a .env file in this folder with one of the following:

     OpenAI example:
       OPENAI_API_KEY=sk-...
       AI_PROVIDER=openai
       # Optional:
       # OPENAI_MODEL=gpt-4o-mini

     Anthropic example:
       ANTHROPIC_API_KEY=sk-ant-...
       AI_PROVIDER=anthropic
       # Optional:
       # ANTHROPIC_MODEL=claude-3-5-sonnet-20240620

   - If AI_PROVIDER is not set, the app will auto-detect the provider based on which API key is present.

4) Run
   - Auto-detect provider/model from environment:
     python -m supermail.main --max 20
   - Or specify explicitly:
     python -m supermail.main --max 20 --provider openai --model gpt-4o-mini
     python -m supermail.main --max 20 --provider anthropic --model claude-3-5-sonnet-20240620

Notes
- First run opens a browser for Gmail OAuth; token is stored in token.json next to credentials.json
- This is a local prototype; no background server, no Pub/Sub. It polls recent emails and summarizes them.
- AI providers supported: OpenAI and Anthropic. You supply your own API key; nothing is hard-coded.

Open Source

This project is intended for open-source release. Feel free to fork, modify, and contribute.
