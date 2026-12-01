from flask import Flask, redirect, render_template, session, url_for
from src.connector import get_connection
from src.payment.functions import add_payment, get_all_payments
from src.ticket.functions import add_ticket, is_seat_taken

app = Flask(__name__, template_folder="ui")
app.secret_key = "dev-secret-change-in-prod"


@app.route("/movie/<int:screening_id>")
def movie_detail(screening_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT screening_id, movie_id, title, genre, language,
                   runtime_minutes, age_rating, screening_date, start_time,
                   venue, seating_capacity
            FROM movierecordmanagement
            WHERE screening_id = %s
        """, (screening_id,))
        movie = cursor.fetchone()
        if not movie:
            return redirect(url_for("homepage"))

        cursor.execute("SELECT COUNT(*) AS booked FROM ticket WHERE screening_id = %s", (screening_id,))
        booked = cursor.fetchone()["booked"]
        capacity = movie.get("seating_capacity") or 0
        movie["available_seats"] = max(capacity - booked, 0)

        cursor.execute("""
            SELECT screening_id, screening_date, start_time, venue, seating_capacity
            FROM movierecordmanagement
            WHERE movie_id = %s AND screening_id != %s
            ORDER BY screening_date, start_time
        """, (movie["movie_id"], screening_id))
        other_screenings = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    payments = get_all_payments()
    return render_template(
        "movie_detail.html",
        movie=movie,
        other_screenings=other_screenings,
        payment_count=len(payments),
    )


if __name__ == "__main__":
    app.run(debug=True, port=5002)