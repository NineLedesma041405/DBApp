# INSERT TABLES HERE (ALL RECORD MANAGEMENT ROWS)
DROP DATABASE IF EXISTS movie_ticketing_system;
CREATE DATABASE movie_ticketing_system;
USE movie_ticketing_system;

CREATE TABLE customer (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email_address VARCHAR(255) NOT NULL UNIQUE,
    mobile_number VARCHAR(20) NOT NULL UNIQUE,
    age TINYINT UNSIGNED NOT NULL
);

CREATE TABLE payment (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    amount DECIMAL(10, 2) NOT NULL, 
    ticket_paid ENUM('Paid', 'Pending') NOT NULL,
    date_paid DATE NULL,
    time_paid TIME NULL,
    CONSTRAINT fk_payment_customer
        FOREIGN KEY(customer_id) REFERENCES customer(customer_id)
);

CREATE TABLE movierecordmanagement (
    screening_id      INT AUTO_INCREMENT PRIMARY KEY,
    movie_id          INT          NOT NULL,
    title             VARCHAR(150) NOT NULL,
    genre             VARCHAR(50)  NOT NULL,
    language          VARCHAR(50)  NOT NULL,
    runtime_minutes   SMALLINT UNSIGNED NOT NULL,
    age_rating        ENUM('G', 'PG', 'R-13', 'R-16', 'R-18') NOT NULL,
    screening_date    DATE         NOT NULL,
    start_time        TIME         NOT NULL,
    venue             VARCHAR(50)  NOT NULL,
    seating_capacity  SMALLINT UNSIGNED NOT NULL,
    CONSTRAINT chk_movie_runtime
        CHECK (runtime_minutes > 0),
    CONSTRAINT chk_movie_capacity
        CHECK (seating_capacity > 0),
    -- a venue cannot host two screenings starting at the same date and time
    CONSTRAINT unique_venue_schedule
        UNIQUE (venue, screening_date, start_time)
);


CREATE TABLE ticket (
    ticket_id INT AUTO_INCREMENT PRIMARY KEY,
    payment_id INT NOT NULL,
    screening_id INT NOT NULL,
    seat_number VARCHAR(10) NOT NULL,
    CONSTRAINT fk_ticket_payment
        FOREIGN KEY(payment_id) REFERENCES payment(payment_id),
    CONSTRAINT fk_ticket_screening
        FOREIGN KEY(screening_id) REFERENCES movierecordmanagement(screening_id),
    CONSTRAINT unique_screening_seat
        UNIQUE(screening_id, seat_number)
);

CREATE VIEW screening_availability AS
SELECT
    m.screening_id,
    m.movie_id,
    m.title,
    m.genre,
    m.language,
    m.runtime_minutes,
    m.age_rating,
    m.screening_date,
    m.start_time,
    m.venue,
    m.seating_capacity,
    COUNT(t.ticket_id)                      AS seats_booked,
    m.seating_capacity - COUNT(t.ticket_id) AS available_seats
FROM movierecordmanagement m
LEFT JOIN ticket t ON t.screening_id = m.screening_id
GROUP BY m.screening_id;
