ALTER TABLE risk_profiles
    ADD COLUMN source_version BIGINT
    CHECK (source_version > 0);
