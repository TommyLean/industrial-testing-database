WITH history AS (
    SELECT *,
        lag(result) OVER (PARTITION BY serial ORDER BY started_at) AS previous_result,
        row_number() OVER (PARTITION BY serial ORDER BY started_at DESC) AS position
    FROM run_summary
)
SELECT serial, started_at, points, failures, signal_errors, max_error,
       previous_result, result
FROM history
WHERE position = 1
ORDER BY serial;
