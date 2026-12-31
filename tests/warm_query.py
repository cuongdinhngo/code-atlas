"""``python -m code_atlas.query`` for the wiki tests, without importing the server each time (545).

``serve`` imports it once. Each question is then a fork of that process, with the caller's
arguments, environment, folder and streams: still its own process, as the kit starts it.
"""

from __future__ import annotations

import gc
import json
import os
import signal
import socket
import struct
import sys

_HEAD = struct.Struct("!I")


def ask(address: str, args: list[str]) -> int:
    """Hand this process's streams to the server and return the question's exit code."""
    said = json.dumps([args, dict(os.environ), os.getcwd()]).encode()
    with socket.socket(socket.AF_UNIX) as line:
        line.connect(address)
        socket.send_fds(line, [_HEAD.pack(len(said))], [0, 1, 2])
        line.sendall(said)
        return _HEAD.unpack(line.recv(_HEAD.size, socket.MSG_WAITALL))[0]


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
            line, _ = door.accept()
            if os.fork() == 0:
                break
            line.close()
    signal.signal(signal.SIGCHLD, signal.SIG_DFL)
    head, streams, _, _ = socket.recv_fds(line, _HEAD.size, 3)
    said = line.recv(_HEAD.unpack(head)[0], socket.MSG_WAITALL)
    child = os.fork()
    if child:
        status = os.waitstatus_to_exitcode(os.waitpid(child, 0)[1])
        line.sendall(_HEAD.pack(status & 0xFF))
        os._exit(0)
    line.close()
    for number, stream in enumerate(streams):
        os.dup2(stream, number)
        os.close(stream)
    args, env, folder = json.loads(said)
    os.environ.clear()
    os.environ.update(env)
    os.chdir(folder)
    sys.argv = [str(query.__file__), *args]
    raise SystemExit(query.main())


if __name__ == "__main__":
    if sys.argv[1] == "serve":
        serve(sys.argv[2])
    else:
        sys.exit(ask(sys.argv[2], sys.argv[3:]))
