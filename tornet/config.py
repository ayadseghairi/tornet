"""User settings (config.json, 0600) and the running-instance state file."""

import json
import os
from dataclasses import asdict, dataclass, field, fields

from . import paths
from .errors import ConfigError

DEFAULT_SOCKS_PORT = 9350
DEFAULT_TIMEOUT = 180


@dataclass
class Settings:
    socks_port: int = DEFAULT_SOCKS_PORT
    bootstrap_timeout: int = DEFAULT_TIMEOUT
    tor_binary: str = None
    pt_binary: str = None

    def validate(self):
        if not (isinstance(self.socks_port, int) and 1024 <= self.socks_port <= 65535) \
                or self.socks_port == 9050:
            raise ConfigError("socks_port must be a number from 1024 to 65535, and not 9050.")
        if not (isinstance(self.bootstrap_timeout, int) and 10 <= self.bootstrap_timeout <= 3600):
            raise ConfigError("bootstrap_timeout must be a number of seconds from 10 to 3600.")
        for name in ("tor_binary", "pt_binary"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not os.path.isabs(value)):
                raise ConfigError(f"{name} must be an absolute path.")
        return self


def settings_path():
    return paths.config_dir() / "config.json"


def load_settings():
    path = settings_path()
    if not path.exists():
        return Settings()
    try:
        data = json.loads(paths.read_private_file(path, "configuration file"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{path} is not valid JSON (line {exc.lineno}).") from None
    if not isinstance(data, dict):
        raise ConfigError(f"{path} must contain a JSON object.")
    known = {f.name for f in fields(Settings)}
    unknown = sorted(set(data) - known)
    if unknown:
        raise ConfigError(f"Unknown setting(s) in {path}: {', '.join(unknown)}.")
    return Settings(**data).validate()


@dataclass
class InstanceState:
    """What other TorNet processes need to find the running instance.
    Never holds secrets: no passwords, no bridge lines, no addresses of
    remote proxies or bridges."""

    pid: int
    start_time: int
    data_dir: str
    control_socket: str
    socks_host: str
    socks_port: int
    tor_binary: str
    started_at: float
    transports: list = field(default_factory=list)
    proxy: str = None          # e.g. "socks5 on loopback", never the address of a remote proxy


def state_path():
    return paths.runtime_dir() / "instance.json"


def write_state(state):
    paths.write_private_file(state_path(), json.dumps(asdict(state), indent=1))


def read_state():
    path = state_path()
    if not path.exists():
        return None
    try:
        data = json.loads(paths.read_private_file(path, "instance state file"))
        return InstanceState(**data)
    except (json.JSONDecodeError, TypeError, ValueError):
        remove_state()
        return None


def remove_state():
    try:
        os.unlink(state_path())
    except FileNotFoundError:
        pass
