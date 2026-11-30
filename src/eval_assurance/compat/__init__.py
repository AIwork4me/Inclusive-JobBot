"""Portable authorization interfaces; mission-specific registry is excluded."""
from .authorization import RunnerAuthorization, authorize_runner

__all__ = ["RunnerAuthorization", "authorize_runner"]
