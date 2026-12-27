"""python3 tesztek/orzo_teszt.py: the guard with a make-believe nvidia-smi: pause, go on, stop when hot, blind, STOP file, guard killed"""
import os, subprocess, sys, tempfile, time
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine", "mese", "gen", "orzo.py")
D = tempfile.mkdtemp()
smi, temp, tick = D + "/smi", D + "/temp", D + "/tick"
open(smi, "w").write(f'#!/bin/sh\nt=$(cat {temp})\n[ "$t" = x ] && exit 9\necho "$t, 99, 150.0, 60"\n'); os.chmod(smi, 0o755)
job = [sys.executable, "-c", f"import time\nfor i in range(400):\n open({tick!r},'w').write(str(i)); time.sleep(.05)"]
env = dict(os.environ, SMI=smi, EVERY=".1", STOPFILE=D + "/STOP")
heat = lambda t: (open(temp + "n", "w").write(str(t)), os.replace(temp + "n", temp))
now = lambda: (time.sleep(.12), open(tick).read())[1]


def go(t=50):
    if os.path.exists(D + "/STOP"):
        os.remove(D + "/STOP")
    heat(t)
    p = subprocess.Popen([sys.executable, G, "--log", D + "/log"] + job, env=env, stdout=subprocess.DEVNULL)
    time.sleep(.8)
    return p


def moves():
    a = now(); time.sleep(.3)
    return a != now()


p = go(); assert moves()
heat(81); time.sleep(.6); assert not moves(), "must pause"
heat(70); time.sleep(.4); assert not moves(), "still too warm"
heat(64); time.sleep(.5); assert moves(), "must go on"
heat(87); assert p.wait(5) == 90 and not moves() and os.path.exists(D + "/STOP")
q = subprocess.run([sys.executable, G, "--log", D + "/log"] + job, env=env, stdout=subprocess.DEVNULL); assert q.returncode == 91   # nothing starts after it
p = go(); heat("x"); assert p.wait(5) == 90 and not moves()
p = go(); open(D + "/STOP", "w").close(); assert p.wait(5) == 90 and not moves()
p = go(); assert moves(); p.kill(); p.wait(); time.sleep(.3); assert not moves(), "the job must die with the guard"
p = go(82); assert p.wait(5) == 91
print("OK")
