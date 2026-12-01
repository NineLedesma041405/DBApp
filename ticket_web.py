from flask import Flask, redirect, render_template, request, url_for
from src.ticket.functions import (
    add_ticket,
    delete_ticket,
    get_all_tickets,
    is_seat_taken,
    update_ticket,
)

app = Flask(__name__, template_folder="ui")


@app.route("/", methods=["GET"])
def ticket_page():
    search = request.args.get("search", "").strip()
    screening_id = request.args.get("screening", "").strip()
    error = request.args.get("error", "").strip()

    tickets = get_all_tickets(
        screening_id=screening_id if screening_id else None,
        search=search,
    )
    return render_template(
        "ticket.html",
        tickets=tickets,
        search=search,
        screening_filter=screening_id,
        error=error,
    )


@app.route("/ticket/save", methods=["POST"])
def save_ticket():
    ticket_id = request.form.get("ticket_id", "").strip()
    payment_id = request.form.get("payment_id", "").strip()
    screening_id = request.form.get("screening_id", "").strip()
    seat_number = request.form.get("seat_number", "").strip().upper()

    if not payment_id or not screening_id or not seat_number:
        return redirect(url_for("ticket_page", error="All fields are required."))

    exclude_id = int(ticket_id) if ticket_id else None
    if is_seat_taken(screening_id, seat_number, exclude_ticket_id=exclude_id):
        return redirect(
            url_for(
                "ticket_page",
                error="That seat is already assigned in this screening. Choose another seat.",
            )
        )

    if ticket_id:
        update_ticket(ticket_id, payment_id, screening_id, seat_number)
    else:
        add_ticket(payment_id, screening_id, seat_number)

    return redirect(url_for("ticket_page"))


@app.route("/ticket/<int:ticket_id>/delete", methods=["POST"])
def remove_ticket(ticket_id):
    delete_ticket(ticket_id)
    return redirect(url_for("ticket_page"))


if __name__ == "__main__":
    app.run(debug=True)