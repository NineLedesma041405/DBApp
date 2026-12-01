from datetime import datetime
from src.connector import get_connection


def get_all_payments(customer_id=None):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        sql = """
            SELECT
                p.payment_id,
                p.customer_id,
                CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
                m.title AS movie_title,
                t.seat_number,
                p.amount,
                p.ticket_paid,
                p.date_paid,
                p.time_paid
            FROM payment p
            JOIN customer c ON p.customer_id = c.customer_id
            LEFT JOIN ticket t ON t.payment_id = p.payment_id
            LEFT JOIN movierecordmanagement m ON t.screening_id = m.screening_id
        """
        params = ()
        if customer_id is not None:
            sql += " WHERE p.customer_id = %s"
            params = (customer_id,)
        sql += " ORDER BY p.payment_id"

        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_payments_by_status(status):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                p.payment_id,
                p.customer_id,
                CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
                m.title AS movie_title,
                t.seat_number,
                p.amount,
                p.ticket_paid,
                p.date_paid,
                p.time_paid
            FROM payment p
            JOIN customer c ON p.customer_id = c.customer_id
            LEFT JOIN ticket t ON t.payment_id = p.payment_id
            LEFT JOIN movierecordmanagement m ON t.screening_id = m.screening_id
            WHERE p.ticket_paid = %s
            ORDER BY p.payment_id
        """, (status,))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def add_payment(customer_id, amount, ticket_paid="Pending"):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        if ticket_paid == "Paid":
            now = datetime.now()
            date_paid = now.strftime("%Y-%m-%d")
            time_paid = now.strftime("%H:%M:%S")
        else:
            ticket_paid = "Pending"
            date_paid = None
            time_paid = None

        cursor.execute("""
            INSERT INTO payment (customer_id, amount, ticket_paid, date_paid, time_paid)
            VALUES (%s, %s, %s, %s, %s)
        """, (customer_id, amount, ticket_paid, date_paid, time_paid))
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        conn.close()


def mark_payment_paid(payment_id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        now = datetime.now()
        date_paid = now.strftime("%Y-%m-%d")
        time_paid = now.strftime("%H:%M:%S")

        cursor.execute("""
            UPDATE payment
            SET ticket_paid = 'Paid', date_paid = %s, time_paid = %s
            WHERE payment_id = %s
        """, (date_paid, time_paid, payment_id))
        conn.commit()
        return cursor.rowcount
    finally:
        cursor.close()
        conn.close()


def delete_payment(payment_id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM payment WHERE payment_id = %s", (payment_id,))
        conn.commit()
        return cursor.rowcount
    finally:
        cursor.close()
        conn.close()