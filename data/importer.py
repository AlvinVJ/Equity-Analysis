import os
import csv
import logging
import mysql.connector
from datetime import datetime
from db_utils import load_env

load_env()

class DataImporter:
    def __init__(self, date_obj):
        self.date = date_obj
        self.date_str_ymd = self.date.strftime("%Y-%m-%d")
        self.base_dir = os.path.join("data", self.date_str_ymd)
        self.bse_symbol_map = {}  # Map SCCODE -> SYMBOL
        
        # Database config
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'user': os.getenv('DB_USER'),
            'password': os.getenv('DB_PASSWORD'), 
            'database': os.getenv('DB_NAME', 'equity_analysis')
        }
        
        # Setup logging
        logging.basicConfig(level=logging.INFO, format="%(asctime)s : %(levelname)s : %(message)s")
        self.logger = logging.getLogger(__name__)

    def _get_db_connection(self):
        try:
            conn = mysql.connector.connect(**self.db_config)
            return conn
        except mysql.connector.Error as err:
            self.logger.error(f"Database connection failed: {err}")
            return None

    def _batch_insert(self, cursor, sql, data):
        if not data: return
        try:
            cursor.executemany(sql, data)
        except mysql.connector.Error as err:
            self.logger.error(f"Batch insert error: {err}")

    def import_bhav(self):
        """Import NSE and BSE Bhavcopy into unified 'bhav' table."""
        files = {
            'N': os.path.join(self.base_dir, "NSE Bhav.csv"),
            'B': os.path.join(self.base_dir, "BSE Bhav.csv")
        }
        
        conn = self._get_db_connection()
        if not conn: return
        cursor = conn.cursor()

        # Table structure specific order for insert
        # TRADEDATE, ISIN, MARKET, OPEN, HIGN, LOW, CLOSE, LAST, PREVCLOSE, TOTALTRADERS, TURNOVER, VOLUME, SYMBOL, SERIES_N, SCCODE_B, SCGROUP_B, TYPE_B
        insert_sql = """
            INSERT INTO BHAV (
                TRADEDATE, ISIN, MARKET, OPEN, HIGN, LOW, CLOSE, LAST, PREVCLOSE, 
                TOTALTRADERS, TURNOVER, VOLUME, SYMBOL, SERIES_N, SCCODE_B, SCGROUP_B, TYPE_B
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        try:
            for market, file_path in files.items():
                if not os.path.exists(file_path):
                    self.logger.warning(f"File not found: {file_path}")
                    continue
                
                self.logger.info(f"Importing {file_path} into BHAV (Market: {market})...")
                
                with open(file_path, 'r', encoding='utf-8-sig') as f:
                    reader = csv.reader(f)
                    next(reader) # Skip Header
                    
                    rows_to_insert = []
                    batch_size = 1000
                    
                    for row in reader:
                        # Cleaning NULLs
                        row = [None if val == '' or val == 'None' else val for val in row]
                        
                        if market == 'N':
                            # NSE CSV: TIMESTAMP(0), SYMBOL(1), SERIES(2), OPEN(3), HIGH(4), LOW(5), CLOSE(6), LAST(7), PREVCLOSE(8), TOTTRDQTY(9), TOTTRDVAL(10), TOTALTRADES(11), ISIN(12)
                            record = (
                                row[0], # TRADEDATE
                                row[12], # ISIN
                                'N',    # MARKET
                                row[3], # OPEN
                                row[4], # HIGN
                                row[5], # LOW
                                row[6], # CLOSE
                                row[7], # LAST
                                row[8], # PREVCLOSE
                                row[11], # TOTALTRADERS
                                row[10], # TURNOVER
                                row[9],  # VOLUME
                                row[1],  # SYMBOL
                                row[2],  # SERIES_N
                                None,    # SCCODE_B
                                None,    # SCGROUP_B
                                None     # TYPE_B
                            )
                        else:
                            # BSE CSV: TRADING_DATE(0), SC_CODE(1), SC_NAME(2), SC_GROUP(3), SC_TYPE(4), OPEN(5), HIGH(6), LOW(7), CLOSE(8), LAST(9), PREVCLOSE(10), NO_TRADES(11), NO_OF_SHRS(12), NET_TURNOV(13), ISIN_CODE(14)
                            sccode = row[1]
                            symbol = row[2]
                            
                            # Populate Map
                            if sccode and symbol:
                                self.bse_symbol_map[sccode] = symbol
                            
                            record = (
                                row[0], # TRADEDATE
                                row[14], # ISIN
                                'B',    # MARKET
                                row[5], # OPEN
                                row[6], # HIGN
                                row[7], # LOW
                                row[8], # CLOSE
                                row[9], # LAST
                                row[10], # PREVCLOSE
                                row[11], # TOTALTRADERS
                                row[13], # TURNOVER
                                row[12], # VOLUME
                                symbol,  # SYMBOL (Using ScName)
                                None,    # SERIES_N
                                sccode,  # SCCODE_B
                                row[3],  # SCGROUP_B
                                row[4]   # TYPE_B
                            )
                        
                        rows_to_insert.append(record)
                        
                        if len(rows_to_insert) >= batch_size:
                            self._batch_insert(cursor, insert_sql, rows_to_insert)
                            rows_to_insert = []
                    
                    if rows_to_insert:
                        self._batch_insert(cursor, insert_sql, rows_to_insert)
                        
            conn.commit()
            self.logger.info("Successfully imported BHAV data.")
            
        except Exception as e:
            self.logger.error(f"Error importing BHAV: {e}")
        finally:
            cursor.close()
            conn.close()

    def import_deli(self):
        """Import NSE and BSE Delivery into unified 'deli' table."""
        files = {
            'N': os.path.join(self.base_dir, "NSE Deli.csv"),
            'B': os.path.join(self.base_dir, "BSE Deli.csv")
        }
        
        conn = self._get_db_connection()
        if not conn: return
        cursor = conn.cursor()

        # TRADEDATE, SYMBOL, MARKET, VOLUME, DELIVOLUME, DELIPERCENT
        insert_sql = """
            INSERT INTO DELI (
                TRADEDATE, SYMBOL, MARKET, VOLUME, DELIVOLUME, DELIPERCENT
            ) VALUES (%s, %s, %s, %s, %s, %s)
        """

        try:
            for market, file_path in files.items():
                if not os.path.exists(file_path):
                    self.logger.warning(f"File not found: {file_path}")
                    continue
                
                self.logger.info(f"Importing {file_path} into DELI (Market: {market})...")
                
                with open(file_path, 'r', encoding='utf-8-sig') as f:
                    reader = csv.reader(f)
                    next(reader) # Skip Header
                    
                    rows_to_insert = []
                    batch_size = 1000
                    
                    for row in reader:
                        row = [None if val == '' or val == 'None' else val for val in row]
                        
                        if market == 'N':
                            # NSE Deli CSV: Timestamp(0), Symbol(1), Series(2), Volume(3), DeliVolume(4), Deli%(5)
                            symbol = row[1]
                            record = (
                                row[0], # TRADEDATE
                                symbol, # SYMBOL
                                'N',    # MARKET
                                row[3], # VOLUME
                                row[4], # DELIVOLUME
                                row[5]  # DELIPERCENT
                            )
                        else:
                            # BSE Deli CSV: Timestamp(0), ScCode(1), DeliVolume(2), DeliTurnover(3), DaysVolume(4), DaysTurnover(5), DeliPercent(6)
                            sccode = row[1]
                            # Use map to find symbol, fallback to sccode
                            symbol = self.bse_symbol_map.get(sccode, sccode)
                            
                            record = (
                                row[0], # TRADEDATE
                                symbol, # SYMBOL
                                'B',    # MARKET
                                row[4], # VOLUME (DaysVolume)
                                row[2], # DELIVOLUME
                                row[6]  # DELIPERCENT
                            )
                        
                        rows_to_insert.append(record)
                        
                        if len(rows_to_insert) >= batch_size:
                            self._batch_insert(cursor, insert_sql, rows_to_insert)
                            rows_to_insert = []
                    
                    if rows_to_insert:
                        self._batch_insert(cursor, insert_sql, rows_to_insert)
                        
            conn.commit()
            self.logger.info("Successfully imported DELI data.")
            
        except Exception as e:
            self.logger.error(f"Error importing DELI: {e}")
        finally:
            cursor.close()
            conn.close()

    def import_prices_clean(self):
        """Populate PRICES_CLEAN table from BHAV and DELI."""
        conn = self._get_db_connection()
        if not conn: return
        cursor = conn.cursor()

        self.logger.info(f"Populating PRICES_CLEAN for {self.date_str_ymd}...")

        # SQL provided by user, with added date filtering for the current run
        sql = """
        INSERT INTO PRICES_CLEAN (
            TRADEDATE, MARKET, SYMBOL, ISIN, OPEN, HIGH, LOW, CLOSE, 
            LAST, PREVCLOSE, TOTALTRADERS, TURNOVER, VOLUME, DELIVOLUME, DELIPERCENT
        )
        SELECT
            b.TRADEDATE, 
            b.MARKET, 
            b.SYMBOL, b.ISIN, b.OPEN, b.HIGN, b.LOW, b.CLOSE, 
            b.LAST, b.PREVCLOSE, b.TOTALTRADERS, b.TURNOVER, b.VOLUME, d.DELIVOLUME, d.DELIPERCENT
        FROM BHAV b
        INNER JOIN DELI d
          ON b.TRADEDATE = d.TRADEDATE
         AND b.SYMBOL = d.SYMBOL
         AND b.MARKET = d.MARKET
        WHERE b.TRADEDATE = %s
        """
        
        try:

            # Clear existing entries for this date first to allow re-runs
            delete_sql = "DELETE FROM PRICES_CLEAN WHERE TRADEDATE = %s"
            cursor.execute(delete_sql, (self.date_str_ymd,))
            
            cursor.execute(sql, (self.date_str_ymd,))
            conn.commit()
            self.logger.info(f"Successfully populated PRICES_CLEAN for {self.date_str_ymd}. Rows affected: {cursor.rowcount}")

        except mysql.connector.Error as err:
            self.logger.error(f"Error populating PRICES_CLEAN: {err}")
        finally:
            cursor.close()
            conn.close()

    def run(self):
        self.import_bhav()
        self.import_deli() 
        self.import_prices_clean()


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        date_str = sys.argv[1]
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            importer = DataImporter(dt)
            importer.run()
        except ValueError:
            print("Invalid date format. Use YYYY-MM-DD.")
    else:
        print("Please provide a date in YYYY-MM-DD format.")
