# Test Scenarios — ERP IFRS MCP Server

A guided walkthrough of all 28 tools. Run these scenarios against your AI assistant once the server is connected. Each scenario includes the prompt to send, which tool it triggers, and what to look for in the response.

Work through them in order — later scenarios build on earlier ones.

---

## Before You Start

1. Run `.\start.bat` and confirm you see `Application startup complete`
2. Start ngrok: `ngrok http 8000`
3. Connect your AI assistant to the MCP URL
4. Paste the contents of `AGENT_PROMPT.md` as the system prompt

---

## Scenario 1 — System Health Check

**Prompt:**
> "What IFRS database tables are available and what data do they contain?"

**Tool triggered:** `get_database_schema`

**What to check:**
- Lists all `ifrs_*` tables: subsidiaries, accounts, fixed_assets, leases, revenue_contracts, performance_obligations, receivables, intercompany_transactions, equity_investments, ifrs_adjustments
- Shows column names and types for each
- No errors on startup

---

## Scenario 2 — ERP Natural Language Query

**Prompt:**
> "How many orders were delayed last month and which departments had the most issues?"

**Tool triggered:** `query_erp`

**What to check:**
- Returns a natural language answer referencing order counts and departments
- Response is coherent and references actual data

**Follow-up prompt:**
> "Show me the current inventory status — which products are low on stock?"

**Tool triggered:** `get_inventory_status`

**What to check:**
- Returns low stock and out-of-stock product lists
- Includes product names and quantities

---

## Scenario 3 — Trial Balance & Chart of Accounts

**Prompt:**
> "Show me the trial balance for 2025."

**Tool triggered:** `get_trial_balance`

**What to check:**
- Returns a list of accounts with codes, names, and balances
- Total debits and credits are shown
- Should have accounts across Assets, Liabilities, Equity, Revenue, Expenses

**Follow-up prompt:**
> "Group those accounts by IFRS category and show me the total for each."

**Tool triggered:** `get_ifrs_mapped_accounts`

**What to check:**
- Accounts grouped into: Assets, Liabilities, Equity, Revenue, Expenses, COGS
- Each category has a subtotal
- Assets should roughly equal Liabilities + Equity

---

## Scenario 4 — Fixed Assets Register (IAS 16)

**Prompt:**
> "Show me the complete fixed assets register with current carrying amounts."

**Tool triggered:** `get_fixed_assets_register`

**What to check:**
- Returns all 5 assets: HQ Building, Manufacturing Equipment, IT Infrastructure, Company Vehicles, Singapore Office
- Each shows: acquisition cost, accumulated depreciation, carrying amount
- Total original cost should be ~$32.7M

**Follow-up prompt:**
> "Calculate the depreciation schedule for the HQ Building."

**Tool triggered:** `calculate_ias16_asset_depreciation`

**What to check:**
- HQ Building: $15M cost, 40-year life, $1.5M residual
- Annual depreciation = ($15M - $1.5M) / 40 = $337,500
- Shows carrying amount at current date
- Remaining useful life displayed

**Follow-up prompt:**
> "The Manufacturing Equipment has a carrying amount of $5.2M but its fair value less costs to sell is only $4.6M and value in use is $4.9M. Does it need to be impaired?"

**Tool triggered:** `perform_ias36_impairment_test`

**What to check:**
- Recoverable amount = max(4.6M, 4.9M) = $4.9M
- Impairment loss = $5.2M - $4.9M = $300,000
- Confirms impairment is required
- Shows the journal entry (Dr Impairment Loss, Cr Accumulated Impairment)

---

## Scenario 5 — Lease Accounting (IFRS 16)

**Prompt:**
> "Show me our complete lease portfolio and the balance sheet impact."

**Tool triggered:** `get_lease_portfolio`

**What to check:**
- Returns 3 leases: Manhattan Office, Singapore Warehouse, Corporate Fleet
- Each shows ROU asset and lease liability
- Total ROU assets and total lease liabilities summarised (~$2.67M each)

**Follow-up prompt:**
> "Calculate the IFRS 16 accounting for the Manhattan Office lease. I need the lease liability, ROU asset, and the first 12 months of journal entries."

**Tool triggered:** `calculate_ifrs16_lease_liability`

**What to check:**
- Monthly payment: $40,000, IBR: 6%, Term: 60 months
- Lease liability should be ~$2.02M (PV of payments at 6%)
- ROU asset equals lease liability at commencement
- Monthly schedule shows: opening liability, interest charge, payment, closing liability
- Month 1: interest ≈ $10,100 (2.02M × 6%/12), principal ≈ $29,900

**Hypothetical lease test prompt:**
> "We're thinking of signing a new warehouse lease: 3 years, $25,000 per month, our borrowing rate is 7%. What would the balance sheet impact be under IFRS 16?"

**Tool triggered:** `calculate_ifrs16_lease_liability` (with user-provided params)

**What to check:**
- Calculates PV correctly without needing database entry
- Shows lease liability and ROU asset for these hypothetical inputs
- Monthly payments: $25,000 × 36 months at 7% annual IBR

---

## Scenario 6 — Expected Credit Loss (IFRS 9)

**Prompt:**
> "Analyse our receivables and calculate the IFRS 9 expected credit loss provision."

**Tool triggered:** `calculate_ifrs9_expected_credit_loss`

**What to check:**
- Returns 3 stages with counts and amounts
- Stage 1 (0–30 days): ~10 receivables, ~1.5% ECL rate
- Stage 2 (31–90 days): ~35 receivables, ~10% ECL rate
- Stage 3 (90+ days): ~5 receivables, ~45% ECL rate
- Total provision ~$2.34M on ~$19.18M gross receivables (coverage ~12%)

**Follow-up prompt:**
> "Give me the full aging analysis. Which customers are in Stage 3 and what's our exposure?"

**Tool triggered:** `get_receivables_aging`

**What to check:**
- Shows aging buckets (0–30, 31–60, 61–90, 90+ days)
- Lists Stage 3 customers individually with outstanding amounts and ECL provisions
- Overall portfolio health summary

---

## Scenario 7 — Revenue Recognition (IFRS 15)

**Prompt:**
> "Show me all our revenue contracts and their recognition status."

**Tool triggered:** `get_revenue_contracts`

**What to check:**
- Returns 5 contracts: Microsoft ($2.5M), Amazon AWS ($3M), Goldman Sachs ($4.5M), Toyota ($2M), JPMorgan ($4M)
- Each contract shows its performance obligations
- Recognition method shown (point-in-time vs over-time)
- Revenue recognised vs deferred amounts

**Follow-up prompt:**
> "Walk me through the Microsoft contract revenue recognition. How should we allocate the $2.5M and how much is recognised?"

**Tool triggered:** `calculate_ifrs15_revenue_recognition`

**What to check:**
- Contract: Software License $1.5M (point-in-time), Implementation $800K (over-time, 8 months), Training $200K (point-in-time)
- Allocation based on standalone selling prices
- Software and Training recognised immediately (delivered)
- Implementation recognised proportionally over 8 months
- Shows total recognised vs deferred

**Hypothetical contract prompt:**
> "We have a new $2M contract with three obligations: a product delivery worth $1.2M standalone, a 6-month installation service worth $600K standalone, and training worth $200K standalone. How do we allocate the $2M transaction price under IFRS 15?"

**What to check:**
- Agent applies the relative SSP method
- Allocation = (SSP of each / total SSP) × transaction price
- Explains which obligations are point-in-time vs over-time

---

## Scenario 8 — Group Structure & Consolidation (IFRS 10)

**Prompt:**
> "Show me our complete group structure. Which entities do we consolidate and which do we equity-account?"

**Tool triggered:** `get_subsidiaries`

**What to check:**
- Parent: TechCorp USA (100%)
- Full consolidation: Germany (95%), Singapore (80%), Canada (100%)
- Equity method: Orient Associates (40%)
- Shows acquisition costs, goodwill, and NCI percentages

**Follow-up prompt:**
> "What intercompany transactions need to be eliminated in 2025?"

**Tool triggered:** `get_intercompany_transactions`

**What to check:**
- Lists all 5 ICTs: management fees (USA→Germany $500K), IT services (USA→Singapore $1.2M), software licences (USA→Canada $800K), component sales (Germany→USA $600K), development services (Singapore→USA $1M)
- Shows which have profit-in-inventory to eliminate

**Follow-up prompt:**
> "Generate the elimination journal entries for consolidation."

**Tool triggered:** `get_consolidation_adjustments`

**What to check:**
- Debit/credit entries for each intercompany transaction
- Unrealised profit elimination entries where inventory profit exists
- Loan elimination entries if applicable

**Follow-up prompt:**
> "Calculate the non-controlling interests for all subsidiaries."

**Tool triggered:** `get_non_controlling_interests`

**What to check:**
- Germany NCI: 5% of Germany net assets
- Singapore NCI: 20% of Singapore net assets
- Shows NCI share of profit and equity separately
- Total NCI in equity ~$4.1M

---

## Scenario 9 — IFRS Adjustments

**Prompt:**
> "Show me all IFRS adjusting entries for 2025."

**Tool triggered:** `get_ifrs_adjustments`

**What to check:**
- Returns 4 adjustments: lease capitalisation (IFRS 16), ECL provision (IFRS 9), depreciation (IAS 16), deferred revenue (IFRS 15)
- Each shows: debit account, credit account, amount, IFRS standard

---

## Scenario 10 — Financial Statement Generation

**Prompt:**
> "Generate the IFRS Statement of Profit or Loss for 2025."

**Tool triggered:** `generate_ifrs_profit_loss_statement`

**What to check:**
- Revenue at top, working down to PAT
- Separate lines for: revenue, COGS, gross profit, operating expenses, EBIT, finance costs (lease interest), PBT, tax, PAT
- Figures tie to trial balance totals

**Follow-up prompt:**
> "Now generate the Balance Sheet as at 31 December 2025."

**Tool triggered:** `generate_ifrs_balance_sheet`

**What to check:**
- Non-current assets: PP&E (net of depreciation), ROU assets, goodwill, equity investments
- Current assets: trade receivables (net of ECL provision), inventory, cash
- Equity: share capital, retained earnings
- Non-current liabilities: lease liabilities (long-term portion)
- Current liabilities: trade payables, lease liabilities (current portion)
- Assets = Liabilities + Equity

**Follow-up prompt:**
> "Generate the cash flow statement using the indirect method."

**Tool triggered:** `generate_ifrs_cash_flow_statement`

**What to check:**
- Starts with PAT
- Adds back: depreciation, amortisation, ECL provision movement
- Working capital changes
- Investing: asset purchases
- Financing: lease liability repayments
- Net change in cash is reasonable

**Follow-up prompt:**
> "Generate the statement of changes in equity."

**Tool triggered:** `generate_ifrs_changes_in_equity`

**What to check:**
- Opening balance + profit for year + other comprehensive income - dividends = closing balance
- NCI column if applicable

---

## Scenario 11 — Consolidated Financial Statements (IFRS 10)

**Prompt:**
> "Generate the full consolidated profit and loss statement for 2025 including all subsidiaries, intercompany eliminations, and NCI attribution."

**Tool triggered:** `generate_ifrs10_consolidated_profit_loss`

**What to check:**
- Combined revenue from all fully consolidated entities
- Intercompany sales eliminated
- NCI share of profit shown separately
- Profit attributable to parent shareholders
- Equity method income from Orient Associates shown as a single line

**Follow-up prompt:**
> "Generate the consolidated balance sheet."

**Tool triggered:** `generate_ifrs_balance_sheet` with `consolidated=True`

**What to check:**
- Goodwill from acquisitions appears as a non-current asset
- NCI appears within equity (not as a liability)
- Intercompany balances eliminated

---

## Scenario 12 — Disclosure Notes

**Prompt:**
> "Prepare the IFRS disclosure notes for the year-end financial statements. I need notes for leases, credit losses, revenue, and fixed assets."

**Tool triggered:** `generate_ifrs_disclosure_notes`

**What to check:**
- **IFRS 16 note:** Maturity analysis of lease liabilities (within 1 year, 1–5 years, over 5 years), ROU asset movements, discount rates used
- **IFRS 9 note:** ECL provision by stage, movement in provision, significant credit risk concentrations
- **IFRS 15 note:** Disaggregation of revenue (point-in-time vs over-time), contract assets/liabilities, remaining performance obligations
- **IAS 16 note:** Asset movements table (cost, additions, disposals, depreciation charge, closing carrying amount by class)

---

## Scenario 13 — Full Year-End Package (Combined)

Run this as a final integration test. Ask your assistant to do it all in one conversation:

**Prompt:**
> "Prepare our complete year-end IFRS reporting package for 2025. I need: the consolidated P&L with NCI attribution, consolidated balance sheet, cash flow statement, statement of changes in equity, and all disclosure notes. Also flag any impairment indicators, high ECL exposures, or significant IFRS adjustments I should be aware of."

**What to check:**
- Assistant calls multiple tools in sequence
- Presents statements in logical order
- Proactively flags: Stage 3 customer concentrations, lease maturity profile, any assets near full depreciation, size of intercompany eliminations
- Output is structured and audit-ready

---

## Scenario 14 — Equity Investments

**Prompt:**
> "Show me our equity method investments. What's the carrying value and our share of profit from Orient Associates?"

**Tool triggered:** `get_equity_investments`

**What to check:**
- Returns Orient Associates: 40% ownership, acquisition cost, carrying value
- Share of profit shown
- Dividends received deducted from carrying value

---

## Quick Reference — Tool Trigger Map

| If the user asks about... | Use this tool |
|---------------------------|---------------|
| Orders, products, inventory | `query_erp`, `get_erp_data`, `get_inventory_status` |
| Database structure | `get_database_schema` |
| Account balances | `get_trial_balance`, `get_ifrs_mapped_accounts` |
| Fixed assets, depreciation | `get_fixed_assets_register`, `calculate_ias16_asset_depreciation` |
| Impairment | `perform_ias36_impairment_test` |
| Leases | `get_lease_portfolio`, `calculate_ifrs16_lease_liability` |
| Credit losses, receivables | `get_receivables_aging`, `calculate_ifrs9_expected_credit_loss` |
| Revenue contracts | `get_revenue_contracts`, `calculate_ifrs15_revenue_recognition` |
| Group structure | `get_subsidiaries`, `get_equity_investments` |
| Intercompany | `get_intercompany_transactions`, `get_consolidation_adjustments` |
| NCI | `get_non_controlling_interests` |
| IFRS journal entries | `get_ifrs_adjustments` |
| P&L | `generate_ifrs_profit_loss_statement`, `generate_ifrs10_consolidated_profit_loss` |
| Balance sheet | `generate_ifrs_balance_sheet` |
| Cash flows | `generate_ifrs_cash_flow_statement` |
| Equity movements | `generate_ifrs_changes_in_equity` |
| Disclosure notes | `generate_ifrs_disclosure_notes` |
