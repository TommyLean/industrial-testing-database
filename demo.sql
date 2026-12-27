BEGIN;
INSERT INTO sensor VALUES ('PT-07'), ('PT-08');
INSERT INTO test_run (serial, started_at) VALUES
    ('PT-07', '2026-03-01 09:00+03'),
    ('PT-07', '2026-03-02 09:00+03'),
    ('PT-08', '2026-03-02 10:00+03');
INSERT INTO reading
SELECT r.run_id, p.t, p.ref,
       CASE WHEN r.serial = 'PT-08' AND p.t=5 THEN 0
            WHEN r.started_at = '2026-03-01 09:00+03' AND p.t=5 THEN 12.2
            ELSE p.ma END, 0.05
FROM test_run r CROSS JOIN (VALUES (0,0,4),(5,5,12),(10,10,20)) p(t,ref,ma)
WHERE (r.serial,r.started_at) IN (
    ('PT-07', timestamptz '2026-03-01 09:00+03'),
    ('PT-07', timestamptz '2026-03-02 09:00+03'),
    ('PT-08', timestamptz '2026-03-02 10:00+03')
);
COMMIT;
