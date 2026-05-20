# Agent Reference & Developer Guide

This document is designed for AI coding agents to rapidly understand the codebase structure, conventions, database schema, data cleanup rules, and legacy code patterns.

---

## 1. Project Map & File Locations

*   `run_bulk.py`: Main entry point orchestrating bulk runs. Import this module to understand sequential execution of dates.
*   `db_utils.py`: Contains the custom environment loader. **Do not introduce dependencies on `python-dotenv`.**
*   `data/fetcher.py`: Downloads files. Uses `ThreadPoolExecutor` (3 workers).
*   `data/cleanup.py`: Handles CSV normalization.
*   `data/importer.py`: Handles MySQL batch inserts.
*   `bulk importer.py`: Entrypoint for historical raw CSV imports.
*   `main14_fix.py`: The legacy monolith containing analytical query definitions. Use as reference for porting reports.

---

## 2. Coding Conventions & Guardrails

### 2.1 Custom Environment Loader
Avoid importing `dotenv`. Use `load_env()` from `db_utils.py`:
```python
from db_utils import load_env
load_env()
```
This updates `os.environ` from the local `.env` file.

### 2.2 Date Formatting Strings
Dates are formatted differently across exchanges. Ensure you use the correct format:
*   **YMD (Default Database)**: `YYYY-MM-DD` (e.g. `self.date.strftime("%Y-%m-%d")`)
*   **YMD (NSE Zip filename)**: `YYYYMMDD` (e.g. `self.date.strftime("%Y%m%d")`)
*   **DMY (NSE MTO Delivery filename)**: `DDMMYYYY` (e.g. `self.date.strftime("%d%m%Y")`)
*   **DMY Short (BSE legacy ZIP filename)**: `DDMMYY` (e.g. `self.date.strftime("%d%m%y")`)

### 2.3 Encoding Configuration
When reading and writing CSV files, always use `encoding='utf-8-sig'` to correctly handle the Byte Order Mark (BOM) characters present in BSE and NSE files:
```python
with open(file_path, 'r', encoding='utf-8-sig') as f:
```

### 2.4 Database Connections
Always fetch credentials from the environment and use `mysql.connector` to connect. Keep connection objects scoped to methods and ensure they are explicitly closed in `finally` blocks:
```python
conn = mysql.connector.connect(
    host=os.getenv('DB_HOST', 'localhost'),
    user=os.getenv('DB_USER'),
    password=os.getenv('DB_PASSWORD'),
    database=os.getenv('DB_NAME', 'equity_analysis')
)
```

---

## 3. CSV File Formats & Parsing Indices

### 3.1 Raw NSE Bhavcopy CSV (`BhavCopy_NSE_CM_...csv`)
*   `row[0]`: TradDt (Trading Date)
*   `row[6]`: ISIN
*   `row[7]`: TckrSymb (Symbol)
*   `row[8]`: Srs (Series, e.g. 'EQ')
*   `row[14]`: Opn (Open Price)
*   `row[15]`: High
*   `row[16]`: Low
*   `row[17]`: Close
*   `row[18]`: Last
*   `row[19]`: PrevClose
*   `row[24]`: Vol (Total Traded Qty)
*   `row[25]`: Val (Total Traded Value)
*   `row[26]`: Trades (Total Trades)

### 3.2 Raw BSE Bhavcopy CSV (`BhavCopy_BSE_CM_...CSV`)
*   `row[0]`: TradDt (Trading Date)
*   `row[5]`: FinInstrmId (Security/Scrip Code)
*   `row[6]`: ISIN
*   `row[7]`: TckrSymb (Scrip Name/Symbol)
*   `row[8]`: Srs (Scrip Group, e.g. A, B, T)
*   `row[14]`: Opn
*   `row[15]`: High
*   `row[16]`: Low
*   `row[17]`: Close
*   `row[18]`: Last
*   `row[19]`: PrevClose
*   `row[24]`: Vol (No. of Shares)
*   `row[25]`: Val (Net Turnover)
*   `row[26]`: Trades (No. of Trades)

### 3.3 Raw NSE Delivery DAT (`MTO_...DAT`)
*   Format: Comma-separated.
*   Header Date Extraction: Line 3 (index 2) contains `Trade Date <DD-MMM-YYYY>`. Parse this line: `header_line.split(',')[0].split('<')[1].split('>')[0]`.
*   Data Rows (skip first 4 lines):
    *   `row[2]`: Symbol
    *   `row[3]`: Series (filter for `EQ`)
    *   `row[4]`: Total Traded Qty
    *   `row[5]`: Deliverable Qty
    *   `row[6]`: Delivery Percentage

### 3.4 Raw BSE Delivery TXT (`SCBSEALL...TXT`)
*   Format: Pipe-separated (`|`).
*   `row[0]`: Date (`DDMMYYYY` format)
*   `row[1]`: ScCode (Numerical ID)
*   `row[2]`: Delivery Quantity
*   `row[3]`: Delivery Value
*   `row[4]`: Total Traded Volume (Days Volume)
*   `row[5]`: Total Turnover (Days Turnover)
*   `row[6]`: Delivery Percentage

---

## 4. Analytical Formula Reference (For Porting Legacy SQL)

When writing Python or SQL queries to port legacy reports:

*   **Average Price**: Combined NSE & BSE value divided by volume.
    `AVGPRICE = (BSE_TURNOVER + NSE_TURNOVER) / (NSE_VOLUME + BSE_VOLUME)`
*   **Volume Per Trader**: Combined volume divided by combined trader count.
    `VOLUMEPERTRADER = (NSE_VOLUME + BSE_VOLUME) / (NSE_TOTTRADER + BSE_TOTTRADERS)`
*   **Percent Spike**: Ratio of current delivery percentage to its 13-month average.
    `PERCENTSPIKE = 1D_DELIPERCENT / 13M_DELIPERCENT`
*   **Del Spike Count**: Count of days in the last 3 months where `PERCENTSPIKE > 1.1`.
*   **Shrink Volume**: Ratio of long-term volume to short-term volume.
    `SHRINK_VOLUME = 13M_AVG_VOLUME / TOTAL_VOLUME`
*   **Vinod Trade Worth**:
    `VINOD_TW = Average(1W_TW, 1M_TW, 3M_TW) / 1D_TW`
*   **V.Price**:
    `V_PRICE = Close / Average(Close of previous 4 days)`
*   **DT**:
    `DT = 1W_DELI_TURNOVER / 3M_DELI_TURNOVER`
