from flask import Blueprint, render_template, request, redirect, url_for, flash

from src.ticket.functions import (
    list_tickets,
    add_ticket,
    update_ticket,
    delete_ticket,
    TicketError
)


ticket_bp = Blueprint("ticket", __name__, url_prefix="/tickets")


@ticket_bp.route("/")
def ticket_list():
    filters = {
        "ticket_id": request.args.get("ticket_id", "").strip(),
        "payment_id": request.args.get("payment_id", "").strip(),
        "screening_id": request.args.get("screening_id", "").strip(),
        "movie_title": request.args.get("movie_title", "").strip(),
        "screening_date": request.args.get("screening_date", "").strip(),
        "venue": request.args.get("venue", "").strip(),
        "seat_number": request.args.get("seat_number", "").strip()
    }

    try:
        for field in ("ticket_id", "payment_id", "screening_id"):
            if filters[field]:
                if not filters[field].isdigit() or int(filters[field]) <= 0:
                    raise TicketError("Please enter valid ID numbers.")

        tickets = list_tickets(
            ticket_id=filters["ticket_id"] or None,
            payment_id=filters["payment_id"] or None,
            screening_id=filters["screening_id"] or None,
            movie_title=filters["movie_title"] or None,
            screening_date=filters["screening_date"] or None,
            venue=filters["venue"] or None,
            seat_number=filters["seat_number"] or None
        )

        return render_template(
            "ticket.html",
            tickets=tickets,
            filters=filters
        )

    except TicketError as err:
        flash(str(err), "warning")
        return redirect(url_for("ticket.ticket_list"))


@ticket_bp.route("/new", methods=["POST"])
def ticket_add():
    try:
        add_ticket(request.form)
        flash("Ticket added successfully.", "success")

    except TicketError as err:
        flash(str(err), "danger")

    return redirect(url_for("ticket.ticket_list"))


@ticket_bp.route("/<int:ticket_id>/edit", methods=["POST"])
def ticket_edit(ticket_id):
    try:
        update_ticket(ticket_id, request.form)
        flash("Ticket updated successfully.", "success")

    except TicketError as err:
        flash(str(err), "danger")

    return redirect(url_for("ticket.ticket_list"))


@ticket_bp.route("/<int:ticket_id>/delete", methods=["POST"])
def ticket_delete(ticket_id):
    try:
        delete_ticket(ticket_id)
        flash("Ticket deleted successfully.", "success")

    except TicketError as err:
        flash(str(err), "danger")

    return redirect(url_for("ticket.ticket_list"))
