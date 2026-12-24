-- WBS-006.04: atomic financial debit commitment.
-- Same-currency principal accounting.
-- Owner-only execution pending service authorization.

CREATE UNIQUE INDEX uq_ledger_debit_commitment
    ON public.journals(product, transaction_id)
    WHERE posting_type = 'DEBIT_COMMITMENT';

CREATE FUNCTION public.commit_reserved_funds(
    p_operation_id UUID,
    p_journal_id UUID,
    p_event_id UUID,
    p_reservation_id UUID,
    p_transaction_id UUID,
    p_product TEXT,
    p_customer_account UUID,
    p_clearing_account UUID,
    p_currency TEXT
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog, pg_temp
SET lock_timeout = '500ms'
AS $function$
DECLARE
    v_existing public.journals%ROWTYPE;
    v_customer public.accounts%ROWTYPE;
    v_clearing public.accounts%ROWTYPE;
    v_customer_balance public.account_balances%ROWTYPE;
    v_clearing_balance public.account_balances%ROWTYPE;
    v_reservation public.reservations%ROWTYPE;
    v_payload JSONB;
    v_count INTEGER;
    v_available NUMERIC;
    v_amount NUMERIC;
BEGIN
    IF p_operation_id IS NULL
       OR p_journal_id IS NULL
       OR p_event_id IS NULL
       OR p_reservation_id IS NULL
       OR p_transaction_id IS NULL
       OR p_customer_account IS NULL
       OR p_clearing_account IS NULL
       OR p_customer_account = p_clearing_account
       OR p_product IS NULL
       OR p_product NOT IN ('GMT', 'WIRE')
       OR p_currency IS NULL
       OR p_currency !~ '^[A-Z]{3}$'
    THEN
        RAISE EXCEPTION 'Invalid commitment input'
            USING ERRCODE = '22023';
    END IF;

    -- Share the journal operation lock namespace with V002.
    PERFORM pg_advisory_xact_lock(
        hashtextextended(p_operation_id::TEXT, 600602)
    );

    -- Lock accounts before balances and reservations.
    PERFORM account_id
    FROM public.accounts
    WHERE account_id IN (
        p_customer_account, p_clearing_account
    )
    ORDER BY account_id
    FOR UPDATE;

    GET DIAGNOSTICS v_count = ROW_COUNT;

    IF v_count <> 2 THEN
        RAISE EXCEPTION 'Commitment account not found';
    END IF;

    SELECT *
    INTO STRICT v_customer
    FROM public.accounts
    WHERE account_id = p_customer_account;

    SELECT *
    INTO STRICT v_clearing
    FROM public.accounts
    WHERE account_id = p_clearing_account;

    PERFORM account_id
    FROM public.account_balances
    WHERE account_id IN (
        p_customer_account, p_clearing_account
    )
    ORDER BY account_id
    FOR UPDATE;

    GET DIAGNOSTICS v_count = ROW_COUNT;

    IF v_count <> 2 THEN
        RAISE EXCEPTION 'Commitment balance not found';
    END IF;

    SELECT *
    INTO STRICT v_customer_balance
    FROM public.account_balances
    WHERE account_id = p_customer_account;

    SELECT *
    INTO STRICT v_clearing_balance
    FROM public.account_balances
    WHERE account_id = p_clearing_account;

    SELECT *
    INTO v_reservation
    FROM public.reservations
    WHERE reservation_id = p_reservation_id
      AND account_id = p_customer_account
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Commitment reservation not found';
    END IF;

    IF v_reservation.transaction_id
           IS DISTINCT FROM p_transaction_id
       OR v_reservation.product
           IS DISTINCT FROM p_product
       OR v_reservation.currency
           IS DISTINCT FROM p_currency
    THEN
        RAISE EXCEPTION 'Commitment reservation identity conflict';
    END IF;

    v_amount := v_reservation.amount;

    IF v_amount::TEXT IN ('NaN', 'Infinity', '-Infinity')
       OR v_amount <= 0
       OR v_amount >= 10000000000000000
       OR v_amount <> round(v_amount, 4)
    THEN
        RAISE EXCEPTION 'Invalid commitment amount';
    END IF;

    -- Financial event contract, version 1.
    -- Amount is represented as an exact decimal string.
    v_payload := jsonb_build_object(
        'schema_version', 1,
        'operation_id', p_operation_id,
        'journal_id', p_journal_id,
        'reservation_id', p_reservation_id,
        'transaction_id', p_transaction_id,
        'product', p_product,
        'customer_account_id', p_customer_account,
        'clearing_account_id', p_clearing_account,
        'currency', p_currency,
        'amount', v_amount::TEXT
    );

    SELECT *
    INTO v_existing
    FROM public.journals
    WHERE operation_id = p_operation_id;

    -- A successful retry returns the original journal.
    -- Publication metadata is intentionally excluded from replay
    -- comparison because the publisher may have updated it.
    IF FOUND THEN
        IF v_existing.journal_id
               IS DISTINCT FROM p_journal_id
           OR v_existing.transaction_id
               IS DISTINCT FROM p_transaction_id
           OR v_existing.product
               IS DISTINCT FROM p_product
           OR v_existing.posting_type <> 'DEBIT_COMMITMENT'
           OR v_reservation.status <> 'CONSUMED'
        THEN
            RAISE EXCEPTION 'Conflicting commitment operation';
        END IF;

        SELECT count(*)
        INTO v_count
        FROM public.journal_lines
        WHERE journal_id = p_journal_id;

        IF v_count <> 2
           OR NOT EXISTS (
               SELECT 1
               FROM public.journal_lines
               WHERE journal_id = p_journal_id
                 AND line_number = 1
                 AND account_id = p_customer_account
                 AND direction = 'DEBIT'
                 AND currency = p_currency
                 AND amount = v_amount
           )
           OR NOT EXISTS (
               SELECT 1
               FROM public.journal_lines
               WHERE journal_id = p_journal_id
                 AND line_number = 2
                 AND account_id = p_clearing_account
                 AND direction = 'CREDIT'
                 AND currency = p_currency
                 AND amount = v_amount
           )
           OR NOT EXISTS (
               SELECT 1
               FROM public.outbox_events
               WHERE event_id = p_event_id
                 AND aggregate_id = p_transaction_id
                 AND event_type = 'ledger.debit_committed.v1'
                 AND payload = v_payload
           )
        THEN
            RAISE EXCEPTION 'Conflicting commitment evidence';
        END IF;

        RETURN v_existing.journal_id;
    END IF;

    IF v_reservation.status <> 'ACTIVE' THEN
        RAISE EXCEPTION 'Reservation cannot be committed';
    END IF;

    IF v_customer.account_type <> 'CUSTOMER'
       OR v_customer.product IS NOT NULL
       OR v_customer.status <> 'ACTIVE'
       OR v_clearing.account_type <> 'CLEARING'
       OR v_clearing.product IS DISTINCT FROM p_product
       OR v_clearing.status <> 'ACTIVE'
       OR v_customer.currency <> p_currency
       OR v_clearing.currency <> p_currency
       OR v_customer_balance.currency <> p_currency
       OR v_clearing_balance.currency <> p_currency
    THEN
        RAISE EXCEPTION 'Invalid commitment accounts';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM public.journals
        WHERE journal_id = p_journal_id
           OR (
               product = p_product
               AND transaction_id = p_transaction_id
               AND posting_type = 'DEBIT_COMMITMENT'
           )
    ) OR EXISTS (
        SELECT 1
        FROM public.outbox_events
        WHERE event_id = p_event_id
    ) THEN
        RAISE EXCEPTION 'Commitment identity conflict';
    END IF;

    IF v_customer_balance.posted_balance::TEXT
           IN ('NaN', 'Infinity', '-Infinity')
       OR v_customer_balance.reserved_balance::TEXT
           IN ('NaN', 'Infinity', '-Infinity')
       OR v_clearing_balance.posted_balance::TEXT
           IN ('NaN', 'Infinity', '-Infinity')
       OR v_customer_balance.reserved_balance < v_amount
       OR v_customer_balance.posted_balance
           < v_customer_balance.reserved_balance
       OR v_clearing_balance.reserved_balance <> 0
    THEN
        RAISE EXCEPTION 'Commitment balance integrity violation';
    END IF;

    v_available := v_customer_balance.posted_balance
                   - v_customer_balance.reserved_balance;

    -- Ensure the authoritative held amount agrees with reservations.
    IF v_customer_balance.reserved_balance <> (
        SELECT COALESCE(sum(amount), 0)
        FROM public.reservations
        WHERE account_id = p_customer_account
          AND status = 'ACTIVE'
    ) THEN
        RAISE EXCEPTION 'Active reservation reconciliation failure';
    END IF;

    INSERT INTO public.journals (
        journal_id, operation_id, transaction_id,
        product, posting_type
    )
    VALUES (
        p_journal_id, p_operation_id, p_transaction_id,
        p_product, 'DEBIT_COMMITMENT'
    );

    INSERT INTO public.journal_lines (
        journal_id, line_number, account_id,
        currency, direction, amount
    )
    VALUES
        (
            p_journal_id, 1, p_customer_account,
            p_currency, 'DEBIT', v_amount
        ),
        (
            p_journal_id, 2, p_clearing_account,
            p_currency, 'CREDIT', v_amount
        );

    UPDATE public.account_balances
    SET posted_balance = posted_balance - v_amount,
        reserved_balance = reserved_balance - v_amount,
        version = version + 1,
        updated_at = clock_timestamp()
    WHERE account_id = p_customer_account;

    GET DIAGNOSTICS v_count = ROW_COUNT;

    IF v_count <> 1 THEN
        RAISE EXCEPTION 'Incomplete customer debit';
    END IF;

    UPDATE public.account_balances
    SET posted_balance = posted_balance + v_amount,
        version = version + 1,
        updated_at = clock_timestamp()
    WHERE account_id = p_clearing_account;

    GET DIAGNOSTICS v_count = ROW_COUNT;

    IF v_count <> 1 THEN
        RAISE EXCEPTION 'Incomplete clearing credit';
    END IF;

    UPDATE public.reservations
    SET status = 'CONSUMED',
        resolved_at = clock_timestamp()
    WHERE reservation_id = p_reservation_id
      AND status = 'ACTIVE';

    GET DIAGNOSTICS v_count = ROW_COUNT;

    IF v_count <> 1 THEN
        RAISE EXCEPTION 'Incomplete reservation consumption';
    END IF;

    INSERT INTO public.outbox_events (
        event_id, aggregate_id, event_type, payload
    )
    VALUES (
        p_event_id, p_transaction_id,
        'ledger.debit_committed.v1', v_payload
    );

    -- Validate the financial result before allowing commit.
    IF NOT EXISTS (
        SELECT 1
        FROM public.account_balances
        WHERE account_id = p_customer_account
          AND posted_balance =
              v_customer_balance.posted_balance - v_amount
          AND reserved_balance =
              v_customer_balance.reserved_balance - v_amount
          AND posted_balance - reserved_balance = v_available
          AND posted_balance - reserved_balance >= 0
          AND version = v_customer_balance.version + 1
    ) OR NOT EXISTS (
        SELECT 1
        FROM public.account_balances
        WHERE account_id = p_clearing_account
          AND posted_balance =
              v_clearing_balance.posted_balance + v_amount
          AND reserved_balance =
              v_clearing_balance.reserved_balance
          AND version = v_clearing_balance.version + 1
    ) THEN
        RAISE EXCEPTION 'Commitment financial invariant failure';
    END IF;

    SELECT count(*)
    INTO v_count
    FROM public.journal_lines
    WHERE journal_id = p_journal_id;

    IF v_count <> 2 OR EXISTS (
        SELECT currency
        FROM public.journal_lines
        WHERE journal_id = p_journal_id
        GROUP BY currency
        HAVING sum(
            CASE direction
                WHEN 'DEBIT' THEN amount
                ELSE -amount
            END
        ) <> 0
    ) THEN
        RAISE EXCEPTION 'Unbalanced commitment journal';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM public.reservations
        WHERE reservation_id = p_reservation_id
          AND status = 'CONSUMED'
          AND resolved_at IS NOT NULL
    ) OR NOT EXISTS (
        SELECT 1
        FROM public.outbox_events
        WHERE event_id = p_event_id
          AND aggregate_id = p_transaction_id
          AND event_type = 'ledger.debit_committed.v1'
          AND payload = v_payload
          AND published_at IS NULL
          AND attempt_count = 0
    ) THEN
        RAISE EXCEPTION 'Incomplete commitment evidence';
    END IF;

    IF (
        SELECT reserved_balance
        FROM public.account_balances
        WHERE account_id = p_customer_account
    ) <> (
        SELECT COALESCE(sum(amount), 0)
        FROM public.reservations
        WHERE account_id = p_customer_account
          AND status = 'ACTIVE'
    ) THEN
        RAISE EXCEPTION 'Post-commit reservation reconciliation failure';
    END IF;

    RETURN p_journal_id;
END;
$function$;

REVOKE ALL ON FUNCTION public.commit_reserved_funds(
    UUID, UUID, UUID, UUID, UUID, TEXT, UUID, UUID, TEXT
) FROM PUBLIC, ledger_app;
