import os
import sqlite3

DATABASE_DIR = "DATA/DATABASE"
os.makedirs(DATABASE_DIR, exist_ok=True)

class HistoryDB:
    def __init__(self):
        self.db_path = os.path.join(DATABASE_DIR, "history.db")
        self._create_table()

    def _create_table(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                number_ok INTEGER DEFAULT 0,
                number_ng INTEGER DEFAULT 0,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()

    def increase(self, number_ok, number_ng):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO history (number_ok, number_ng)
            VALUES (?, ?)
        ''', (number_ok, number_ng))
        conn.commit()
        conn.close()

    def get_data(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT SUM(number_ok) as total_ok, SUM(number_ng) as total_ng
            FROM history
        ''')
        result = cursor.fetchone()
        conn.close()
        return {
            "number_ok": result[0] or 0,
            "number_ng": result[1] or 0
        }

    def reset_data(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM history')
        conn.commit()
        conn.close()

history_db = HistoryDB()