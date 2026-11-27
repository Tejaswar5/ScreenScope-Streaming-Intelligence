# Windows startup guide (PowerShell)

This guide is for running the ScreenScope project on Windows 10/11. Use **PowerShell**, not Command Prompt, for the commands in this document. Do not type the `PS C:\...>` prompt itself.

## 1. Extract and open the project

1. Extract `ScreenScope_Streaming_Intelligence_Updated.zip` into a folder you can find, such as `Downloads`.
2. Open the extracted `Netflix_Content_Intelligence_Professional` folder in File Explorer.
3. Click the File Explorer address bar, type `powershell`, and press Enter. PowerShell opens in that folder.
4. Confirm that the current folder contains `backend`, `frontend` and `data`:

```powershell
Get-ChildItem -Directory
```

If those three folders are not listed, change to the extracted project root before continuing. For PowerShell, use `Set-Location "C:\path\to\Netflix_Content_Intelligence_Professional"`; do not use the CMD-only `cd /d` syntax.

## 2. Check Python and Node.js

Use stable Python 3.12 or 3.13. Python 3.15 caused a Pandas access violation in the earlier Windows environment and is not the verified runtime for this project.

```powershell
python --version
node --version
npm --version
```

Expected major versions: Python `3.12.x` or `3.13.x`; Node.js `22.x` (Node 20 or newer is supported by the frontend package).

If Python displays 3.15, install Python 3.12 or 3.13 from the official Windows downloads page, enable **Add python.exe to PATH**, close PowerShell, open a new PowerShell window in the project folder, and check `python --version` again. Do not use the old Python 3.15 `.venv`.

## 3. Create the backend environment

Run these commands from the project root, where the `backend` folder is visible:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

If PowerShell blocks environment activation, run this once in that terminal and then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

The terminal prompt should now start with `(.venv)`.

## 4. Create your local environment file

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
notepad .env
```

In Notepad, replace the `SECRET_KEY` placeholder with the newly generated value and set `ADMIN_EMAILS` to the email address you will use for your own administrator account. Save and close Notepad.

The AI provider is optional for local startup. Keep `AI_API_KEY=` empty to use the local catalog answer mode. A live provider key may involve separate API billing. Never put a provider key in React source code, Git, a screenshot, or a chat message. The `.env` file is intentionally excluded from the project ZIP.

## 5. Run the backend

From the project root, with `(.venv)` active, run:

```powershell
$env:PYTHONPATH = "backend"
python -m pytest backend\tests -q
```

The verified baseline is 13 passing backend tests. Then start FastAPI:

```powershell
python -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Keep this terminal open. Check these pages in Chrome:

- API: `http://127.0.0.1:8000/`
- Health: `http://127.0.0.1:8000/api/v1/health`
- Interactive API docs: `http://127.0.0.1:8000/docs`

Health should report `dataset_loaded: true` and 9,425 records for the original supplied CSV.

## 6. Run the React frontend

Open a **second PowerShell window**. Open the same extracted project root, then run:

```powershell
Set-Location .\frontend
npm install
npm test
npm run build
npm run dev
```

Keep this second terminal open. Vite prints the local URL; normally it is `http://localhost:5173`. Open that address in Chrome. Vite forwards `/api` requests to FastAPI on port 8000.

If `npm install` fails, read the complete npm error. A registry/network timeout is different from a code error; retry on a working network before running `npm test` or `npm run build`.

## 7. Configure administrator access and optional AI

- Register using the same email address you entered in `ADMIN_EMAILS` to get the administrator role.
- Dataset replacement and import history are admin-only; a standard account can browse the public catalog but cannot replace the shared dataset.
- For live AI, set `AI_API_KEY` and the matching `AI_PROVIDER`/`AI_MODEL` values in the backend `.env`, then restart FastAPI. Never put the key in the frontend.

## 8. Rebuild the analytics deliverables (optional)

From the project root, in an activated Python environment:

```powershell
python analytics\generate_analysis.py
python analytics\load_sqlite.py
python analytics\validate_sql.py
```

To execute the EDA notebook, install the optional packages and use Jupyter:

```powershell
python -m pip install -r analytics\requirements.txt
jupyter lab analytics\notebooks\netflix_catalog_eda.ipynb
```

## 9. What the current project does and does not claim

- Relevance search is TF-IDF matching over catalog metadata, not a neural embedding model.
- Forecast assessment applies a holdout check; it withholds a future estimate when it does not beat a simple baseline. The supplied dataset does not contain views, watch time, engagement or revenue.
- The automated backend test suite passes in the audit environment. Frontend npm tests/build and live browser walkthrough still need to be run on the local Windows machine after `npm install` succeeds.
- Docker/PostgreSQL and a public deployment need Docker installed and a configured deployment environment. Follow `docs/deployment/DEPLOYMENT_RUNBOOK.md`.
