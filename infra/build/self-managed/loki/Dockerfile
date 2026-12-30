FROM grafana/loki@sha256:4c86f2ad5003304c8da84d29da2279b04eb999d716f8089c88e4fa4a44b0781e AS runtime-files

FROM gcr.io/distroless/static@sha256:1bc76f0b74a48a40fc9856f2d412d6dded9c796c5bd36d7a3f4381f24b5f6bd3

COPY --chown=0:0 --chmod=0755 loki /usr/bin/loki
COPY --from=runtime-files --chown=10001:10001 /etc/loki /etc/loki
COPY --from=runtime-files --chown=10001:10001 /loki /loki
COPY --from=runtime-files /etc/passwd /etc/passwd
COPY --from=runtime-files /etc/group /etc/group

ENV PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
ENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

USER 10001
WORKDIR /
EXPOSE 3100

LABEL org.opencontainers.image.title="Loki"
LABEL org.opencontainers.image.version="3.7.11-sec004.1"
LABEL org.opencontainers.image.source="https://github.com/grafana/loki"
LABEL org.opencontainers.image.revision="56f8c86a518e652c21f4d13db10e193b729115d8"
LABEL io.resilience-sim.remediation="SEC-004"

ENTRYPOINT ["/usr/bin/loki"]
CMD ["-config.file=/etc/loki/local-config.yaml"]
