-- WBS-006.03: atomic reservation and release.
-- Owner-only execution pending service authorization.

CREATE FUNCTION public.reserve_funds(
    p_reservation_id UUID,
    p_operation_id UUID,
    p_transaction_id UUID,
    p_product TEXT,
    p_account_id UUID,
    p_currency TEXT,
    p_amount NUMERIC
)
RETURNS TEXT
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog, pg_temp
SET lock_timeout = '500ms'
AS $function$
DECLARE
    v_account public.accounts%ROWTYPE;
    v_balance public.account_balances%ROWTYPE;
    v_existing public.reservations%ROWTYPE;
BEGIN
    IF p_reservation_id IS NULL
       OR p_operation_id IS NULL
       OR p_transaction_id IS NULL
       OR p_account_id IS NULL
       OR p_product IS NULL
       OR p_product NOT IN ('GMT', 'WIRE')
       OR p_currency IS NULL
       OR p_currency !~ '^[A-Z]{3}$'
       OR p_amount IS NULL
       OR p_amount::TEXT IN ('NaN', 'Infinity', '-Infinity')
       OR p_amount <= 0
       OR p_amount >= 10000000000000000
       OR p_amount <> round(p_amount, 4)
    THEN
        RAISE EXCEPTION 'Invalid reservation input'
            USING ERRCODE = '22023';
    END IF;

    PERFORM pg_advisory_xact_lock(
        hashtextextended(p_operation_id::TEXT, 600603)
    );

    SELECT *
    INTO v_account
    FROM public.accounts
    WHERE account_id = p_account_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Account not found';
    END IF;

    SELECT *
    INTO v_balance
    FROM public.account_balances
    WHERE account_id = p_account_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Account balance not found';
    END IF;

    SELECT *
    INTO v_existing
    FROM public.reservations
    WHERE operation_id = p_operation_id;

    IF FOUND THEN
        IF v_existing.reservation_id
               IS DISTINCT FROM p_reservation_id
           OR v_existing.transaction_id
               IS DISTINCT FROM p_transaction_id
           OR v_existing.product
               IS DISTINCT FROM p_product
           OR v_existing.account_id
               IS DISTINCT FROM p_account_id
           OR v_existing.currency
               IS DISTINCT FROM p_currency
           OR v_existing.amount
               IS DISTINCT FROM p_amount
        THEN
            RAISE EXCEPTION 'Reservation operation conflict';
        END IF;

        RETURN v_existing.status;
    END IF;

    IF v_account.account_type <> 'CUSTOMER'
       OR v_account.status <> 'ACTIVE'
       OR v_account.currency <> p_currency
       OR v_balance.currency <> p_currency
    THEN
        RAISE EXCEPTION 'Account ineligible for reservation';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM public.reservations
        WHERE reservation_id = p_reservation_id
           OR (
               product = p_product
               AND transaction_id = p_transaction_id
           )
    ) THEN
        RAISE EXCEPTION 'Reservation identity conflict';
    END IF;

    IF v_balance.posted_balance
       - v_balance.reserved_balance < p_amount
    THEN
        RAISE EXCEPTION 'Insufficient available funds';
    END IF;

    INSERT INTO public.reservations (
        reservation_id,
        operation_id,
        transaction_id,
        product,
        account_id,
        currency,
        amount,
        status
    )
    VALUES (
        p_reservation_id,
        p_operation_id,
        p_transaction_id,
        p_product,
        p_account_id,
        p_currency,
        p_amount,
        'ACTIVE'
    );

    UPDATE public.account_balances
    SET reserved_balance = reserved_balance + p_amount,
        version = version + 1,
        updated_at = clock_timestamp()
    WHERE account_id = p_account_id;

    RETURN 'ACTIVE';
END;
$function$;


CREATE FUNCTION public.release_reservation(
    p_reservation_id UUID,
    p_transaction_id UUID,
    p_product TEXT,
    p_account_id UUID
)
RETURNS TEXT
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog, pg_temp
SET lock_timeout = '500ms'
AS $function$
DECLARE
    v_balance public.account_balances%ROWTYPE;
    v_reservation public.reservations%ROWTYPE;
BEGIN
    IF p_reservation_id IS NULL
       OR p_transaction_id IS NULL
       OR p_account_id IS NULL
       OR p_product IS NULL
       OR p_product NOT IN ('GMT', 'WIRE')
    THEN
        RAISE EXCEPTION 'Invalid release input'
            USING ERRCODE = '22023';
    END IF;

    PERFORM 1
    FROM public.accounts
    WHERE account_id = p_account_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Account not found';
    END IF;

    SELECT *
    INTO v_balance
    FROM public.account_balances
    WHERE account_id = p_account_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Account balance not found';
    END IF;

    SELECT *
    INTO v_reservation
    FROM public.reservations
    WHERE reservation_id = p_reservation_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Reservation not found';
    END IF;

    IF v_reservation.transaction_id
           IS DISTINCT FROM p_transaction_id
       OR v_reservation.product
           IS DISTINCT FROM p_product
       OR v_reservation.account_id
           IS DISTINCT FROM p_account_id
       OR v_reservation.currency
           IS DISTINCT FROM v_balance.currency
    THEN
        RAISE EXCEPTION 'Release identity conflict';
    END IF;

    IF v_reservation.status = 'RELEASED' THEN
        RETURN 'RELEASED';
    END IF;

    IF v_reservation.status <> 'ACTIVE' THEN
        RAISE EXCEPTION 'Reservation cannot be released';
    END IF;

    IF v_balance.reserved_balance < v_reservation.amount
    THEN
        RAISE EXCEPTION 'Reserved balance integrity violation';
    END IF;

    UPDATE public.reservations
    SET status = 'RELEASED',
        resolved_at = clock_timestamp()
    WHERE reservation_id = p_reservation_id;

    UPDATE public.account_balances
    SET reserved_balance =
            reserved_balance - v_reservation.amount,
        version = version + 1,
        updated_at = clock_timestamp()
    WHERE account_id = p_account_id;

    RETURN 'RELEASED';
END;
$function$;


REVOKE ALL ON FUNCTION public.reserve_funds(
    UUID, UUID, UUID, TEXT, UUID, TEXT, NUMERIC
) FROM PUBLIC, ledger_app;

REVOKE ALL ON FUNCTION public.release_reservation(
    UUID, UUID, TEXT, UUID
) FROM PUBLIC, ledger_app;
