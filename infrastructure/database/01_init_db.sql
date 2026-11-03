-- ============================================================================
-- TEAMFLOW V3: PostgreSQL Multi-Role Security & Database Initialization
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Create table owner / migration role (teamflow_owner)
-- Owns the schema and tables, executes migrations, never used for ordinary web requests
DO $do$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'teamflow_owner') THEN
      CREATE ROLE teamflow_owner WITH LOGIN PASSWORD 'teamflow_owner_secure_pass' CREATEDB;
   END IF;
END $do$;

-- 2. Create restricted application runtime role (teamflow_app)
-- Used for normal HTTP API requests. Strictly NOT superuser, NO BYPASSRLS, DOES NOT OWN TABLES.
DO $do$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'teamflow_app') THEN
      CREATE ROLE teamflow_app WITH LOGIN PASSWORD 'teamflow_app_secure_pass' NOSUPERUSER CREATEDB NOCREATEROLE NOBYPASSRLS;
   END IF;
END $do$;

-- 3. Create restricted read-only reporting role (teamflow_readonly)
DO $do$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'teamflow_readonly') THEN
      CREATE ROLE teamflow_readonly WITH LOGIN PASSWORD 'teamflow_ro_secure_pass' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
   END IF;
END $do$;

-- Grant database connection privileges
GRANT CONNECT ON DATABASE teamflow_db TO teamflow_owner, teamflow_app, teamflow_readonly;

-- Schema ownership and privileges
ALTER SCHEMA public OWNER TO teamflow_owner;
GRANT ALL ON SCHEMA public TO teamflow_owner;
GRANT USAGE ON SCHEMA public TO teamflow_app, teamflow_readonly;

-- Configure default privileges for future tables created by teamflow_owner
ALTER DEFAULT PRIVILEGES FOR ROLE teamflow_owner IN SCHEMA public 
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO teamflow_app;

ALTER DEFAULT PRIVILEGES FOR ROLE teamflow_owner IN SCHEMA public 
GRANT USAGE, SELECT ON SEQUENCES TO teamflow_app;

ALTER DEFAULT PRIVILEGES FOR ROLE teamflow_owner IN SCHEMA public 
GRANT SELECT ON TABLES TO teamflow_readonly;

ALTER DEFAULT PRIVILEGES FOR ROLE teamflow_owner IN SCHEMA public 
GRANT EXECUTE ON FUNCTIONS TO teamflow_app, teamflow_readonly;
