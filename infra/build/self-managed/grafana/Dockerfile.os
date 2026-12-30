FROM docker.io/grafana/grafana@sha256:5733544633c2af3000acf7cb689848aaa9a87f8562d15e3f27b3f0f1341263a7
USER 0
RUN --mount=type=bind,source=apks,target=/patches,readonly     apk add --no-network /patches/*.apk
USER 472
