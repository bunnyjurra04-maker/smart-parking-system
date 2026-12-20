import os
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, flash,jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    logout_user,
    login_required,
    current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import inspect, text

# Initialize Flask application
app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "smart-parking-development-key"
)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///parking.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Initialize database and login manager
db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to continue."


# USER DATABASE MODEL
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)


# PARKING SLOT DATABASE MODEL
class ParkingSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slot_number = db.Column(db.String(10), unique=True, nullable=False)
    is_available = db.Column(db.Boolean, default=True)


# BOOKING DATABASE MODEL
class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey("parking_slot.id"), nullable=False)
    booking_time = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="Active")

# Vehicle Details
    vehicle_number = db.Column(db.String(20), nullable=True)
    vehicle_type = db.Column(db.String(30), nullable=True)
    vehicle_model = db.Column(db.String(100), nullable=True)

    # Parking Payment Details
    parking_fee = db.Column(db.Float, default=0.0)
    payment_status = db.Column(
        db.String(20),
        default="Pending"
    )
    payment_method = db.Column(
        db.String(30),
        nullable=True
    )

    user = db.relationship("User", backref="bookings")
    slot = db.relationship("ParkingSlot", backref="bookings")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# CREATE DATABASE AND DEFAULT PARKING SLOTS
def initialize_database():
    with app.app_context():
        db.create_all()
        # Safely add vehicle columns to existing database
        inspector = inspect(db.engine)

        columns = {
            column["name"]
            for column in inspector.get_columns("booking")
        }

        new_columns = {
            "vehicle_number": "VARCHAR(20)",
            "vehicle_type": "VARCHAR(30)",
            "vehicle_model": "VARCHAR(100)",
            "parking_fee": "FLOAT DEFAULT 0.0",
            "payment_status": "VARCHAR(20) DEFAULT 'pending'",
            "payment_method": "VARCHAR(30)"
        }

        for column_name, column_type in new_columns.items():
            if column_name not in columns:
                db.session.execute(
                    text(
                        f"ALTER TABLE booking ADD COLUMN "
                        f"{column_name} {column_type}"
                    )
                )

        db.session.commit()

        # Create 20 parking slots
        for number in range(1, 21):
            slot_name = f"P{number:02d}"

            existing_slot = ParkingSlot.query.filter_by(
                slot_number=slot_name
            ).first()

            if not existing_slot:
                db.session.add(ParkingSlot(slot_number=slot_name))

        # Create default administrator account
        admin = User.query.filter_by(
            email="admin@parking.com"
        ).first()

        if not admin:
            admin = User(
                name="Parking Admin",
                email="admin@parking.com",
                password=generate_password_hash("Admin@12345"),
                is_admin=True
            )
            db.session.add(admin)

        db.session.commit()


# HOME PAGE
@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("admin" if current_user.is_admin else "dashboard"))

    return redirect(url_for("login"))


# USER REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.", "danger")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for("register"))

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email is already registered.", "danger")
            return redirect(url_for("register"))

        user = User(
            name=name,
            email=email,
            password=generate_password_hash(password),
            is_admin=False
        )

        db.session.add(user)
        db.session.commit()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


# USER AND ADMIN LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin" if current_user.is_admin else "dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)

            flash("Login successful!", "success")

            if user.is_admin:
                return redirect(url_for("admin"))

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("login"))


# USER DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.is_admin:
        return redirect(url_for("admin"))

    slots = ParkingSlot.query.order_by(ParkingSlot.id).all()

    available_count = ParkingSlot.query.filter_by(
        is_available=True
    ).count()

    occupied_count = ParkingSlot.query.filter_by(
        is_available=False
    ).count()

    bookings = Booking.query.filter_by(
        user_id=current_user.id
    ).order_by(Booking.booking_time.desc()).all()

    return render_template(
        "dashboard.html",
        slots=slots,
        available_count=available_count,
        occupied_count=occupied_count,
        bookings=bookings
    )


# LIVE PARKING AVAILABILITY API

@app.route('/api/parking-slots')
@login_required
def parking_slots_api():

    slots = ParkingSlot.query.order_by(ParkingSlot.id).all()

    slot_data = []

    for slot in slots:
        slot_data.append({
            "id": slot.id,
            "slot_number": slot.slot_number,
            "is_available": slot.is_available
        })

    return jsonify({
        "success": True,
        "slots": slot_data
    })
# BOOK A PARKING SLOT
# BOOK A PARKING SLOT WITH VEHICLE DETAILS
@app.route("/book/<int:slot_id>", methods=["POST"])
@login_required
def book_slot(slot_id):

    if current_user.is_admin:
        flash("Administrators cannot book parking slots.", "warning")
        return redirect(url_for("admin"))

    slot = db.session.get(ParkingSlot, slot_id)

    if not slot:
        flash("Parking slot not found.", "danger")
        return redirect(url_for("dashboard"))

    if not slot.is_available:
        flash("This parking slot is already occupied.", "danger")
        return redirect(url_for("dashboard"))

    # Get vehicle details from the booking form
    vehicle_number = request.form.get(
        "vehicle_number", ""
    ).strip().upper()

    vehicle_type = request.form.get(
        "vehicle_type", ""
    ).strip()

    vehicle_model = request.form.get(
        "vehicle_model", ""
    ).strip()

    # Validate vehicle information
    if not vehicle_number or not vehicle_type or not vehicle_model:
        flash("Please enter all vehicle details.", "warning")
        return redirect(url_for("dashboard"))

    if vehicle_type not in ["Two Wheeler", "Four Wheeler"]:
        flash("Please select a valid vehicle type.", "danger") 
        return redirect(url_for("dashboard"))
    # Calculate parking fee
    if vehicle_type == "Two Wheeler":
        parking_fee = 20
    elif   vehicle_type == "Four Wheeler":
        parking_fee = 50
    else:
         parking_fee = 0

    # Create booking
    booking = Booking(
        user_id=current_user.id,
        slot_id=slot.id,
        vehicle_number=vehicle_number,
        vehicle_type=vehicle_type,
        vehicle_model=vehicle_model,
        status="Active",
        parking_fee=parking_fee,
        payment_status="pending",
        payment_method=None
    )

    slot.is_available = False

    db.session.add(booking)
    db.session.commit()
    booking.parking_fee = 50.0
    booking.payment_status = "Pending"
    booking.payment_method = "Cash"

    db.session.commit()

    flash(
        f"Parking slot {slot.slot_number} booked successfully!",
        "success"
    )

    return redirect(url_for("dashboard"))

# PARKING PAYMENT ROUTE
@app.route("/payment/<int:booking_id>", methods=["GET", "POST"])
@login_required
def pay_booking(booking_id):

    booking = db.session.get(Booking, booking_id)

    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for("dashboard"))

    if booking.user_id != current_user.id:
        flash("You cannot access this booking.", "danger")
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        payment_method = request.form.get("payment_method")

        if payment_method not in ["UPI", "Card", "Cash"]:
            flash("Please select a valid payment method.", "danger")
            return redirect(
                url_for("pay_booking", booking_id=booking.id)
            )

        if booking.payment_status == "Paid":
            flash("This booking is already paid.", "info")
            return redirect(url_for("dashboard"))

        booking.payment_method = payment_method

        if payment_method == "Cash":
            booking.payment_status = "Pending"
            db.session.commit()

            flash(
                "Please pay at the parking counter.",
                "success"
            )
            return redirect(url_for("dashboard"))

        flash(
            "Online payment gateway setup is required before payment.",
            "warning"
        )

        return redirect(
            url_for("pay_booking", booking_id=booking.id)
        )

    return render_template(
        "payment.html",
        booking=booking
    )

# CANCEL BOOKING
@app.route("/cancel/<int:booking_id>", methods=["POST"])
@login_required
def cancel_booking(booking_id):
    booking = db.session.get(Booking, booking_id)

    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for("dashboard"))

    if current_user.is_admin or booking.user_id != current_user.id:
        flash("You are not authorized to cancel this booking.", "danger")
        return redirect(url_for("dashboard"))

    if booking.status == "Active":
        booking.status = "Cancelled"
        booking.slot.is_available = True
        db.session.commit()
        flash("Booking cancelled successfully.", "success")
    else:
        flash("This booking has already been cancelled.", "warning")

    return redirect(url_for("dashboard"))

    # ======================================
# PARKING BOOKING RECEIPT
# ======================================

@app.route("/receipt/<int:booking_id>")
@login_required
def booking_receipt(booking_id):

    booking = db.session.get(Booking, booking_id)

    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for("dashboard"))

    # Allow users to view only their own receipts.
    # Administrators can view any booking receipt.
    if not current_user.is_admin and booking.user_id != current_user.id:
        flash("You are not authorized to view this receipt.", "danger")
        return redirect(url_for("dashboard"))

    return render_template(
        "booking_receipt.html",
        booking=booking
    )


# ADMIN DASHBOARD
@app.route("/admin")
@login_required
def admin():
    if not current_user.is_admin:
        flash("Administrator access required.", "danger")
        return redirect(url_for("dashboard"))

    slots = ParkingSlot.query.order_by(ParkingSlot.id).all()

    total_slots = len(slots)

    available_count = ParkingSlot.query.filter_by(
        is_available=True
    ).count()

    occupied_count = total_slots - available_count

    bookings = Booking.query.order_by(
        Booking.booking_time.desc()
    ).all()

    users = User.query.filter_by(is_admin=False).all()

    return render_template(
        "admin.html",
        slots=slots,
        total_slots=total_slots,
        available_count=available_count,
        occupied_count=occupied_count,
        bookings=bookings,
        users=users
    )


# ADMIN SLOT AVAILABILITY MANAGEMENT
@app.route("/admin/toggle/<int:slot_id>", methods=["POST"])
@login_required
def toggle_slot(slot_id):
    if not current_user.is_admin:
        flash("Administrator access required.", "danger")
        return redirect(url_for("dashboard"))

    slot = db.session.get(ParkingSlot, slot_id)

    if not slot:
        flash("Parking slot not found.", "danger")
        return redirect(url_for("admin"))

    active_booking = Booking.query.filter_by(
        slot_id=slot.id,
        status="Active"
    ).first()

    if active_booking:
        flash("Cancel the active booking before changing this slot.", "warning")
        return redirect(url_for("admin"))

    slot.is_available = not slot.is_available
    db.session.commit()

    flash("Parking slot status updated.", "success")
    return redirect(url_for("admin"))


# START APPLICATION
initialize_database()

if __name__ == "__main__":
    app.run(debug=True)