import os
from pathlib import Path
from uuid import uuid4

import psycopg

from application.infrastructure.passwords import PasswordSecurity


passwords = PasswordSecurity()

database_password = Path(
    os.environ["CIAM_ADMIN_PASSWORD_FILE"]
).read_text().strip()

validation_password = Path(
    os.environ["CIAM_VALIDATION_PASSWORD_FILE"]
).read_text().strip()

accounts = [
    ("customer", "customer01", ["customer"], True),
    ("workforce", "employee01", ["operator"], True),
    ("customer", "disabled01", ["customer"], False),
]

with psycopg.connect(
    host=os.environ["CIAM_DB_HOST"],
    dbname="ciam",
    user=os.environ["CIAM_ADMIN_USER"],
    password=database_password,
    connect_timeout=5,
) as connection:

    for domain, username, roles, enabled in accounts:
        connection.execute(
            """
            INSERT INTO identities (
                identity_id,
                identity_domain,
                username,
                password_hash,
                roles,
                enabled
            ) VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                uuid4(),
                domain,
                username,
                passwords.hash(validation_password),
                roles,
                enabled,
            ),
        )

print("PASS: Three synthetic validation identities created")
