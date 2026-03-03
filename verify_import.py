import mysql.connector as mc
import os
from db_utils import load_env

load_env()

def verify_import():
    try:
        conn = mc.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            database=os.getenv('DB_NAME', 'equity_analysis')
        )
        cursor = conn.cursor()

        # Check row counts
        cursor.execute("SELECT COUNT(*) FROM bhav")
        bhav_count = cursor.fetchone()[0]
        print(f"Total rows in bhav: {bhav_count}")

        cursor.execute("SELECT COUNT(*) FROM deli")
        deli_count = cursor.fetchone()[0]
        print(f"Total rows in deli: {deli_count}")

        # Check distinct markets
        cursor.execute("SELECT MARKET, COUNT(*) FROM bhav GROUP BY MARKET")
        print("Bhav Market distribution:", cursor.fetchall())

        cursor.execute("SELECT MARKET, COUNT(*) FROM deli GROUP BY MARKET")
        print("Deli Market distribution:", cursor.fetchall())
        
        # Check sample NSE data
        print("\nSample NSE Bhav Data:")
        cursor.execute("SELECT * FROM bhav WHERE MARKET='N' LIMIT 1")
        print(cursor.fetchone())

        # Check sample BSE data
        print("\nSample BSE Bhav Data:")
        cursor.execute("SELECT * FROM bhav WHERE MARKET='B' LIMIT 1")
        print(cursor.fetchone())
        
        conn.close()

    except mc.Error as e:
        print(f"Error validating data: {e}")

if __name__ == "__main__":
    verify_import()
