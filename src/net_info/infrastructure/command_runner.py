"""Run external OS commands with a timeout and safe decoding."""

from __future__ import annotations

import subprocess
from typing import Protocol, Sequence


class CommandError(RuntimeError):
    """An external command could not be executed or returned non-zero."""


class CommandRunner(Protocol):
    """Runs a command and returns its standard output."""

    def run(self, args: Sequence[str], timeout: float = 5.0) -> str:
        """Execute ``args`` and return stdout."""
        ...


class SubprocessRunner:
    """Default command runner backed by ``subprocess.run``."""

    def run(self, args: Sequence[str], timeout: float = 5.0) -> str:
        try:
            completed = subprocess.run(
                list(args),
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise CommandError(str(exc)) from exc
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or "").strip()
            message = f"{args[0]} exited with status {completed.returncode}"
            if detail:
                message = f"{message}: {detail}"
            raise CommandError(message)
        return completed.stdout
