from flask import Flask, redirect, render_template, request, session, url_for
from src.connector import get_connection
from src.payment.functions import add_payment, get_all_payments, mark_payment_paid

app = Flask(__name__, template_folder="ui")
app.secret_key = "dev-secret-change-in-prod"


def get_customer(customer_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT customer_id, first_name, last_name
            FROM customer
            WHERE customer_id = %s
            """,
            (customer_id,),
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


@app.route("/", methods=["GET"])
def payment_page():
    customer_id = session.get("customer_id")
    if not customer_id:
        return redirect(url_for("login"))

    payments = get_all_payments(customer_id=customer_id)
    total_amount = sum(float(p["amount"]) for p in payments)
    return render_template(
        "payment.html",
        payments=payments,
        customer=get_customer(customer_id),
        total_amount=total_amount,
    )


@app.route("/payment/submit", methods=["POST"])
def submit_payment():
    customer_id = session.get("customer_id")
    if not customer_id:
        return redirect(url_for("login"))

    raw_amount = request.form.get("amount", "").strip()
    try:
        amount = float(raw_amount)
    except (TypeError, ValueError):
        return redirect(url_for("payment_page"))

    if amount > 0:
        add_payment(customer_id, amount, ticket_paid="Pending")
    return redirect(url_for("payment_page"))


@app.route("/payment/<int:payment_id>/pay", methods=["POST"])
def pay_existing_payment(payment_id):
    customer_id = session.get("customer_id")
    if not customer_id:
        return redirect(url_for("login"))

    mark_payment_paid(payment_id)
    return redirect(url_for("payment_page"))


# Temporary test helper until the login route is wired into this app
@app.route("/login-test/<int:customer_id>")
def login(customer_id):
    session["customer_id"] = customer_id
    return redirect(url_for("payment_page"))


if __name__ == "__main__":
    app.run(debug=True)