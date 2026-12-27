import argparse
import csv
import os
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import psycopg

ROOT = Path(__file__).parent
COLUMNS = ["time_s", "reference_bar", "current_ma", "tolerance_bar"]


def load_points(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not set(COLUMNS).issubset(reader.fieldnames or []):
            raise ValueError("Missing protocol columns")
        points = []
        for row in reader:
            if None in row:
                raise ValueError("Extra CSV fields")
            values = tuple(Decimal(row[k]) for k in COLUMNS)
            if not all(x.is_finite() for x in values):
                raise ValueError("Non-finite measurement")
            points.append(values)
    if not points:
        raise ValueError("No measurements")
    return points


def import_run(db, serial, started, points):
    if started.tzinfo is None or not points:
        raise ValueError("Need timezone and at least one measurement")
    with db.transaction():
        db.execute("INSERT INTO sensor VALUES (%s) ON CONFLICT DO NOTHING", (serial,))
        run_id = db.execute(
            "INSERT INTO test_run (serial,started_at) VALUES (%s,%s) RETURNING run_id",
            (serial, started),
        ).fetchone()[0]
        with db.cursor() as cur:
            cur.executemany(
                "INSERT INTO reading VALUES (%s,%s,%s,%s,%s)",
                [(run_id, *point) for point in points],
            )
    return run_id


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["init", "load", "report"])
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--serial")
    parser.add_argument("--start", type=datetime.fromisoformat)
    args = parser.parse_args()
    if args.command == "load" and not all((args.csv, args.serial, args.start)):
        parser.error("load requires --csv, --serial and --start")
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        if args.command == "init":
            db.execute((ROOT / "schema.sql").read_text(encoding="utf8"))
        elif args.command == "load":
            print(import_run(db, args.serial, args.start, load_points(args.csv)))
        else:
            cursor = db.execute((ROOT / "report.sql").read_text(encoding="utf8"))
            print(" | ".join(c.name for c in cursor.description))
            for row in cursor:
                print(" | ".join(str(x) if x is not None else "—" for x in row))


if __name__ == "__main__":
    main()
