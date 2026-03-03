import os
import requests
import zipfile
import datetime
import shutil
from concurrent.futures import ThreadPoolExecutor

class DataFetcher:
    def __init__(self, date_obj):
        """
        Initialize the DataFetcher with a specific date.
        
        Args:
            date_obj (datetime.date): The date for which to fetch data.
        """
        self.date = date_obj
        self.date_str_ymd = self.date.strftime("%Y%m%d")
        self.date_str_dmy = self.date.strftime("%d%m%Y")
        self.date_str_dmy_short = self.date.strftime("%d%m%y")
        self.base_dir = os.path.join("data", "rawData", self.date.strftime("%Y-%m-%d"))
        
        # Ensure the directory exists
        os.makedirs(self.base_dir, exist_ok=True)
        
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }

    def _download_file(self, url, filename):
        """
        Helper method to download a file from a URL.
        """
        file_path = os.path.join(self.base_dir, filename)
        print(f"Downloading {url} to {file_path}...")
        try:
            response = requests.get(url, headers=self.headers, stream=True, timeout=30)
            if response.status_code == 200:
                with open(file_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                print(f"Successfully downloaded {filename}")
                return file_path
            else:
                print(f"Failed to download {url}. Status Code: {response.status_code}")
                return None
        except Exception as e:
            print(f"Error downloading {url}: {e}")
            return None

    def _unzip_file(self, zip_path, extract_to=None):
        """
        Helper method to unzip a file.
        """
        if not zip_path or not os.path.exists(zip_path):
            return
        
        if extract_to is None:
            extract_to = self.base_dir

        print(f"Unzipping {zip_path}...")
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_to)
            print(f"Extracted to {extract_to}")
            # Optional: Remove the zip file after extraction
            # os.remove(zip_path)
        except zipfile.BadZipFile:
            print(f"Error: {zip_path} is not a valid zip file.")
        except Exception as e:
            print(f"Error unzipping {zip_path}: {e}")

    def fetch_nse_bhav(self):
        """
        Fetch NSE Bhavcopy.
        URL Format: https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{YYYYMMDD}_F_0000.csv.zip
        """
        filename = f"BhavCopy_NSE_CM_0_0_0_{self.date_str_ymd}_F_0000.csv.zip"
        url = f"https://nsearchives.nseindia.com/content/cm/{filename}"
        zip_path = self._download_file(url, filename)
        if zip_path:
            self._unzip_file(zip_path)

    def fetch_nse_deli(self):
        """
        Fetch NSE Delivery Data.
        URL Format: https://nsearchives.nseindia.com/archives/equities/mto/MTO_{DDMMYYYY}.DAT
        """
        filename = f"MTO_{self.date_str_dmy}.DAT"
        url = f"https://nsearchives.nseindia.com/archives/equities/mto/{filename}"
        
        print(f"Attempting to download NSE Delivery Data: {url}")
        self._download_file(url, filename)

    def fetch_bse_bhav(self):
        """
        Fetch BSE Bhavcopy.
        URL Format (New): https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_{YYYYMMDD}_F_0000.CSV
        URL Format (Legacy Zip): https://www.bseindia.com/download/BhavCopy/Equity/EQ{DD}{MM}{YY}_CSV.ZIP
        """
        # Try New Format first (CSV)
        filename_new = f"BhavCopy_BSE_CM_0_0_0_{self.date_str_ymd}_F_0000.CSV"
        url_new = f"https://www.bseindia.com/download/BhavCopy/Equity/{filename_new}"
        
        print(f"Attempting to download BSE Bhavcopy (New Format): {url_new}")
        file_path = self._download_file(url_new, filename_new)
        
        if not file_path:
            # Fallback to Legacy ZIP
            print("New format download failed. Trying Legacy ZIP format...")
            filename_legacy = f"EQ{self.date_str_dmy_short}_CSV.ZIP"
            url_legacy = f"https://www.bseindia.com/download/BhavCopy/Equity/{filename_legacy}"
            zip_path = self._download_file(url_legacy, filename_legacy)
            if zip_path:
                self._unzip_file(zip_path)

    def fetch_bse_deli(self):
        """
        Fetch BSE Delivery Data.
        URL Format: https://www.bseindia.com/BSEDATA/gross/{YYYY}/SCBSEALL{DD}{MM}.zip
        """
        # Format: SCBSEALL{DD}{MM}.zip -> SCBSEALL0410.zip for 4th Oct
        filename = f"SCBSEALL{self.date.strftime('%d%m')}.zip"
        url = f"https://www.bseindia.com/BSEDATA/gross/{self.date.year}/{filename}"
        
        print(f"Attempting to download BSE Delivery Data: {url}")
        zip_path = self._download_file(url, filename)
        if zip_path:
            self._unzip_file(zip_path)

    def run(self):
        """
        Execute all fetch operations.
        """
        print(f"Starting data fetch for date: {self.date}")
        
        # Use ThreadPoolExecutor for parallel downloads
        with ThreadPoolExecutor(max_workers=3) as executor:
            executor.submit(self.fetch_nse_bhav)
            executor.submit(self.fetch_nse_deli)
            executor.submit(self.fetch_bse_bhav)
            
        self.fetch_bse_deli()
        print(f"Data fetch completed. Check directory: {self.base_dir}")

if __name__ == "__main__":
    # Example usage: Fetch for a known past trading date (e.g., last Friday or yesterday)
    # Check if a date is provided via command line, else use yesterday
    import sys
    
    if len(sys.argv) > 1:
        date_str = sys.argv[1]
        try:
            target_date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            print("Invalid date format. Use YYYY-MM-DD.")
            sys.exit(1)
    else:
        # Default to previous day (or today if needed, but markets might not be closed)
        target_date = datetime.date.today() - datetime.timedelta(days=1)
        # If today is Monday (0), Saturday (5), or Sunday (6), adjust to Friday
        if target_date.weekday() >= 5: # Sat or Sun
             target_date = target_date - datetime.timedelta(days=(target_date.weekday() - 4))

    fetcher = DataFetcher(target_date)
    fetcher.run()
