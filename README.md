# Equity Analysis System

A modular system designed to automate the fetching, cleaning, and analysis of NSE and BSE stock market data. This project aims to replace my legacy monolithic script (`main14_fix.py`) with a maintainable, modular pipeline.

## Project Goal
The primary objective is to streamline equity market analysis by providing a structured way to:
- Automatically fetch Bhavcopy and Delivery data from NSE and BSE.
- Clean and unify data formats for storage.
- Import data into a MySQL database for complex analysis.
- Replace legacy code with a modern, modular architecture.

## Key Improvements over Legacy (`main14_fix.py`)

### 1. Performance & Scalability
- **Parallel Processing**: Designed to handle bulk data fetching and imports far more efficiently than the sequential legacy script.
- **Optimized Imports**: Utilizes batch database insertions (e.g., 1000 rows at a time) to significantly reduce overhead compared to single-row processing.

### 2. Enhanced Database Structure
- **Long-term Analysis**: The new schema (unifying NSE and BSE data into specialized tables like `BHAV`, `DELI`, and `PRICES_CLEAN`) is specifically optimized for querying equity data across multi-year periods.
- **Data Integrity**: Unified structures eliminate the fragmentation seen in legacy reports, making it easier to build automated analysis tools on top of the data.

## Project Status
> [!NOTE]
> This project is currently in active development and has not yet reached full completion.

## Project Structure
- `data/`: Modular package for data handling.
  - `fetcher.py`: Handles downloading raw data.
  - `cleanup.py`: Unifies data formats.
  - `importer.py`: Handles database insertion.
- `run_bulk.py`: The entry point for processing data over a date range.
- `db_utils.py`: Lightweight utility for loading environment variables.
- `outputs/`: Directory for generated reports and analysis output.
- `main14_fix.py`: (Legacy) Monolithic script being replaced.

## Setup

### Prerequisites
- Python 3.10+
- MySQL Server

### Environment Configuration
1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
2. Edit `.env` and provide your MySQL credentials:
   ```env
   DB_HOST=localhost
   DB_USER=root
   DB_PASSWORD=your_password
   DB_NAME=equity_analysis
   ```

### Installation
Since the project uses a custom environment loader, no external dependencies like `python-dotenv` are strictly required, making it easy to run on various systems (including Arch Linux).

## Usage
To process data for a specific date range, update the dates in `run_bulk.py` and run:
```bash
python run_bulk.py
```

## Legacy Support
The original logic is still available in `main14_fix.py`, but it is recommended to use the new modular pipeline for any future developments.
