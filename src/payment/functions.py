from datetime import datetime
from src.connector import get_connection


def get_all_payments():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT payment_id, amount, ticket_paid, date_paid, time_paid
            FROM payment
            ORDER BY payment_id
        """)
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_payments_by_status(status):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT payment_id, amount, ticket_paid, date_paid, time_paid
            FROM payment
            WHERE ticket_paid = %s
            ORDER BY payment_id
        """, (status,))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def add_payment(amount, ticket_paid="Pending"):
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
            INSERT INTO payment (amount, ticket_paid, date_paid, time_paid)
            VALUES (%s, %s, %s, %s)
        """, (amount, ticket_paid, date_paid, time_paid))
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