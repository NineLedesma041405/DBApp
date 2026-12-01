import calendar
from datetime import datetime, timedelta

from flask import Flask, flash, redirect, render_template, request, session, url_for
import mysql.connector

from src.connector import get_connection
from src.movie.routes import movie_bp
from src.payment.functions import add_payment, get_all_payments
from src.payment.routes import payment_bp
from src.ticket.functions import add_ticket, is_seat_taken
from src.ticket.routes import ticket_bp

app = Flask(__name__, template_folder="ui")
app.secret_key = "hello"
app.register_blueprint(movie_bp)
app.register_blueprint(payment_bp)
app.register_blueprint(ticket_bp)

# ADMIN CREDENTIALS

ADMIN_EMAIL_ADDRESS = "admin@gmail.com"
ADMIN_MOBILE_NUMBER = "09999999999"


def _require_admin():
    return "email_address" in session and "mobile_number" in session


def get_customer_by_id(customer_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT customer_id, first_name, last_name, email_address, mobile_number, age
            FROM customer
            WHERE customer_id = %s
            """,
            (customer_id,),
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def get_screenings():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT screening_id, movie_id, title, genre, language,
                   runtime_minutes, age_rating, screening_date, start_time,
                   venue, seating_capacity
            FROM movierecordmanagement
            ORDER BY screening_date, start_time, screening_id
            """
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_screenings_with_price():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT screening_id, title, screening_date, start_time, venue,
                   COALESCE(ticket_price, 250.00) AS price
            FROM movierecordmanagement
            ORDER BY screening_date, start_time, screening_id
            """
        )
        return cursor.fetchall()
    except mysql.connector.Error:
        cursor.execute(
            """
            SELECT screening_id, title, screening_date, start_time, venue,
                   250.00 AS price
            FROM movierecordmanagement
            ORDER BY screening_date, start_time, screening_id
            """
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_taken_seats(screening_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT UPPER(seat_number) AS seat_number
            FROM ticket
            WHERE screening_id = %s
            """,
            (int(screening_id),),
        )
        return [row["seat_number"] for row in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


def get_admin_payments(payment_id="", customer_id="", status="", date_paid=""):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        sql = """
            SELECT
                p.payment_id,
                p.customer_id,
                CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
                c.email_address,
                p.amount,
                p.ticket_paid,
                p.date_paid,
                p.time_paid,
                COUNT(t.ticket_id) AS ticket_count
            FROM payment p
            LEFT JOIN customer c
                ON p.customer_id = c.customer_id
            LEFT JOIN ticket t
                ON p.payment_id = t.payment_id
            WHERE 1=1
        """
        params = []

        if payment_id.isdigit():
            sql += " AND p.payment_id = %s"
            params.append(int(payment_id))

        if customer_id.isdigit():
            sql += " AND p.customer_id = %s"
            params.append(int(customer_id))

        if status:
            sql += " AND p.ticket_paid = %s"
            params.append(status)

        if date_paid:
            sql += " AND p.date_paid = %s"
            params.append(date_paid)

        sql += """
            GROUP BY
                p.payment_id, p.customer_id, customer_name, c.email_address,
                p.amount, p.ticket_paid, p.date_paid, p.time_paid
            ORDER BY p.payment_id DESC
        """
        cursor.execute(sql, tuple(params))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def _redirect_admin_module_nav(form):
    """Handle shared module navigation buttons across admin views."""
    if "customerViewBtn" in form:
        return redirect(url_for("customerModule"))
    if "reportViewBtn" in form:
        return redirect(url_for("reportModule"))
    if "screeningViewBtn" in form or "movieViewBtn" in form:
        return redirect(url_for("movie.movie_list"))
    if "ticketViewBtn" in form:
        return redirect(url_for("ticket.ticket_list"))
    if "paymentViewBtn" in form:
        return redirect(url_for("admin_payments"))
    return None


@app.route("/", methods=["POST", "GET"])
def signup():
    """Displays the signup page and processes the signup form."""
    if request.method == "POST":
        signupAccount()
        return redirect(url_for("signup"))

    return render_template("signup.html")


@app.route("/login", methods=["POST", "GET"])
def login():
    """Displays the login page and processes the login form."""
    if request.method == "POST":
        email_address = request.form["email_address"]
        mobile_number = request.form["mobile_number"]

        if email_address == ADMIN_EMAIL_ADDRESS and mobile_number == ADMIN_MOBILE_NUMBER:
            session["email_address"] = email_address
            session["mobile_number"] = mobile_number
            return redirect(url_for("customerModule"))

        return loginAccount()

    session.pop("email_address", None)
    session.pop("mobile_number", None)
    session.pop("customer_id", None)
    return render_template("login.html")


@app.route("/homepage", methods=["GET"])
def homepage():
    """Displays the customer homepage with available screenings."""
    customer_id = session.get("customer_id")
    customer = get_customer_by_id(customer_id) if customer_id else None
    payments = get_all_payments(customer_id=customer_id) if customer_id else get_all_payments()
    movies = get_screenings()

    return render_template(
        "homepage.html",
        movies=movies,
        payment_count=len(payments),
        customer=customer,
    )


@app.route("/screening/<int:screening_id>", methods=["GET"])
def screening_detail(screening_id):
    """Displays customer movie detail, seat availability, and other screenings."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT screening_id, movie_id, title, genre, language,
                   runtime_minutes, age_rating, screening_date, start_time,
                   venue, seating_capacity
            FROM movierecordmanagement
            WHERE screening_id = %s
            """,
            (screening_id,),
        )
        movie = cursor.fetchone()
        if not movie:
            return redirect(url_for("homepage"))

        cursor.execute(
            "SELECT COUNT(*) AS booked FROM ticket WHERE screening_id = %s",
            (screening_id,),
        )
        booked = cursor.fetchone()["booked"]
        capacity = movie.get("seating_capacity") or 0
        movie["seats_booked"] = booked
        movie["available_seats"] = max(capacity - booked, 0)

        cursor.execute(
            """
            SELECT screening_id, screening_date, start_time, venue, seating_capacity
            FROM movierecordmanagement
            WHERE movie_id = %s AND screening_id != %s
            ORDER BY screening_date, start_time
            """,
            (movie["movie_id"], screening_id),
        )
        other_screenings = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    customer_id = session.get("customer_id")
    customer = get_customer_by_id(customer_id) if customer_id else None
    payments = get_all_payments(customer_id=customer_id) if customer_id else get_all_payments()

    return render_template(
        "movie_detail_c.html",
        movie=movie,
        other_screenings=other_screenings,
        payment_count=len(payments),
        customer=customer,
    )


@app.route("/seatmap", methods=["GET"])
def seatmap_page():
    """Displays the customer seat map for a chosen screening."""
    customer_id = session.get("customer_id")
    if not customer_id:
        return redirect(url_for("login"))

    screenings = get_screenings_with_price()
    requested_id = request.args.get("screening_id", type=int)
    error = request.args.get("error", "").strip()

    selected = None
    if screenings:
        selected = next(
            (s for s in screenings if s["screening_id"] == requested_id),
            screenings[0],
        )

    taken_seats = get_taken_seats(selected["screening_id"]) if selected else []
    return render_template(
        "seatmap.html",
        screenings=screenings,
        selected_screening=selected,
        taken_seats=taken_seats,
        error=error,
        customer=get_customer_by_id(customer_id),
    )


@app.route("/seatmap/book", methods=["POST"])
def seatmap_book():
    """Creates pending payments and tickets for selected seats."""
    customer_id = session.get("customer_id")
    if not customer_id:
        return redirect(url_for("login"))

    screening_id = request.form.get("screening_id", type=int)
    raw_seats = request.form.get("selected_seats", "").strip()
    seats = [s.strip().upper() for s in raw_seats.split(",") if s.strip()]

    if not screening_id or not seats:
        return redirect(
            url_for(
                "seatmap_page",
                screening_id=screening_id,
                error="Please select at least one seat.",
            )
        )

    for seat in seats:
        if is_seat_taken(screening_id, seat):
            return redirect(
                url_for(
                    "seatmap_page",
                    screening_id=screening_id,
                    error=f"Seat {seat} was just taken for this screening. Pick another seat.",
                )
            )

    screenings = get_screenings_with_price()
    selected = next((s for s in screenings if s["screening_id"] == screening_id), None)
    unit_price = float(selected["price"]) if selected else 250.00

    for seat in seats:
        payment_id = add_payment(customer_id, unit_price, ticket_paid="Pending")
        add_ticket(
            {
                "payment_id": payment_id,
                "screening_id": screening_id,
                "seat_number": seat,
            }
        )

    return redirect(url_for("payment.payment_page"))


@app.route("/admin/payments", methods=["GET", "POST"])
def admin_payments():
    """Admin view for managing all customer payment records."""
    if not _require_admin():
        return redirect(url_for("login"))

    if request.method == "POST":
        nav_redirect = _redirect_admin_module_nav(request.form)
        if nav_redirect:
            return nav_redirect

        action = request.form.get("action", "").strip()
        conn = get_connection()
        cursor = conn.cursor()

        try:
            if action == "add":
                cust_id = request.form.get("customer_id", "").strip()
                raw_amount = request.form.get("amount", "").strip()
                status = request.form.get("ticket_paid", "Pending").strip() or "Pending"

                if not cust_id.isdigit():
                    flash("Please enter a valid numeric Customer ID.", "warning")
                    return redirect(url_for("admin_payments"))

                amount = float(raw_amount)
                if amount <= 0:
                    flash("Amount must be greater than 0.", "warning")
                    return redirect(url_for("admin_payments"))

                add_payment(int(cust_id), amount, ticket_paid=status)
                flash("Payment record added.", "success")

            elif action == "update":
                pay_id = request.form.get("payment_id", "").strip()
                raw_amount = request.form.get("amount", "").strip()
                status = request.form.get("ticket_paid", "Pending").strip()

                if not pay_id.isdigit():
                    flash("Invalid Payment ID.", "warning")
                    return redirect(url_for("admin_payments"))

                amount = float(raw_amount)
                if amount <= 0:
                    flash("Amount must be greater than 0.", "warning")
                    return redirect(url_for("admin_payments"))

                cursor.execute(
                    """
                    UPDATE payment
                    SET amount = %s,
                        ticket_paid = %s,
                        date_paid = CASE WHEN %s = 'Paid' THEN COALESCE(date_paid, CURDATE()) ELSE date_paid END,
                        time_paid = CASE WHEN %s = 'Paid' THEN COALESCE(time_paid, CURTIME()) ELSE time_paid END
                    WHERE payment_id = %s
                    """,
                    (amount, status, status, status, int(pay_id)),
                )
                conn.commit()
                flash(f"Payment #{pay_id} updated.", "success")

            elif action == "mark_paid":
                pay_id = request.form.get("payment_id", "").strip()
                if pay_id.isdigit():
                    cursor.execute(
                        """
                        UPDATE payment
                        SET ticket_paid = 'Paid',
                            date_paid = COALESCE(date_paid, CURDATE()),
                            time_paid = COALESCE(time_paid, CURTIME())
                        WHERE payment_id = %s
                        """,
                        (int(pay_id),),
                    )
                    conn.commit()
                    flash(f"Payment #{pay_id} marked as Paid.", "success")

            elif action == "delete":
                pay_id = request.form.get("payment_id", "").strip()
                if pay_id.isdigit():
                    cursor.execute("DELETE FROM payment WHERE payment_id = %s", (int(pay_id),))
                    conn.commit()
                    flash(f"Payment #{pay_id} deleted.", "info")

        except ValueError:
            flash("Please enter a valid number for amount.", "warning")
        except mysql.connector.IntegrityError:
            conn.rollback()
            flash("Cannot modify/delete payment because of related records or invalid customer ID.", "danger")
        except mysql.connector.Error:
            conn.rollback()
            flash("Database error while updating payment records.", "danger")
        finally:
            cursor.close()
            conn.close()

        return redirect(url_for("admin_payments"))

    filters = {
        "payment_id": request.args.get("payment_id", "").strip(),
        "customer_id": request.args.get("customer_id", "").strip(),
        "status": request.args.get("status", "").strip(),
        "date_paid": request.args.get("date_paid", "").strip(),
    }
    payments = get_admin_payments(**filters)
    total_paid = sum(float(p["amount"] or 0) for p in payments if p.get("ticket_paid") == "Paid")
    total_pending = sum(float(p["amount"] or 0) for p in payments if p.get("ticket_paid") != "Paid")

    return render_template(
        "admin_payments.html",
        payments=payments,
        filters=filters,
        total_paid=total_paid,
        total_pending=total_pending,
    )


@app.route("/customerModule", methods=["POST", "GET"])
def customerModule():
    """Displays the customer module."""
    if _require_admin():
        db = get_connection()
        cursor = db.cursor()

        try:
            cursor.execute(
                "SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer"
            )
            customers = cursor.fetchall()

            search_query = ""
            filters = ""
            customerBtnFlag = False
            updateFlag = False
            customer = None

            if request.method == "POST":
                nav_redirect = _redirect_admin_module_nav(request.form)
                if nav_redirect:
                    return nav_redirect

                if "search_query" in request.form:
                    search_query = request.form["search_query"]
                    filters = request.form["filters"]

                    if search_query.isdigit() and filters == "customer_id":
                        cursor.execute(
                            "SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE customer_id=%s",
                            (search_query,),
                        )
                        customers = cursor.fetchall()
                    elif search_query and filters == "first_name":
                        cursor.execute(
                            "SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE first_name LIKE %s",
                            (search_query + "%",),
                        )
                        customers = cursor.fetchall()
                    elif search_query and filters == "last_name":
                        cursor.execute(
                            "SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE last_name LIKE %s",
                            (search_query + "%",),
                        )
                        customers = cursor.fetchall()
                    elif search_query and filters == "email_address":
                        cursor.execute(
                            "SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE email_address LIKE %s",
                            (search_query + "%",),
                        )
                        customers = cursor.fetchall()
                    elif search_query and filters == "mobile_number":
                        cursor.execute(
                            "SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE mobile_number LIKE %s",
                            (search_query + "%",),
                        )
                        customers = cursor.fetchall()
                    elif search_query.isdigit() and filters == "age":
                        cursor.execute(
                            "SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE age BETWEEN %s AND %s",
                            ("1", search_query),
                        )
                        customers = cursor.fetchall()

                elif "addCustomerBtn" in request.form:
                    customerBtnFlag = True
                elif "submitCustomerBtn" in request.form:
                    signupAccount()
                    return redirect(url_for("customerModule"))

                elif "deleteBtn" in request.form:
                    customer_id = request.form["deleteBtn"]
                    cursor.execute("DELETE FROM customer WHERE customer_id=%s", (customer_id,))
                    db.commit()
                    return redirect(url_for("customerModule"))

                elif "updateBtn" in request.form:
                    customer_id = request.form["updateBtn"]
                    cursor.execute(
                        "SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE customer_id=%s",
                        (customer_id,),
                    )
                    customer = cursor.fetchone()
                    updateFlag = True
                elif "submitUpdateBtn" in request.form:
                    customer_id = request.form["submitUpdateBtn"]
                    first_name = request.form["first_name"]
                    last_name = request.form["last_name"]
                    email_address = request.form["email_address"]
                    mobile_number = request.form["mobile_number"]
                    age = request.form["age"]

                    cursor.execute(
                        "UPDATE customer SET first_name=%s, last_name=%s, email_address=%s, mobile_number=%s, age=%s WHERE customer_id=%s",
                        (first_name, last_name, email_address, mobile_number, age, customer_id),
                    )
                    db.commit()
                    flash("Successfully updated record", "info")
                    return redirect(url_for("customerModule"))

            return render_template(
                "customerModule.html",
                customers=customers,
                search_query=search_query,
                filters=filters,
                customerBtnFlag=customerBtnFlag,
                updateFlag=updateFlag,
                customer=customer,
            )
        except mysql.connector.IntegrityError:
            flash("Email or number already exists", "error")
            return redirect(url_for("customerModule"))
        except mysql.connector.Error:
            flash("Something went wrong", "error")
            return redirect(url_for("customerModule"))
        finally:
            cursor.close()
            db.close()

    return redirect(url_for("login"))


@app.route("/reportModule", methods=["POST", "GET"])
def reportModule():
    """Displays the report module."""
    if _require_admin():
        db = get_connection()
        cursor = db.cursor()

        movies = []

        try:
            if request.method == "POST":
                nav_redirect = _redirect_admin_module_nav(request.form)
                if nav_redirect:
                    return nav_redirect

                if "weeklyGenerateBtn" in request.form:
                    weekStartingDate = request.form["weekStartingDate"]
                    weekEndingDate = (
                        datetime.strptime(weekStartingDate, "%Y-%m-%d").date()
                        + timedelta(days=6)
                    ).strftime("%Y-%m-%d")

                    cursor.execute(
                        """
                        SELECT
                            m.movie_id,
                            m.title,
                            COUNT(DISTINCT m.screening_id) AS number_of_screenings,
                            COUNT(p.payment_id) AS total_seats_sold,
                            (
                                SELECT COALESCE(SUM(seating_capacity), 0)
                                FROM movierecordmanagement
                                WHERE screening_date BETWEEN %s AND %s
                                    AND movie_id = m.movie_id
                            ) AS total_seating_capacity,
                            ROUND(
                                COUNT(p.payment_id) /
                                NULLIF(
                                    (
                                        SELECT SUM(seating_capacity)
                                        FROM movierecordmanagement
                                        WHERE screening_date BETWEEN %s AND %s
                                            AND movie_id = m.movie_id
                                    ),
                                    0
                                ) * 100,
                                2
                            ) AS occupancy_rate,
                            COALESCE(SUM(p.amount), 0) AS total_revenue
                        FROM movierecordmanagement m
                        LEFT JOIN ticket t
                            ON m.screening_id = t.screening_id
                        LEFT JOIN payment p
                            ON p.payment_id = t.payment_id
                                AND p.ticket_paid = 'Paid'
                        WHERE m.screening_date BETWEEN %s AND %s
                        GROUP BY m.movie_id, m.title
                        ORDER BY m.title
                        """,
                        (
                            weekStartingDate,
                            weekEndingDate,
                            weekStartingDate,
                            weekEndingDate,
                            weekStartingDate,
                            weekEndingDate,
                        ),
                    )
                    movies = cursor.fetchall()

                elif "monthlyGenerateBtn" in request.form:
                    monthAndYear = request.form["monthAndYear"]
                    startDate = datetime.strptime(monthAndYear, "%Y-%m").date()
                    lastDay = calendar.monthrange(startDate.year, startDate.month)[1]
                    endDate = startDate.replace(day=lastDay)
                    monthStartingDate = startDate.strftime("%Y-%m-%d")
                    monthEndingDate = endDate.strftime("%Y-%m-%d")

                    cursor.execute(
                        """
                        SELECT
                            m.movie_id,
                            m.title,
                            COUNT(DISTINCT m.screening_id) AS number_of_screenings,
                            COUNT(p.payment_id) AS total_seats_sold,
                            (
                                SELECT COALESCE(SUM(seating_capacity), 0)
                                FROM movierecordmanagement
                                WHERE screening_date BETWEEN %s AND %s
                                    AND movie_id = m.movie_id
                            ) AS total_seating_capacity,
                            ROUND(
                                COUNT(p.payment_id) /
                                NULLIF(
                                    (
                                        SELECT SUM(seating_capacity)
                                        FROM movierecordmanagement
                                        WHERE screening_date BETWEEN %s AND %s
                                            AND movie_id = m.movie_id
                                    ),
                                    0
                                ) * 100,
                                2
                            ) AS occupancy_rate,
                            COALESCE(SUM(p.amount), 0) AS total_revenue
                        FROM movierecordmanagement m
                        LEFT JOIN ticket t
                            ON m.screening_id = t.screening_id
                        LEFT JOIN payment p
                            ON p.payment_id = t.payment_id
                                AND p.ticket_paid = 'Paid'
                        WHERE m.screening_date BETWEEN %s AND %s
                        GROUP BY m.movie_id, m.title
                        ORDER BY m.title
                        """,
                        (
                            monthStartingDate,
                            monthEndingDate,
                            monthStartingDate,
                            monthEndingDate,
                            monthStartingDate,
                            monthEndingDate,
                        ),
                    )
                    movies = cursor.fetchall()

            return render_template("reportModule.html", movies=movies)
        except mysql.connector.Error:
            flash("Something went wrong", "error")
            return redirect(url_for("customerModule"))
        finally:
            cursor.close()
            db.close()

    return redirect(url_for("login"))


def signupAccount():
    """Registers a new account."""
    db = get_connection()
    cursor = db.cursor()

    try:
        first_name = request.form["first_name"]
        last_name = request.form["last_name"]
        email_address = request.form["email_address"]
        mobile_number = request.form["mobile_number"]
        age = request.form["age"]

        cursor.execute(
            "SELECT customer_id FROM customer WHERE email_address=%s OR mobile_number=%s",
            (email_address, mobile_number),
        )
        row = cursor.fetchone()

        if not row:
            cursor.execute(
                "INSERT INTO customer(first_name, last_name, email_address, mobile_number, age) VALUES(%s, %s, %s, %s, %s)",
                (first_name, last_name, email_address, mobile_number, age),
            )
            db.commit()
            flash("Successfully registered account", "info")
        else:
            flash("Email or number already exists", "error")
    except mysql.connector.IntegrityError:
        flash("Email or number already exists", "error")
    finally:
        cursor.close()
        db.close()


def loginAccount():
    """Logs in an account."""
    db = get_connection()
    cursor = db.cursor()

    try:
        email_address = request.form["email_address"]
        mobile_number = request.form["mobile_number"]

        cursor.execute(
            "SELECT customer_id FROM customer WHERE email_address=%s AND mobile_number=%s",
            (email_address, mobile_number),
        )
        row = cursor.fetchone()

        if row:
            session["customer_id"] = row[0]
            return redirect(url_for("homepage"))

        flash("Account does not exist", "error")
        return redirect(url_for("login"))
    except mysql.connector.Error:
        flash("Account does not exist", "error")
        return redirect(url_for("login"))
    finally:
        cursor.close()
        db.close()


if __name__ == "__main__":
    app.run(debug=True)