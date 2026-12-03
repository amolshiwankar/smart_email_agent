# Streamlit AI Email Assistant

This converts the uploaded LangGraph email workflow into a Streamlit web UI.

## Features
- Enter an email request in plain language.
- Extract recipient and purpose using Groq structured output.
- Generate a subject and body.
- Review the draft in Streamlit.
- Approve before sending, or provide feedback to revise it.
- Email credentials are read from environment variables, not hard-coded.

## Setup (Windows)

1. Install Python 3.10 or newer.
2. Open Command Prompt or PowerShell in this folder.
3. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .venv\\Scripts\\activate
   ```

4. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env` and fill in:
   - `GROQ_API_KEY`
   - `SMTP_EMAIL`
   - `SMTP_APP_PASSWORD`
   - Optionally `GROQ_MODEL`

6. Start Streamlit:

   ```powershell
   streamlit run app.py
   ```

## Gmail setup
Use a Google App Password with 2-Step Verification enabled. Do not use your normal Gmail password.
Never commit `.env` to Git or share it.

## Workflow
User request -> detail extraction -> email drafting -> human review -> revise or approve -> send.

The application uses LangGraph's in-memory checkpointer. Pending workflow state is held in server memory;
restarting the Streamlit process clears pending drafts.

## Security note
The original uploaded `send_email.py` contained a hard-coded SMTP credential. This version removes
hard-coded credentials and reads them from `.env`. If the uploaded credential was real, revoke it
and create a new Google App Password before using this app.
