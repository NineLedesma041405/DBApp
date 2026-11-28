USE movie_ticketing_system;

INSERT INTO payment (payment_id, amount, ticket_paid, date_paid, time_paid) VALUES
  (1, '400.00', 'Paid', '2026-11-16', '04:07:28'),
  (2, '500.00', 'Paid', '2026-03-16', '14:11:48'),
  (3, '350.00', 'Pending', NULL, NULL),
  (4, '400.00', 'Paid', '2026-05-20', '07:54:47'),
  (5, '500.00', 'Paid', '2026-04-16', '02:22:46'),
  (6, '500.00', 'Pending', NULL, NULL),
  (7, '350.00', 'Pending', NULL, NULL),
  (8, '350.00', 'Pending', NULL, NULL),
  (9, '500.00', 'Paid', '2026-10-28', '10:16:18'),
  (10, '500.00', 'Paid', '2026-07-08', '23:58:30');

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
