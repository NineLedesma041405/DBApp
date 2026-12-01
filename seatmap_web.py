from flask import Flask, redirect, render_template, request, session, url_for
from src.connector import get_connection
from src.payment.functions import add_payment
from src.ticket.functions import add_ticket, is_seat_taken

app = Flask(__name__, template_folder="ui")
app.secret_key = "dev-secret-change-in-prod"


def get_screenings_with_price():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT screening_id, title, screening_date, start_time, venue,
                   COALESCE(ticket_price, 250.00) AS price
            FROM movierecordmanagement
            ORDER BY screening_date, start_time, screening_id
        """)
        return cursor.fetchall()
    except Exception:
        cursor.execute("""
            SELECT screening_id, title, screening_date, start_time, venue,
                   250.00 AS price
            FROM movierecordmanagement
            ORDER BY screening_date, start_time, screening_id
        """)
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_taken_seats(screening_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT UPPER(seat_number) AS seat_number
            FROM ticket
            WHERE screening_id = %s
        """, (int(screening_id),))
        return [row["seat_number"] for row in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


@app.route("/seatmap", methods=["GET"])
def seatmap_page():
    screenings = get_screenings_with_price()
    requested_id = request.args.get("screening_id", type=int)
    error = request.args.get("error", "").strip()

    selected = None
    if screenings:
        selected = next((s for s in screenings if s["screening_id"] == requested_id), screenings[0])

    taken_seats = get_taken_seats(selected["screening_id"]) if selected else []
    return render_template(
        "seatmap.html",
        screenings=screenings,
        selected_screening=selected,
        taken_seats=taken_seats,
        error=error,
    )


@app.route("/seatmap/book", methods=["POST"])
def seatmap_book():
    customer_id = session.get("customer_id") or 1
    screening_id = request.form.get("screening_id", type=int)
    raw_seats = request.form.get("selected_seats", "").strip()
    seats = [s.strip().upper() for s in raw_seats.split(",") if s.strip()]

    if not screening_id or not seats:
        return redirect(url_for("seatmap_page", screening_id=screening_id, error="Please select at least one seat."))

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
        add_ticket(payment_id, screening_id, seat)

    return redirect(url_for("payment_page"))


if __name__ == "__main__":
    app.run(debug=True, port=5003)