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
  room_id INTEGER NOT NULL REFERENCES rooms(id),
  check_in TEXT NOT NULL CHECK (date(check_in) IS check_in),
  check_out TEXT NOT NULL CHECK (date(check_out) IS check_out),
  cancelled_at TEXT,
  CHECK (check_in < check_out)
);

CREATE TABLE room_nights (
  room_id INTEGER NOT NULL REFERENCES rooms(id),
  night_date TEXT NOT NULL CHECK (date(night_date) IS night_date),
  booking_id INTEGER NOT NULL REFERENCES bookings(id),
  PRIMARY KEY (room_id, night_date)
);

PRAGMA application_id = 1296128331;

PRAGMA user_version = 1;
COMMIT;
