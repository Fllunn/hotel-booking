PRAGMA foreign_keys = ON;
BEGIN IMMEDIATE;

CREATE TABLE repairs (
  id INTEGER PRIMARY KEY,
  room_id INTEGER NOT NULL REFERENCES rooms(id),
  start_date TEXT NOT NULL CHECK (date(start_date) IS start_date),
  end_date TEXT NOT NULL CHECK (date(end_date) IS end_date),
  reason TEXT NOT NULL,
  opened_at TEXT,
  CHECK (start_date < end_date),
  UNIQUE (id, room_id)
);

ALTER TABLE room_nights RENAME TO old_room_nights;

CREATE TABLE room_nights (
  room_id INTEGER NOT NULL REFERENCES rooms(id),
  night_date TEXT NOT NULL CHECK (date(night_date) IS night_date),
  booking_id INTEGER,
  repair_id INTEGER,
  PRIMARY KEY (room_id, night_date),
  CHECK ((booking_id IS NULL) <> (repair_id IS NULL)),
  FOREIGN KEY (booking_id, room_id)
    REFERENCES booking_rooms(booking_id, room_id),
  FOREIGN KEY (repair_id, room_id)
    REFERENCES repairs(id, room_id)
);

INSERT INTO room_nights (room_id, night_date, booking_id)
SELECT room_id, night_date, booking_id FROM old_room_nights;

DROP TABLE old_room_nights;

PRAGMA user_version = 3;
COMMIT;
