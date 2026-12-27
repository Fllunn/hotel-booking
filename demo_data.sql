PRAGMA foreign_keys = ON;
BEGIN IMMEDIATE;

INSERT INTO guests (id, name) VALUES
  (1, 'Анна Волкова'), (2, 'Борис Орлов'), (3, 'Ирина Белова');

INSERT INTO rooms (id, number, category) VALUES
  (101, '101', 'Стандарт'), (102, '102', 'Двухместный'), (103, '103', 'Люкс'),
  (104, '104', 'Стандарт'), (105, '105', 'Стандарт'), (106, '106', 'Двухместный'),
  (107, '107', 'Семейный'), (108, '108', 'Стандарт'), (109, '109', 'Двухместный'),
  (110, '110', 'Люкс'), (111, '111', 'Семейный'), (112, '112', 'Стандарт');

INSERT INTO bookings (id, guest_id, room_id, check_in, check_out)
VALUES (1, 3, 103, '2027-05-10', '2027-05-12');

INSERT INTO room_nights (room_id, night_date, booking_id) VALUES
  (103, '2027-05-10', 1), (103, '2027-05-11', 1);

COMMIT;
