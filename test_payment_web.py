from flask import Flask, render_template, request
from src.payment.functions import add_payment, get_all_payments  # adjust module path to match your file name

app = Flask(__name__)


@app.route("/", methods=["GET"])
def payment_page():
    payments = get_all_payments()
    return render_template("payment.html", payments=payments)


@app.route("/payment/submit", methods=["POST"])
def submit_payment():
    amount = request.form.get("amount")
    ticket_paid = request.form.get("ticket_paid", "Pending")

    new_id = add_payment(amount, ticket_paid)
    payments = get_all_payments()
    return f"Saved payment #{new_id}! Total rows in payment table: {len(payments)}"


if __name__ == "__main__":
    app.run(debug=True)