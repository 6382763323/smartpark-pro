"""
test_smoke.py
-------------
End-to-end smoke tests for SmartPark Pro.

Run: python test_smoke.py
Tests run against a temporary SQLite database, so the application database
created by `python app.py` is never modified.
"""

import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta

# Point the application at an isolated database before importing it.
_TEST_DIR = tempfile.mkdtemp(prefix="smartpark_smoke_")
os.environ["SMARTPARK_DB"] = os.path.join(_TEST_DIR, "smartpark_test.db")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_module  # noqa: E402
import database  # noqa: E402
from billing import calculate_parking_fee  # noqa: E402


class SmartParkSmokeTests(unittest.TestCase):
    """Sequential workflow tests covering the required demo scenarios."""

    @classmethod
    def setUpClass(cls):
        cls.client = app_module.app.test_client()

    def test_01_billing_rules(self):
        """Fee rules: first hour, extra hours, rounding and the ₹100 cap."""
        start = datetime(2026, 1, 1, 10, 0, 0)
        cases = [
            (30, 20, "30m"),
            (60, 20, "1h"),
            (90, 30, "1h30m"),
            (120, 30, "2h"),
            (180, 40, "3h"),
            (600, 100, "10h (cap)"),
            (1500, 100, "25h (cap)"),
        ]
        for minutes, expected_fee, label in cases:
            with self.subTest(case=label):
                result = calculate_parking_fee(start, start + timedelta(minutes=minutes))
                self.assertEqual(result["fee"], expected_fee, label)

    def test_02_full_workflow(self):
        client = self.client

        # --- Protected routes and login errors ---
        response = client.get("/attendant/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

        for remaining in (2, 1):
            response = client.post(
                "/login", data={"username": "attendant", "password": "wrong-password"}
            )
            self.assertIn(b"Invalid username or password.", response.data)
            self.assertIn(f"{remaining} attempt(s) remaining".encode(), response.data)

        response = client.post(
            "/login", data={"username": "attendant", "password": "wrong-password"}
        )
        self.assertIn(b"Account locked after 3 consecutive failed attempts", response.data)

        # A locked account rejects even the correct password.
        response = client.post(
            "/login", data={"username": "attendant", "password": "attendant123"}
        )
        self.assertIn(b"Account locked", response.data)

        self.assertTrue(database.unlock_user("attendant"))

        # --- Successful attendant login ---
        response = client.post(
            "/login", data={"username": "attendant", "password": "attendant123"}
        )
        self.assertEqual(response.status_code, 302)
        dashboard = client.get("/attendant/dashboard")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn(b"Attendant Dashboard", dashboard.data)

        slots_page = client.get("/slots")
        self.assertIn(b"C01", slots_page.data)
        self.assertIn(b"B01", slots_page.data)

        # --- Car entry + duplicate rejection ---
        response = client.post(
            "/entry",
            data={"vehicle_number": "mh-12 ab 1234", "vehicle_type": "Car"},
            follow_redirects=True,
        )
        self.assertIn(b"MH12AB1234 entered successfully", response.data)
        self.assertIn(b"Allocated slot: C01", response.data)

        duplicate = client.post(
            "/entry", data={"vehicle_number": "MH12AB1234", "vehicle_type": "Car"}
        )
        self.assertIn(b"already parked", duplicate.data)

        # --- Bike entry ---
        response = client.post(
            "/entry", data={"vehicle_number": "KA01AB1234", "vehicle_type": "Bike"}
        )
        self.assertEqual(response.status_code, 302)

        stats = client.get("/api/stats").get_json()
        self.assertEqual(stats["total_slots"], 20)
        self.assertEqual(stats["occupied_slots"], 2)
        self.assertEqual(stats["available_slots"], 18)
        self.assertEqual(stats["parked_vehicles"], 2)
        self.assertEqual(stats["car_occupied"], 1)
        self.assertEqual(stats["bike_occupied"], 1)

        # --- Manager role protection ---
        client.get("/logout")
        response = client.post(
            "/login", data={"username": "manager", "password": "manager123"}
        )
        self.assertEqual(response.status_code, 302)
        manager_page = client.get("/manager/dashboard")
        self.assertIn(b"Manager Dashboard", manager_page.data)
        self.assertIn(b"MH12AB1234", manager_page.data)
        self.assertIn(b"Read-only access", manager_page.data)

        for protected in ("/entry", "/exit"):
            blocked = client.get(protected, follow_redirects=True)
            self.assertIn(b"do not have permission", blocked.data)

        self.assertIn(b"MH12AB1234", client.get("/history").data)

        # --- Logout destroys the session ---
        client.get("/logout")
        after_logout = client.get("/attendant/dashboard")
        self.assertEqual(after_logout.status_code, 302)
        self.assertIn("/login", after_logout.headers["Location"])

        # --- Exit billing: 10 hours must hit the ₹100 cap ---
        client.post("/login", data={"username": "attendant", "password": "attendant123"})
        conn = database.get_db_connection()
        car_record = conn.execute(
            "SELECT * FROM parking_records WHERE vehicle_number = 'MH12AB1234'"
        ).fetchone()
        self.assertIsNotNone(car_record)
        entry_time = datetime.fromisoformat(car_record["entry_time"])
        exit_time = entry_time + timedelta(hours=10)
        conn.close()

        response = client.post(
            "/exit",
            data={
                "vehicle_number": "MH12AB1234",
                "exit_time": exit_time.replace(microsecond=0).isoformat(sep="T"),
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/receipt/", response.headers["Location"])

        receipt = client.get(response.headers["Location"])
        self.assertIn(b"MH12AB1234", receipt.data)
        self.assertIn("₹100".encode("utf-8"), receipt.data)
        self.assertIn(b"Paid", receipt.data)

        conn = database.get_db_connection()
        exited = conn.execute(
            "SELECT * FROM parking_records WHERE vehicle_number = 'MH12AB1234'"
        ).fetchone()
        released_slot = conn.execute(
            "SELECT * FROM parking_slots WHERE slot_number = 'C01'"
        ).fetchone()
        self.assertEqual(exited["parking_fee"], 100)
        self.assertIsNotNone(exited["exit_time"])
        self.assertEqual(exited["payment_status"], "Paid")
        self.assertEqual(released_slot["status"], "Free")
        self.assertIsNone(released_slot["vehicle_number"])

        # --- Exit billing: 1h30m must be ₹30 ---
        bike_record = conn.execute(
            "SELECT * FROM parking_records WHERE vehicle_number = 'KA01AB1234'"
        ).fetchone()
        bike_entry = datetime.fromisoformat(bike_record["entry_time"])
        conn.close()
        response = client.post(
            "/exit",
            data={
                "vehicle_number": "KA01AB1234",
                "exit_time": (bike_entry + timedelta(minutes=90))
                .replace(microsecond=0)
                .isoformat(sep="T"),
            },
        )
        self.assertEqual(response.status_code, 302)
        conn = database.get_db_connection()
        bike_exited = conn.execute(
            "SELECT parking_fee FROM parking_records WHERE vehicle_number = 'KA01AB1234'"
        ).fetchone()
        self.assertEqual(bike_exited["parking_fee"], 30)
        conn.close()

        # --- Fill every remaining car slot, then reject another car ---
        for index in range(12):
            plate = f"MH12AB{2000 + index}"
            result = client.post(
                "/entry", data={"vehicle_number": plate, "vehicle_type": "Car"}
            )
            self.assertEqual(result.status_code, 302, plate)

        full = client.post(
            "/entry", data={"vehicle_number": "MH12AB9999", "vehicle_type": "Car"}
        )
        self.assertIn(b"No parking slots available for this vehicle type.", full.data)

        stats = client.get("/api/stats").get_json()
        self.assertEqual(stats["occupied_slots"], 12)
        self.assertEqual(stats["available_slots"], 8)

        # --- History filters ---
        history = client.get("/history?vehicle=MH12AB1234")
        self.assertIn(b"MH12AB1234", history.data)
        filtered = client.get("/history?vehicle_type=Bike&sort=amount_high")
        self.assertEqual(filtered.status_code, 200)
        self.assertIn(b"KA01AB1234", filtered.data)
        dated = client.get("/history?date=2026-01-01&sort=oldest")
        self.assertEqual(dated.status_code, 200)

    def test_03_every_page_renders(self):
        """No route should return a server error for either role."""
        client = self.client

        attendant_pages = [
            "/", "/attendant/dashboard", "/slots", "/entry", "/exit",
            "/history", "/api/stats", "/static/css/style.css", "/static/js/script.js",
        ]
        for path in attendant_pages:
            with self.subTest(page=path):
                response = client.get(path)
                self.assertLess(response.status_code, 500, path)
                response.close()

        client.get("/logout")
        client.post("/login", data={"username": "manager", "password": "manager123"})
        manager_pages = ["/manager/dashboard", "/slots", "/history", "/receipt/1"]
        for path in manager_pages:
            with self.subTest(page=path):
                response = client.get(path)
                self.assertEqual(response.status_code, 200, path)

        missing = client.get("/this-page-does-not-exist")
        self.assertEqual(missing.status_code, 404)
        self.assertIn(b"Page not found", missing.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
