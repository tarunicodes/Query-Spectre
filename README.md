# Policy Phantom
# Oracle Database AI Agent

A beginner-friendly Streamlit chatbot that turns natural-language questions into safe, read-only Oracle SQL, runs that SQL against the existing database, and explains the returned rows with Google Gemini.

## Architecture

1. `database.py` discovers the logged-in Oracle user's tables and columns through `USER_TAB_COLUMNS`.
2. `gemini_agent.py` sends the question and discovered schema to Gemini for one SQL statement, then sends the bounded result back for explanation.
3. `sql_validator.py` permits only a single `SELECT` or `WITH` statement and blocks write, DDL, privilege, and transaction keywords.
4. `app.py` provides chat history, connection status, errors, and query details.

## Setup

Install Python 3.10 or newer, ensure Oracle XE is running, and make sure the `hr` user can connect. From this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` with the `hr` password and a Gemini API key. The default Oracle settings are `localhost:1521`, SID `xe`, user `hr`; they can all be changed through the environment variables. The default Gemini model is `gemini-3.6-flash` and can also be changed with `GEMINI_MODEL`. No credentials are shown in the interface.

If Oracle reports `DPY-3010`, your database version is too old for the default Thin mode. Install the Oracle Instant Client for Windows, set `ORACLE_CLIENT_LIB_DIR` to its folder, and restart the app. The application will then use Thick mode automatically.

Run the application:

```powershell
streamlit run app.py
```

## Example questions

Try questions such as “How many employees are there?”, “Which department has the highest average salary?”, or “Show the employee name, department name, and job title.” These are examples only; the application generates queries dynamically from the discovered schema.

## Safety limitations

Gemini never receives database credentials and is instructed to generate SQL only. The validator rejects non-read-only statements, but this is a local guardrail rather than a complete SQL security boundary. Use a least-privilege Oracle account, review generated SQL in the Query details expander, and avoid exposing the app to untrusted users without authentication and stronger database controls. Results are limited to 200 fetched rows; aggregations and other compact results are preserved.
