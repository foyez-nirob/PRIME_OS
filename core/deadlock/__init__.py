"""Deadlock Avoidance — Banker's Algorithm core module for PRIME OS."""

from core.deadlock.models import (
    ResourceConfig,
    BankersState,
    SafetyResult,
    SafetyStep,
    RequestResult,
    ReleaseResult,
)
from core.deadlock.resource_manager import ResourceManager
from core.deadlock.bankers_algorithm import BankersAlgorithm

__all__ = [
    "ResourceConfig",
    "BankersState",
    "SafetyResult",
    "SafetyStep",
    "RequestResult",
    "ReleaseResult",
    "ResourceManager",
    "BankersAlgorithm",
]
