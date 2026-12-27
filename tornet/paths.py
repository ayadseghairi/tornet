"""Per-user paths and private file handling (0700 directories, 0600 files)."""

import os
import stat
from pathlib import Path

from .errors import ConfigError, PermissionProblem

APP = "tornet"
# sockaddr_un.sun_path is 108 bytes on Linux, including the final NUL.
MAX_UNIX_SOCKET_PATH = 107


def _xdg(var, fallback):
    value = os.environ.get(var)
    if value and os.path.isabs(value):
        return Path(value)
    return Path.home() / fallback


def config_dir():
    return _xdg("XDG_CONFIG_HOME", ".config") / APP


def data_dir():
    return _xdg("XDG_DATA_HOME", ".local/share") / APP


def runtime_dir():
    """$XDG_RUNTIME_DIR/tornet if usable (a tmpfs cleared at logout/reboot,
    so instance state cannot outlive the processes), else the data dir."""
    base = os.environ.get("XDG_RUNTIME_DIR")
    if base and os.path.isabs(base):
        try:
            st = os.stat(base)
        except OSError:
            st = None
        if st and stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid() \
                and stat.S_IMODE(st.st_mode) & 0o077 == 0:
            return Path(base) / APP
    return data_dir() / "run"


def ensure_private_dir(path):
    """Create path (mode 0700) if needed and check it is a real directory
    owned by this user. Tightens the mode of a directory we own."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        pass
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        raise PermissionProblem(f"{path} must be a directory, not a link or file.")
    if st.st_uid != os.getuid():
        raise PermissionProblem(f"{path} is owned by another user; refusing to use it.")
    if stat.S_IMODE(st.st_mode) != 0o700:
        os.chmod(path, 0o700)
    return path


def write_private_file(path, data):
    """Atomically write bytes or str to path with mode 0600. Never follows
    a symlink at the destination."""
    path = Path(path)
    ensure_private_dir(path.parent)
    if isinstance(data, str):
        data = data.encode()
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def read_private_file(path, what="file"):
    """Read a file that must be a regular file owned by this user and not
    readable or writable by group or others (0600 or 0400)."""
    path = Path(path)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
        raise ConfigError(f"The {what} {path} does not exist.") from None
    except OSError as exc:
        if exc.errno == 40:  # ELOOP: final component is a symlink
            raise PermissionProblem(f"The {what} {path} is a symbolic link; give the real file.") from None
        raise PermissionProblem(f"Cannot read the {what} {path}: {exc.strerror}.") from None
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode):
            raise PermissionProblem(f"The {what} {path} is not a regular file.")
        if st.st_uid != os.getuid():
            raise PermissionProblem(f"The {what} {path} is owned by another user.")
        if stat.S_IMODE(st.st_mode) & 0o077:
            raise PermissionProblem(
                f"The {what} {path} can be read or changed by other users "
                f"(mode {stat.S_IMODE(st.st_mode):04o}). Run: chmod 600 {path}")
        return f.read()


def check_socket_path(path):
    if len(os.fsencode(str(path))) > MAX_UNIX_SOCKET_PATH:
        raise ConfigError(
            f"The control socket path {path} is too long for a Unix socket. "
            "Set XDG_RUNTIME_DIR, or use a shorter home directory path.")
    return path
