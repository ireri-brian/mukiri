import sqlite3
import json
import os
from datetime import datetime

from config import DATABASE_PATH


def connect():
    os.makedirs("data", exist_ok=True)

    return sqlite3.connect(DATABASE_PATH)

def initialize_database():

    connection = connect()

    cursor = connection.cursor()

    cursor.execute("""  
        CREATE TABLE IF NOT EXISTS system_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        cpu REAL,
        ram REAL,
        disk REAL,
        process_count INTEGER

        )
    """)

    cursor.execute(""" 
        CREATE TABLE IF NOT EXISTS agent_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT, 
            command TEXT,
            response TEXT
        )
     """)

    connection.commit()
    connection.close()

def save_snapshot(data):

    connection = connect()
    cursor = connection.cursor()
    cursor.execute("""
        INSERT INTO system_history
        (timestamp, cpu, ram, disk, process_count)
        VALUES (?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(),
        data["cpu"],
        data["ram"],
        data["disk"],
        data["processes"]
    ))

    connection.commit()
    connection.close()

def  save_log(command, response):

    connection = connect()
    cursor = connection.cursor()
    cursor.execute(""" 
            INSERT INTO agent_logs
            (timestamp, command, response)

            VALUES (? ,? ,? )
    """, (
        datetime.now().isoformat(),command,json.dumps(response, default=str)
    ))

    connection.commit()
    connection.close()

def get_history(limit=10):

        connection = connect()
        cursor = connection.cursor()

        cursor.execute(""" 
        SELECT timestamp, cpu, ram, disk, process_count
                FROM system_history
                ORDER BY id DESC
                LIMIT ?
        """, (limit,))

        results = cursor.fetchall()

        connection.close()

        return results
