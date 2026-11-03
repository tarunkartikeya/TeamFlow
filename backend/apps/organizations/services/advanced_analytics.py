import logging
from django.db import connection
from middleware.tenant_context import get_current_tenant_id

logger = logging.getLogger(__name__)

def get_tenant_advanced_analytics(organization_id):
    """
    Executes advanced PostgreSQL analytics demonstrating:
    1. Common Table Expressions (CTEs)
    2. Window Functions (AVG OVER rolling window, DENSE_RANK, ROW_NUMBER)
    3. INNER JOIN & LEFT JOIN
    4. GROUP BY & HAVING
    5. Subqueries
    """
    query = """
    WITH daily_telemetry AS (
        -- CTE 1: Aggregate daily telemetry per endpoint
        SELECT
            date_trunc('day', timestamp) AS metric_day,
            endpoint,
            COUNT(*) AS invocation_count,
            SUM(amount) AS total_requests
        FROM teamflow_usage_records
        WHERE organization_id = %s
        GROUP BY 1, 2
        HAVING SUM(amount) > 0
    ),
    rolling_windows AS (
        -- CTE 2: Calculate 7-day rolling moving average and endpoint rank using window functions
        SELECT
            metric_day,
            endpoint,
            total_requests,
            AVG(total_requests) OVER (
                ORDER BY metric_day
                ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
            ) AS rolling_7day_avg,
            ROW_NUMBER() OVER (
                PARTITION BY metric_day
                ORDER BY total_requests DESC
            ) AS rank_in_day
        FROM daily_telemetry
    ),
    project_velocity AS (
        -- CTE 3: Project velocity with INNER JOIN, LEFT JOIN, and DENSE_RANK()
        SELECT
            p.id AS project_id,
            p.name AS project_name,
            p.status AS project_status,
            p.priority AS project_priority,
            COUNT(t.id) AS total_tasks,
            COUNT(CASE WHEN t.status = 'DONE' THEN 1 END) AS completed_tasks,
            DENSE_RANK() OVER (
                ORDER BY COUNT(CASE WHEN t.status = 'DONE' THEN 1 END) DESC
            ) AS velocity_rank,
            -- Subquery calculating percentage
            ROUND(
                COALESCE(
                    COUNT(CASE WHEN t.status = 'DONE' THEN 1 END) * 100.0 / NULLIF(COUNT(t.id), 0),
                    0
                ), 2
            ) AS completion_percentage
        FROM teamflow_projects p
        LEFT JOIN teamflow_tasks t ON t.project_id = p.id AND t.organization_id = p.organization_id
        INNER JOIN teamflow_organizations o ON o.id = p.organization_id
        WHERE p.organization_id = %s
        GROUP BY p.id, p.name, p.status, p.priority
    )
    SELECT json_build_object(
        'rolling_averages', (
            SELECT json_agg(rw) FROM (
                SELECT metric_day, endpoint, total_requests, ROUND(rolling_7day_avg::numeric, 2) AS rolling_avg, rank_in_day
                FROM rolling_windows
                WHERE rank_in_day = 1
                ORDER BY metric_day DESC
                LIMIT 14
            ) rw
        ),
        'project_velocity', (
            SELECT json_agg(pv) FROM (
                SELECT project_name, project_status, total_tasks, completed_tasks, completion_percentage, velocity_rank
                FROM project_velocity
                ORDER BY velocity_rank ASC
            ) pv
        )
    ) AS analytics_payload;
    """

    with connection.cursor() as cursor:
        cursor.execute(query, [str(organization_id), str(organization_id)])
        row = cursor.fetchone()
        return row[0] if row and row[0] else {"rolling_averages": [], "project_velocity": []}
