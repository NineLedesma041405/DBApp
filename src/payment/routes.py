from flask import Blueprint, redirect, render_template, request, session, url_for
from src.connector import get_connection
from src.payment.functions import add_payment, get_all_payments, mark_payment_paid

payment_bp = Blueprint("payment", __name__, url_prefix="/payment")


def get_customer(customer_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT customer_id, first_name, last_name
            FROM customer
            WHERE customer_id = %s
        """, (customer_id,))
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


@payment_bp.route("", methods=["GET"])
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


@payment_bp.route("/submit", methods=["POST"])
def submit_payment():
    customer_id = session.get("customer_id")
    if not customer_id:
        return redirect(url_for("login"))

    amount = request.form.get("amount")
    add_payment(customer_id, amount, ticket_paid="Pending")
    return redirect(url_for("payment.payment_page"))


@payment_bp.route("/<int:payment_id>/pay", methods=["POST"])
def pay_existing_payment(payment_id):
    mark_payment_paid(payment_id)
    return redirect(url_for("payment.payment_page"))