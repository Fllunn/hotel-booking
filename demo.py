"""Reproduce the hotel exam checks with Python's built-in SQLite."""
import argparse
from datetime import date, timedelta
from pathlib import Path
import sqlite3, sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
MIGRATIONS = [
    "01_mvp_migration.sql",
    "02_group_bookings.sql",
    "03_room_repairs.sql",
]
CONFLICT = "UNIQUE constraint failed: room_nights.room_id, room_nights.night_date"
START = "2027-05-10"
END = "2027-05-12"


def apply(db, path):
    db.executescript(path.read_text(encoding="utf-8"))


def rows(db, sql, params=()):
    return db.execute(sql, params).fetchall()


def check(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}\nОжидалось: {expected!r}\nПолучено: {actual!r}")
    print(f"{label}\n  Ожидалось: {expected!r}\n  Получено:  {actual!r}")


def reserve_nights(db, room, start, end, *, booking=None, repair=None):
    night = date.fromisoformat(start)
    last = date.fromisoformat(end)
    while night < last:
        if booking is not None:
            db.execute(
                "INSERT INTO room_nights (room_id, night_date, booking_id) VALUES (?, ?, ?)",
                (room, night.isoformat(), booking),
            )
        else:
            db.execute(
                "INSERT INTO room_nights (room_id, night_date, repair_id) VALUES (?, ?, ?)",
                (room, night.isoformat(), repair),
            )
        night += timedelta(days=1)


def insert_booking(db, stage, guest, rooms, start, end):
    if stage == 1:
        cursor = db.execute(
            "INSERT INTO bookings (guest_id, room_id, check_in, check_out) VALUES (?, ?, ?, ?)",
            (guest, rooms[0], start, end),
        )
    else:
        cursor = db.execute(
            "INSERT INTO bookings (guest_id, check_in, check_out) VALUES (?, ?, ?)",
            (guest, start, end),
        )
    booking = cursor.lastrowid
    for room in rooms:
        if stage > 1:
            db.execute("INSERT INTO booking_rooms VALUES (?, ?)", (booking, room))
        reserve_nights(db, room, start, end, booking=booking)
    return booking


def make_booking(db, stage, guest, rooms, start=START, end=END):
    with db:
        db.execute("BEGIN IMMEDIATE")
        return insert_booking(db, stage, guest, rooms, start, end)


def insert_repair(db, room, start, end):
    cursor = db.execute(
        "INSERT INTO repairs (room_id, start_date, end_date, reason) VALUES (?, ?, ?, ?)",
        (room, start, end, "Плановый ремонт"),
    )
    reserve_nights(db, room, start, end, repair=cursor.lastrowid)
    return cursor.lastrowid


def make_repair(db, room, start=START, end=END):
    with db:
        db.execute("BEGIN IMMEDIATE")
        return insert_repair(db, room, start, end)


def error_from(operation, kind=sqlite3.IntegrityError):
    try:
        operation()
    except kind as error:
        return str(error)
    return "Операция прошла"


def booking_snapshot(db, stage):
    bookings = rows(db, "SELECT id, guest_id, check_in, check_out, cancelled_at FROM bookings ORDER BY id")
    if stage == 1:
        links = rows(db, "SELECT id, room_id FROM bookings ORDER BY id")
    else:
        links = rows(db, "SELECT booking_id, room_id FROM booking_rooms ORDER BY booking_id, room_id")
    nights = rows(db, """
        SELECT room_id, night_date, booking_id FROM room_nights
        WHERE booking_id IS NOT NULL ORDER BY room_id, night_date
    """)
    return bookings, links, nights


def migrate(db, previous_stage):
    next_stage = previous_stage + 1
    before = booking_snapshot(db, previous_stage)
    apply(db, ROOT / "migrations" / MIGRATIONS[next_stage - 1])
    check(f"R{previous_stage} → R{next_stage}. Брони, связи и ночи совпадают",
          booking_snapshot(db, next_stage) == before, True)
    check(f"R{next_stage}. Нарушения внешних ключей", rows(db, "PRAGMA foreign_key_check"), [])


def check_r1(db):
    print("\nR1. Один номер. Исходная бронь №1 занимает №103 с 10 по 12 мая.")
    check("Бронь Анны на №101 с 10 по 12 мая", make_booking(db, 1, 1, [101]), 2)
    check("Ночи брони №2", rows(db, """
        SELECT room_id, night_date FROM room_nights WHERE booking_id = 2 ORDER BY night_date
    """), [(101, "2027-05-10"), (101, "2027-05-11")])
    check("Борис запрашивает №101 на те же даты",
          error_from(lambda: make_booking(db, 1, 2, [101])), CONFLICT)
    check("После отказа остались только брони №1 и №2",
          rows(db, "SELECT id FROM bookings ORDER BY id"), [(1,), (2,)])
    check("Борис заезжает в №101 в день выезда Анны",
          make_booking(db, 1, 2, [101], END, "2027-05-13"), 3)


def check_r2(db):
    print("\nR2. Несколько номеров. №102 свободен, №103 занят исходной бронью.")
    before = booking_snapshot(db, 2)
    check("Заявка на №102 и №103 с 10 по 12 мая",
          error_from(lambda: make_booking(db, 2, 1, [102, 103])), CONFLICT)
    check("Откат убрал и строку брони, и уже добавленные ночи №102",
          booking_snapshot(db, 2) == before, True)
    check("Заявка на свободные №102 и №104 на те же даты",
          make_booking(db, 2, 1, [102, 104]), 4)
    check("Одна бронь связывает два номера",
          rows(db, "SELECT booking_id, room_id FROM booking_rooms WHERE booking_id = 4 ORDER BY room_id"),
          [(4, 102), (4, 104)])


def check_r3(db):
    print("\nR3. Ремонт. №105 свободен, №103 всё ещё занят исходной бронью.")
    check("Создание ремонта №105", make_repair(db, 105), 1)
    check("Попытка забронировать №105 во время ремонта",
          error_from(lambda: make_booking(db, 3, 2, [105])), CONFLICT)
    check("Попытка закрыть на ремонт занятый №103",
          error_from(lambda: make_repair(db, 103)), CONFLICT)
    check("В таблице остался только первый ремонт",
          rows(db, "SELECT id, room_id FROM repairs ORDER BY id"), [(1, 105)])
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE repairs SET opened_at = datetime('now') WHERE id = 1")
        db.execute("DELETE FROM room_nights WHERE repair_id = 1")
    check("После снятия ремонта номер №105 снова можно забронировать",
          make_booking(db, 3, 2, [105]), 5)


def race(path, first_action, commit_first):
    """Two independent connections to the same SQLite file."""
    with TemporaryDirectory() as temp_dir:
        first = sqlite3.connect(Path(temp_dir) / "race.sqlite", timeout=0)
        second = sqlite3.connect(Path(temp_dir) / "race.sqlite", timeout=0)
        try:
            source = sqlite3.connect(path)
            try:
                source.backup(first)
            finally:
                source.close()
            for db in (first, second):
                db.execute("PRAGMA foreign_keys = ON")
            first.execute("BEGIN IMMEDIATE")
            if first_action == "бронь":
                insert_booking(first, 3, 1, [112], START, END)
                retry = lambda: make_repair(second, 112)
            else:
                insert_repair(first, 112, START, END)
                retry = lambda: make_booking(second, 3, 1, [112])
            ending = "COMMIT" if commit_first else "ROLLBACK"
            check(f"№112, первая операция — {first_action}, затем {ending}. Вторая операция до завершения первой",
                  error_from(retry, sqlite3.OperationalError), "database is locked")
            if commit_first:
                first.commit()
                check("Повтор второй операции после COMMIT", error_from(retry), CONFLICT)
            else:
                first.rollback()
                check("Повтор второй операции после ROLLBACK", retry() > 0, True)
            winner = first_action if commit_first else ("ремонт" if first_action == "бронь" else "бронь")
            actual = rows(second, """
                SELECT booking_id IS NOT NULL, repair_id IS NOT NULL
                FROM room_nights WHERE room_id = 112 ORDER BY night_date
            """)
            expected = (1, 0) if winner == "бронь" else (0, 1)
            check(f"Итог по №112: две ночи занимает {winner}", actual, [expected, expected])
        finally:
            second.close()
            first.close()


def check_dates(db, stage):
    print(f"\nR{stage}. База принимает только существующие даты в формате ГГГГ-ММ-ДД.")
    before = booking_snapshot(db, stage)
    for start, end in [("2027-02-30", "2027-03-02"), ("abc", "abd")]:
        check(f"Бронь №106 с датой заезда {start}",
              error_from(lambda: make_booking(db, stage, 1, [106], start, end)),
              "CHECK constraint failed: date(check_in) IS check_in")
    if stage == 3:
        check("Ремонт №106 с датой начала 2027-02-30",
              error_from(lambda: make_repair(db, 106, "2027-02-30", "2027-03-02")),
              "CHECK constraint failed: date(start_date) IS start_date")
    check("После отказов брони, связи и ночи не изменились",
          booking_snapshot(db, stage) == before, True)


def without_key(path):
    """Counterexample: the calendar without its primary key, on a separate copy."""
    print("\nКонтрпример. Тот же календарь без ключа (room_id, night_date).")
    db = sqlite3.connect(":memory:")
    source = sqlite3.connect(path)
    try:
        source.backup(db)
        db.executescript("""
            CREATE TABLE nights_copy AS SELECT * FROM room_nights;
            DROP TABLE room_nights;
            ALTER TABLE nights_copy RENAME TO room_nights;
        """)
        make_booking(db, 3, 1, [112])
        check("Ремонт №112 поверх брони на те же ночи",
              error_from(lambda: make_repair(db, 112)), "Операция прошла")
        check("Записей на каждую ночь №112", rows(db, """
            SELECT night_date, count(booking_id), count(repair_id)
            FROM room_nights WHERE room_id = 112 GROUP BY night_date ORDER BY night_date
        """), [("2027-05-10", 1, 1), ("2027-05-11", 1, 1)])
    finally:
        source.close()
        db.close()


def table_columns(db, table):
    return rows(db, f"PRAGMA table_info({table})")


def all_tables(db):
    return rows(db, "SELECT name FROM sqlite_schema WHERE type = 'table' ORDER BY name")


def verify_final_schema(db):
    independent = sqlite3.connect(":memory:")
    try:
        apply(independent, ROOT / "migrations" / "schema_final.sql")
        for (table,) in all_tables(db):
            assert table_columns(db, table) == table_columns(independent, table), table
            assert rows(db, f"PRAGMA foreign_key_list({table})") == rows(independent, f"PRAGMA foreign_key_list({table})"), table
        assert all_tables(db) == all_tables(independent)
    finally:
        independent.close()
    print("\nИтоговая схема совпала по таблицам, столбцам, первичным и внешним ключам.")


def main():
    # Windows may default to cp1251, which cannot encode the arrows in the output.
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Демонстрационные проверки отеля «Маяк»")
    parser.add_argument("--schema", action="store_true", help="показать итоговый DDL")
    args = parser.parse_args()
    if args.schema:
        print((ROOT / "migrations" / "schema_final.sql").read_text(encoding="utf-8"), end="")
        return
    print(f"SQLite {sqlite3.sqlite_version}. Даты примеров — май 2027 года.")
    with TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / "mayak.sqlite"
        db = sqlite3.connect(path)
        try:
            apply(db, ROOT / "migrations" / MIGRATIONS[0])
            apply(db, ROOT / "demo_data.sql")
            check_r1(db)
            check_dates(db, 1)
            migrate(db, 1)
            check_r2(db)
            migrate(db, 2)
            check_r3(db)
            check_dates(db, 3)
            verify_final_schema(db)
        finally:
            db.close()
        print("\nR3. Два соединения запрашивают №112 на одни даты.")
        race(path, "бронь", True)
        race(path, "ремонт", True)
        race(path, "бронь", False)
        without_key(path)
    print("\nВсе проверки пройдены.")


if __name__ == "__main__":
    main()
