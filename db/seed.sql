USE movie_ticketing_system;

INSERT INTO customer (customer_id, first_name, last_name, email_address, mobile_number, age) VALUES
    (1, 'Jess', 'Quinto', 'jquinto@gmail.com', '09335558364', 58),
    (2, 'Bettina', 'Castillo', 'bettcastillo012@gmail.com', '09285529459', 34),
    (3, 'Mikhaila', 'Yason', 'mikayason12@gmail.com', '09081224880', 20),
    (4, 'Phoebe', 'Pichay', 'pbAndJ@gmail.com', '09323231920', 19),
    (5, 'Ihriel', 'Lim', 'ihrielim@gmail.com', '09193323643', 17),
    (6, 'Theo', 'Gallego', 'gallego.theo@gmail.com', '09291234117', 26),
    (7, 'Thomas', 'Guevarra', 'guevarrathomas@gmail.com', '09085554880', 63),
    (8, 'Bettina', 'Nicolas', 'bnnicolas@gmail.com', '09289670915', 47),
    (9, 'Mariel', 'Santiago', 'marielll@gmail.com', '09337452445', 31),
    (10, 'Aaron', 'Santiago', 'santiago12345@gmail.com', '09334442445', 31);

-- 12 screenings of 5 fictional films
-- Must run BEFORE the ticket inserts (ticket.screening_id references it).
-- Venues: Cinema 1 = 60 seats, Cinema 2 = 48 seats, Cinema 3 = 40 seats
INSERT INTO movierecordmanagement (screening_id, movie_id, title, genre, language, runtime_minutes, age_rating,
                   screening_date, start_time, venue, seating_capacity) VALUES
    (1,  1, 'Tides of Manila',  'Drama',     'Filipino', 118, 'PG',   '2026-11-20', '13:00:00', 'Cinema 1', 60),
    (2,  1, 'Tides of Manila',  'Drama',     'Filipino', 118, 'PG',   '2026-11-21', '18:30:00', 'Cinema 1', 60),
    (3,  2, 'Orbit Nine',       'Sci-Fi',    'English',  132, 'PG',   '2026-11-20', '15:30:00', 'Cinema 2', 48),
    (4,  2, 'Orbit Nine',       'Sci-Fi',    'English',  132, 'PG',   '2026-11-27', '19:00:00', 'Cinema 2', 48),
    (5,  3, 'The Last Jeepney', 'Comedy',    'Filipino', 101, 'G',    '2026-11-22', '10:30:00', 'Cinema 3', 40),
    (6,  3, 'The Last Jeepney', 'Comedy',    'Filipino', 101, 'G',    '2026-11-28', '14:00:00', 'Cinema 3', 40),
    (7,  4, 'Silent Monsoon',   'Horror',    'Filipino',  96, 'R-16', '2026-11-27', '21:30:00', 'Cinema 1', 60),
    (8,  4, 'Silent Monsoon',   'Horror',    'Filipino',  96, 'R-16', '2026-12-04', '21:30:00', 'Cinema 1', 60),
    (9,  5, 'Kites Over Taal',  'Animation', 'English',   89, 'G',    '2026-11-29', '11:00:00', 'Cinema 3', 40),
    (10, 5, 'Kites Over Taal',  'Animation', 'English',   89, 'G',    '2026-12-05', '11:00:00', 'Cinema 3', 40),
    (11, 1, 'Tides of Manila',  'Drama',     'Filipino', 118, 'PG',   '2026-12-05', '16:00:00', 'Cinema 1', 60),
    (12, 2, 'Orbit Nine',       'Sci-Fi',    'English',  132, 'PG',   '2026-12-06', '19:00:00', 'Cinema 2', 48);


INSERT INTO payment (payment_id, customer_id, amount, ticket_paid, date_paid, time_paid) VALUES
  (1, 1, '400.00', 'Paid', '2026-11-16', '04:07:28'),
  (2, 2, '500.00', 'Paid', '2026-03-16', '14:11:48'),
  (3, 1, '350.00', 'Pending', NULL, NULL),
  (4, 3, '400.00', 'Paid', '2026-05-20', '07:54:47'),
  (5, 2, '500.00', 'Paid', '2026-04-16', '02:22:46'),
  (6, 4, '500.00', 'Pending', NULL, NULL),
  (7, 3, '350.00', 'Pending', NULL, NULL),
  (8, 5, '350.00', 'Pending', NULL, NULL),
  (9, 4, '500.00', 'Paid', '2026-10-28', '10:16:18'),
  (10, 5, '500.00', 'Paid', '2026-07-08', '23:58:30');

INSERT INTO ticket (ticket_id, payment_id, screening_id, seat_number) VALUES
    (1, 1, 1, 'A1'),
    (2, 2, 1, 'A2'),
    (3, 3, 1, 'A3'),
    (4, 4, 2, 'B1'),
    (5, 5, 2, 'B2'),
    (6, 6, 2, 'B3'),
    (7, 7, 3, 'C1'),
    (8, 8, 3, 'C2'),
    (9, 9, 4, 'D1'),
    (10, 10, 4, 'D2');
