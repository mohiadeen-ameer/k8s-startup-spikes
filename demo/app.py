"""Startup-peak demo workload.

Simulates an application whose resource usage is much higher during startup
(JVM heap growth, JIT compilation, class loading, connection-pool warm-up)
than in steady state. On boot it allocates and touches STARTUP_MEMORY_MIB of
memory, holds it for STARTUP_SECONDS, then releases it and marks itself Ready.
"""
import gc
import os
import time

PAGESIZE = 4096


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def touch(buf):
    for i in range(0, len(buf), PAGESIZE):
        buf[i] = 1


def main():
    startup_mib = int(os.environ.get("STARTUP_MEMORY_MIB", "1024"))
    startup_sec = int(os.environ.get("STARTUP_SECONDS", "45"))
    steady_mib = int(os.environ.get("STEADY_MEMORY_MIB", "64"))

    log(f"startup phase: allocating {startup_mib} MiB ...")
    peak = bytearray(startup_mib * 1024 * 1024)
    touch(peak)
    log(f"startup phase: {startup_mib} MiB committed, holding {startup_sec}s")

    # Simulate a readiness endpoint reaching "ready" only after startup work.
    for _ in range(startup_sec):
        time.sleep(1)

    del peak
    gc.collect()
    log("startup phase: done, released peak memory")

    with open("/tmp/ready", "w") as f:
        f.write("ready\n")

    steady = bytearray(steady_mib * 1024 * 1024)
    touch(steady)
    log(f"steady state: holding {steady_mib} MiB, ready")

    while True:
        time.sleep(30)


if __name__ == "__main__":
    main()
