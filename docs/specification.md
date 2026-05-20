# Technical Specification Document

This document defines the architecture, components, data flows, and database schemas of the Equity Analysis System. It outlines both the legacy monolithic script (`main14_fix.py`) and the modern modular pipeline.

---

## 1. System Overview & Architecture

The Equity Analysis System is designed to automate the process of fetching daily market data (Bhavcopy and Delivery) from the National Stock Exchange (NSE) and Bombay Stock Exchange (BSE) of India, cleaning the data, unifying it, and importing it into a MySQL database for financial analysis and stock scanning.

### Monolithic vs. Modular Architecture

```mermaid
graph TD
    subgraph Legacy Architecture (main14_fix.py)
        A[CLI Menu] --> B[Sequential Downloader]
        B --> C[File Extractor]
        C --> D[Legacy Tables Ingestion]
        D --> E[In-Database SQL Views]
        E --> F[Monolithic Analytical Reports]
    end

    subgraph Modular Pipeline (run_bulk.py)
        G[run_bulk.py Orchestrator] --> H[DataFetcher]
        H --> I[DataCleaner]
        I --> J[DataImporter]
        J --> K[Unified Database Schema]
    end
```

### Key Technical Characteristics
*   **Language**: Python 3.10+
*   **Database**: MySQL Server
*   **Concurreny**: Parallel downloads using Python's `concurrent.futures.ThreadPoolExecutor` (fetching Bhavcopies and Delivery files simultaneously).
*   **Dependencies**: Only basic standard library modules + `requests` and `mysql-connector-python`. No dotenv library dependency (uses custom parser).

---

## 2. Component Specification

### 2.1 environment Utility (`db_utils.py`)
A lightweight utility designed to load environment configurations from a local `.env` file into `os.environ` manually. This avoids installing external dotenv packages, keeping deployment lightweight on custom environments (like Arch Linux).

*   **Function**: `load_env(env_path=".env")`
    *   **Logic**: Skips comments (`#`), strips whitespace, splits on the first `=`, and updates `os.environ`.

### 2.2 Data Fetcher (`data/fetcher.py`)
Responsible for requesting and downloading daily trading reports and decompressing ZIP files.

*   **Class**: `DataFetcher`
    *   **Inputs**: `date_obj` (Python `datetime.date`)
    *   **Directory Structure**: Creates raw directories at `data/rawData/YYYY-MM-DD/`.
    *   **Threading**: Executes NSE CM Bhavcopy, NSE Delivery Data, and BSE Bhavcopy downloads concurrently in a thread pool (max 3 workers). BSE Delivery data is fetched sequentially after.
    *   **Network Config**: Emulates standard desktop headers (`Mozilla/5.0` User-Agent) to avoid HTTP 403 blocks from exchange archives.
    *   **Fetched Data Paths & Fallbacks**:
        1.  **NSE Bhavcopy**: `https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{YYYYMMDD}_F_0000.csv.zip`
        2.  **NSE Delivery**: `https://nsearchives.nseindia.com/archives/equities/mto/MTO_{DDMMYYYY}.DAT`
        3.  **BSE Bhavcopy**: First attempts the new CSV format (`https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_{YYYYMMDD}_F_0000.CSV`). If failed, falls back to legacy ZIP format (`https://www.bseindia.com/download/BhavCopy/Equity/EQ{DD}{MM}{YY}_CSV.ZIP`).
        4.  **BSE Delivery**: `https://www.bseindia.com/BSEDATA/gross/{YYYY}/SCBSEALL{DD}{MM}.zip`

### 2.3 Data Cleaner (`data/cleanup.py`)
Identifies raw files and parses them into standardized, comma-separated CSV structures.

*   **Class**: `DataCleaner`
    *   **Outputs**: Generates unified cleaned CSVs directly inside the date folder:
        *   `NSE Bhav.csv`
        *   `BSE Bhav.csv`
        *   `NSE Deli.csv`
        *   `BSE Deli.csv`
    *   **Cleanup Rules**:
        *   **NSE Bhavcopy**: Extracts only Equity (`Series == 'EQ'`) and excludes mutual fund ISINs starting with `INF`. Replaces missing close values or zero prices with `None`/`NULL`.
        *   **BSE Bhavcopy**: Excludes names ending with `#` (typically indicating derivatives/rights or suspension), filters for valid groups (`A`, `B`, `X`, `MS`, `P`, `T`, `TS`, `XT`, `Z`, `ZP`), and ignores `INF` mutual fund ISINs. Hardcodes security type to `'q'`.
        *   **NSE Delivery**: Parses date from line 3 header (`Trade Date <DD-MMM-YYYY>`), skips first 4 lines, and filters for `Series == 'EQ'`.
        *   **BSE Delivery**: Parses pipe-separated (`|`) records, converts dates from `DDMMYYYY` to `YYYY-MM-DD`, and maps columns.

### 2.4 Data Importer (`data/importer.py`)
Handles database connections and inserts files into target tables using highly optimized batch operations.

*   **Class**: `DataImporter`
    *   **Database Config**: Loaded from environment (`DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`).
    *   **Operations**:
        *   `import_bhav()`: Batch inserts NSE & BSE Bhavcopy rows (1,000 records per execution) into `BHAV`. Maps `SCCODE` to `SYMBOL` for BSE rows to populate `self.bse_symbol_map`.
        *   `import_deli()`: Batch inserts delivery volumes into `DELI`. Translates BSE `SCCODE` into symbols using the symbol map compiled in the previous step.
        *   `import_prices_clean()`: Executes an `INNER JOIN` query between `BHAV` and `DELI` matching on `TRADEDATE`, `SYMBOL`, and `MARKET` for the current execution date. Inserts the clean results into `PRICES_CLEAN` (after purging any existing records for the same day to allow idempotent re-runs).

### 2.5 Ingestion Orchestrator (`run_bulk.py`)
Iterates daily over a user-defined date range, coordinating fetcher, cleaner, and importer steps.

---

## 3. Database Schema Design

### 3.1 Modular Schema (Current Target)

#### Table: `bhav`
Stores core price-volume records for NSE and BSE stocks.
*   **Primary Key**: `(TRADEDATE, SYMBOL, MARKET)`

| Column Name | Data Type | Key | Nullable | Description |
| :--- | :--- | :---: | :---: | :--- |
| `TRADEDATE` | `DATE` | PK | NO | Date of trade |
| `ISIN` | `CHAR(12)` | | NO | International Securities Identifier |
| `MARKET` | `ENUM('N','B')` | PK | NO | `N` for NSE, `B` for BSE |
| `OPEN` | `DECIMAL(25,6)` | | NO | Daily open price |
| `HIGN` | `DECIMAL(25,6)` | | NO | Daily high price |
| `LOW` | `DECIMAL(25,6)` | | NO | Daily low price |
| `CLOSE` | `DECIMAL(25,6)` | | NO | Daily close price |
| `LAST` | `DECIMAL(25,6)` | | NO | Last traded price |
| `PREVCLOSE` | `DECIMAL(25,6)` | | NO | Close price of the previous day |
| `TOTALTRADERS`| `BIGINT UNSIGNED` | | NO | Number of trades executed |
| `TURNOVER` | `DECIMAL(25,6)` | | NO | Total value traded (INR) |
| `VOLUME` | `BIGINT UNSIGNED` | | NO | Total quantity traded |
| `SYMBOL` | `VARCHAR(12)` | PK | NO | Stock ticker symbol (BSE ScName / NSE Symbol) |
| `SERIES_N` | `VARCHAR(4)` | | YES | NSE series (e.g. 'EQ') |
| `SCCODE_B` | `VARCHAR(12)` | | YES | BSE numerical code |
| `SCGROUP_B` | `VARCHAR(2)` | | YES | BSE trading group (A, B, T, etc.) |
| `TYPE_B` | `VARCHAR(2)` | | YES | BSE instrument type |

#### Table: `deli`
Stores delivery volumes and percentages.
*   **Primary Key**: `(TRADEDATE, SYMBOL, MARKET)`

| Column Name | Data Type | Key | Nullable | Description |
| :--- | :--- | :---: | :---: | :--- |
| `TRADEDATE` | `DATE` | PK | NO | Date of trade |
| `SYMBOL` | `VARCHAR(12)` | PK | NO | Stock ticker symbol |
| `MARKET` | `ENUM('N','B')` | PK | NO | `N` (NSE) or `B` (BSE) |
| `VOLUME` | `BIGINT` | | NO | Total volume (quantity traded) |
| `DELIVOLUME` | `BIGINT` | | NO | Quantity delivered to Demat accounts |
| `DELIPERCENT` | `DECIMAL(6,3)` | | NO | Delivery quantity as % of total volume |

#### Table: `PRICES_CLEAN`
Denormalized, unified query table combining price indicators with delivery metrics.
*   **Primary Key**: `(TRADEDATE, SYMBOL, MARKET)`

| Column Name | Data Type | Key | Nullable | Description |
| :--- | :--- | :---: | :---: | :--- |
| `TRADEDATE` | `DATE` | PK | NO | Date of trade |
| `MARKET` | `ENUM('N','B')` | PK | NO | Exchange identifier |
| `SYMBOL` | `VARCHAR(12)` | PK | NO | Stock ticker symbol |
| `ISIN` | `CHAR(12)` | | NO | Security ISIN |
| `OPEN` | `DECIMAL(25,6)` | | NO | Open price |
| `HIGH` | `DECIMAL(25,6)` | | NO | High price |
| `LOW` | `DECIMAL(25,6)` | | NO | Low price |
| `CLOSE` | `DECIMAL(25,6)` | | NO | Close price |
| `LAST` | `DECIMAL(25,6)` | | NO | Last traded price |
| `PREVCLOSE` | `DECIMAL(25,6)` | | NO | Previous day's close price |
| `TOTALTRADERS`| `BIGINT UNSIGNED` | | NO | Number of trades |
| `TURNOVER` | `DECIMAL(25,6)` | | NO | Traded turnover in INR |
| `VOLUME` | `BIGINT UNSIGNED` | | NO | Traded quantity |
| `DELIVOLUME` | `BIGINT` | | NO | Delivery volume |
| `DELIPERCENT` | `DECIMAL(6,3)` | | NO | Delivery percentage |

---

### 3.2 Legacy Database Schema (`main14_fix.py`)
The legacy system operates on a database named `stocks`.

#### Raw Data Tables:
1.  **`NSE_BHAV`**: Daily Bhavcopy data from NSE.
2.  **`BSE_BHAV`**: Daily Bhavcopy data from BSE.
3.  **`NSE_DELI`**: Delivery quantity details from NSE.
4.  **`BSE_DELI`**: Delivery quantity details from BSE.
5.  **`FUNDAMENTALS`**: Stores `NOSHARECR` (total shares outstanding in Crores) and `SECTOR` mapped by ISIN.

#### SQL Views (Core Analysis Layer):
1.  **`NSE_BDC`**: Left joins `NSE_BHAV` and `NSE_DELI` on `SYMBOL`, `TIMESTAMP`, and `SERIES`.
2.  **`BSE_BDC`**: Left joins `BSE_BHAV` and `BSE_DELI` on `SCCODE` and `TIMESTAMP`.
3.  **`NSE_BSE_COMMON`**: Joins `NSE_BDC` and `BSE_BDC` on `TIMESTAMP` and `ISIN`. Computes:
    *   `AVGPRICE = (BSE_TURNOVER + NSE_TURNOVER)/(NSE_VOLUME + BSE_VOLUME)`
    *   `VOLUMEPERTRADER = (NSE_VOLUME + BSE_VOLUME)/(NSE_TOTTRADER + BSE_TOTTRADERS)`
4.  **`NSE_ONLY`**: `NSE_BDC` entries where ISIN is not present in `BSE_BHAV`.
5.  **`BSE_ONLY`**: `BSE_BDC` entries where ISIN is not present in `NSE_BHAV`.

#### Analytical Output Tables:
1.  **`NSE_BSE_COMMON_PREV_DATA`** / **`NSE_ONLY_PREV_DATA`** / **`BSE_ONLY_PREV_DATA`**: Daily records of `PERCENT_SPIKE` mapped by ISIN.
2.  **`NSE_BSE_COMMON_REPORTS`**: Contains historical records of all calculated averages, ratio spikes, price moving averages, and shrink volume counts.
