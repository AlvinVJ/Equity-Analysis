import os
import csv
import logging
from datetime import datetime

class DataCleaner:
    def __init__(self, date_obj):
        self.date = date_obj
        self.date_str_ymd = self.date.strftime("%Y-%m-%d")
        self.base_dir = os.path.join("data", "rawData", self.date_str_ymd)
        
        # Setup logging
        logging.basicConfig(level=logging.INFO, format="%(asctime)s : %(levelname)s : %(message)s")
        self.logger = logging.getLogger(__name__)

    def _get_files(self):
        """Identify relevant files in the directory."""
        files = {
            'nse_bhav': None,
            'bse_bhav': None,
            'nse_deli': None,
            'bse_deli': None
        }
        
        for f in os.listdir(self.base_dir):
            if f.startswith("BhavCopy_NSE_CM") and f.endswith(".csv"):
                files['nse_bhav'] = os.path.join(self.base_dir, f)
            elif f.startswith("BhavCopy_BSE_CM") and f.endswith(".CSV"):
                files['bse_bhav'] = os.path.join(self.base_dir, f)
            elif f.startswith("MTO_") and f.endswith(".DAT"):
                files['nse_deli'] = os.path.join(self.base_dir, f)
            elif f.startswith("SCBSEALL") and f.endswith(".TXT"):
                files['bse_deli'] = os.path.join(self.base_dir, f)
        
        return files

    def clean_nse_bhav(self, input_path):
        """Clean NSE Bhavcopy."""
        if not input_path:
            self.logger.warning("NSE Bhavcopy file not found.")
            return

        output_path = os.path.join(self.base_dir, "NSE Bhav.csv")
        self.logger.info(f"Cleaning NSE Bhavcopy: {input_path} -> {output_path}")

        try:
            with open(input_path, 'r', encoding='utf-8-sig') as f_in, \
                 open(output_path, 'w', encoding='utf-8-sig', newline='') as f_out:
                
                reader = csv.reader(f_in)
                writer = csv.writer(f_out)
                
                # Input Header (verified): 
                # [0]TradDt, [6]ISIN, [7]TckrSymb, [8]Srs, [14]Opn, [15]High, [16]Low, [17]Close, [18]Last, [19]PrevClose, [24]Vol, [25]Val, [26]Trades
                
                # Output Header
                writer.writerow(['TIMESTAMP', 'SYMBOL', 'SERIES', 'OPEN', 'HIGH', 'LOW', 'CLOSE', 'LAST', 'PREVCLOSE', 'TOTTRDQTY', 'TOTTRDVAL', 'TOTALTRADES', 'ISIN'])
                
                # Skip header
                next(reader, None)
                
                for row in reader:
                    if not row: continue
                    
                    # Logic from main14_fix.py
                    series = row[8]
                    isin = row[6]
                    
                    if series != 'EQ':
                        continue
                    if isin.startswith('INF'):
                        continue
                        
                    last_price = row[18]
                    if last_price == '':
                        continue

                    if float(last_price) == 0:
                        last_price = None

                    # Mapping
                    new_row = [
                        row[0], # TIMESTAMP (TradDt)
                        row[7], # SYMBOL
                        row[8], # SERIES
                        row[14], # OPEN
                        row[15], # HIGH
                        row[16], # LOW
                        row[17], # CLOSE
                        last_price, # LAST
                        row[19], # PREVCLOSE
                        row[24], # TOTTRDQTY
                        row[25], # TOTTRDVAL
                        row[26], # TOTALTRADES
                        row[6]  # ISIN
                    ]
                    writer.writerow(new_row)
                    
            self.logger.info("NSE Bhavcopy cleaned successfully.")
            
        except Exception as e:
            self.logger.error(f"Error cleaning NSE Bhavcopy: {e}")

    def clean_bse_bhav(self, input_path):
        """Clean BSE Bhavcopy."""
        if not input_path:
            self.logger.warning("BSE Bhavcopy file not found.")
            return

        output_path = os.path.join(self.base_dir, "BSE Bhav.csv")
        self.logger.info(f"Cleaning BSE Bhavcopy: {input_path} -> {output_path}")

        try:
            with open(input_path, 'r', encoding='utf-8-sig') as f_in, \
                 open(output_path, 'w', encoding='utf-8-sig', newline='') as f_out:
                
                reader = csv.reader(f_in)
                writer = csv.writer(f_out)
                
                # Input Header (verified):
                # [0]TradDt, [5]FinInstrmId(ScCode), [6]ISIN, [7]TckrSymb(ScName), [8]Srs(ScGroup), 
                # [14]Opn, [15]High, [16]Low, [17]Close, [18]Last, [19]PrevClose, [24]Vol, [25]Val, [26]Trades
                
                # Output Header
                writer.writerow(['TRADING_DATE', 'SC_CODE', 'SC_NAME', 'SC_GROUP', 'SC_TYPE', 'OPEN', 'HIGH', 'LOW', 'CLOSE', 'LAST', 'PREVCLOSE', 'NO_TRADES', 'NO_OF_SHRS', 'NET_TURNOV', 'ISIN_CODE'])
                
                # Skip header
                next(reader, None)
                
                valid_groups = ["A", "B", "X", "MS", "P", "T", "TS", "XT", "Z", "ZP"]
                
                for row in reader:
                    if not row: continue

                    # Logic from main14_fix.py
                    sc_name = row[7]
                    sc_group = row[8]
                    isin = row[6]
                    prev_close = row[19]
                    
                    if sc_name.endswith('#'):
                        continue
                    
                    if sc_group not in valid_groups:
                        continue
                        
                    if isin.startswith('INF'):
                        continue
                        
                    if prev_close == '':
                        continue

                    if float(prev_close) == 0:
                        prev_close = None

                    # Mapping
                    new_row = [
                        row[0], # TRADING_DATE
                        row[5], # SC_CODE
                        row[7], # SC_NAME
                        row[8], # SC_GROUP
                        'q',    # SC_TYPE (Hardcoded as 'q' in reference)
                        row[14], # OPEN
                        row[15], # HIGH
                        row[16], # LOW
                        row[17], # CLOSE
                        row[18], # LAST
                        row[19], # PREVCLOSE
                        row[26], # NO_TRADES (Index 26 in new format, logic used 26)
                        row[24], # NO_OF_SHRS (Vol)
                        row[25], # NET_TURNOV (Val)
                        row[6]   # ISIN_CODE
                    ]
                    writer.writerow(new_row)
            
            self.logger.info("BSE Bhavcopy cleaned successfully.")

        except Exception as e:
            self.logger.error(f"Error cleaning BSE Bhavcopy: {e}")

    def clean_nse_deli(self, input_path):
        """Clean NSE Delivery Data."""
        if not input_path:
            self.logger.warning("NSE Delivery file not found.")
            return

        output_path = os.path.join(self.base_dir, "NSE Deli.csv")
        self.logger.info(f"Cleaning NSE Delivery: {input_path} -> {output_path}")

        try:
            with open(input_path, 'r', encoding='utf-8-sig') as f_in:
                lines = f_in.readlines()
            
            if len(lines) < 5:
                self.logger.error("NSE Delivery file too short.")
                return
                
            # Parse Date from Header (Line 3: "Trade Date <09-FEB-2026>,Settlement Type <N>")
            header_line = lines[2]
            # Extract 09-FEB-2026
            try:
                date_part = header_line.split(',')[0] # "Trade Date <09-FEB-2026>"
                raw_date = date_part.split('<')[1].split('>')[0] # "09-FEB-2026"
                # Convert to YYYY-MM-DD
                dt = datetime.strptime(raw_date, "%d-%b-%Y")
                formatted_date = dt.strftime("%Y-%m-%d")
            except Exception as e:
                self.logger.error(f"Error parsing date from NSE Deli header: {e}")
                return

            with open(output_path, 'w', encoding='utf-8-sig', newline='') as f_out:
                writer = csv.writer(f_out)
                
                # Header
                writer.writerow(['Timestamp', 'Symbol', 'Series', 'Volume', 'DeliVolume', 'Deli%'])
                
                # Skip first 4 lines
                data_lines = lines[4:]
                
                for line in data_lines:
                    row = line.strip().split(',')
                    if len(row) < 7: continue
                    # row indices: [0]RecType, [1]SrNo, [2]Symbol, [3]Series, [4]TradedQty, [5]DeliQty, [6]Deli%
                    
                    # Logic says: row=[date, ele[2], ele[3], ele[4], ele[5], ele[6]]
                    # Filter: Series must be 'EQ' (wait, logic for NSE_DELI in InsertToTable says 'if ele[2] not in [EQ] continue', wait.
                    # InsertToTable: "if table in ['NSE_BHAV', 'NSE_DELI']: if ele[2] not in ['EQ',]: continue"
                    # But ele[2] in MTO is Symbol? 
                    # Ah, InsertToTable logic might be mixing indices from different file types?
                    # Let's check MakeCsvFile (Logic choice 3).
                    # MakeCsvFile choice 3:
                    #   writer.writerow(['Timestamp', 'Symbol', 'Series', 'Volume', 'DeliVolume', 'Deli%'])
                    #   row=[date, ele[2], ele[3], ele[4], ele[5], ele[6]]
                    # It DOES NOT filter by Series here. It filters in InsertToTable.
                    # I will NOT filter here to preserve data, OR I should filter to match "Cleanup".
                    # Let's check logic: "if table in ['NSE_BHAV', 'NSE_DELI']: if ele[2] not in ['EQ',]: continue"
                    # In NSE_DELI csv defined above, ele[2] IS SERIES (Timestamp, Symbol, Series...).
                    # So yes, I should probably filter Series == 'EQ'.
                    # In MTO file, Series is index 3.
                    
                    series = row[3]
                    if series != 'EQ':
                        continue # Filtering as per implied logic
                    
                    new_row = [
                        formatted_date,
                        row[2], # Symbol
                        row[3], # Series
                        row[4], # Volume
                        row[5], # DeliVolume
                        row[6]  # Deli%
                    ]
                    writer.writerow(new_row)

            self.logger.info("NSE Delivery cleaned successfully.")

        except Exception as e:
            self.logger.error(f"Error cleaning NSE Delivery: {e}")

    def clean_bse_deli(self, input_path):
        """Clean BSE Delivery Data."""
        if not input_path:
            self.logger.warning("BSE Delivery file not found.")
            return
            
        output_path = os.path.join(self.base_dir, "BSE Deli.csv")
        self.logger.info(f"Cleaning BSE Delivery: {input_path} -> {output_path}")
        
        try:
            with open(input_path, 'r', encoding='utf-8-sig') as f_in, \
                 open(output_path, 'w', encoding='utf-8-sig', newline='') as f_out:
                 
                # Input is pipe separated
                reader = csv.reader(f_in, delimiter='|')
                writer = csv.writer(f_out)
                
                # Output Header
                writer.writerow(['Timestamp', 'ScCode', 'DeliVolume', 'DeliTurnover', 'DaysVolume', 'DaysTurnover', 'DeliPercent'])
                
                # Skip header
                next(reader, None)
                
                for row in reader:
                    if not row: continue
                    # [0]DATE(DDMMYYYY), [1]ScCode, [2]DeliQty, [3]DeliVal, [4]DayVol, [5]DayTurn, [6]Deli%
                    
                    # Date formatting
                    d = row[0]
                    if len(d) == 8:
                        # DDMMYYYY -> YYYY-MM-DD
                        formatted_date = f"{d[4:]}-{d[2:4]}-{d[0:2]}"
                    else:
                        formatted_date = d
                        
                    new_row = [
                        formatted_date,
                        row[1], # ScCode
                        row[2], # DeliVolume
                        row[3], # DeliTurnover
                        row[4], # DaysVolume
                        row[5], # DaysTurnover
                        row[6]  # DeliPercent
                    ]
                    writer.writerow(new_row)

            self.logger.info("BSE Delivery cleaned successfully.")

        except Exception as e:
            self.logger.error(f"Error cleaning BSE Delivery: {e}")

    def run(self):
        files = self._get_files()
        
        self.clean_nse_bhav(files['nse_bhav'])
        self.clean_bse_bhav(files['bse_bhav'])
        self.clean_nse_deli(files['nse_deli'])
        self.clean_bse_deli(files['bse_deli'])

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        date_str = sys.argv[1]
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            cleaner = DataCleaner(dt)
            cleaner.run()
        except ValueError:
            print("Invalid date format. Use YYYY-MM-DD.")
    else:
        # Default to today or yesterday? Let's use yesterday for safety or current date logic
         print("Please provide a date in YYYY-MM-DD format.")
