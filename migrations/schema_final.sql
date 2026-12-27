PRAGMA foreign_keys = ON;
BEGIN IMMEDIATE;

CREATE TABLE guests (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 100)
);

CREATE TABLE rooms (
  id INTEGER PRIMARY KEY,
  number TEXT NOT NULL UNIQUE,
  category TEXT NOT NULL
);

CREATE TABLE bookings (
  id INTEGER PRIMARY KEY,
  guest_id INTEGER NOT NULL REFERENCES guests(id),
  check_in TEXT NOT NULL CHECK (date(check_in) IS check_in),
  check_out TEXT NOT NULL CHECK (date(check_out) IS check_out),
  cancelled_at TEXT,
  CHECK (check_in < check_out)
);

CREATE TABLE booking_rooms (
  booking_id INTEGER NOT NULL REFERENCES bookings(id),
  room_id INTEGER NOT NULL REFERENCES rooms(id),
  PRIMARY KEY (booking_id, room_id)
);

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

PRAGMA application_id = 1296128331;

PRAGMA user_version = 3;
COMMIT;
