# Build tooling must not enter final runtime images.
FROM ghcr.io/vishchandran/resilience-sim/python-runtime@sha256:ba55845aeeb7b6bf7fc08c8263cbd5252faa003dfaf14a50aabc01097244327d AS dependency-builder

USER 0:0

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

COPY build-tooling/pip-26.2-py3-none-any.whl /build/pip-26.2-py3-none-any.whl

RUN echo "931c303696af6fa3417112103b1cad26890e5a07eccb5b99783700e33f2b8aad  /build/pip-26.2-py3-none-any.whl" \
    | sha256sum -c -

RUN python -m venv --without-pip /opt/service-venv

COPY requirements.txt /build/service-requirements.txt

RUN PYTHONPATH=/build/pip-26.2-py3-none-any.whl \
    /opt/service-venv/bin/python -m pip install \
        --no-cache-dir \
        --require-hashes \
        --only-binary=:all: \
        -r /build/service-requirements.txt \
    && PYTHONPATH=/build/pip-26.2-py3-none-any.whl \
        /opt/service-venv/bin/python -m pip check \
    && /opt/service-venv/bin/python -c "import importlib.util; assert importlib.util.find_spec('pip') is None"

FROM ghcr.io/vishchandran/resilience-sim/python-runtime@sha256:ba55845aeeb7b6bf7fc08c8263cbd5252faa003dfaf14a50aabc01097244327d AS service-base

USER 0:0

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/service-venv \
    PATH="/opt/service-venv/bin:${PATH}"

WORKDIR /app

COPY --from=dependency-builder /opt/service-venv /opt/service-venv

COPY application/ /app/application/

RUN /opt/service-venv/bin/python -c "import importlib.util; assert importlib.util.find_spec('pip') is None"

USER 10001:10001

EXPOSE 8080

FROM service-base AS gateway

CMD ["python", "-m", "application.secure_startup", "gateway"]

FROM service-base AS ledger

CMD ["python", "-m", "application.secure_startup", "ledger"]
