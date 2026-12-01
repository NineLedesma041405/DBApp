from flask import Flask, render_template
from src.connector import get_connection
from src.payment.functions import get_all_payments

app = Flask(__name__, template_folder="ui")


def get_screenings():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT screening_id, title, genre, runtime_minutes, age_rating,
                   screening_date, start_time, venue
            FROM movierecordmanagement
            ORDER BY screening_date, start_time, screening_id
        """)
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


@app.route("/")
def homepage():
    movies = get_screenings()
    payments = get_all_payments()
    return render_template(
        "homepage.html",
        movies=movies,
        payment_count=len(payments),
        customer=None,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)