-- WBS-006.01: service-owned application grants
-- Service: wire-network
BEGIN;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM wire_network_app;
GRANT USAGE ON SCHEMA public TO wire_network_app;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, wire_network_app;
REVOKE ALL ON SCHEMA migration_control FROM PUBLIC, wire_network_app;
REVOKE ALL ON ALL TABLES IN SCHEMA migration_control FROM PUBLIC, wire_network_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
GRANT SELECT ON public.settlement_windows TO wire_network_app;
GRANT SELECT, INSERT ON public.instruction_outcomes TO wire_network_app;
GRANT SELECT, INSERT ON public.settlement_assignments TO wire_network_app;
GRANT SELECT, INSERT ON public.inbox_events TO wire_network_app;
GRANT SELECT, INSERT, UPDATE ON public.external_instructions TO wire_network_app;
GRANT SELECT, INSERT ON public.outbox_events TO wire_network_app;
GRANT UPDATE (published_at, attempt_count) ON public.outbox_events TO wire_network_app;
COMMIT;
