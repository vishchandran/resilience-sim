"""Uvicorn application factory entry point."""

from .runtime import create_runtime_app


def create_app():
    return create_runtime_app()
