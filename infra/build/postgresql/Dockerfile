FROM postgres:17-alpine@sha256:84962f84a57fd2e6333de040999ad81cb6497e10bbf428579955fec06c5db325

ARG ALPINE_UPDATES=

RUN apk upgrade --no-cache \
    && apk add --no-cache gosu \
    && rm /usr/local/bin/gosu \
    && test "$(command -v gosu)" = "/usr/bin/gosu" \
    && apk info --who-owns /usr/bin/gosu \
    && gosu postgres id

ENV POSTGRES_INITDB_ARGS="--auth-local=scram-sha-256 --auth-host=scram-sha-256" \
    POSTGRES_HOST_AUTH_METHOD="scram-sha-256"
