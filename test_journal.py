import os
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import psycopg
import pytest

from journal import ROOT, import_run, load_points


def test_protocol():
    points = load_points("protocol.csv")
    assert len(points) == 11
    assert points[4] == (20, 8, 17, Decimal(".05"))


@pytest.mark.parametrize(
    "data",
    [
        "",
        "time_s,reference_bar,current_ma,tolerance_bar\n",
        "time_s,reference_bar,current_ma,tolerance_bar\n1,0,NaN,1",
    ],
)
def test_invalid(tmp_path, data):
    f = tmp_path / "test.csv"
    f.write_text(data)
    with pytest.raises(ValueError):
        load_points(f)


def test_postgres():
    if not os.getenv("DATABASE_URL"):
        pytest.skip("Set DATABASE_URL for PostgreSQL integration test")
    with (
        psycopg.connect(os.environ["DATABASE_URL"]) as db,
        db.transaction(force_rollback=True),
    ):
        db.execute("CREATE SCHEMA test_journal_tmp")
        db.execute("SET LOCAL search_path TO test_journal_tmp")
        db.execute((ROOT / "schema.sql").read_text())
        t = datetime.now(UTC)
        points = load_points("protocol.csv")
        with pytest.raises(psycopg.errors.UniqueViolation):
            import_run(db, "P1", t, points * 2)
        assert db.execute("select count(*) from test_run").fetchone() == (0,)
        import_run(db, "P1", t, points)
        import_run(db, "P1", t + timedelta(days=1), [(0, 0, 4, 0.05)])
        assert db.execute((ROOT / "report.sql").read_text()).fetchone()[-2:] == (
            "FAIL",
            "PASS",
        )
