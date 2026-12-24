-- WBS-006.01: service-owned application grants
-- Service: wire
BEGIN;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM wire_app;
GRANT USAGE ON SCHEMA public TO wire_app;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, wire_app;
REVOKE ALL ON SCHEMA migration_control FROM PUBLIC, wire_app;
REVOKE ALL ON ALL TABLES IN SCHEMA migration_control FROM PUBLIC, wire_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
GRANT SELECT, INSERT ON public.payment_history TO wire_app;
GRANT SELECT, INSERT ON public.settlement_records TO wire_app;
GRANT SELECT, INSERT ON public.inbox_events TO wire_app;
GRANT SELECT, INSERT, UPDATE ON public.payments TO wire_app;
GRANT SELECT, INSERT, UPDATE ON public.submission_intents TO wire_app;
GRANT SELECT, INSERT ON public.outbox_events TO wire_app;
GRANT UPDATE (published_at, attempt_count) ON public.outbox_events TO wire_app;
COMMIT;
