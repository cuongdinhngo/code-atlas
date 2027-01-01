"""``python -m code_atlas.query`` for the wiki tests, without importing the server each time (545).

``serve`` imports it once. Each question is then a fork of that process, with the caller's
arguments, environment, folder and streams: still its own process, as the kit starts it.
"""

from __future__ import annotations

import gc
import json
import os
import select
import signal
import socket
import struct
import sys

_HEAD = struct.Struct("!I")
NO_ANSWER = 70  # no code of the query itself: its handler died


def ask(address: str, args: list[str]) -> int:
    """Hand this process's streams to the server and return the question's exit code."""
    said = json.dumps([args, dict(os.environ), os.getcwd()]).encode()
    with socket.socket(socket.AF_UNIX) as line:
        line.connect(address)
        socket.send_fds(line, [_HEAD.pack(len(said))], [0, 1, 2])
        line.sendall(said)
        code = line.recv(_HEAD.size, socket.MSG_WAITALL)
        return _HEAD.unpack(code)[0] if len(code) == _HEAD.size else NO_ANSWER


def _ended(child: int, line: socket.socket) -> int:
    """The question's exit code; it is killed when its caller went away, as at a timeout."""
    while True:
        done, status = os.waitpid(child, os.WNOHANG)
        if done:
            return os.waitstatus_to_exitcode(status)
        if select.select([line], [], [], 0.01)[0]:  # a caller says nothing more: this is its end
            os.kill(child, signal.SIGKILL)
            os.waitpid(child, 0)
            os._exit(0)


def serve(address: str) -> None:
    import code_atlas.main  # noqa: F401  (what a tool question loads)
    from code_atlas import query

    gc.freeze()  # else each fork's collector walks, and so copies, all that is loaded here
    with socket.socket(socket.AF_UNIX) as door:
        door.bind(address)
        door.listen(64)
        print("ready", flush=True)
        signal.signal(signal.SIGCHLD, signal.SIG_IGN)
        while True:
            if 0 in select.select([door, 0], [], [])[0]:
                return  # the test worker is gone
            line, _ = door.accept()
            if os.fork() == 0:
                break
            line.close()
    signal.signal(signal.SIGCHLD, signal.SIG_DFL)
    head, streams, _, _ = socket.recv_fds(line, _HEAD.size, 3)
    said = line.recv(_HEAD.unpack(head)[0], socket.MSG_WAITALL)
    child = os.fork()
    if child:
        line.sendall(_HEAD.pack(_ended(child, line) & 0xFF))
        os._exit(0)
    line.close()
    for number, stream in enumerate(streams):
        os.dup2(stream, number)
        os.close(stream)
    args, env, folder = json.loads(said)
    os.environ.clear()
    os.environ.update(env)
    os.chdir(folder)
    # As a real start opens them: these files, not the server's, and the caller's encoding.
    encoding = env.get("PYTHONIOENCODING") or sys.stdout.encoding
    sys.stdin = open(0, encoding=encoding, errors=sys.stdin.errors, closefd=False)
    sys.stdout = open(1, "w", encoding=encoding, errors=sys.stdout.errors, closefd=False)
    sys.stderr = open(2, "w", 1, encoding=encoding, errors="backslashreplace", closefd=False)
    sys.argv = [str(query.__file__), *args]
    raise SystemExit(query.main())


if __name__ == "__main__":
    if sys.argv[1] == "serve":
        serve(sys.argv[2])
    else:
        sys.exit(ask(sys.argv[2], sys.argv[3:]))
