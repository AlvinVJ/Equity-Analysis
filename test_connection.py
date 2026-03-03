import mysql.connector
import os
from db_utils import load_env

load_env()

try:
    conn = mysql.connector.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD')
    )
    if conn.is_connected():
        print("Connected to MySQL successfully!")
        cursor = conn.cursor()
        cursor.execute("SHOW DATABASES;")
        print("Databases:", [db[0] for db in cursor.fetchall()])
        cursor.close()
        conn.close()
    else:
        print("Connection failed.")
except mysql.connector.Error as err:
    print(f"Error: {err}")
