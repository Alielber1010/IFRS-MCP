# Quick Start

## Prerequisites

- Python 3.11
- Windows (uses `.venv\Scripts\` paths)

## First-time setup

```powershell
# 1. Create virtual environment
python -m venv .venv

# 2. Install dependencies
.venv\Scripts\pip install -r requirements.txt

# 3. Copy environment config
copy .env.example .env
# Edit .env and set OPENAI_API_KEY if you have one (optional)
```

## Start the server

```batch
.\start.bat
```

This automatically:
- Kills anything on port 8000
- Creates and seeds all database tables
- Starts the server at `http://localhost:8000`

## Expose to the internet (for cloud AI assistants)

Install ngrok once:
```
winget install ngrok.ngrok
ngrok config add-authtoken YOUR_TOKEN
```

Then in a second terminal while the server is running:
```
ngrok http 8000
```

Give your AI assistant the URL shown: `https://xxxx.ngrok-free.app/mcp`

## Default credentials (REST API)

| Role  | Username | Password   |
|-------|----------|------------|
| Admin | admin    | admin123   |
| User  | user     | user123    |

## Key URLs

| URL | Description |
|-----|-------------|
| `http://localhost:8000` | Web interface |
| `http://localhost:8000/docs` | Interactive API docs |
| `http://localhost:8000/mcp` | MCP endpoint |
| `http://localhost:8000/health` | Health check |

## Troubleshooting

**Port still in use after start.bat**
```powershell
Stop-Process -Id (Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue).OwningProcess -Force
```

**ModuleNotFoundError**
Always use `.\start.bat` — it sets `PYTHONPATH` and uses the venv Python. Never run `python app/main.py` directly.

**Reset the database**
```powershell
Remove-Item erp_data.db
.\start.bat    # will re-seed automatically
```

**Logs**
```
logs\erp_llm.log
```
