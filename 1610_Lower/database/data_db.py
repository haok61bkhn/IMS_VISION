import os
import sqlite3

DATABASE_DIR = "DATA/DATABASE"
os.makedirs(DATABASE_DIR, exist_ok=True)

class DataDB:
    def __init__(self):
        self.db_path = os.path.join(DATABASE_DIR, "data.db")
        self._create_table()

    def _create_table(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME,
                status BOOLEAN
            )
        ''')
        conn.commit()
        conn.close()

    def insert_data(self, timestamp, status):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO data (timestamp, status)
            VALUES (?, ?)
        ''', (timestamp, status))
        conn.commit()
        conn.close()

data_db = DataDB()
