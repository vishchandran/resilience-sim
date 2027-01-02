-- WBS-006.01: service-owned application grants
-- Service: fx-pricing
BEGIN;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM fx_pricing_app;
GRANT USAGE ON SCHEMA public TO fx_pricing_app;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, fx_pricing_app;
REVOKE ALL ON SCHEMA migration_control FROM PUBLIC, fx_pricing_app;
REVOKE ALL ON ALL TABLES IN SCHEMA migration_control FROM PUBLIC, fx_pricing_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
GRANT SELECT ON public.exchange_rates TO fx_pricing_app;
GRANT SELECT ON public.pricing_rules TO fx_pricing_app;
GRANT SELECT, INSERT ON public.quotes TO fx_pricing_app;
GRANT SELECT, INSERT ON public.inbox_events TO fx_pricing_app;
GRANT SELECT, INSERT ON public.outbox_events TO fx_pricing_app;
GRANT UPDATE (published_at, attempt_count) ON public.outbox_events TO fx_pricing_app;
GRANT SELECT, INSERT ON public.quote_confirmations TO fx_pricing_app;
COMMIT;
