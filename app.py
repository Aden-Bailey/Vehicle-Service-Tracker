from datetime import date
from decimal import Decimal, InvalidOperation
import os
import sqlite3
import re

from datetime import timedelta
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import (
    generate_password_hash, check_password_hash
)
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv
from functools import wraps
from contextlib import closing

from database import (
    get_db_connection, init_db, DATABASE_PATH
)

load_dotenv()

app = Flask(__name__)

app.config.update(
    SECRET_KEY=os.environ["SECRET_KEY"],
    DATABASE=DATABASE_PATH,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
    MAX_CONTENT_LENGTH=1024 * 1024
)

csrf = CSRFProtect(app)

limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    storage_uri="memory://"
)

init_db()


def get_db():
    return get_db_connection(app.config["DATABASE"])


def log_event(action, details="", user_id=None):
    with closing(get_db()) as db:
        db.execute(
            """INSERT INTO audit_logs
            (user_id, action, details)
            VALUES (?, ?, ?)""",
            (user_id, action, details)
        )
        db.commit()


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def register():
    if request.method == "POST":
        username = request.form.get(
            "username", ""
        ).strip().lower()

        password = request.form.get("password", "")

        if not re.fullmatch(r"[a-z0-9_]{3,30}", username):
            flash(
                "Use 3-30 letters, numbers, or underscores.",
                "error"
            )
            return render_template("register.html")

        if not 12 <= len(password) <= 128:
            flash(
                "Password must be 12-128 characters.",
                "error"
            )
            return render_template("register.html")

        password_hash = generate_password_hash(password)

        try:
            with closing(get_db()) as db:
                cursor = db.execute(
                    """INSERT INTO users
                    (username, password_hash)
                    VALUES (?, ?)""",
                    (username, password_hash)
                )
                user_id = cursor.lastrowid
                db.commit()

        except sqlite3.IntegrityError:
            flash("Unable to register that username.", "error")
            return render_template("register.html")

        log_event(
            "REGISTER",
            "New account created",
            user_id
        )

        flash("Account created. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    if request.method == "POST":
        username = request.form.get(
            "username", ""
        ).strip().lower()

        password = request.form.get("password", "")

        with closing(get_db()) as db:
            user = db.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            ).fetchone()

        if (
            user
            and len(password) <= 128
            and check_password_hash(
                user["password_hash"], password
            )
        ):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session.permanent = True

            log_event(
                "LOGIN_SUCCESS",
                "Successful login",
                user["id"]
            )

            return redirect(url_for("dashboard"))

        log_event("LOGIN_FAILED", "Invalid credentials")
        flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    log_event(
        "LOGOUT",
        "User logged out",
        session["user_id"]
    )

    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    with closing(get_db()) as db:
        vehicles = db.execute(
            """SELECT vehicles.*,
                      COUNT(service_records.id) AS service_count,
                      COALESCE(SUM(service_records.cost_cents), 0)
                          AS total_cost
               FROM vehicles
               LEFT JOIN service_records
               ON vehicles.id = service_records.vehicle_id
               WHERE vehicles.user_id = ?
               GROUP BY vehicles.id
               ORDER BY vehicles.id""",
            (session["user_id"],)
        ).fetchall()

    total_vehicles = len(vehicles)
    total_services = sum(v["service_count"] for v in vehicles)
    total_expenses = sum(v["total_cost"] for v in vehicles)

    return render_template(
        "dashboard.html",
        vehicles=vehicles,
        total_vehicles=total_vehicles,
        total_services=total_services,
        total_expenses=total_expenses
    )

    with closing(get_db()) as db:
        vehicles = db.execute(
            "SELECT * FROM vehicles WHERE user_id = ?",
            (session["user_id"],)
        ).fetchall()

    return render_template(
        "dashboard.html",
        vehicles=vehicles
    )

def validate_vehicle():
    make = request.form.get("make", "").strip()
    model = request.form.get("model", "").strip()

    try:
        year = int(request.form.get("year", ""))
        mileage = int(request.form.get("mileage", ""))
    except ValueError:
        return None

    if not 1 <= len(make) <= 50:
        return None

    if not 1 <= len(model) <= 50:
        return None

    if not 1886 <= year <= 2027:
        return None

    if not 0 <= mileage <= 2000000:
        return None

    return make, model, year, mileage


@app.route("/vehicles/add", methods=["GET", "POST"])
@login_required
def add_vehicle():
    if request.method == "POST":
        data = validate_vehicle()

        if data is None:
            flash("Please enter valid vehicle information.", "error")
            return render_template(
                "vehicle.html", vehicle=None
            )

        with closing(get_db()) as db:
            db.execute(
                """INSERT INTO vehicles
                (user_id, make, model, year, mileage)
                VALUES (?, ?, ?, ?, ?)""",
                (session["user_id"], *data)
            )
            db.commit()

        log_event(
            "VEHICLE_ADDED",
            "Vehicle added",
            session["user_id"]
        )

        flash("Vehicle added successfully.", "success")
        return redirect(url_for("dashboard"))

    return render_template("vehicle.html", vehicle=None)


@app.route("/vehicles/<int:vehicle_id>/edit",
           methods=["GET", "POST"])
@login_required
def edit_vehicle(vehicle_id):
    with closing(get_db()) as db:
        vehicle = db.execute(
            """SELECT * FROM vehicles
            WHERE id = ? AND user_id = ?""",
            (vehicle_id, session["user_id"])
        ).fetchone()

        if vehicle is None:
            flash("Vehicle not found or access denied.", "error")
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            data = validate_vehicle()

            if data is None:
                flash("Please enter valid information.", "error")
                return render_template(
                    "vehicle.html", vehicle=vehicle
                )

            db.execute(
                """UPDATE vehicles
                SET make = ?, model = ?, year = ?, mileage = ?
                WHERE id = ? AND user_id = ?""",
                (*data, vehicle_id, session["user_id"])
            )
            db.commit()

            log_event(
                "VEHICLE_UPDATED",
                "Vehicle information updated",
                session["user_id"]
            )

            flash("Vehicle updated successfully.", "success")
            return redirect(url_for("dashboard"))

    return render_template("vehicle.html", vehicle=vehicle)


@app.route("/vehicles/<int:vehicle_id>/delete",
           methods=["POST"])
@login_required
def delete_vehicle(vehicle_id):
    with closing(get_db()) as db:
        cursor = db.execute(
            """DELETE FROM vehicles
            WHERE id = ? AND user_id = ?""",
            (vehicle_id, session["user_id"])
        )
        deleted = cursor.rowcount
        db.commit()

    if deleted:
        log_event(
            "VEHICLE_DELETED",
            "Vehicle deleted",
            session["user_id"]
        )
        flash("Vehicle deleted successfully.", "success")
    else:
        flash("Vehicle not found or access denied.", "error")

    return redirect(url_for("dashboard"))

def get_owned_vehicle(vehicle_id):
    with closing(get_db()) as db:
        return db.execute(
            "SELECT * FROM vehicles WHERE id = ? AND user_id = ?",
            (vehicle_id, session["user_id"])
        ).fetchone()


@app.route("/vehicles/<int:vehicle_id>/services")
@login_required
def service_history(vehicle_id):
    vehicle = get_owned_vehicle(vehicle_id)

    if vehicle is None:
        flash("Vehicle not found or access denied.", "error")
        return redirect(url_for("dashboard"))

    with closing(get_db()) as db:
        records = db.execute(
            """SELECT * FROM service_records
               WHERE vehicle_id = ?
               ORDER BY service_date DESC, id DESC""",
            (vehicle_id,)
        ).fetchall()

    total_cost = sum(record["cost_cents"] for record in records)

    return render_template(
        "service_history.html",
        vehicle=vehicle,
        records=records,
        total_cost=total_cost
    )


@app.route("/vehicles/<int:vehicle_id>/services/add",
           methods=["GET", "POST"])
@login_required
def add_service(vehicle_id):
    vehicle = get_owned_vehicle(vehicle_id)

    if vehicle is None:
        flash("Vehicle not found or access denied.", "error")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        service_type = request.form.get("service_type", "").strip()
        service_date = request.form.get("service_date", "").strip()
        notes = request.form.get("notes", "").strip()

        try:
            mileage = int(request.form.get("mileage", ""))
            cost = Decimal(request.form.get("cost", ""))
            parsed_date = date.fromisoformat(service_date)

            if not 1 <= len(service_type) <= 100:
                raise ValueError()

            if not 0 <= mileage <= 2000000:
                raise ValueError()

            if not cost.is_finite():
                raise ValueError()

            if not 0 <= cost <= 1000000:
                raise ValueError()

            if cost != cost.quantize(Decimal("0.01")):
                raise ValueError()

            if parsed_date > date.today():
                raise ValueError()

            if len(notes) > 1000:
                raise ValueError()

            cost_cents = int(cost * 100)

        except (ValueError, InvalidOperation):
            flash("Please enter valid service information.", "error")
            return render_template("service.html", vehicle=vehicle)

        with closing(get_db()) as db:
            db.execute(
                """INSERT INTO service_records
                   (vehicle_id, service_type, service_date,
                    mileage, cost_cents, notes)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (vehicle_id, service_type, service_date,
                 mileage, cost_cents, notes)
            )

            db.commit()

        log_event(
            "SERVICE_ADDED",
            "Maintenance record added",
            session["user_id"]
        )

        flash("Service record added successfully.", "success")

        return redirect(
            url_for("service_history", vehicle_id=vehicle_id)
        )

    return render_template("service.html", vehicle=vehicle)


@app.route("/services/<int:service_id>/delete", methods=["POST"])
@login_required
def delete_service(service_id):
    with closing(get_db()) as db:
        record = db.execute(
            """SELECT service_records.*
               FROM service_records
               JOIN vehicles
               ON service_records.vehicle_id = vehicles.id
               WHERE service_records.id = ?
               AND vehicles.user_id = ?""",
            (service_id, session["user_id"])
        ).fetchone()

        if record is None:
            flash("Service record not found or access denied.", "error")
            return redirect(url_for("dashboard"))

        vehicle_id = record["vehicle_id"]

        db.execute(
            "DELETE FROM service_records WHERE id = ?",
            (service_id,)
        )

        db.commit()

    log_event(
        "SERVICE_DELETED",
        "Maintenance record deleted",
        session["user_id"]
    )

    flash("Service record deleted successfully.", "success")

    return redirect(
        url_for("service_history", vehicle_id=vehicle_id)
    )


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )