"""
SysWatch — Linux System Monitor
System metric collectors for CPU, memory, disk, network, and processes.
"""

import time
import logging
import platform
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger("SysWatch.Collectors")


@dataclass
class MetricSnapshot:
    timestamp: float
    hostname: str
    cpu: dict = field(default_factory=dict)
    memory: dict = field(default_factory=dict)
    disk: dict = field(default_factory=dict)
    network: dict = field(default_factory=dict)
    processes: list = field(default_factory=list)
    load_average: tuple = (0.0, 0.0, 0.0)


class CPUCollector:
    """Collects CPU metrics."""

    def __init__(self):
        self._prev_times = None

    def collect(self) -> dict:
        """Collect CPU utilization metrics."""
        try:
            import psutil
            cpu_percent = psutil.cpu_percent(interval=0.1, percpu=True)
            cpu_times = psutil.cpu_times_percent(interval=0)
            cpu_freq = psutil.cpu_freq()
            
            return {
                "overall_percent": sum(cpu_percent) / len(cpu_percent),
                "per_core": cpu_percent,
                "core_count": psutil.cpu_count(logical=True),
                "physical_cores": psutil.cpu_count(logical=False),
                "user": cpu_times.user,
                "system": cpu_times.system,
                "idle": cpu_times.idle,
                "iowait": getattr(cpu_times, "iowait", 0),
                "frequency_mhz": cpu_freq.current if cpu_freq else 0,
                "frequency_max_mhz": cpu_freq.max if cpu_freq else 0,
            }
        except ImportError:
            return self._fallback_cpu()

    def _fallback_cpu(self) -> dict:
        """Fallback using /proc/stat on Linux."""
        try:
            with open("/proc/stat") as f:
                line = f.readline()
            parts = line.split()
            user, nice, system, idle = int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4])
            total = user + nice + system + idle
            usage = (total - idle) / total * 100 if total > 0 else 0
            return {"overall_percent": round(usage, 1), "per_core": []}
        except FileNotFoundError:
            return {"overall_percent": 0, "per_core": [], "error": "Not running on Linux"}


class MemoryCollector:
    """Collects memory and swap metrics."""

    def collect(self) -> dict:
        try:
            import psutil
            mem = psutil.virtual_memory()
            swap = psutil.swap_memory()
            return {
                "total_gb": round(mem.total / (1024**3), 2),
                "available_gb": round(mem.available / (1024**3), 2),
                "used_gb": round(mem.used / (1024**3), 2),
                "percent": mem.percent,
                "cached_gb": round(getattr(mem, "cached", 0) / (1024**3), 2),
                "buffers_gb": round(getattr(mem, "buffers", 0) / (1024**3), 2),
                "swap_total_gb": round(swap.total / (1024**3), 2),
                "swap_used_gb": round(swap.used / (1024**3), 2),
                "swap_percent": swap.percent,
            }
        except ImportError:
            return self._fallback_memory()

    def _fallback_memory(self) -> dict:
        try:
            with open("/proc/meminfo") as f:
                info = {}
                for line in f:
                    key, value = line.split(":")
                    info[key.strip()] = int(value.strip().split()[0])
            total = info.get("MemTotal", 0) / (1024**2)
            available = info.get("MemAvailable", 0) / (1024**2)
            return {"total_gb": round(total, 2), "available_gb": round(available, 2),
                    "percent": round((total - available) / total * 100, 1) if total > 0 else 0}
        except FileNotFoundError:
            return {"total_gb": 0, "available_gb": 0, "percent": 0}


class DiskCollector:
    """Collects disk usage and I/O metrics."""

    def collect(self) -> dict:
        try:
            import psutil
            partitions = []
            for part in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    partitions.append({
                        "device": part.device,
                        "mountpoint": part.mountpoint,
                        "fstype": part.fstype,
                        "total_gb": round(usage.total / (1024**3), 2),
                        "used_gb": round(usage.used / (1024**3), 2),
                        "free_gb": round(usage.free / (1024**3), 2),
                        "percent": usage.percent,
                    })
                except PermissionError:
                    continue

            io = psutil.disk_io_counters()
            io_stats = {
                "read_bytes": io.read_bytes if io else 0,
                "write_bytes": io.write_bytes if io else 0,
                "read_count": io.read_count if io else 0,
                "write_count": io.write_count if io else 0,
            }

            return {"partitions": partitions, "io": io_stats}
        except ImportError:
            return {"partitions": [], "io": {}}


class NetworkCollector:
    """Collects network metrics."""

    def __init__(self):
        self._prev_counters = None
        self._prev_time = None

    def collect(self) -> dict:
        try:
            import psutil
            counters = psutil.net_io_counters()
            now = time.time()

            rates = {}
            if self._prev_counters and self._prev_time:
                dt = now - self._prev_time
                if dt > 0:
                    rates = {
                        "bytes_sent_per_sec": (counters.bytes_sent - self._prev_counters.bytes_sent) / dt,
                        "bytes_recv_per_sec": (counters.bytes_recv - self._prev_counters.bytes_recv) / dt,
                    }

            self._prev_counters = counters
            self._prev_time = now

            interfaces = {}
            for name, addrs in psutil.net_if_addrs().items():
                for addr in addrs:
                    if addr.family == 2:  # AF_INET
                        interfaces[name] = addr.address

            connections = len(psutil.net_connections(kind="inet"))

            return {
                "bytes_sent": counters.bytes_sent,
                "bytes_recv": counters.bytes_recv,
                "packets_sent": counters.packets_sent,
                "packets_recv": counters.packets_recv,
                "errors_in": counters.errin,
                "errors_out": counters.errout,
                "rates": rates,
                "interfaces": interfaces,
                "active_connections": connections,
            }
        except ImportError:
            return {}


class ProcessCollector:
    """Collects process information."""

    def collect(self, top_n: int = 20) -> list:
        try:
            import psutil
            processes = []
            for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status", "username"]):
                try:
                    info = proc.info
                    processes.append({
                        "pid": info["pid"],
                        "name": info["name"],
                        "cpu_percent": info["cpu_percent"] or 0,
                        "memory_percent": round(info["memory_percent"] or 0, 2),
                        "status": info["status"],
                        "user": info["username"],
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            # Sort by CPU usage
            processes.sort(key=lambda p: p["cpu_percent"], reverse=True)

            # Detect zombies
            zombies = [p for p in processes if p["status"] == "zombie"]
            if zombies:
                logger.warning(f"Found {len(zombies)} zombie processes!")

            return processes[:top_n]
        except ImportError:
            return []


class SystemCollector:
    """Aggregates all collectors into a single snapshot."""

    def __init__(self):
        self.cpu = CPUCollector()
        self.memory = MemoryCollector()
        self.disk = DiskCollector()
        self.network = NetworkCollector()
        self.process = ProcessCollector()

    def collect(self) -> MetricSnapshot:
        """Collect all system metrics."""
        import os
        snapshot = MetricSnapshot(
            timestamp=time.time(),
            hostname=platform.node(),
            cpu=self.cpu.collect(),
            memory=self.memory.collect(),
            disk=self.disk.collect(),
            network=self.network.collect(),
            processes=self.process.collect(),
        )

        try:
            snapshot.load_average = os.getloadavg()
        except (AttributeError, OSError):
            snapshot.load_average = (0.0, 0.0, 0.0)

        return snapshot
