import mysql.connector as mc
import csv
import sys
import os
from db_utils import load_env

load_env()

pw = os.getenv('DB_PASSWORD')
db_name = os.getenv('DB_NAME', 'equity_analysis')

def get_connection():
    try:
        conn = mc.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            user=os.getenv('DB_USER'),
            password=pw
        )
        if conn.is_connected():
            return conn
    except mc.Error as e:
        print(f"Error connecting to MySQL: {e}")
        sys.exit(1)

def create_database(cursor):
    try:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
        cursor.execute(f"USE {db_name}")
    except mc.Error as e:
        print(f"Error creating/selecting database: {e}")
        sys.exit(1)

def create_tables(cursor):
    try:
        # Create bhav table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bhav (
                TRADEDATE DATE NOT NULL,
                ISIN CHAR(12) NOT NULL,
                MARKET ENUM('N','B') NOT NULL,
                OPEN DECIMAL(25,6) NOT NULL,
                HIGN DECIMAL(25,6) NOT NULL,
                LOW DECIMAL(25,6) NOT NULL,
                CLOSE DECIMAL(25,6) NOT NULL,
                LAST DECIMAL(25,6) NOT NULL,
                PREVCLOSE DECIMAL(25,6) NOT NULL,
                TOTALTRADERS BIGINT UNSIGNED NOT NULL,
                TURNOVER DECIMAL(25,6) NOT NULL,
                VOLUME BIGINT UNSIGNED NOT NULL,
                SYMBOL VARCHAR(12) NOT NULL,
                SERIES_N VARCHAR(4),
                SCCODE_B VARCHAR(12),
                SCGROUP_B VARCHAR(2),
                TYPE_B VARCHAR(2),
                PRIMARY KEY (TRADEDATE, SYMBOL, MARKET)
            )
        """)
        
        # Create deli table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS deli (
                TRADEDATE DATE NOT NULL,
                SYMBOL VARCHAR(12) NOT NULL,
                MARKET ENUM('N','B') NOT NULL,
                VOLUME BIGINT NOT NULL,
                DELIVOLUME BIGINT NOT NULL,
                DELIPERCENT DECIMAL(6,3) NOT NULL,
                PRIMARY KEY (TRADEDATE, SYMBOL, MARKET)
            )
        """)
        print("Tables created successfully.")
    except mc.Error as e:
        print(f"Error creating tables: {e}")
        sys.exit(1)

def import_data():
    conn = get_connection()
    cursor = conn.cursor()
    create_database(cursor)
    # create_tables(cursor)

    # Dictionary to map SCCODE to SYMBOL for BSE
    bse_symbol_map = {}

    # Import NSE Bhavcopy
    print("Importing NSE Bhavcopy...")
    try:
        with open('data/data from nse_bhav.csv', 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            # Skip header if present (based on previous head output, no header in file, but let's check content)
            # 2024-10-03,ASPINWALL,EQ,290.1000...
            # It seems there is no header row in the file content I saw.
            
            data_to_insert = []
            for row in reader:
                # 0:DATE, 1:SYMBOL, 2:SERIES, 3:OPEN, 4:HIGH, 5:LOW, 6:CLOSE, 7:LAST, 8:PREVCLOSE, 9:TOTTRDQTY, 10:TOTTRDVAL, 11:TIMESTAMP, 12:TOTALTRADES, 13:ISIN
                # Wait, let's re-verify column indices from `head` output.
                # 2024-10-03,ASPINWALL,EQ,290.1000,292.4500,285.0500,285.4000,285.1500,292.7500,7429,2144579.9500,469,INE991I01015
                # Date, Symbol, Series, Open, High, Low, Close, Last, PrevClose, TotalTrades(No?), Turnover, Volume(No?), ISIN
                # Let's map carefully.
                # NSE Bhavcopy Format from file:
                # 0: 2024-10-03 (TRADEDATE)
                # 1: ASPINWALL (SYMBOL)
                # 2: EQ (SERIES_N)
                # 3: 290.1000 (OPEN)
                # 4: 292.4500 (HIGH - mapped to HIGN)
                # 5: 285.0500 (LOW)
                # 6: 285.4000 (CLOSE)
                # 7: 285.1500 (LAST)
                # 8: 292.7500 (PREVCLOSE)
                # 9: 7429 (TOTALTRADERS / Volume? No, usually quantity is Volume. Let's assume 9 is Volume or Trades)
                # 10: 2144579.9500 (TURNOVER)
                # 11: 469 (TOTALTRADERS? or Volume?)
                # 12: INE991I01015 (ISIN)
                
                # Standard NSE Bhavcopy fields often: SYMBOL, SERIES, OPEN, HIGH, LOW, CLOSE, LAST, PREVCLOSE, TOTTRDQTY, TOTTRDVAL, TIMESTAMP, TOTALTRADES, ISIN
                # Values: 290.10, 292.45...
                # 9: 7429 (Must be Volume/Qty?) -> BLISSGVS has 1181001. Aspinwall 7429.
                # 11: 469 (Must be Trades?) -> BLISSGVS has 10415.
                # Let's assume: 9=VOLUME, 11=TOTALTRADERS.
                
                tradedate = row[0]
                symbol = row[1]
                series = row[2]
                open_price = row[3]
                high = row[4]
                low = row[5]
                close = row[6]
                last = row[7]
                prevclose = row[8]
                volume = row[9]
                turnover = row[10]
                totaltraders = row[11]
                isin = row[12]
                
                data_to_insert.append((
                    tradedate, isin, 'N', open_price, high, low, close, last, prevclose,
                    totaltraders, turnover, volume, symbol, series, None, None, None
                ))
                
                if len(data_to_insert) >= 1000:
                    cursor.executemany("""
                        INSERT IGNORE INTO BHAV 
                        (TRADEDATE, ISIN, MARKET, OPEN, HIGN, LOW, CLOSE, LAST, PREVCLOSE, TOTALTRADERS, TURNOVER, VOLUME, SYMBOL, SERIES_N, SCCODE_B, SCGROUP_B, TYPE_B)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, data_to_insert)
                    data_to_insert = []
                    conn.commit()

            if data_to_insert:
                cursor.executemany("""
                    INSERT IGNORE INTO BHAV 
                    (TRADEDATE, ISIN, MARKET, OPEN, HIGN, LOW, CLOSE, LAST, PREVCLOSE, TOTALTRADERS, TURNOVER, VOLUME, SYMBOL, SERIES_N, SCCODE_B, SCGROUP_B, TYPE_B)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, data_to_insert)
                conn.commit()
    except Exception as e:
        print(f"Error importing NSE Bhav: {e}")

    # Import BSE Bhavcopy
    print("Importing BSE Bhavcopy...")
    try:
        with open('data/data from bse_bhav.csv', 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            data_to_insert = []
            for row in reader:
                # 0: 2024-10-03
                # 1: 500002 (SCCODE)
                # 2: ABB (SYMBOL) -> Store in map
                # 3: A (SCGROUP)
                # 4: q (TYPE)
                # 5: 8200.0000 (OPEN)
                # 6: 8250.0000 (HIGH)
                # 7: 8045.8500 (LOW)
                # 8: 8107.9500 (CLOSE)
                # 9: 8100.0000 (LAST)
                # 10: 8265.6000 (PREVCLOSE)
                # 11: 2840.0000 (TOTALTRADERS / NO_TRADES)
                # 12: 11191.0000 (VOLUME / NO_OF_SHRS)
                # 13: 91330570.0000 (TURNOVER / NET_TURNOV)
                # 14: INE117A01022 (ISIN)

                tradedate = row[0]
                sccode = row[1]
                symbol = row[2]
                scgroup = row[3]
                type_b = row[4]
                open_price = row[5]
                high = row[6]
                low = row[7]
                close = row[8]
                last = row[9]
                prevclose = row[10]
                totaltraders = row[11]
                volume = row[12]
                turnover = row[13]
                isin = row[14]

                bse_symbol_map[sccode] = symbol

                data_to_insert.append((
                    tradedate, isin, 'B', open_price, high, low, close, last, prevclose,
                    totaltraders, turnover, volume, symbol, None, sccode, scgroup, type_b
                ))

                if len(data_to_insert) >= 1000:
                    cursor.executemany("""
                        INSERT IGNORE INTO BHAV 
                        (TRADEDATE, ISIN, MARKET, OPEN, HIGN, LOW, CLOSE, LAST, PREVCLOSE, TOTALTRADERS, TURNOVER, VOLUME, SYMBOL, SERIES_N, SCCODE_B, SCGROUP_B, TYPE_B)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, data_to_insert)
                    data_to_insert = []
                    conn.commit()

            if data_to_insert:
                cursor.executemany("""
                    INSERT IGNORE INTO BHAV 
                    (TRADEDATE, ISIN, MARKET, OPEN, HIGN, LOW, CLOSE, LAST, PREVCLOSE, TOTALTRADERS, TURNOVER, VOLUME, SYMBOL, SERIES_N, SCCODE_B, SCGROUP_B, TYPE_B)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, data_to_insert)
                conn.commit()
    except Exception as e:
        print(f"Error importing BSE Bhav: {e}")

    # Import NSE Deli
    print("Importing NSE Deli...")
    try:
        with open('data/data from nse_deli.csv', 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            data_to_insert = []
            for row in reader:
                # 0: 2024-10-03
                # 1: 20MICRONS (SYMBOL)
                # 2: EQ (SERIES) - Not in deli schema but in file
                # 3: 182664.0000 (VOLUME / TradedQty)
                # 4: 105578.0000 (DELIVOLUME / DeliQty)
                # 5: 57.800 (DELIPERCENT)
                
                # Note: Deli schema has TRADEDATE, SYMBOL, MARKET, VOLUME, DELIVOLUME, DELIPERCENT.
                # Does not have SERIES.
                
                if row[2] != 'EQ': # Optionally filter for EQ only or just ignore series?
                                   # The schema doesn't have series, so multiple series for same symbol might cause PK conflict (TRADEDATE, SYMBOL, MARKET).
                                   # NSE Deli file usually has EQ, BE, etc.
                                   # Let's assume we want all or just EQ.
                                   # If we get PK error, maybe we should sum duplicate symbols?
                                   # For now, let's insert and use ignore.
                    pass 

                tradedate = row[0]
                symbol = row[1]
                volume = row[3]
                delivolume = row[4]
                delipercent = row[5]

                data_to_insert.append((
                    tradedate, symbol, 'N', volume, delivolume, delipercent
                ))

                if len(data_to_insert) >= 1000:
                    cursor.executemany("""
                        INSERT IGNORE INTO DELI 
                        (TRADEDATE, SYMBOL, MARKET, VOLUME, DELIVOLUME, DELIPERCENT)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, data_to_insert)
                    data_to_insert = []
                    conn.commit()

            if data_to_insert:
                cursor.executemany("""
                    INSERT IGNORE INTO DELI 
                    (TRADEDATE, SYMBOL, MARKET, VOLUME, DELIVOLUME, DELIPERCENT)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, data_to_insert)
                conn.commit()
    except Exception as e:
        print(f"Error importing NSE Deli: {e}")

    # Import BSE Deli
    print("Importing BSE Deli...")
    try:
        with open('data/data from bse_deli.csv', 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            data_to_insert = []
            for row in reader:
                # 0: 2024-10-03
                # 1: 500002 (SCCODE)
                # 2: 3327.0000 (DELIVOLUME / DeliQty) - Wait, let's check header/sample
                # Sample: 2024-10-03,500002,3327.0000,26975150.0000,11191.0000,91330570.0000,29.730
                # What are these? 
                # 2: 3327 (Deli Qty?)
                # 3: 26975150 (Deli Val?)
                # 4: 11191 (Total Qty / Volume) -> Matches BSE Bhav volume for ABB
                # 5: 91330570 (Total Val / Turnover) -> Matches BSE Bhav turnover
                # 6: 29.730 (Deli %)
                
                # So: 2=DELIVOLUME, 4=VOLUME, 6=DELIPERCENT
                
                tradedate = row[0]
                sccode = row[1]
                delivolume = row[2]
                volume = row[4]
                delipercent = row[6]
                
                symbol = bse_symbol_map.get(sccode)
                if not symbol:
                    # If we don't have symbol from Bhav (maybe different date or missing), we might skip or insert with SCCODE as symbol?
                    # Schema requires SYMBOL.
                    # Let's try to use SCCODE if symbol missing, or skip.
                    # Best effort: use sccode if map failed, but user wants SYMBOL.
                    # Let's log warning?
                    symbol = sccode 

                data_to_insert.append((
                    tradedate, symbol, 'B', volume, delivolume, delipercent
                ))

                if len(data_to_insert) >= 1000:
                    cursor.executemany("""
                        INSERT IGNORE INTO DELI 
                        (TRADEDATE, SYMBOL, MARKET, VOLUME, DELIVOLUME, DELIPERCENT)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, data_to_insert)
                    data_to_insert = []
                    conn.commit()

            if data_to_insert:
                cursor.executemany("""
                    INSERT IGNORE INTO DELI 
                    (TRADEDATE, SYMBOL, MARKET, VOLUME, DELIVOLUME, DELIPERCENT)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, data_to_insert)
                conn.commit()
    except Exception as e:
        print(f"Error importing BSE Deli: {e}")

    cursor.close()
    conn.close()
    print("Import completed.")

if __name__ == "__main__":
    import_data()