import os
import secrets
import string
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deploying")
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{BASE_DIR / 'reservations.db'}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# The cost matrix is 12 rows by 4 columns, as required by the project.
def get_cost_matrix():
    """Return the price of each seat (12 rows x 4 columns)."""
    return [[100, 75, 50, 100] for row in range(12)]


COST_MATRIX = get_cost_matrix()
COLUMN_LABELS = ["A", "B", "C", "D"]


class Reservation(db.Model):
    __tablename__ = "reservations"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    passengerName = db.Column(db.Text, nullable=False)
    seatRow = db.Column(db.Integer, nullable=False)       # Database rows are 0 through 11
    seatColumn = db.Column(db.Integer, nullable=False)    # Database columns are 0 through 3
    eTicketNumber = db.Column(db.Text, nullable=False)
    created = db.Column(db.DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"))

    @property
    def seat_name(self):
        return f"{self.seatRow + 1}{COLUMN_LABELS[self.seatColumn]}"

    @property
    def price(self):
        return COST_MATRIX[self.seatRow][self.seatColumn]


class Admin(db.Model):
    __tablename__ = "admins"

    username = db.Column(db.Text, primary_key=True)
    password = db.Column(db.Text, nullable=False)


def create_reservation_code():
    """Create a short, unique reservation code."""
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "TRIP-" + "".join(secrets.choice(alphabet) for _ in range(8))
        if not Reservation.query.filter_by(eTicketNumber=code).first():
            return code


def get_seating_chart():
    """Return all 48 seats with their availability and price."""
    reservations = Reservation.query.all()
    occupied = {(r.seatRow, r.seatColumn): r for r in reservations}
    chart = []
    for row_index in range(12):
        row = []
        for column_index in range(4):
            reservation = occupied.get((row_index, column_index))
            row.append({
                "row": row_index + 1,
                "column": COLUMN_LABELS[column_index],
                "price": COST_MATRIX[row_index][column_index],
                "reserved": reservation is not None,
                "passenger": reservation.passengerName if reservation else None,
            })
        chart.append(row)
    return chart


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/reserve", methods=["GET", "POST"])
def reserve():
    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        row_text = request.form.get("seat_row", "")
        column = request.form.get("seat_column", "")

        if not first_name or not last_name:
            flash("Please enter both your first and last name.", "error")
            return redirect(url_for("reserve"))
        if len(first_name) > 60 or len(last_name) > 60:
            flash("Names must be 60 characters or fewer.", "error")
            return redirect(url_for("reserve"))
        if not row_text.isdigit() or not (1 <= int(row_text) <= 12):
            flash("Please select a row from 1 through 12.", "error")
            return redirect(url_for("reserve"))
        if column not in COLUMN_LABELS:
            flash("Please select a valid seat column.", "error")
            return redirect(url_for("reserve"))

        seat_row = int(row_text) - 1
        seat_column = COLUMN_LABELS.index(column)
        existing = Reservation.query.filter_by(seatRow=seat_row, seatColumn=seat_column).first()
        if existing:
            flash("That seat has already been reserved. Please choose another seat.", "error")
            return redirect(url_for("reserve"))

        reservation = Reservation(
            passengerName=f"{first_name} {last_name}",
            seatRow=seat_row,
            seatColumn=seat_column,
            eTicketNumber=create_reservation_code(),
        )
        try:
            db.session.add(reservation)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("We could not save that reservation. Please try again.", "error")
            return redirect(url_for("reserve"))

        return render_template("confirmation.html", reservation=reservation)

    return render_template(
        "reserve.html",
        seating_chart=get_seating_chart(),
        columns=COLUMN_LABELS,
        cost_matrix=COST_MATRIX,
    )


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = Admin.query.filter_by(username=username, password=password).first()
        if admin:
            session.clear()
            session["admin_username"] = admin.username
            return redirect(url_for("admin_dashboard"))
        flash("Incorrect username or password.", "error")
    return render_template("admin_login.html")


@app.route("/admin")
def admin_dashboard():
    if "admin_username" not in session:
        flash("Please log in to view the administrator page.", "error")
        return redirect(url_for("admin_login"))

    reservations = Reservation.query.order_by(Reservation.seatRow, Reservation.seatColumn).all()
    total_sales = sum(reservation.price for reservation in reservations)
    return render_template(
        "admin.html",
        reservations=reservations,
        seating_chart=get_seating_chart(),
        total_sales=total_sales,
        admin_username=session["admin_username"],
    )


@app.route("/admin/delete/<int:reservation_id>", methods=["POST"])
def delete_reservation(reservation_id):
    if "admin_username" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("admin_login"))

    reservation = db.session.get(Reservation, reservation_id)
    if reservation:
        passenger_name = reservation.passengerName
        db.session.delete(reservation)
        db.session.commit()
        flash(f"Reservation for {passenger_name} was deleted.", "success")
    else:
        flash("That reservation could not be found.", "error")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


@app.errorhandler(404)
def page_not_found(_error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    # The supplied database is used as-is. If it is missing, create the tables
    # and a development admin account so the application can still start.
    with app.app_context():
        db.create_all()
        if Admin.query.count() == 0:
            db.session.add(Admin(username="admin", password="password"))
            db.session.commit()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5001)), debug=True)
