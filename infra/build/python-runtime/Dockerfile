FROM python:3.12-alpine@sha256:bc21b0346f531d55bcf3759f1f03df668fa0f0ba6bb1f5fa50f395f9dd680ea7

ARG ALPINE_UPDATES=
RUN apk upgrade --no-cache

ENV PYTHONDONTWRITEBYTECODE=1     PYTHONUNBUFFERED=1

RUN python -m pip uninstall -y setuptools pip

WORKDIR /app

USER 10001:10001

EXPOSE 8080
