-- Run locally after applying Alembic migrations.
-- This role is deliberately not a superuser and cannot bypass RLS.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'atlasops_app') THEN
        EXECUTE 'CREATE ROLE atlasops_app LOGIN PASSWORD ''atlasops-app-local-only'' NOSUPERUSER NOBYPASSRLS';
    END IF;
END
$$;

GRANT CONNECT ON DATABASE atlasops TO atlasops_app;
GRANT USAGE ON SCHEMA public TO atlasops_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO atlasops_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO atlasops_app;
