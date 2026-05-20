# Functional Feature Document

This document details the functional capabilities, indicators, and analytical screens of the Equity Analysis System, highlighting the algorithms reverse-engineered from the legacy codebase (`main14_fix.py`).

---

## 1. Core Pipeline Features

### 1.1 Daily Automated Ingestion
*   **Parallel Downloading**: The system simultaneously pulls price (`Bhavcopy`) and delivery sheets from both exchanges (NSE & BSE) using python-native multiprocessing/threading concepts to minimize network overhead.
*   **Automatic Formatting Fallbacks**: When downloading BSE documents, if the modern `.CSV` URL format fails (due to exchange structural updates), it automatically falls back to fetching and extracting the legacy `.ZIP` format.
*   **Idempotency & Cleaning**: Filters out mutual fund securities, illiquid classes, and suspended listings before populating raw tables. Re-running the pipeline for a past date automatically cleanses existing data for that day before inserting new data to prevent duplicates.

---

## 2. Advanced Analytical Reports & Screens (Legacy Core)

The legacy monolithic code contains proprietary trading screens based on volume, delivery, and price action. These represent the target features to be ported to the new modular architecture.

### 2.1 The Daily Aggregator Report (`report`)
Generates comprehensive spreadsheets tracking performance metrics over 5 distinct lookback windows: **1 Day, 1 Week (7 Days), 1 Month, 3 Months, and 13 Months**. 

For every stock common to both exchanges, it tracks:
*   **Delivery Turnover (DT)**: Delivery Volume * Average Price.
*   **Delivery Percentage (D%)**: Delivery Volume / Total Volume * 100.
*   **Trade Worth (TW)**: Average size of a single trade (Volume * Avg Price / Total Trades).
*   **Turnover (TO)**: Aggregate value traded.

#### Proprietary Indicators calculated:
1.  **`VINOD TW` (Trade Worth Shift)**: Calculates how today's average trade size compares to medium-term historical size.
    $$\text{VINOD TW} = \frac{\text{Average}(1\text{W TW}, 1\text{M TW}, 3\text{M TW})}{1\text{D TW}}$$
2.  **`V.PRICE` (Short-term Price Velocity)**: Compares today's closing price against the average closing price of the prior 4 trading days.
    $$\text{V.PRICE} = \frac{\text{CLOSE}}{\text{Average Price of last 4 days}}$$
3.  **`DEL SPIKE COUNT` (Institutional Accumulation)**: Counts the number of trading sessions in the last 3 months where the stock's delivery percentage spike exceeded $1.1\times$ of its 13-month average.
4.  **`DT Ratio` (Medium-term Delivery Growth)**:
    $$\text{DT Ratio} = \frac{1\text{W Delivery Turnover}}{3\text{M Delivery Turnover}}$$
5.  **`SMA 20:10` (Moving Average Trend)**: The ratio of the 10-day SMA to the 20-day SMA.
6.  **`SHRINK VOLUME` (Volume Contraction Indicator)**: Measures how dry/contracted today's volume is compared to the 13-month average volume.
    $$\text{SHRINK VOLUME} = \frac{13\text{M Average Volume}}{\text{Today's Volume}}$$

---

### 2.2 Momentum Stocks Screen (`trending`)
Designed to flag stocks undergoing a strong breakout characterized by massive delivery accumulation and price trading above long-term moving averages.

*   **Logic**:
    1.  Calculates delivery accumulation ratios:
        $$\text{Ratio} = \frac{\text{Daily Delivery Turnover} \times \text{Daily Avg Trade Worth}}{\text{Historical Avg Delivery Turnover} \times \text{Historical Avg Trade Worth}}$$
    2.  Calculates these ratios for the current day ($D_0$), 1 day back ($D_1$), and 2 days back ($D_2$) relative to both 3-month and 13-month historical benchmarks.
*   **Screening Criteria**:
    *   $\text{Ratio}(D_0 \text{ vs } 3\text{M}) > 1.5$ and $\text{Ratio}(D_0 \text{ vs } 13\text{M}) > 1.5$
    *   $\text{Ratio}(D_1 \text{ vs } 3\text{M}) > 1.5$ and $\text{Ratio}(D_1 \text{ vs } 13\text{M}) > 1.5$
    *   $\text{Ratio}(D_2 \text{ vs } 3\text{M}) > 1.5$ and $\text{Ratio}(D_2 \text{ vs } 13\text{M}) > 1.5$
    *   $\text{Delivery Percent Spike} > 1.1$ (Current day delivery % divided by 13-month average delivery % is greater than 1.1)
    *   $\text{Close Price} > \text{50-day Simple Moving Average (50SMA)}$
*   **Output**: Exports lists to `TRENDING_{DATE}_NSE_BSE_COMMON.csv` and `TRENDING_{DATE}_BSE ONLY.csv`.

---

### 2.3 Volume Spike / Institutional Interest Screen (`trending_VolumePerTrader`)
Focuses on identifying stocks where the size of transactions per active participant has surged, which is typical of institutional blocks or smart-money entry.

*   **Screening Criteria**:
    *   $\text{Average Volume Per Trader (last 2 days)} \ge 2 \times \text{3-Month Average Volume Per Trader}$
    *   $\text{Gain Percent} > 0$ (Price must close in the green for the day)
*   **Output**: Saves matching tickers to `VolumeSpike_{DATE}_NSE_BSE_COMMON.csv`.

---

### 2.4 Sequential Accumulation Screen (`TradeWorthMovement`)
Identifies stocks experiencing steady, low-volatility accumulation. It looks for rising delivery volumes accompanied by growing trade sizes, without triggering a massive price spike that would alert the broader market.

*   **Screening Criteria**:
    *   **Delivery Growth**: 5-Day Avg Delivery Turnover > 1-Month Avg Delivery Turnover > 3-Month Avg Delivery Turnover.
    *   **Size Growth**: 5-Day Avg Trade Worth > 1-Month Avg Trade Worth > 3-Month Avg Trade Worth.
    *   **Controlled Price Appreciation**: Today's close must be between **5% and 10% higher** than the close 5 days ago (representing a steady, orderly upward trend).
*   **Output**: Saves top 5 matching stocks sorted by 5-Day to 1-Month Trade Worth ratio to `TradeWorthMovement_{DATE}_NSE_BSE_COMMON.csv`.

---

### 2.5 Volume Contraction / Shrink Volume Screen (`shrink_trade`)
Identifies stocks showing extreme volume contraction (dryness) after a history of institutional interest. In technical analysis, volume drying up on consolidations indicates a lack of sellers, setting up the stock for a low-risk explosive breakout.

*   **Screening Criteria**:
    *   $\text{DEL SPIKE COUNT} > 15$ (Must have had at least 15 delivery spike sessions in the last 3 months, showing consistent historical buying).
    *   $\text{Today's Shrink Volume} > 2.5 \times \text{Average Shrink Volume of the last 20 days}$ (Today's volume is extremely dry compared to the average dryness).
    *   $\text{Today's Shrink Volume} = \text{Maximum Shrink Volume of the last 20 days}$ (Today's volume is the most dry it has been in the last 20 sessions).
*   **Output**: Saves matches to `Shrink_volume_{DATE}_NSE_BSE_COMMON.csv`.

---

## 3. Modular Implementation Roadmap

To fully migrate the legacy monolithic code to the modern modular format, the following phases are planned:

### Phase 1: Complete Ingestion Modernization (Completed)
*   Replace manual file uploads via Tkinter dialogs with the automated fetcher (`fetcher.py`).
*   Replace file cleaning and custom CSV builders with the DataCleaner (`cleanup.py`).
*   Establish optimized batch importing into unified tables (`importer.py` & `run_bulk.py`).

### Phase 2: Analytics Module Creation (Proposed)
*   Create `data/analytics.py` containing:
    *   `class MomentumScreen` (implementing `trending()`).
    *   `class VolumeSpikeScreen` (implementing `trending_VolumePerTrader()`).
    *   `class AccumulationScreen` (implementing `TradeWorthMovement()`).
    *   `class VolumeContractionScreen` (implementing `shrink_trade()`).
*   Avoid temporary tables in MySQL by utilizing modern SQL features (Common Table Expressions - CTEs, window functions) or pandas processing to perform the calculations.

### Phase 3: Reporting & Task Scheduling
*   Integrate CLI commands or configuration files to automatically trigger daily screens and email/save output CSV reports to the `outputs/` directory.
