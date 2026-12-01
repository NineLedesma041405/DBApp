USE movie_ticketing_system;

SELECT
    p.payment_id,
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
