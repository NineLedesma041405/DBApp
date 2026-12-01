from src.connector import get_connection


def get_all_tickets(screening_id=None, search=""):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        sql = """
            SELECT ticket_id, payment_id, screening_id, seat_number
            FROM ticket
            WHERE 1=1
        """
        params = []

        if screening_id:
            sql += " AND screening_id = %s"
            params.append(int(screening_id))

        if search:
            like = f"%{search.strip()}%"
            sql += """
                AND (
                    CAST(ticket_id AS CHAR) LIKE %s
                    OR CAST(payment_id AS CHAR) LIKE %s
                    OR CAST(screening_id AS CHAR) LIKE %s
                    OR seat_number LIKE %s
                )
            """
            params.extend([like, like, like, like])

        sql += " ORDER BY ticket_id"
        cursor.execute(sql, tuple(params))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_ticket_by_id(ticket_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT ticket_id, payment_id, screening_id, seat_number
            FROM ticket
            WHERE ticket_id = %s
        """, (ticket_id,))
        return cursor.fetchone()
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


def add_ticket(payment_id, screening_id, seat_number):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO ticket (payment_id, screening_id, seat_number)
            VALUES (%s, %s, %s)
        """, (int(payment_id), int(screening_id), seat_number.strip().upper()))
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        conn.close()


def update_ticket(ticket_id, payment_id, screening_id, seat_number):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE ticket
            SET payment_id = %s, screening_id = %s, seat_number = %s
            WHERE ticket_id = %s
        """, (int(payment_id), int(screening_id), seat_number.strip().upper(), int(ticket_id)))
        conn.commit()
        return cursor.rowcount
    finally:
        cursor.close()
        conn.close()


def delete_ticket(ticket_id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM ticket WHERE ticket_id = %s", (int(ticket_id),))
        conn.commit()
        return cursor.rowcount
    finally:
        cursor.close()
        conn.close()