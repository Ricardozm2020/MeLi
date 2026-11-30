"""Delegating tasks to other agents (Claude Code, Codex...) through the context broker."""

from meli.delegation.agents import DelegationResult, ExternalAgent, delegate

__all__ = ["DelegationResult", "ExternalAgent", "delegate"]
