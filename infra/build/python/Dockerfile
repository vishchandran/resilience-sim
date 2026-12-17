FROM python:3.12-alpine@sha256:bc21b0346f531d55bcf3759f1f03df668fa0f0ba6bb1f5fa50f395f9dd680ea7

ARG ALPINE_UPDATES=
RUN apk upgrade --no-cache

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY --from=bootstrap bootstrap.lock /tmp/bootstrap.lock
COPY requirements.lock .

RUN python -m pip --isolated install --no-cache-dir --index-url https://pypi.org/simple \
    --require-hashes \
    --only-binary=:all: \
    -r /tmp/bootstrap.lock \
    && python -m pip --isolated install --no-cache-dir --index-url https://pypi.org/simple \
    --require-hashes \
    --only-binary=:all: \
    -r requirements.lock \
    && python -m pip uninstall -y setuptools \
    && python -m pip check \
    && python -m pip uninstall -y pip \
    && rm /tmp/bootstrap.lock

RUN addgroup -S -g 10001 appgroup \
    && adduser -S -D -H -u 10001 \
       -G appgroup appuser

COPY application/ ./application/

USER 10001:10001

EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=3s \
    --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health/live', timeout=2).close()"]

CMD ["python", "-m", "uvicorn", "application.main:app", "--host", "0.0.0.0", "--port", "8080"]
