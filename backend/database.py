import sqlite3
import os
import json
import time
from typing import List, Dict, Any

DB_PATH = "data/hwsec_database.db"

class DatabaseManager:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # 1. Shipments Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS shipments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tracking_number TEXT UNIQUE NOT NULL,
                    origin TEXT NOT NULL,
                    manufacturer TEXT NOT NULL,
                    item_name TEXT NOT NULL,
                    status TEXT DEFAULT 'PENDING',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 2. Inspection Records Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS inspections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    shipment_id INTEGER NOT NULL,
                    threat_score REAL NOT NULL,
                    cv_status TEXT NOT NULL,
                    rf_status TEXT NOT NULL,
                    anomalies_count INTEGER NOT NULL,
                    report_path TEXT,
                    inspected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (shipment_id) REFERENCES shipments(id)
                )
            ''')

            # Insert sample initial data if empty
            cursor.execute("SELECT COUNT(*) FROM shipments")
            if cursor.fetchone()[0] == 0:
                cursor.execute('''
                    INSERT INTO shipments (tracking_number, origin, manufacturer, item_name, status)
                    VALUES 
                    ('SHIP-2026-001', 'Taiwan', 'MicroTech Global', 'Main Router Board v2', 'APPROVED'),
                    ('SHIP-2026-002', 'Germany', 'Siemens HW Logistics', 'Industrial Controller Board', 'PENDING'),
                    ('SHIP-2026-003', 'Japan', 'Tokyo Cybertronics', 'Encrypted Gateway PCB', 'SUSPECTED')
                ''')
                conn.commit()

    def add_shipment(self, tracking_number: str, origin: str, manufacturer: str, item_name: str):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO shipments (tracking_number, origin, manufacturer, item_name)
                VALUES (?, ?, ?, ?)
            ''', (tracking_number, origin, manufacturer, item_name))
            conn.commit()
            return cursor.lastrowid

    def list_shipments(self) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM shipments ORDER BY id DESC")
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def record_inspection(self, shipment_id: int, threat_score: float, cv_status: str, rf_status: str, anomalies_count: int, report_path: str):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO inspections (shipment_id, threat_score, cv_status, rf_status, anomalies_count, report_path)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (shipment_id, threat_score, cv_status, rf_status, anomalies_count, report_path))

            # Update shipment status
            new_status = "APPROVED" if threat_score < 30 and anomalies_count == 0 else "REJECTED"
            cursor.execute("UPDATE shipments SET status = ? WHERE id = ?", (new_status, shipment_id))
            conn.commit()

if __name__ == "__main__":
    db = DatabaseManager()
    print(f"[Database] SQLite DB initialized with {len(db.list_shipments())} initial shipments.")
