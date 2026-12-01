from mysql.connector import Error as MySQLError
from src.connector import get_connection


TICKET_COLUMNS = """
    t.ticket_id,
    t.payment_id,
    t.screening_id,
    t.seat_number,
    p.customer_id,
    CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
    m.title AS movie_title,
    m.screening_date,
    m.start_time,
    m.venue
"""


class TicketError(Exception):
    pass


def list_tickets(ticket_id=None, payment_id=None, screening_id=None,
                 movie_title=None, screening_date=None, venue=None,
                 seat_number=None, search=""):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        sql = f"""
            SELECT {TICKET_COLUMNS}
            FROM ticket t
            JOIN payment p ON t.payment_id = p.payment_id
            JOIN customer c ON p.customer_id = c.customer_id
            JOIN movierecordmanagement m ON t.screening_id = m.screening_id
            WHERE 1=1
        """
        params = []

        if ticket_id:
            sql += " AND t.ticket_id = %s"
            params.append(int(ticket_id))

        if payment_id:
            sql += " AND t.payment_id = %s"
            params.append(int(payment_id))

        if screening_id:
            sql += " AND t.screening_id = %s"
            params.append(int(screening_id))

        if movie_title:
            sql += " AND m.title LIKE %s"
            params.append(f"%{movie_title.strip()}%")

        if screening_date:
            sql += " AND m.screening_date = %s"
            params.append(screening_date)

        if venue:
            sql += " AND m.venue LIKE %s"
            params.append(f"%{venue.strip()}%")

        if seat_number:
            sql += " AND UPPER(t.seat_number) LIKE %s"
            params.append(f"%{seat_number.strip().upper()}%")

        if search:
            like = f"%{search.strip()}%"
            sql += """
                AND (
                    CAST(t.ticket_id AS CHAR) LIKE %s
                    OR CAST(t.payment_id AS CHAR) LIKE %s
                    OR CAST(t.screening_id AS CHAR) LIKE %s
                    OR UPPER(t.seat_number) LIKE UPPER(%s)
                    OR m.title LIKE %s
                    OR CONCAT(c.first_name, ' ', c.last_name) LIKE %s
                )
            """
            params.extend([like, like, like, like, like, like])

        sql += " ORDER BY t.ticket_id"
        cursor.execute(sql, tuple(params))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_all_tickets(screening_id=None, search=""):
    return list_tickets(screening_id=screening_id, search=search)


def get_ticket(ticket_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        sql = f"""
            SELECT {TICKET_COLUMNS}
            FROM ticket t
            JOIN payment p ON t.payment_id = p.payment_id
            JOIN customer c ON p.customer_id = c.customer_id
            JOIN movierecordmanagement m ON t.screening_id = m.screening_id
            WHERE t.ticket_id = %s
        """
        cursor.execute(sql, (int(ticket_id),))
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def get_ticket_by_id(ticket_id):
    return get_ticket(ticket_id)


def get_screening_tickets(screening_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        sql = f"""
            SELECT {TICKET_COLUMNS}
            FROM ticket t
            JOIN payment p ON t.payment_id = p.payment_id
            JOIN customer c ON p.customer_id = c.customer_id
            JOIN movierecordmanagement m ON t.screening_id = m.screening_id
            WHERE t.screening_id = %s
            ORDER BY t.seat_number
        """
        cursor.execute(sql, (int(screening_id),))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def is_seat_taken(screening_id, seat_number, exclude_ticket_id=None):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        sql = """
            SELECT ticket_id
            FROM ticket
            WHERE screening_id = %s
              AND UPPER(seat_number) = UPPER(%s)
        """
        params = [int(screening_id), seat_number.strip().upper()]

        if exclude_ticket_id is not None:
            sql += " AND ticket_id != %s"
            params.append(int(exclude_ticket_id))

        cursor.execute(sql, tuple(params))
        return cursor.fetchone() is not None
    finally:
        cursor.close()
        conn.close()


def _validate_ticket_data(data):
    payment_id = data.get("payment_id")
    screening_id = data.get("screening_id")
    seat_number = str(data.get("seat_number", "")).strip().upper()

    if not str(payment_id).isdigit() or int(payment_id) <= 0:
        raise TicketError("Please enter a valid payment ID.")

    if not str(screening_id).isdigit() or int(screening_id) <= 0:
        raise TicketError("Please enter a valid screening ID.")

    if not seat_number:
        raise TicketError("Seat number is required.")

    if len(seat_number) > 10:
        raise TicketError("Seat number must not exceed 10 characters.")

    return int(payment_id), int(screening_id), seat_number


def _check_ticket(cursor, payment_id, screening_id, ticket_id=None):
    cursor.execute(
        "SELECT payment_id FROM payment WHERE payment_id = %s",
        (payment_id,)
    )
    if not cursor.fetchone():
        raise TicketError("The payment ID does not exist.")

    cursor.execute("""
        SELECT seating_capacity
        FROM movierecordmanagement
        WHERE screening_id = %s
    """, (screening_id,))
    screening = cursor.fetchone()
    if not screening:
        raise TicketError("The screening ID does not exist.")

    sql = """
        SELECT COUNT(*) AS ticket_count
        FROM ticket
        WHERE screening_id = %s
    """
    params = [screening_id]

    if ticket_id is not None:
        sql += " AND ticket_id != %s"
        params.append(int(ticket_id))

    cursor.execute(sql, tuple(params))
    ticket_count = cursor.fetchone()["ticket_count"]

    if ticket_count >= screening["seating_capacity"]:
        raise TicketError("This screening has reached its seating capacity.")


def add_ticket(data_or_payment_id, screening_id=None, seat_number=None):
    if isinstance(data_or_payment_id, dict):
        data = data_or_payment_id
    else:
        data = {
            "payment_id": data_or_payment_id,
            "screening_id": screening_id,
            "seat_number": seat_number,
        }

    payment_id, validated_screening_id, validated_seat = _validate_ticket_data(data)

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        _check_ticket(cursor, payment_id, validated_screening_id)

        cursor.execute("""
            INSERT INTO ticket (payment_id, screening_id, seat_number)
            VALUES (%s, %s, %s)
        """, (payment_id, validated_screening_id, validated_seat))

        conn.commit()
        return cursor.lastrowid

    except MySQLError as err:
        conn.rollback()
        if err.errno == 1062:
            raise TicketError("This seat is already booked for the screening.")
        elif err.errno == 1452:
            raise TicketError("The payment ID or screening ID does not exist.")
        raise TicketError("Unable to add ticket.")

    finally:
        cursor.close()
        conn.close()


def update_ticket(ticket_id, data_or_payment_id, screening_id=None, seat_number=None):
    if isinstance(data_or_payment_id, dict):
        data = data_or_payment_id
    else:
        data = {
            "payment_id": data_or_payment_id,
            "screening_id": screening_id,
            "seat_number": seat_number,
        }

    payment_id, validated_screening_id, validated_seat = _validate_ticket_data(data)

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT ticket_id FROM ticket WHERE ticket_id = %s",
            (int(ticket_id),)
        )
        if not cursor.fetchone():
            raise TicketError("Ticket not found.")

        _check_ticket(cursor, payment_id, validated_screening_id, int(ticket_id))

        cursor.execute("""
            UPDATE ticket
            SET payment_id = %s,
                screening_id = %s,
                seat_number = %s
            WHERE ticket_id = %s
        """, (payment_id, validated_screening_id, validated_seat, int(ticket_id)))

        conn.commit()
        return cursor.rowcount

    except MySQLError as err:
        conn.rollback()
        if err.errno == 1062:
            raise TicketError("This seat is already booked for the screening.")
        elif err.errno == 1452:
            raise TicketError("The payment ID or screening ID does not exist.")
        raise TicketError("Unable to update ticket.")

    finally:
        cursor.close()
        conn.close()


def delete_ticket(ticket_id):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM ticket WHERE ticket_id = %s",
            (int(ticket_id),)
        )
        conn.commit()
        return cursor.rowcount

    except MySQLError:
        conn.rollback()
        raise TicketError("Unable to delete ticket.")

    finally:
        cursor.close()
        conn.close()