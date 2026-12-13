-- Offline candidate for one database, same Query Store lifetime.
-- Bind datetimeoffset @a < @b < @c (equal windows), @asof >= @c,
-- positive integer @top_n and optional bigint @watch_id. Require external coverage checks.
-- @mode 0 latest, 1 both, 2 both plus one predeclared query.
;WITH periods AS (
    SELECT 0 AS win, @a AS lo, @b AS hi
    UNION ALL SELECT 1, @b, @c
), cells AS (
    SELECT w.win, p.query_id, p.plan_id, i.runtime_stats_interval_id, r.execution_type,
           SUM(r.count_executions) AS executions,
           SUM(r.avg_cpu_time * r.count_executions) AS cpu_us
    FROM periods AS w
    JOIN sys.query_store_runtime_stats_interval AS i
      ON i.start_time >= w.lo AND i.end_time <= w.hi AND i.end_time <= @asof
    JOIN sys.query_store_runtime_stats AS r
      ON r.runtime_stats_interval_id = i.runtime_stats_interval_id
    JOIN sys.query_store_plan AS p ON p.plan_id = r.plan_id
    GROUP BY w.win, p.query_id, p.plan_id, i.runtime_stats_interval_id, r.execution_type
), ranked AS (
    SELECT win, query_id,
           RANK() OVER (PARTITION BY win ORDER BY SUM(executions) DESC) AS by_count,
           RANK() OVER (PARTITION BY win ORDER BY SUM(cpu_us) DESC) AS by_cpu
    FROM cells
    GROUP BY win, query_id
), selected AS (
    SELECT query_id FROM ranked
    WHERE (win = 1 OR @mode IN (1, 2)) AND (by_count <= @top_n OR by_cpu <= @top_n)
    UNION SELECT @watch_id WHERE @mode = 2 AND @watch_id IS NOT NULL
)
SELECT s.query_id, w.win, d.plan_id, d.runtime_stats_interval_id, d.execution_type,
       d.executions, d.cpu_us
FROM selected AS s CROSS JOIN periods AS w
LEFT JOIN cells AS d ON d.win = w.win AND d.query_id = s.query_id
ORDER BY s.query_id, w.win, d.plan_id, d.runtime_stats_interval_id, d.execution_type;
