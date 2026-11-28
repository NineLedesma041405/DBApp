# INSERT TABLES HERE (ALL RECORD MANAGEMENT ROWS)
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
    amount DECIMAL(10, 2) NOT NULL, 
    ticket_paid ENUM('Paid', 'Pending') NOT NULL,
    date_paid DATE NULL,
    time_paid TIME NULL,
    CONSTRAINT fk_payment_customer
        FOREIGN KEY(customer_id) REFERENCES customer(customer_id)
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
