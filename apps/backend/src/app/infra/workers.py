def claim_and_enqueue_due_triggers(limit: int=50) -> int:
    """
        -- Claim atomique sans doublon entre plusieurs réplicas du backend
        WITH due AS (
            SELECT id
            FROM triggers
            WHERE status = 'ACTIVE'
            AND next_run_at <= NOW()
            AND (locked_until IS NULL OR locked_until < NOW())
            ORDER BY next_run_at ASC
            LIMIT 50
            FOR UPDATE SKIP LOCKED
        )
        UPDATE triggers t
        SET locked_until = NOW() + INTERVAL '30 seconds',
            locked_by    = :worker_id
        FROM due
        WHERE t.id = due.id
        RETURNING t.*;
    """
    ...