FROM haproxy@sha256:eafff59d618230cbbfac285637a1d4e8320b44f36d5fafde41926e86b2bb126e

USER 0:0

RUN apk add --no-cache --upgrade \
    busybox=1.38.0-r13 \
    busybox-binsh=1.38.0-r13 \
    ssl_client=1.38.0-r13


USER haproxy
