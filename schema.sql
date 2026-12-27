CREATE TABLE IF NOT EXISTS sensor (
    serial text PRIMARY KEY CHECK (btrim(serial) <> '')
);

CREATE TABLE IF NOT EXISTS test_run (
    run_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    serial text NOT NULL REFERENCES sensor,
    started_at timestamptz NOT NULL,
    UNIQUE (serial, started_at)
);

CREATE TABLE IF NOT EXISTS reading (
    run_id bigint REFERENCES test_run,
    time_s numeric CHECK (time_s >= 0 AND time_s < 'Infinity'),
    reference_bar numeric NOT NULL CHECK (reference_bar BETWEEN 0 AND 10),
    current_ma numeric NOT NULL CHECK (abs(current_ma) < 'Infinity'),
    tolerance_bar numeric NOT NULL CHECK (tolerance_bar >= 0 AND tolerance_bar < 'Infinity'),
    PRIMARY KEY (run_id, time_s)
);

CREATE OR REPLACE VIEW checked AS
SELECT *, CASE
    WHEN current_ma NOT BETWEEN 3.6 AND 21 THEN 'SIGNAL'
    WHEN abs(error_bar) > tolerance_bar THEN 'FAIL'
    ELSE 'PASS' END AS status
FROM (
    SELECT *, (current_ma - 4) * 0.625 - reference_bar AS error_bar
    FROM reading
) AS calculated;

CREATE OR REPLACE VIEW run_summary AS
SELECT r.serial, r.started_at, r.run_id,
       count(c.time_s) AS points,
       count(*) FILTER (WHERE c.status = 'FAIL') AS failures,
       count(*) FILTER (WHERE c.status = 'SIGNAL') AS signal_errors,
       max(abs(c.error_bar)) FILTER (WHERE c.status <> 'SIGNAL') AS max_error,
       CASE WHEN count(c.time_s) = 0 THEN 'EMPTY'
            WHEN bool_and(c.status = 'PASS') THEN 'PASS'
            ELSE 'FAIL' END AS result
FROM test_run r LEFT JOIN checked c USING (run_id)
GROUP BY r.run_id;
