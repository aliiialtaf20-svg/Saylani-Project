# CivicEye AI

A Python + Streamlit educational prototype for citizen complaints and public-safety issue management.

## Features
- Citizen registration and login
- Submit gas, fire, water, electricity, road and other complaints
- Optional image and location coordinates
- Transparent keyword-based complaint classification and priority suggestion
- Ticket ID and complaint tracking
- Admin dashboard, charts and status updates
- SQLite database persistence

## Run locally
1. Install Python 3.10 or newer.
2. Open this folder in VS Code.
3. In the terminal run:
   ```bash
   python -m pip install -r requirements.txt
   python -m streamlit run app.py
   ```
4. Open the local URL shown in the terminal.

## Demo admin login
- Username: `admin`
- Password: `Admin@123`

Create a citizen account from the login page to submit and track reports.

## Project structure
- `app.py` — Streamlit user interface and app workflow
- `database.py` — SQLite database and authentication
- `ai_engine.py` — explainable text classification and priority rules
- `requirements.txt` — Python dependencies
- `uploads/` — uploaded complaint photos (created automatically)
- `civiceye.db` — database file (created automatically on first run)

## Important limitations
This is a classroom prototype. It does not detect gas in the physical environment, analyze uploaded images with a trained vision model, or contact emergency services. Real gas/fire detection requires certified sensors and a reliable alert/response integration. AI priority suggestions are not verified diagnoses and must be reviewed by a responsible human. Do not use this prototype as an emergency response system.
