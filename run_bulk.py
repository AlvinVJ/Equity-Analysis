from datetime import date, timedelta
import logging
import sys
import os

# Add current directory to path so we can import modules from data package
sys.path.append(os.getcwd())

from data.fetcher import DataFetcher
from data.cleanup import DataCleaner
from data.importer import DataImporter

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s : %(levelname)s : %(message)s",
    handlers=[
        logging.FileHandler("bulk_run.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def run_pipeline(start_date, end_date):
    current_date = start_date
    delta = timedelta(days=1)

    while current_date <= end_date:
        logger.info(f"========== Processing Date: {current_date} ==========")
        try:
            # Step 1: Fetch Data
            logger.info(f"[{current_date}] Starting Data Fetch...")
            fetcher = DataFetcher(current_date)
            fetcher.run()
            logger.info(f"[{current_date}] Data Fetch Completed.")

            # Step 2: Clean Data
            logger.info(f"[{current_date}] Starting Data Cleanup...")
            cleaner = DataCleaner(current_date)
            cleaner.run()
            logger.info(f"[{current_date}] Data Cleanup Completed.")

            # Step 3: Import Data
            logger.info(f"[{current_date}] Starting Data Import...")
            importer = DataImporter(current_date)
            # Ensure DB connection works before running
            if importer._get_db_connection():
                importer.run()
                logger.info(f"[{current_date}] Data Import Completed.")
            else:
                logger.error(f"[{current_date}] Skipping Import: Database connection failed.")

        except Exception as e:
            logger.error(f"[{current_date}] Pipeline Failed: {e}")
        
        current_date += delta

if __name__ == "__main__":
    # Define date range: Jan 31 2026 to Feb 10 2026
    start_dt = date(2026, 1, 31)
    end_dt = date(2026, 2, 10)
    
    logger.info(f"Starting bulk processing from {start_dt} to {end_dt}")
    run_pipeline(start_dt, end_dt)
    logger.info("Bulk processing finished.")
