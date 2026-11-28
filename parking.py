"""
parking.py
----------
All parking business logic and the authenticated application routes.

Entry/exit operations use explicit SQLite transactions (BEGIN IMMEDIATE) so a
slot can never be allocated to two vehicles at the same time.
"""

import re
import sqlite3
from datetime import date, datetime, timedelta

from flask import (
    Blueprint,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from auth import role_required
from billing import calculate_parking_fee, format_duration
from database import get_db_connection

parking_bp = Blueprint("parking", __name__)

# Registration numbers are normalised to uppercase alphanumeric text so that
# "mh-12 ab 1234" and "MH12AB1234" are treated as the same vehicle.
_NON_ALPHANUMERIC = re.compile(r"[^A-Z0-9]")
_PLATE_FORMAT = re.compile(r"^[A-Z]{2}[0-9]{1,2}[A-Z]{0,3}[0-9]{1,4}$")

VALID_VEHICLE_TYPES = ("Car", "Bike")


class ParkingError(Exception):
    """Raised for expected, user-facing parking rule violations."""


def get_free_slot_numbers():
    """Return the slot numbers of every currently free space."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT slot_number FROM parking_slots WHERE status = 'Free' ORDER BY id"
        ).fetchall()
    finally:
        conn.close()
    return [row["slot_number"] for row in rows]


def split_free_slots(slot_numbers):
    """Split free slot numbers into car and bike groups for the entry page."""
    return (
        [number for number in slot_numbers if number.startswith("C")],
        [number for number in slot_numbers if number.startswith("B")],
    )


# ---------------------------------------------------------------------------
# Helpers shared by the routes
# ---------------------------------------------------------------------------

def normalize_vehicle_number(raw_value):
    """Strip separators/spaces and uppercase a registration number."""
    return _NON_ALPHANUMERIC.sub("", (raw_value or "").upper())


def is_valid_vehicle_number(value):
    return bool(_PLATE_FORMAT.fullmatch(value))


def now_iso():
    """Return the current local time as an ISO string stored in SQLite."""
    return datetime.now().replace(microsecond=0).isoformat(sep=" ")


def parse_iso(value):
    """Parse an ISO datetime string coming from the database or a form."""
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).strip().replace("T", " "))


def format_datetime(value):
    """Friendly datetime format used in tables and receipts."""
    parsed = parse_iso(value)
    return parsed.strftime("%d %b %Y, %I:%M %p") if parsed else "—"


def _rollback_quietly(conn):
    try:
        conn.execute("ROLLBACK")
    except sqlite3.Error:
        pass


def get_dashboard_stats():
    """Return live counts calculated directly from SQLite (never hardcoded)."""
    conn = get_db_connection()
    try:
        total = conn.execute("SELECT COUNT(*) AS c FROM parking_slots").fetchone()["c"]
        free = conn.execute(
            "SELECT COUNT(*) AS c FROM parking_slots WHERE status = 'Free'"
        ).fetchone()["c"]
        occupied = conn.execute(
            "SELECT COUNT(*) AS c FROM parking_slots WHERE status = 'Occupied'"
        ).fetchone()["c"]
        parked = conn.execute(
            "SELECT COUNT(*) AS c FROM parking_records WHERE exit_time IS NULL"
        ).fetchone()["c"]
        completed = conn.execute(
            "SELECT COUNT(*) AS c FROM parking_records WHERE exit_time IS NOT NULL"
        ).fetchone()["c"]
        car_total = conn.execute(
            "SELECT COUNT(*) AS c FROM parking_slots WHERE vehicle_type = 'Car'"
        ).fetchone()["c"]
        bike_total = conn.execute(
            "SELECT COUNT(*) AS c FROM parking_slots WHERE vehicle_type = 'Bike'"
        ).fetchone()["c"]
        car_occupied = conn.execute(
            """SELECT COUNT(*) AS c FROM parking_slots
               WHERE vehicle_type = 'Car' AND status = 'Occupied'"""
        ).fetchone()["c"]
        bike_occupied = conn.execute(
            """SELECT COUNT(*) AS c FROM parking_slots
               WHERE vehicle_type = 'Bike' AND status = 'Occupied'"""
        ).fetchone()["c"]
    finally:
        conn.close()

    occupancy = round((occupied / total) * 100, 1) if total else 0.0
    return {
        "total_slots": total,
        "available_slots": free,
        "occupied_slots": occupied,
        "parked_vehicles": parked,
        "completed_trips": completed,
        "occupancy": occupancy,
        "car_total": car_total,
        "bike_total": bike_total,
        "car_occupied": car_occupied,
        "bike_occupied": bike_occupied,
        "car_free": car_total - car_occupied,
        "bike_free": bike_total - bike_occupied,
    }


def get_recent_activity(limit=6):
    """Most recent entries and exits combined into one activity feed."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, vehicle_number, vehicle_type, slot_number,
                   entry_time AS activity_time, 'Entry' AS activity_type,
                   NULL AS parking_fee
              FROM parking_records
            UNION ALL
            SELECT id, vehicle_number, vehicle_type, slot_number,
                   exit_time AS activity_time, 'Exit' AS activity_type,
                   parking_fee
              FROM parking_records
             WHERE exit_time IS NOT NULL
             ORDER BY activity_time DESC, id DESC
             LIMIT ?
            """,
            (limit,),
        ).fetchall()
    finally:
        conn.close()

    return [
        {
            "vehicle_number": row["vehicle_number"],
            "vehicle_type": row["vehicle_type"],
            "slot_number": row["slot_number"],
            "activity_time": format_datetime(row["activity_time"]),
            "activity_type": row["activity_type"],
            "parking_fee": row["parking_fee"],
        }
        for row in rows
    ]


def get_current_parked_vehicles():
    """Currently parked vehicles with live parking durations."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            """SELECT * FROM parking_records
                WHERE exit_time IS NULL
                ORDER BY entry_time DESC, id DESC"""
        ).fetchall()
    finally:
        conn.close()

    now = datetime.now()
    vehicles = []
    for row in rows:
        entry = parse_iso(row["entry_time"])
        seconds = max(0, (now - entry).total_seconds())
        vehicles.append(
            {
                "id": row["id"],
                "vehicle_number": row["vehicle_number"],
                "vehicle_type": row["vehicle_type"],
                "slot_number": row["slot_number"],
                "entry_time": format_datetime(row["entry_time"]),
                "current_duration": format_duration(seconds),
            }
        )
    return vehicles


def get_activity_trend(days=7):
    """Entry/exit counts for the last N days, used by dashboard charts."""
    today = date.today()
    dates = [today - timedelta(days=offset) for offset in reversed(range(days))]
    labels = [day.strftime("%d %b") for day in dates]

    conn = get_db_connection()
    try:
        entries = [
            conn.execute(
                "SELECT COUNT(*) AS c FROM parking_records WHERE date(entry_time) = ?",
                (day.isoformat(),),
            ).fetchone()["c"]
            for day in dates
        ]
        exits = [
            conn.execute(
                "SELECT COUNT(*) AS c FROM parking_records WHERE date(exit_time) = ?",
                (day.isoformat(),),
            ).fetchone()["c"]
            for day in dates
        ]
    finally:
        conn.close()
    return {"labels": labels, "entries": entries, "exits": exits}


# ---------------------------------------------------------------------------
# Dashboard and shared pages
# ---------------------------------------------------------------------------

@parking_bp.route("/dashboard")
@role_required("attendant", "manager")
def dashboard():
    """Send each role to its own purpose-built dashboard."""
    if session.get("role") == "manager":
        return redirect(url_for("parking.manager_dashboard"))
    return redirect(url_for("parking.attendant_dashboard"))


@parking_bp.route("/attendant/dashboard")
@role_required("attendant")
def attendant_dashboard():
    conn = get_db_connection()
    try:
        slot_overview = conn.execute(
            "SELECT slot_number, vehicle_type, status, vehicle_number "
            "FROM parking_slots ORDER BY vehicle_type DESC, id ASC"
        ).fetchall()
    finally:
        conn.close()

    return render_template(
        "attendant_dashboard.html",
        stats=get_dashboard_stats(),
        slot_overview=slot_overview,
        recent_activity=get_recent_activity(6),
        trend=get_activity_trend(7),
        format_datetime=format_datetime,
    )


@parking_bp.route("/manager/dashboard")
@role_required("manager")
def manager_dashboard():
    stats = get_dashboard_stats()
    return render_template(
        "manager_dashboard.html",
        stats=stats,
        parked_vehicles=get_current_parked_vehicles(),
        recent_activity=get_recent_activity(5),
        trend=get_activity_trend(7),
    )


@parking_bp.route("/slots")
@role_required("attendant", "manager")
def slots():
    conn = get_db_connection()
    try:
        slot_rows = conn.execute(
            "SELECT * FROM parking_slots ORDER BY vehicle_type DESC, id ASC"
        ).fetchall()
    finally:
        conn.close()
    return render_template(
        "parking_slots.html",
        slots=slot_rows,
        stats=get_dashboard_stats(),
    )


@parking_bp.route("/api/stats")
@role_required("attendant", "manager")
def api_stats():
    """Lightweight JSON endpoint polled by the front end for live statistics."""
    stats = get_dashboard_stats()
    stats["server_time"] = datetime.now().strftime("%I:%M:%S %p")
    response = jsonify(stats)
    response.headers["Cache-Control"] = "no-store"
    return response


# ---------------------------------------------------------------------------
# Vehicle entry (attendant only)
# ---------------------------------------------------------------------------

@parking_bp.route("/entry", methods=["GET", "POST"])
@role_required("attendant")
def vehicle_entry():
    free_slot_numbers = get_free_slot_numbers()

    if request.method == "GET":
        car_free, bike_free = split_free_slots(free_slot_numbers)
        return render_template(
            "vehicle_entry.html",
            form_data={"vehicle_type": "Car"},
            car_free_slots=car_free,
            bike_free_slots=bike_free,
        )

    plate = normalize_vehicle_number(request.form.get("vehicle_number", ""))
    vehicle_type = (request.form.get("vehicle_type") or "").strip()
    form_data = {"vehicle_number": plate, "vehicle_type": vehicle_type}
    entry_time = now_iso()

    # Validate before touching the database.
    if not is_valid_vehicle_number(plate):
        flash("Enter a valid registration number, for example MH12AB1234.", "danger")
    elif vehicle_type not in VALID_VEHICLE_TYPES:
        flash("Select a valid vehicle type (Car or Bike).", "danger")
    else:
        conn = get_db_connection()
        try:
            # IMMEDIATE obtains a write lock before we look for a free slot.
            conn.execute("BEGIN IMMEDIATE")

            already_parked = conn.execute(
                """SELECT id FROM parking_records
                    WHERE vehicle_number = ? AND exit_time IS NULL""",
                (plate,),
            ).fetchone()
            if already_parked:
                raise ParkingError(
                    f"Vehicle {plate} is already parked. Process its exit first."
                )

            slot = conn.execute(
                """SELECT id, slot_number FROM parking_slots
                    WHERE vehicle_type = ? AND status = 'Free'
                    ORDER BY id LIMIT 1""",
                (vehicle_type,),
            ).fetchone()
            if slot is None:
                raise ParkingError(
                    f"No parking slots available for this vehicle type."
                )

            conn.execute(
                """INSERT INTO parking_records
                   (vehicle_number, vehicle_type, slot_number, entry_time,
                    exit_time, duration, parking_fee, payment_status)
                   VALUES (?, ?, ?, ?, NULL, NULL, NULL, 'Pending')""",
                (plate, vehicle_type, slot["slot_number"], entry_time),
            )

            # The WHERE status = 'Free' guard is a second layer of protection.
            cursor = conn.execute(
                """UPDATE parking_slots
                      SET status = 'Occupied', vehicle_number = ?
                    WHERE id = ? AND status = 'Free'""",
                (plate, slot["id"]),
            )
            if cursor.rowcount != 1:
                raise ParkingError("That slot was just taken. Please try again.")

            conn.execute("COMMIT")
            flash(
                f"Vehicle {plate} entered successfully. "
                f"Allocated slot: {slot['slot_number']} at "
                f"{format_datetime(entry_time)}.",
                "success",
            )
            form_data = {}
            return redirect(url_for("parking.attendant_dashboard"))

        except ParkingError as error:
            _rollback_quietly(conn)
            flash(str(error), "danger")
        except sqlite3.Error:
            _rollback_quietly(conn)
            flash("A database error occurred. Please try again.", "danger")
        finally:
            conn.close()

    # Refresh availability for the re-rendered form.
    car_free, bike_free = split_free_slots(get_free_slot_numbers())
    return render_template(
        "vehicle_entry.html",
        form_data=form_data,
        car_free_slots=car_free,
        bike_free_slots=bike_free,
    )


# ---------------------------------------------------------------------------
# Vehicle exit + automatic billing (attendant only)
# ---------------------------------------------------------------------------

@parking_bp.route("/exit", methods=["GET", "POST"])
@role_required("attendant")
def vehicle_exit():
    active_vehicles = get_current_parked_vehicles()

    if request.method == "GET":
        return render_template(
            "vehicle_exit.html",
            form_data={},
            active_vehicles=active_vehicles,
            default_exit_time=datetime.now().replace(microsecond=0).isoformat(sep="T"),
        )

    plate = normalize_vehicle_number(request.form.get("vehicle_number", ""))
    exit_time_raw = (request.form.get("exit_time") or "").strip()
    form_data = {"vehicle_number": plate, "exit_time": exit_time_raw}
    exit_time = None

    if not is_valid_vehicle_number(plate):
        flash("Enter a valid vehicle registration number.", "danger")
    else:
        try:
            exit_time = (
                parse_iso(exit_time_raw)
                if exit_time_raw
                else datetime.now().replace(microsecond=0)
            )
        except ValueError:
            flash("Enter a valid exit date and time.", "danger")
            exit_time = None

    if is_valid_vehicle_number(plate) and exit_time is not None:
        conn = get_db_connection()
        try:
            conn.execute("BEGIN IMMEDIATE")
            record = conn.execute(
                """SELECT * FROM parking_records
                    WHERE vehicle_number = ? AND exit_time IS NULL
                    ORDER BY entry_time DESC, id DESC LIMIT 1""",
                (plate,),
            ).fetchone()

            if record is None:
                raise ParkingError(
                    f"No active parking record found for {plate}."
                )

            entry_value = parse_iso(record["entry_time"])
            bill = calculate_parking_fee(entry_value, exit_time)
            exit_value = exit_time.replace(microsecond=0).isoformat(sep=" ")

            conn.execute(
                """UPDATE parking_records
                      SET exit_time = ?, duration = ?, parking_fee = ?,
                          payment_status = 'Paid'
                    WHERE id = ?""",
                (
                    exit_value,
                    bill["duration"],
                    bill["fee"],
                    record["id"],
                ),
            )

            cursor = conn.execute(
                """UPDATE parking_slots
                      SET status = 'Free', vehicle_number = NULL
                    WHERE slot_number = ? AND vehicle_number = ?""",
                (record["slot_number"], plate),
            )
            if cursor.rowcount != 1:
                raise ParkingError(
                    "Could not release the slot. Please check the parking map."
                )

            conn.execute("COMMIT")
            flash(
                f"Exit processed for {plate}. Parking fee: Rs. {bill['fee']}.",
                "success",
            )
            return redirect(url_for("parking.receipt", record_id=record["id"]))

        except (ParkingError, ValueError) as error:
            _rollback_quietly(conn)
            flash(str(error), "danger")
        except sqlite3.Error:
            _rollback_quietly(conn)
            flash("A database error occurred. Please try again.", "danger")
        finally:
            conn.close()

    return render_template(
        "vehicle_exit.html",
        form_data=form_data,
        active_vehicles=get_current_parked_vehicles(),
        default_exit_time=exit_time_raw or datetime.now().replace(
            microsecond=0
        ).isoformat(sep="T"),
    )


# ---------------------------------------------------------------------------
# History and receipt
# ---------------------------------------------------------------------------

SORT_OPTIONS = {
    "newest": "ORDER BY entry_time DESC, id DESC",
    "oldest": "ORDER BY entry_time ASC, id ASC",
    "amount_high": "ORDER BY parking_fee DESC, id DESC",
    "amount_low": "ORDER BY parking_fee ASC, id ASC",
    "vehicle": "ORDER BY vehicle_number ASC, id DESC",
}


@parking_bp.route("/history")
@role_required("attendant", "manager")
def parking_history():
    vehicle_query = (request.args.get("vehicle") or "").strip().upper()
    vehicle_type = (request.args.get("vehicle_type") or "").strip()
    date_filter = (request.args.get("date") or "").strip()
    sort_key = (request.args.get("sort") or "newest").strip()

    clauses = []
    params = []
    if vehicle_query:
        clauses.append("UPPER(vehicle_number) LIKE ?")
        params.append(f"%{vehicle_query}%")
    if vehicle_type in VALID_VEHICLE_TYPES:
        clauses.append("vehicle_type = ?")
        params.append(vehicle_type)
    if date_filter:
        clauses.append("date(entry_time) = ?")
        params.append(date_filter)

    where_sql = " AND ".join(clauses) if clauses else "1 = 1"
    order_sql = SORT_OPTIONS.get(sort_key, SORT_OPTIONS["newest"])

    conn = get_db_connection()
    try:
        records = conn.execute(
            f"SELECT * FROM parking_records WHERE {where_sql} {order_sql}",
            tuple(params),
        ).fetchall()
        summary = conn.execute(
            """SELECT COUNT(*) AS trips,
                      COALESCE(SUM(parking_fee), 0) AS revenue
                 FROM parking_records"""
        ).fetchone()
    finally:
        conn.close()

    return render_template(
        "parking_history.html",
        records=records,
        summary=summary,
        filters={
            "vehicle": vehicle_query,
            "vehicle_type": vehicle_type,
            "date": date_filter,
            "sort": sort_key if sort_key in SORT_OPTIONS else "newest",
        },
        format_datetime=format_datetime,
    )


@parking_bp.route("/receipt/<int:record_id>")
@role_required("attendant", "manager")
def receipt(record_id):
    conn = get_db_connection()
    try:
        record = conn.execute(
            "SELECT * FROM parking_records WHERE id = ?", (record_id,)
        ).fetchone()
    finally:
        conn.close()

    if record is None:
        flash("Receipt not found.", "danger")
        return redirect(url_for("parking.parking_history"))

    return render_template(
        "receipt.html",
        record=record,
        entry_time=format_datetime(record["entry_time"]),
        exit_time=format_datetime(record["exit_time"]),
    )
