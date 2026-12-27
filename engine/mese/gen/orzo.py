"""Guard for a computer that works alone: runs one heavy job and stops it before anything gets too hot or runs out.

    python orzo.py [--log FILE] COMMAND ...

Every 3 seconds it asks nvidia-smi for the temperature of the card.
  80 C or more, twice in a row   the job is paused until the card is back at 65 C
  86 C or more                   the job is stopped at once, and so is the queue (file STOP is made)
  no cooling in 10 minutes, no temperature three times in a row, less than 10 GB free on the disk, less than 0.7 GB free
  memory for 30 s, or a file named STOP beside this program: the job is stopped
If the guard itself dies, the job dies with it (Windows job object; on Linux a death signal). Nothing starts while STOP exists.
It can not see the temperature of the processor or the drives: Windows does not tell that without administrator rights.
Exit code: that of the job, 90 = stopped by the guard, 91 = not started.
Limits by environment: WARM, COOL, HOT, SMI (path of nvidia-smi)."""
import ctypes
import os
import shutil
import signal
import subprocess
import sys
import time

import psutil

HERE = os.path.dirname(os.path.abspath(__file__))
STOP = os.environ.get("STOPFILE", os.path.join(HERE, "STOP"))
WARM, COOL, HOT = (float(os.environ.get(k, v)) for k, v in (("WARM", 80), ("COOL", 65), ("HOT", 86)))
EVERY = float(os.environ.get("EVERY", 3))
WIN = os.name == "nt"


def card():
    """(temperature, load %, watts, fan %) or None"""
    try:
        o = subprocess.run([os.environ.get("SMI", "nvidia-smi"), "--query-gpu=temperature.gpu,utilization.gpu,power.draw,fan.speed",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10,
                           creationflags=0x08000000 if WIN else 0).stdout.strip().splitlines()[0].split(",")
        v = []
        for x in o:
            try:
                v.append(float(x))
            except ValueError:
                v.append(-1.0)
        return v if len(v) == 4 and 5 < v[0] < 130 else None
    except (OSError, subprocess.SubprocessError, IndexError):
        return None


def leash():
    """Windows: guard and job live in one job object that closes with the guard; whatever the job starts is inside from birth"""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
    k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

    class Basic(ctypes.Structure):
        _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("flags", ctypes.c_uint32), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t),
                    ("e", ctypes.c_uint32), ("f", ctypes.c_size_t), ("g", ctypes.c_uint32), ("h", ctypes.c_uint32)]

    class Extended(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]
    job = k.CreateJobObjectW(None, None)
    e = Extended()
    e.basic.flags = 0x2000                                           # kill on close
    if not (job and k.SetInformationJobObject(job, 9, ctypes.byref(e), ctypes.sizeof(e))
            and k.AssignProcessToJobObject(job, k.GetCurrentProcess())):
        raise OSError("job object", ctypes.get_last_error())
    return job


def tree(p):
    try:
        q = psutil.Process(p.pid)
        return q.children(recursive=True) + [q]
    except psutil.Error:
        return []


def each(p, what):
    for q in tree(p):
        try:
            getattr(q, what)()
        except psutil.Error:
            pass


def main():
    a = sys.argv[1:]
    log = os.path.join(HERE, "orzo.log")
    if a[:1] == ["--log"]:
        log, a = a[1], a[2:]

    def say(*x):
        line = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(y) for y in x)
        print(line, flush=True)
        with open(log, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    if os.path.exists(STOP):
        say("not started: the file STOP is there")
        return 91
    c = card()
    if c is None or c[0] >= WARM:
        say("not started:", "the temperature can not be read" if c is None else f"the card is already {c[0]:.0f} C")
        return 91
    kw = {"creationflags": 0x00004000 | 0x08000000} if WIN else {"preexec_fn": lambda: ctypes.CDLL(None).prctl(1, signal.SIGKILL)}
    try:
        WIN and leash()                               # the handle stays open until the guard ends
    except OSError as e:
        say("not started: the leash failed:", e)
        return 91
    p = subprocess.Popen(a, stdout=sys.stdout, stderr=sys.stderr, **kw)                                    # below normal priority, no window
    say(f"start at {c[0]:.0f} C:", " ".join(a))
    blind = warm = low = 0
    paused, top, last, why = None, c[0], time.time(), None
    while p.poll() is None:
        time.sleep(EVERY)
        c = card()
        blind = blind + 1 if c is None else 0
        if c:
            top = max(top, c[0])
            warm = warm + 1 if c[0] >= WARM else 0
        low = low + 1 if psutil.virtual_memory().available < .7e9 else 0
        hard = bool(c and c[0] >= HOT)
        if hard:
            why = f"the card is {c[0]:.0f} C"
        elif blind >= 3:
            why = "the temperature can not be read"
        elif os.path.exists(STOP):
            why = "the file STOP is there"
        elif shutil.disk_usage(HERE).free < 10e9:
            why = "less than 10 GB free on the disk"
        elif low * EVERY >= 30:
            why = "the memory is full"
        elif paused and time.time() - paused > 600:
            why, hard = "the card does not cool down", True
        if why:
            each(p, "kill")
            p.wait()
            say("STOPPED:", why)
            if hard:
                with open(STOP, "w") as f:
                    f.write(why)
            return 90
        if c and not paused and warm >= 2:
            each(p, "suspend")
            paused = time.time()
            say(f"pause: {c[0]:.0f} C")
        elif c and paused and c[0] <= COOL:
            each(p, "resume")
            say(f"goes on: {c[0]:.0f} C after {time.time() - paused:.0f} s")
            paused, warm = None, 0
        if c and time.time() - last >= 60:
            say(f"{c[0]:.0f} C, load {c[1]:.0f}%, {c[2]:.0f} W, fan {c[3]:.0f}%")
            last = time.time()
    say(f"end, code {p.returncode}, hottest {top:.0f} C")
    return p.returncode


if __name__ == "__main__":
    sys.exit(main())
