"""Every path code-atlas reads from, or writes into, the indexed repo resolves inside it (342).

The indexed repo is untrusted content and git stores symlinks, so a committed link can aim a read
(an indexed body, a quoted README) or a write (the onboarding tree) anywhere on the host. This is
the one containment rule; each read or write site asks it rather than carrying its own check.

Every file the index keeps is opened here (420): the file itself never through a link, its
directory a real one inside the given root, created private to the user. ``generate_onboarding``'s
cache is written the same way (430); its page tree is guarded by ``require_writable``.
Reads that cross the trust line go through :func:`open_inside` (430).
"""

import contextlib
import errno
import os
import secrets
import sys
from pathlib import Path
from typing import BinaryIO

from code_atlas.limits import MAX_FILE_BYTES_CEILING

PRIVATE_DIR = 0o700
PRIVATE_FILE = 0o600
# Windows has neither flag; there a link is refused by a check before the open instead.
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_PLATFORM_FLAGS = getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_BINARY", 0)
# No read through the trust line returns more than this; a source file has its own, lower cap.
MAX_READ_BYTES = MAX_FILE_BYTES_CEILING


class UnsafeWrite(OSError):
    """A write that would follow a link or leave its root. An ``OSError``, so best-effort stays."""


class UnsafeRead(OSError):
    """A read that follows a link, leaves its root, or opens a file other than the one checked."""


def resolves_inside(root: Path, path: Path) -> bool:
    """Whether ``path``, symlinks followed, is ``root`` or under it. A loop or error is outside."""
    return _resolved_inside(root, path) is not None


def _resolved_inside(root: Path, path: Path) -> Path | None:
    """What ``path`` resolves to when that is inside ``root``: each resolve is slow on Windows."""
    try:
        target = path.resolve()
        base = root.resolve()
        if target.is_symlink():  # 3.13 returns a loop unresolved instead of raising (R4.2)
            return None
    except (OSError, RuntimeError, ValueError):
        # RuntimeError: a symlink loop, before Python 3.13. ValueError: a zero byte, or too long.
        return None
    return target if target == base or target.is_relative_to(base) else None


def require_writable(root: Path, path: Path) -> Path:
    """``path`` if a write there stays in the repo; a symlinked target is refused even in-root.

    Writing through an in-root link would overwrite whatever file it names — source included.
    """
    if path.is_symlink() or not resolves_inside(root, path):
        raise ValueError(
            f"refusing to write {path.relative_to(root).as_posix()}: it is a symlink or "
            f"resolves outside the indexed repo"
        )
    return path


def make_private_dir(path: Path) -> None:
    """Create ``path`` and its parents, the leaf ``0700``; an existing directory is left as is."""
    path.mkdir(mode=PRIVATE_DIR, parents=True, exist_ok=True)


def safe_open(path: Path, flags: int, *, root: Path | None = None) -> int:
    """A descriptor for ``path``, created ``0600``, that follows no link and stays inside ``root``.

    ``root`` defaults to the file's own directory, which must then not be a link itself.
    """
    parent = path.parent
    linked = parent.is_symlink() or parent.is_junction()
    if linked or not resolves_inside(parent if root is None else root, parent):
        raise UnsafeWrite(errno.ELOOP, "refusing to write through a link", str(path))
    if not _NOFOLLOW and path.is_symlink():
        raise UnsafeWrite(errno.ELOOP, "refusing to write through a link", str(path))
    return os.open(path, flags | _NOFOLLOW | _PLATFORM_FLAGS, PRIVATE_FILE)


def safe_write(path: Path, data: str | bytes, *, root: Path | None = None) -> None:
    """Replace ``path`` with ``data``: a fresh private file beside it, then one ``os.replace``.

    The replace swaps a planted link for the file rather than writing through it.
    """
    payload = data.encode("utf-8") if isinstance(data, str) else data
    staged = path.with_name(f".{path.name}.{secrets.token_hex(8)}.tmp")
    descriptor = safe_open(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL, root=root)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
        os.replace(staged, path)
    except BaseException:
        with contextlib.suppress(OSError):
            staged.unlink()
        raise


def safe_append(path: Path, text: str, *, root: Path | None = None) -> None:
    """Append ``text`` to ``path``, created private; a linked file is refused, never followed."""
    descriptor = safe_open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, root=root)
    with os.fdopen(descriptor, "a", encoding="utf-8") as handle:
        handle.write(text)


def _descriptor_path(descriptor: int) -> str | None:
    """Where an open descriptor really is, from the kernel; ``None`` where it cannot say."""
    proc = f"/proc/self/fd/{descriptor}"
    if os.path.islink(proc):
        return os.readlink(proc)
    if sys.platform == "darwin":
        import fcntl

        return os.fsdecode(fcntl.fcntl(descriptor, fcntl.F_GETPATH, bytes(1024))).rstrip("\0")
    return None


def open_inside(root: Path, path: Path) -> BinaryIO:
    """``path`` opened for reading only if it resolves inside ``root`` and is what was checked.

    The final link is never followed, and the open descriptor must be the file the resolved path
    names and, where the kernel reports it, inside ``root``: a swapped parent is refused too (430).
    """
    resolved = _resolved_inside(root, path)
    if resolved is None:
        raise UnsafeRead(errno.ELOOP, "refusing to read outside the indexed repo", str(path))
    descriptor = os.open(resolved, os.O_RDONLY | _NOFOLLOW | _PLATFORM_FLAGS)
    try:
        opened, named = os.fstat(descriptor), os.stat(resolved)
        if (opened.st_dev, opened.st_ino) != (named.st_dev, named.st_ino):
            raise UnsafeRead(errno.ELOOP, "the file changed while it was opened", str(path))
        actual = _descriptor_path(descriptor)
        if actual is not None and not Path(actual).is_relative_to(root.resolve()):
            raise UnsafeRead(errno.ELOOP, "the file changed while it was opened", str(path))
    except BaseException:
        os.close(descriptor)
        raise
    return os.fdopen(descriptor, "rb")


def read_text(
    root: Path, path: Path, *, errors: str = "strict", limit: int = MAX_READ_BYTES
) -> str:
    """UTF-8 text of ``path`` through :func:`open_inside`, newlines translated as ``open`` does."""
    text = read_bytes(root, path, limit=limit).decode("utf-8", errors=errors)
    return text.replace("\r\n", "\n").replace("\r", "\n")


def read_bytes(root: Path, path: Path, *, limit: int = MAX_READ_BYTES) -> bytes:
    """The bytes of ``path`` read through :func:`open_inside`; ``UnsafeRead`` when it is refused.

    A file over ``limit`` is refused whole, never truncated: a partial file reads as complete.
    """
    with open_inside(root, path) as handle:
        # A read of ``limit`` bytes reserves them all, for each small file: ask by its size (547).
        size = min(os.fstat(handle.fileno()).st_size, limit)
        data = handle.read(size + 1)
        if len(data) > size:  # it grew, or it is a kind of file that states no size
            data += handle.read(limit - size)
    if len(data) > limit:
        raise UnsafeRead(errno.EFBIG, f"refusing to read over {limit} bytes", str(path))
    return data
