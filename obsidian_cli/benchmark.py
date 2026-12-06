"""Repeated local measurements; recorded timings are real process observations."""

import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time

from . import VERSION


WORKLOADS = {
    "startup": "pass",
    "numeric": "sum(i*i for i in range(250000))",
    "json": "import json; data=json.dumps([{'i':i,'s':'x'*8} for i in range(5000)]);json.loads(data)",
    "file": "import tempfile, pathlib; p=pathlib.Path(tempfile.gettempdir())/'obsidian-benchmark.txt';p.write_text('abc\\n'*20000);p.read_text();p.unlink()",
    "imports": "import asyncio, json, sqlite3, ssl, logging",
    "error": "try:\n  1+'a'\nexcept TypeError:\n  pass",
}


def _version(binary):
    value = subprocess.check_output([binary, "-c", "import sys;print(sys.version.split()[0])"], text=True)
    return value.strip()


def _size(path):
    total = 0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root, d))]
        for name in files:
            file = os.path.join(root, name)
            if not os.path.islink(file):
                total += os.path.getsize(file)
    return total


def _sample(command, expected=0):
    # wait4 gives per-child max RSS on Linux; wall time includes interpreter startup.
    started = time.perf_counter_ns()
    pid = os.posix_spawn(command[0], command, os.environ.copy(), file_actions=[
        (os.POSIX_SPAWN_OPEN, 1, os.devnull, os.O_WRONLY, 0),
        (os.POSIX_SPAWN_OPEN, 2, os.devnull, os.O_WRONLY, 0),
    ])
    _, status, usage = os.wait4(pid, 0)
    elapsed = (time.perf_counter_ns() - started) / 1e6
    if os.waitstatus_to_exitcode(status) != expected:
        raise ValueError(f"Benchmark command exited nonzero: {command[:2]}")
    return {"wall_ms": round(elapsed, 4), "peak_rss_kib": usage.ru_maxrss}


def _idle_rss(binary):
    child = subprocess.Popen([binary, "-c", "import sys;print('READY',flush=True);sys.stdin.read(1)"],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        if child.stdout.readline().strip() != "READY":
            raise ValueError("Interpreter exited before idle memory measurement")
        with open(f"/proc/{child.pid}/status", encoding="ascii") as file:
            line = next((line for line in file if line.startswith("VmRSS:")), None)
        if line is None:
            raise ValueError("Linux /proc did not report idle resident memory")
        return int(line.split()[1])
    finally:
        child.communicate(input="\n", timeout=10)


def benchmark(reference, output=None, repeats=9):
    if not sys.platform.startswith("linux"):
        raise ValueError("This prototype's RSS measurements require Linux")
    if repeats < 3 or repeats > 100:
        raise ValueError("--repeats must be between 3 and 100")
    reference = os.path.abspath(reference)
    current = os.path.abspath(sys.executable)
    if not os.path.isfile(reference) or not os.access(reference, os.X_OK):
        raise ValueError("--reference must point to an executable official CPython binary")
    if os.path.samefile(reference, current):
        raise ValueError("Reference and current interpreter must differ")
    version = _version(current)
    if _version(reference) != version:
        raise ValueError("Both interpreters must have the same Python patch version")
    with open("/proc/cpuinfo", encoding="ascii") as file:
        cpu_model = next((line.split(":", 1)[1].strip() for line in file if line.startswith("model name")), "unknown")
    with open("/proc/meminfo", encoding="ascii") as file:
        memory_total_kib = next(int(line.split()[1]) for line in file if line.startswith("MemTotal:"))
    disk = os.statvfs(os.path.dirname(current))
    report = {"platform": platform.platform(), "machine": platform.machine(), "processor": cpu_model,
              "cpu_count": os.cpu_count(), "memory_total_kib": memory_total_kib,
              "disk_total_bytes": disk.f_blocks * disk.f_frsize,
              "disk_free_bytes_at_start": disk.f_bavail * disk.f_frsize,
              "python_version": version, "obsidian_tools_version": VERSION, "repeats": repeats,
              "units": {"wall": "ms", "peak_rss": "KiB", "install_size": "bytes"},
              "method": "Alternating processes, per-child wait4 max RSS, monotonic wall clock and live /proc idle RSS. Warm runs follow an unrecorded warmup.",
              "limitations": "Cold startup requires a controlled cache drop and is UNMEASURED. CPU load, filesystem cache and allocator noise affect results. Two copies of the SAME build isolate packaging differences, not build-flag speedups.",
              "interpreters": {"reference": reference, "obsidian": current}, "results": {}}
    interpreters = {"reference": reference, "obsidian": current}
    for label, script in WORKLOADS.items():
        commands = {key: [binary, "-c", script] for key, binary in interpreters.items()}
        for command in commands.values():
            _sample(command)
        observations = {key: [] for key in commands}
        for i in range(repeats):
            for key in (("reference", "obsidian") if i % 2 == 0 else ("obsidian", "reference")):
                observations[key].append(_sample(commands[key]))
        report["results"][label] = {key: {"raw": values,
            "median_wall_ms": statistics.median(v["wall_ms"] for v in values),
            "median_peak_rss_kib": statistics.median(v["peak_rss_kib"] for v in values)}
            for key, values in observations.items()}
    idle = {key: [] for key in interpreters}
    for i in range(repeats):
        for key in (("reference", "obsidian") if i % 2 == 0 else ("obsidian", "reference")):
            idle[key].append(_idle_rss(interpreters[key]))
    report["results"]["idle_rss_kib"] = {
        key: {"raw": values, "median": statistics.median(values)} for key, values in idle.items()}
    # Error output is redirected to /dev/null in BOTH cases to measure process overhead.
    with tempfile.TemporaryDirectory() as folder:
        broken = os.path.join(folder, "broken.py")
        with open(broken, "w", encoding="utf-8") as file:
            file.write("10 + 'five'\n")
        error_commands = {"reference": [reference, broken],
                          "obsidian": [os.path.join(os.path.dirname(current), "obsidian"), "run", broken]}
        for command in error_commands.values():
            _sample(command, expected=1)
        error_raw = {key: [] for key in error_commands}
        for i in range(repeats):
            for key in (("reference", "obsidian") if i % 2 == 0 else ("obsidian", "reference")):
                error_raw[key].append(_sample(error_commands[key], expected=1))
        report["results"]["error_reporting"] = {key: {"raw": values,
            "median_wall_ms": statistics.median(v["wall_ms"] for v in values),
            "median_peak_rss_kib": statistics.median(v["peak_rss_kib"] for v in values)}
            for key, values in error_raw.items()}
    for name, binary in interpreters.items():
        prefix = os.path.dirname(os.path.dirname(binary))
        report["interpreters"][name + "_install_size_bytes"] = _size(prefix)
    data = json.dumps(report, indent=2) + "\n"
    if output:
        with open(output, "w", encoding="utf-8") as file:
            file.write(data)
        print(f"Saved measurements to {output}")
    else:
        print(data, end="")
