"""Рассылка изменений мест из PostgreSQL."""

from alembic import op

revision = "a41b2c7145aa"
down_revision = "0c210c3a8c8b"


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION notify_event_seats(target bigint) RETURNS void
        LANGUAGE sql AS $$
            SELECT pg_notify('seats', json_build_object(
                'event_id', e.id,
                'status', e.status,
                'capacity', e.capacity,
                'free_seats', CASE WHEN e.status = 'published' THEN
                    greatest(0, e.capacity - (
                        SELECT count(*) FROM registrations r
                        WHERE r.event_id = e.id AND r.status = 'active'
                    ))
                    ELSE 0 END
            )::text)
            FROM events e WHERE e.id = target
        $$
    """)
    op.execute("""
        CREATE FUNCTION seats_changed() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_TABLE_NAME = 'events' THEN
                IF NEW.status <> 'pending' OR (TG_OP = 'UPDATE' AND OLD.status = 'published') THEN
                    PERFORM notify_event_seats(NEW.id);
                END IF;
            ELSE
                IF TG_OP = 'DELETE' OR (TG_OP = 'UPDATE' AND OLD.event_id <> NEW.event_id) THEN
                    PERFORM notify_event_seats(OLD.event_id);
                END IF;
                IF TG_OP <> 'DELETE' THEN
                    PERFORM notify_event_seats(NEW.event_id);
                END IF;
            END IF;
            RETURN NULL;
        END
        $$
    """)
    op.execute("""
        CREATE TRIGGER seats_on_event AFTER INSERT OR UPDATE OF capacity, status
        ON events FOR EACH ROW EXECUTE FUNCTION seats_changed()
    """)
    op.execute("""
        CREATE TRIGGER seats_on_registration AFTER INSERT OR DELETE OR UPDATE OF event_id, status
        ON registrations FOR EACH ROW EXECUTE FUNCTION seats_changed()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER seats_on_registration ON registrations")
    op.execute("DROP TRIGGER seats_on_event ON events")
    op.execute("DROP FUNCTION seats_changed()")
    op.execute("DROP FUNCTION notify_event_seats(bigint)")
