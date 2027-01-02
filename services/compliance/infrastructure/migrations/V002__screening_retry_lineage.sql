ALTER TABLE public.screening_decisions
    ADD COLUMN previous_decision_id UUID
        REFERENCES public.screening_decisions(decision_id),
    ADD COLUMN attempt_number INTEGER NOT NULL DEFAULT 1,
    ADD CONSTRAINT screening_attempt_limit
        CHECK (attempt_number BETWEEN 1 AND 3),
    ADD CONSTRAINT screening_attempt_lineage
        CHECK (
            (attempt_number = 1 AND previous_decision_id IS NULL)
            OR
            (attempt_number > 1 AND previous_decision_id IS NOT NULL)
        ),
    ADD CONSTRAINT screening_transaction_attempt_unique
        UNIQUE (product, transaction_id, attempt_number),
    ADD CONSTRAINT screening_retry_parent_unique
        UNIQUE (previous_decision_id);
