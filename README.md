# ERP LLM — IFRS MCP Server

Natural language ERP querying and full IFRS financial reporting, exposed as an MCP server for AI assistants (Claude, ChatGPT, Copilot, Dify, etc.).

---

## What This System Does

Connects to your ERP database and provides 28 specialised tools covering:

- **Natural language ERP queries** — ask questions about orders, products, inventory, and customers in plain English
- **IFRS 16** — lease liability, ROU asset, amortisation schedules
- **IFRS 15** — revenue contract recognition, performance obligation allocation
- **IFRS 9** — expected credit loss (3-stage ECL model)
- **IAS 16** — fixed asset depreciation and carrying amounts
- **IAS 36** — asset impairment testing
- **IFRS 10** — consolidated statements, intercompany eliminations, NCI
- **Full financial statement generation** — P&L, Balance Sheet, Cash Flow, Equity, Disclosure Notes

---

## Quick Start

```batch
.\start.bat
```

That's it. The script will:
1. Kill anything already on port 8000
2. Initialise ERP and IFRS database tables (idempotent)
3. Seed sample data if not already present
4. Start the server at `http://localhost:8000`

**MCP endpoint:** `http://localhost:8000/mcp`

To expose it publicly (for cloud AI assistants):
```
ngrok http 8000
```
Then give your AI assistant: `https://xxxx.ngrok-free.app/mcp`

---

## Project Structure

```
erp-llm/
├── app/
│   ├── main.py                     # FastAPI entry point + MCP lifespan
│   ├── config.py
│   ├── mcp_server.py               # 28 MCP tools (FastMCP)
│   │
│   ├── ifrs/                       # IFRS engine
│   │   ├── models.py               # SQLAlchemy models for all IFRS entities
│   │   ├── calculations/
│   │   │   ├── ifrs16.py           # Lease liability / ROU asset
│   │   │   ├── ifrs15.py           # Revenue recognition
│   │   │   ├── ifrs9.py            # Expected credit loss
│   │   │   ├── ias16.py            # Asset depreciation
│   │   │   ├── ias36.py            # Impairment testing
│   │   │   └── ifrs10.py           # Consolidation / NCI
│   │   └── statements/
│   │       └── generators.py       # P&L, Balance Sheet, Cash Flow, etc.
│   │
│   ├── data_access/
│   │   ├── database.py             # SQLAlchemy engine + session
│   │   └── erp_connector.py        # ERP data abstraction
│   │
│   ├── llm/
│   │   ├── llm_service.py          # OpenAI / local LLM integration
│   │   ├── query_processor.py      # NL query understanding
│   │   └── prompt_builder.py
│   │
│   ├── preprocessing/
│   │   ├── transformer.py
│   │   ├── aggregator.py
│   │   └── data_masker.py          # Masks SSN, email, phone in responses
│   │
│   ├── api/routes/                 # REST API (queries, data, auth)
│   ├── security/                   # JWT auth, audit logging, RBAC
│   └── models/                     # ERP SQLAlchemy models
│
├── database/
│   ├── init_db.py                  # ERP sample data seeder
│   └── init_ifrs_db.py             # IFRS sample data seeder (idempotent)
│
├── frontend/                       # Web UI (served at /)
├── start.bat                       # One-click start (Windows)
├── AGENT_PROMPT.md                 # System prompt for AI agents
└── QUICKSTART.md
```

---

## Available MCP Tools (28)

### ERP Query Tools (4)
| Tool | Description |
|------|-------------|
| `query_erp` | Natural language query against ERP data |
| `get_erp_data` | Raw records by entity type |
| `get_inventory_status` | Inventory summary (low stock, out of stock) |
| `get_delayed_orders` | Delayed orders summary |

### IFRS Database Query Tools (10)
| Tool | Description |
|------|-------------|
| `get_database_schema` | All IFRS table structures |
| `get_trial_balance` | Chart of accounts with balances |
| `get_ifrs_mapped_accounts` | Accounts grouped by IFRS category |
| `get_fixed_assets_register` | PP&E register with carrying amounts |
| `get_lease_portfolio` | Active leases with IFRS 16 BS impact |
| `get_revenue_contracts` | IFRS 15 contracts and obligations |
| `get_receivables_aging` | AR aging with ECL staging |
| `get_subsidiaries` | Group structure and ownership |
| `get_intercompany_transactions` | ICT for elimination |
| `get_equity_investments` | Associates and joint ventures |

### IFRS Calculation Tools (8)
| Tool | Description |
|------|-------------|
| `calculate_ifrs16_lease_liability` | Lease PV, ROU asset, amortisation schedule |
| `calculate_ifrs9_expected_credit_loss` | ECL provision by stage |
| `calculate_ias16_asset_depreciation` | Depreciation schedule per asset |
| `calculate_ifrs15_revenue_recognition` | Revenue allocation and recognition status |
| `perform_ias36_impairment_test` | Impairment loss calculation |
| `get_consolidation_adjustments` | Intercompany elimination journal entries |
| `get_non_controlling_interests` | NCI share of equity and profit |
| `get_ifrs_adjustments` | All IFRS journal adjustments |

### Statement Generation Tools (6)
| Tool | Description |
|------|-------------|
| `generate_ifrs_profit_loss_statement` | P&L (entity or consolidated) |
| `generate_ifrs_balance_sheet` | Statement of Financial Position |
| `generate_ifrs_cash_flow_statement` | Cash flows (indirect method) |
| `generate_ifrs_changes_in_equity` | Statement of Changes in Equity |
| `generate_ifrs_disclosure_notes` | IFRS 16 / 15 / 9 / IAS 16 notes |
| `generate_ifrs10_consolidated_profit_loss` | Consolidated P&L with NCI attribution |

---

## Sample Data

The IFRS database is pre-seeded with enterprise-grade data:

- **5 subsidiaries** — USA (parent), Germany (95%), Singapore (80%), Canada (100%), plus an associate at 40%
- **$32.7M fixed assets** — HQ building, manufacturing equipment, IT infrastructure, vehicles, Singapore office
- **3 active leases** — Manhattan office, Singapore warehouse, corporate fleet
- **5 revenue contracts** — Microsoft ($2.5M), Amazon AWS ($3M), Goldman Sachs ($4.5M), Toyota ($2M), JPMorgan ($4M)
- **50 receivables** — 10 Stage 1, 35 Stage 2, 5 Stage 3 (ECL staged)
- **5 intercompany transactions** — management fees, IT services, software licences
- **$7M goodwill** across acquisitions

---

## Configuration

Copy `.env.example` to `.env`:

```
OPENAI_API_KEY=your_key_here      # Optional — system works without it
SECRET_KEY=change_this_in_prod
DATABASE_URL=sqlite:///./erp_data.db
```

---

## Security

- Read-only database access — no ERP data can be modified
- Sensitive data (SSN, email, phone) automatically masked in responses
- JWT authentication on REST API endpoints
- Full audit logging of all queries

---

## License

MIT
