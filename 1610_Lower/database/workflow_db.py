import sqlite3
import os


DATABASE_DIR = "DATA/DATABASE"
os.makedirs(DATABASE_DIR, exist_ok=True)


class WorkflowDB:
    def __init__(self):
        self.db_path = os.path.join(DATABASE_DIR, "workflow.db")
        self._create_table()

    def _create_table(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS workflows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                workflow_path TEXT NOT NULL
            )
        """
        )
        conn.commit()
        conn.close()

    def insert_workflow(self, name, workflow_path):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO workflows (name, workflow_path)
                VALUES (?, ?)
            """,
                (name, workflow_path),
            )
            conn.commit()
            conn.close()
            return True
        except sqlite3.Error as e:
            print(f"Error inserting workflow: {e}")
            return False

    def get_workflow(self, name):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM workflows WHERE name = ?
            """,
                (name,),
            )
            return cursor.fetchone()
        except sqlite3.Error as e:
            print(f"Error getting workflow: {e}")
            return None

    def delete_workflow(self, name):
        try:
            workflow = self.get_workflow(name)
            if not workflow:
                return False
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                DELETE FROM workflows
                WHERE name = ?
            """,
                (name,),
            )
            conn.commit()
            conn.close()
            return True
        except sqlite3.Error as e:
            print(f"Error deleting workflow: {e}")
            return False

    def get_all_workflows(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name, workflow_path FROM workflows")
        workflows = cursor.fetchall()
        conn.close()
        return workflows

    def get_workflow_path(self, name):
        workflow = self.get_workflow(name)
        if workflow:
            return workflow[2]
        return None


workflow_db = WorkflowDB()
