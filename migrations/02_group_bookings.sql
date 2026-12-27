PRAGMA foreign_keys = ON;
BEGIN IMMEDIATE;

CREATE TABLE booking_rooms (
  booking_id INTEGER NOT NULL REFERENCES bookings(id),
  room_id INTEGER NOT NULL REFERENCES rooms(id),
  PRIMARY KEY (booking_id, room_id)
);

INSERT INTO booking_rooms (booking_id, room_id)
SELECT id, room_id FROM bookings;

ALTER TABLE bookings DROP COLUMN room_id;

ALTER TABLE room_nights RENAME TO old_room_nights;

CREATE TABLE room_nights (
  room_id INTEGER NOT NULL REFERENCES rooms(id),
  night_date TEXT NOT NULL CHECK (date(night_date) IS night_date),
  booking_id INTEGER NOT NULL,
  PRIMARY KEY (room_id, night_date),
  FOREIGN KEY (booking_id, room_id)
    REFERENCES booking_rooms(booking_id, room_id)
);

INSERT INTO room_nights (room_id, night_date, booking_id)
SELECT room_id, night_date, booking_id FROM old_room_nights;

DROP TABLE old_room_nights;

PRAGMA user_version = 2;
COMMIT;
