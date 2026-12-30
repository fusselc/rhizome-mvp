"""Builds the investigator sandbox, then replaces itself with the investigator.

Runs as its own process: python -I launcher.py '<spec json>'. Standalone on purpose
(standard library only, no genesis imports). Every step must succeed; any failure is
reported on the status pipe and the investigator never starts.

Layers, all enforced by the kernel:
  * user, mount, network, PID, IPC and UTS namespaces (no interfaces are up, not even lo)
  * a fresh in-memory root holding only the Python runtime and the staged files;
    the host filesystem is detached, there is no /proc, /dev, /home or /tmp
  * the whole root is read-only; all capabilities are dropped; no_new_privs
  * seccomp: no sockets, no new processes, no mounts, namespaces, ptrace or keyrings
  * hard CPU, memory, file-size and descriptor limits; an empty, fixed environment
"""

import ctypes
import json
import os
import platform
import resource
import shutil
import signal
import struct
import sys
import sysconfig

libc = ctypes.CDLL(None, use_errno=True)

CLONE_NEWNS, CLONE_NEWUTS, CLONE_NEWIPC = 0x20000, 0x4000000, 0x8000000
CLONE_NEWUSER, CLONE_NEWPID, CLONE_NEWNET = 0x10000000, 0x20000000, 0x40000000
MS_RDONLY, MS_NOSUID, MS_NODEV, MS_REMOUNT, MS_BIND = 1, 2, 4, 32, 4096
MS_REC, MS_PRIVATE = 16384, 1 << 18
MNT_DETACH = 2
PR_SET_PDEATHSIG, PR_CAPBSET_DROP, PR_SET_NO_NEW_PRIVS, PR_SET_SECCOMP = 1, 24, 38, 22
PR_CAP_AMBIENT, PR_CAP_AMBIENT_CLEAR_ALL = 47, 4
SYS_PIVOT_ROOT = 155  # x86_64

ENV = {
    "PATH": "/nonexistent",
    "LANG": "C.UTF-8",
    "PYTHONPATH": "/app",
    "PYTHONHASHSEED": "0",
    "PYTHONDONTWRITEBYTECODE": "1",
}

# x86_64 system calls refused with EPERM.
DENIED = {
    "socket": 41, "connect": 42, "accept": 43, "sendto": 44, "sendmsg": 46, "bind": 49, "listen": 50,
    "socketpair": 53, "accept4": 288, "clone": 56, "fork": 57, "vfork": 58, "ptrace": 101,
    "pivot_root": 155, "chroot": 161, "mount": 165, "umount2": 166, "kexec_load": 246,
    "init_module": 175, "finit_module": 313, "add_key": 248, "request_key": 249, "keyctl": 250,
    "unshare": 272, "perf_event_open": 298, "name_to_handle_at": 303, "open_by_handle_at": 304,
    "setns": 308, "process_vm_readv": 310, "process_vm_writev": 311, "memfd_create": 319, "bpf": 321,
    "userfaultfd": 323, "io_uring_setup": 425, "open_tree": 428, "move_mount": 429, "fsopen": 430,
    "fsconfig": 431, "fsmount": 432, "fspick": 433, "pidfd_open": 434, "clone3": 435,
    "pidfd_getfd": 438, "mount_setattr": 442,
}  # fmt: skip


def check(result, what):
    if result != 0:
        code = ctypes.get_errno()
        raise OSError(code, f"{what}: {os.strerror(code)}")


def mount(source, target, fstype, flags, data=None):
    args = [None if v is None else os.fsencode(v) for v in (source, target, fstype)]
    check(libc.mount(*args, ctypes.c_ulong(flags), data), f"mount {target}")


def prctl(option, *args):
    padded = [ctypes.c_ulong(a) for a in (*args, 0, 0, 0, 0)[:4]]
    return libc.prctl(ctypes.c_int(option), *padded)


def bind_read_only(source, target):
    mount(source, target, None, MS_BIND | MS_REC)
    # A user namespace may not clear flags inherited from the host, so carry them over.
    flags = os.statvfs(target).f_flag
    keep = flags & (os.ST_NOSUID | os.ST_NODEV | os.ST_NOEXEC | os.ST_NOATIME | os.ST_NODIRATIME)
    keep |= (1 << 21) if flags & os.ST_RELATIME else 0
    mount(None, target, None, MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV | keep)


def runtime_paths():
    """The interpreter, its standard library and the system shared libraries."""
    exe = os.path.realpath(getattr(sys, "_base_executable", None) or sys.executable)
    prefix = os.path.realpath(sys.base_prefix)
    paths = [exe, os.path.realpath(sysconfig.get_path("stdlib"))] if prefix in ("/usr", "/usr/local") else [prefix]
    for lib in ("/lib/x86_64-linux-gnu", "/lib64", "/usr/lib64", "/usr/local/lib/x86_64-linux-gnu"):
        if os.path.isdir(lib):
            paths.append(os.path.realpath(lib))
    kept = []
    for path in sorted(set(paths)):
        if not any(path == k or path.startswith(k + "/") for k in kept):
            kept.append(path)
    return exe, kept


def build_root(root, files):
    mount(None, "/", None, MS_REC | MS_PRIVATE)
    mount("tmpfs", root, "tmpfs", MS_NOSUID | MS_NODEV, b"size=16m,mode=755")
    exe, paths = runtime_paths()
    for path in paths:
        target = root + path
        if os.path.isdir(path):
            os.makedirs(target, exist_ok=True)
        else:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            open(target, "x").close()
        bind_read_only(path, target)
    for link in ("/lib", "/lib64"):  # merged-/usr symlinks the dynamic loader relies on
        if os.path.islink(link) and not os.path.lexists(root + link):
            os.symlink(os.readlink(link), root + link)
    for name, text in files.items():
        target = os.path.normpath(os.path.join(root, "app", name))
        if not target.startswith(root + "/app/"):
            raise ValueError(f"bad staged file name {name!r}")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    os.mkdir(root + "/old")
    os.chdir(root)
    check(libc.syscall(ctypes.c_long(SYS_PIVOT_ROOT), b".", b"old"), "pivot_root")
    os.chdir("/")
    check(libc.umount2(b"/old", MNT_DETACH), "detach host filesystem")
    os.rmdir("/old")
    mount(None, "/", None, MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV)
    return exe


def drop_capabilities():
    prctl(PR_CAP_AMBIENT, PR_CAP_AMBIENT_CLEAR_ALL)
    for cap in range(64):
        if prctl(PR_CAPBSET_DROP, cap) != 0:
            if cap == 0:
                raise OSError("could not drop capabilities")
            break  # past the last capability this kernel knows
    header = struct.pack("=Ii", 0x20080522, 0)
    check(libc.capset(header, struct.pack("=6I", *[0] * 6)), "capset")
    check(prctl(PR_SET_NO_NEW_PRIVS, 1), "no_new_privs")


def install_seccomp():
    def op(code, k, jt=0, jf=0):
        return struct.pack("=HBBI", code, jt, jf, k)

    load, equal, at_least, ret = 0x20, 0x15, 0x35, 0x06
    kill, refuse, allow = 0x80000000, 0x00050000 | 1, 0x7FFF0000
    program = [op(load, 4), op(equal, 0xC000003E, 1, 0), op(ret, kill), op(load, 0)]
    program += [op(at_least, 0x40000000, 0, 1), op(ret, kill)]  # x32 calls would dodge the list
    for number in DENIED.values():
        program += [op(equal, number, 0, 1), op(ret, refuse)]
    program.append(op(ret, allow))
    code = ctypes.create_string_buffer(b"".join(program))
    fprog = struct.pack("@HP", len(program), ctypes.addressof(code))
    check(libc.prctl(PR_SET_SECCOMP, 2, fprog, 0, 0), "seccomp")


def limit(kind, value):
    resource.setrlimit(kind, (value, value))


def investigator(spec, status_fd):
    check(prctl(PR_SET_PDEATHSIG, signal.SIGKILL), "pdeathsig")
    os.setsid()
    exe = build_root(spec["root"], spec["files"])
    check(libc.sethostname(b"genesis", 7), "sethostname")
    limits = spec["limits"]
    limit(resource.RLIMIT_CORE, 0)
    limit(resource.RLIMIT_FSIZE, 0)
    limit(resource.RLIMIT_NOFILE, 32)
    limit(resource.RLIMIT_AS, limits["memory_bytes"])
    limit(resource.RLIMIT_CPU, limits["cpu_seconds"])
    os.umask(0o077)
    os.set_inheritable(status_fd, False)
    os.closerange(3, status_fd)
    os.closerange(status_fd + 1, 4096)
    drop_capabilities()
    install_seccomp()
    os.write(status_fd, b'{"ready":true}\n')
    os.execve(exe, [exe, "-S", "-s", "-P", "-B", "-m", spec["module"], *spec["argv"]], ENV)


def main():
    spec = json.loads(sys.argv[1])
    status_fd = spec["status_fd"]

    def report(obj):
        os.write(status_fd, (json.dumps(obj) + "\n").encode())

    try:
        if platform.machine() != "x86_64":
            raise OSError("the sandbox is only implemented and tested for x86_64")
        check(prctl(PR_SET_PDEATHSIG, signal.SIGKILL), "pdeathsig")
        uid, gid = os.getuid(), os.getgid()
        flags = CLONE_NEWUSER | CLONE_NEWNS | CLONE_NEWNET | CLONE_NEWPID | CLONE_NEWIPC | CLONE_NEWUTS
        check(libc.unshare(flags), "unshare namespaces")
        for name, text in (("setgroups", "deny"), ("uid_map", f"0 {uid} 1"), ("gid_map", f"0 {gid} 1")):
            with open(f"/proc/self/{name}", "w") as handle:
                handle.write(text)
        pid = os.fork()
        if pid == 0:
            try:
                investigator(spec, status_fd)
            except BaseException as exc:
                report({"setup_error": f"{type(exc).__name__}: {exc}"})
            os._exit(97)
        _, status, usage = os.wait4(pid, 0)
        report(
            {
                "exit": os.waitstatus_to_exitcode(status),
                "cpu_ms": round((usage.ru_utime + usage.ru_stime) * 1000),
                "max_rss_kib": usage.ru_maxrss,
            }
        )
    except BaseException as exc:
        report({"setup_error": f"{type(exc).__name__}: {exc}"})
        return 97
    return 0


if __name__ == "__main__":
    sys.exit(main())
