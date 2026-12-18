from datetime import datetime, timedelta, timezone
from uuid import uuid4

from application.domain.authentication import (
    AuthenticationRejected,
    AuthenticationResult,
)
from application.domain.identity import (
    ACCESS_TOKEN_TTL_SECONDS,
    SESSION_TTL_SECONDS,
)
from application.infrastructure.tokens import (
    generate_refresh_token,
    refresh_token_digest,
)


class AuthenticationService:
    def __init__(self, database, passwords, tokens):
        self.database = database
        self.passwords = passwords
        self.tokens = tokens
        self._dummy_hash = passwords.hash(generate_refresh_token())

    @staticmethod
    def _audit(
        connection, domain, event, outcome,
        identity_id=None, session_id=None,
    ):
        connection.execute(
            """
            INSERT INTO authentication_audit (
                event_id, identity_id, session_id,
                identity_domain, event_type, outcome
            ) VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                uuid4(), identity_id, session_id,
                domain.value, event, outcome,
            ),
        )

    def _result(self, identity, domain, session_id,
                refresh_token, expires_at):
        remaining = int(
            (expires_at - datetime.now(timezone.utc))
            .total_seconds()
        )

        if remaining < ACCESS_TOKEN_TTL_SECONDS:
            raise AuthenticationRejected()

        access_token = self.tokens.issue_access_token(
            str(identity["identity_id"]),
            domain,
            identity["roles"],
            str(session_id),
        )

        return AuthenticationResult(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=ACCESS_TOKEN_TTL_SECONDS,
            refresh_expires_in=remaining,
        )

    def login(self, domain, username, password):
        result = None

        with self.database.connect() as connection:
            identity = connection.execute(
                """
                SELECT identity_id, password_hash, roles, enabled
                FROM identities
                WHERE identity_domain = %s AND username = %s
                FOR SHARE
                """,
                (domain.value, username),
            ).fetchone()

            encoded_hash = (
                identity["password_hash"]
                if identity else self._dummy_hash
            )

            valid = self.passwords.verify(
                encoded_hash, password
            )

            if not identity or not identity["enabled"] or not valid:
                self._audit(
                    connection, domain, "login", "rejected",
                    identity["identity_id"] if identity else None,
                )
            else:
                session_id = uuid4()
                expires_at = (
                    datetime.now(timezone.utc)
                    + timedelta(seconds=SESSION_TTL_SECONDS)
                )
                refresh_token = generate_refresh_token()

                connection.execute(
                    """
                    INSERT INTO sessions (
                        session_id, identity_id, expires_at
                    ) VALUES (%s, %s, %s)
                    """,
                    (
                        session_id, identity["identity_id"],
                        expires_at,
                    ),
                )

                connection.execute(
                    """
                    INSERT INTO refresh_credentials (
                        token_digest, session_id, expires_at
                    ) VALUES (%s, %s, %s)
                    """,
                    (
                        refresh_token_digest(refresh_token),
                        session_id, expires_at,
                    ),
                )

                result = self._result(
                    identity, domain, session_id,
                    refresh_token, expires_at,
                )

                self._audit(
                    connection, domain, "login", "success",
                    identity["identity_id"], session_id,
                )

        if result is None:
            raise AuthenticationRejected()

        return result

    @staticmethod
    def _lock_session(connection, digest, domain):
        return connection.execute(
            """
            SELECT
                s.session_id,
                s.identity_id,
                s.expires_at,
                s.revoked_at,
                i.roles,
                i.enabled
            FROM sessions s
            JOIN identities i
                ON i.identity_id = s.identity_id
            JOIN refresh_credentials r
                ON r.session_id = s.session_id
            WHERE r.token_digest = %s
                AND i.identity_domain = %s
            FOR UPDATE OF s
            FOR SHARE OF i
            """,
            (digest, domain.value),
        ).fetchone()

    @staticmethod
    def _revoke(connection, session_id):
        connection.execute(
            """
            UPDATE sessions
            SET revoked_at = COALESCE(revoked_at, NOW())
            WHERE session_id = %s
            """,
            (session_id,),
        )

    def refresh(self, domain, refresh_token):
        digest = refresh_token_digest(refresh_token)
        result = None

        with self.database.connect() as connection:
            session = self._lock_session(
                connection, digest, domain
            )

            if session is None:
                self._audit(
                    connection, domain, "refresh", "rejected"
                )
            else:
                session_id = session["session_id"]
                identity_id = session["identity_id"]

                credential = connection.execute(
                    """
                    SELECT consumed_at, expires_at
                    FROM refresh_credentials
                    WHERE token_digest = %s
                    """,
                    (digest,),
                ).fetchone()

                now = datetime.now(timezone.utc)

                if credential["consumed_at"] is not None:
                    self._revoke(connection, session_id)
                    self._audit(
                        connection, domain,
                        "refresh_replay", "rejected",
                        identity_id, session_id,
                    )

                elif (
                    session["revoked_at"] is not None
                    or not session["enabled"]
                    or credential["expires_at"] <= now
                    or session["expires_at"] <= (
                        now + timedelta(
                            seconds=ACCESS_TOKEN_TTL_SECONDS + 1
                        )
                    )
                ):
                    self._audit(
                        connection, domain,
                        "refresh", "rejected",
                        identity_id, session_id,
                    )

                else:
                    replacement = generate_refresh_token()

                    connection.execute(
                        """
                        UPDATE refresh_credentials
                        SET consumed_at = NOW()
                        WHERE token_digest = %s
                        """,
                        (digest,),
                    )

                    connection.execute(
                        """
                        INSERT INTO refresh_credentials (
                            token_digest,
                            session_id,
                            expires_at
                        ) VALUES (%s, %s, %s)
                        """,
                        (
                            refresh_token_digest(replacement),
                            session_id,
                            session["expires_at"],
                        ),
                    )

                    result = self._result(
                        session, domain, session_id,
                        replacement, session["expires_at"],
                    )

                    self._audit(
                        connection, domain,
                        "refresh", "success",
                        identity_id, session_id,
                    )

        if result is None:
            raise AuthenticationRejected()

        return result

    def logout(self, domain, refresh_token):
        digest = refresh_token_digest(refresh_token)
        revoked = False

        with self.database.connect() as connection:
            session = self._lock_session(
                connection, digest, domain
            )

            if session is None:
                self._audit(
                    connection, domain, "logout", "rejected"
                )
            else:
                self._revoke(
                    connection, session["session_id"]
                )

                self._audit(
                    connection, domain, "logout", "success",
                    session["identity_id"],
                    session["session_id"],
                )
                revoked = True

        if not revoked:
            raise AuthenticationRejected()
