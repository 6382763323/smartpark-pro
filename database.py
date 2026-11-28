"""
database.py
-----------
SQLite connection management, schema creation and seed data for SmartPark Pro.

All SQL in this project is executed through get_db_connection() so that every
module uses the same database file and the same row factory.
"""

import os
import sqlite3

from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "database", "smartpark.db")

# The environment variable is useful for isolated automated tests:
#   $env:SMARTPARK_DB = "C:\temp\test.db"
DB_PATH = os.environ.get("SMARTPARK_DB", DEFAULT_DB_PATH)

# Demo accounts. Passwords are hashed with Werkzeug (PBKDF2-SHA256 by default).
DEMO_USERS = (
    ("attendant", "attendant123", "attendant"),
    ("manager", "manager123", "manager"),
)

CAR_SLOT_COUNT = 12
BIKE_SLOT_COUNT = 8


def get_db_connection():
    """Return a new SQLite connection configured for dictionary-like rows."""
    directory = os.path.dirname(os.path.abspath(DB_PATH))
    if directory:
        os.makedirs(directory, exist_ok=True)

    conn = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 10000")
    return conn


def init_db():
    """Create the schema and seed demo users/parking slots (idempotent)."""
    conn = get_db_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                username        TEXT NOT NULL UNIQUE,
                password_hash   TEXT NOT NULL,
                role            TEXT NOT NULL CHECK (role IN ('attendant', 'manager')),
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                is_locked       INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS parking_slots (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                slot_number    TEXT NOT NULL UNIQUE,
                vehicle_type   TEXT NOT NULL CHECK (vehicle_type IN ('Car', 'Bike')),
                status         TEXT NOT NULL DEFAULT 'Free'
                               CHECK (status IN ('Free', 'Occupied')),
                vehicle_number TEXT
            );

            CREATE TABLE IF NOT EXISTS parking_records (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_number TEXT NOT NULL,
                vehicle_type   TEXT NOT NULL CHECK (vehicle_type IN ('Car', 'Bike')),
                slot_number    TEXT NOT NULL,
                entry_time     TEXT NOT NULL,
                exit_time      TEXT,
                duration       TEXT,
                parking_fee    REAL,
                payment_status TEXT NOT NULL DEFAULT 'Pending'
            );

            CREATE INDEX IF NOT EXISTS idx_records_vehicle
                ON parking_records(vehicle_number);
            CREATE INDEX IF NOT EXISTS idx_records_entry
                ON parking_records(entry_time DESC);
            CREATE INDEX IF NOT EXISTS idx_records_exit
                ON parking_records(exit_time);
            CREATE INDEX IF NOT EXISTS idx_slots_status
                ON parking_slots(status, vehicle_type);
            """
        )

        # Seed the two demo accounts. INSERT OR IGNORE keeps any password the
        # user may have changed between runs.
        for username, password, role in DEMO_USERS:
            conn.execute(
                """INSERT OR IGNORE INTO users
                   (username, password_hash, role, failed_attempts, is_locked)
                   VALUES (?, ?, ?, 0, 0)""",
                (username, generate_password_hash(password), role),
            )

        # Seed 12 car slots (C01-C12) and 8 bike slots (B01-B08).
        for index in range(1, CAR_SLOT_COUNT + 1):
            conn.execute(
                """INSERT OR IGNORE INTO parking_slots
                   (slot_number, vehicle_type, status, vehicle_number)
                   VALUES (?, 'Car', 'Free', NULL)""",
                (f"C{index:02d}",),
            )
        for index in range(1, BIKE_SLOT_COUNT + 1):
            conn.execute(
                """INSERT OR IGNORE INTO parking_slots
                   (slot_number, vehicle_type, status, vehicle_number)
                   VALUES (?, 'Bike', 'Free', NULL)""",
                (f"B{index:02d}",),
            )
    finally:
        conn.close()


def unlock_user(username):
    """Reset the lockout counters for a demo account. Returns True if found."""
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            "UPDATE users SET failed_attempts = 0, is_locked = 0 WHERE username = ?",
            (username.strip().lower(),),
        )
        return cursor.rowcount > 0
    finally:
        conn.close()
