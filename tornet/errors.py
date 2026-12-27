"""Typed errors. Each carries the exit code the CLI uses for it."""


class TorNetError(Exception):
    """Base class. The message is shown to the user, so it must never
    contain secrets (bridge lines, passwords, cookies, real IP addresses)."""

    exit_code = 1


class UnsupportedPlatformError(TorNetError):
    exit_code = 2


class ConfigError(TorNetError):
    """Invalid user input or configuration."""

    exit_code = 2


class PermissionProblem(TorNetError):
    """A file, directory or socket has unsafe permissions or is not readable."""

    exit_code = 3


class TorNotFound(TorNetError):
    exit_code = 4


class PortInUse(TorNetError):
    exit_code = 5


class AlreadyRunning(TorNetError):
    exit_code = 6


class NotRunning(TorNetError):
    exit_code = 7


class ControlError(TorNetError):
    """Tor's control socket could not be reached or refused a command."""

    exit_code = 8


class NotConnected(TorNetError):
    """Tor started but did not finish bootstrapping (fail closed)."""

    exit_code = 9


class TransportUnavailable(TorNetError):
    """A needed pluggable transport is missing."""

    exit_code = 10


class Unsupported(TorNetError):
    """A combination TorNet refuses because it was not tested to work."""

    exit_code = 11


EXIT_CODES = {
    0: "success (for status: CONNECTED)",
    1: "other error",
    2: "invalid input, configuration or platform",
    3: "unsafe permissions or permission denied",
    4: "tor (or another required program) not found",
    5: "the SOCKS port is already in use",
    6: "a TorNet instance is already running",
    7: "no TorNet instance is running",
    8: "Tor's control interface failed",
    9: "not connected: Tor did not finish bootstrapping",
    10: "a needed pluggable transport is not available",
    11: "refused: combination not supported",
    12: "could not get an answer through Tor (legacy --ip)",
}
