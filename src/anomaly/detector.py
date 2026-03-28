"""
Anomaly Detector — ML-based system metric anomaly detection.
"""

import logging
import math
from collections import deque
from dataclasses import dataclass

logger = logging.getLogger("SysWatch.Anomaly")


@dataclass
class AnomalyAlert:
    metric: str
    value: float
    expected_range: tuple
    severity: str  # "warning", "critical"
    message: str
    timestamp: float = 0.0


class StatisticalAnomalyDetector:
    """Detects anomalies using statistical methods (Z-score, IQR, rolling statistics)."""

    def __init__(self, window_size: int = 100, z_threshold: float = 3.0):
        self.window_size = window_size
        self.z_threshold = z_threshold
        self.history: dict[str, deque] = {}

    def check(self, metric_name: str, value: float) -> list[AnomalyAlert]:
        """Check if a metric value is anomalous."""
        if metric_name not in self.history:
            self.history[metric_name] = deque(maxlen=self.window_size)

        history = self.history[metric_name]
        alerts = []

        if len(history) >= 10:
            mean = sum(history) / len(history)
            variance = sum((x - mean) ** 2 for x in history) / len(history)
            std = math.sqrt(variance) if variance > 0 else 0.001

            z_score = abs(value - mean) / std

            if z_score > self.z_threshold * 1.5:
                alerts.append(AnomalyAlert(
                    metric=metric_name,
                    value=value,
                    expected_range=(mean - 2 * std, mean + 2 * std),
                    severity="critical",
                    message=f"{metric_name} is {z_score:.1f} standard deviations from normal ({value:.2f} vs mean {mean:.2f})",
                ))
            elif z_score > self.z_threshold:
                alerts.append(AnomalyAlert(
                    metric=metric_name,
                    value=value,
                    expected_range=(mean - 2 * std, mean + 2 * std),
                    severity="warning",
                    message=f"{metric_name} is elevated ({value:.2f} vs mean {mean:.2f})",
                ))

        history.append(value)
        return alerts

    def check_snapshot(self, snapshot) -> list[AnomalyAlert]:
        """Check all metrics in a system snapshot for anomalies."""
        alerts = []

        # CPU
        cpu_pct = snapshot.cpu.get("overall_percent", 0)
        alerts.extend(self.check("cpu_percent", cpu_pct))

        # Memory
        mem_pct = snapshot.memory.get("percent", 0)
        alerts.extend(self.check("memory_percent", mem_pct))

        # Disk I/O
        io = snapshot.disk.get("io", {})
        if io.get("read_bytes"):
            alerts.extend(self.check("disk_read_bytes", io["read_bytes"]))
        if io.get("write_bytes"):
            alerts.extend(self.check("disk_write_bytes", io["write_bytes"]))

        # Network
        net_rates = snapshot.network.get("rates", {})
        if net_rates.get("bytes_recv_per_sec"):
            alerts.extend(self.check("net_recv_rate", net_rates["bytes_recv_per_sec"]))

        # Static thresholds
        if cpu_pct > 95:
            alerts.append(AnomalyAlert(
                metric="cpu_percent", value=cpu_pct,
                expected_range=(0, 90), severity="critical",
                message=f"CPU at {cpu_pct:.1f}% — system may be unresponsive",
            ))

        if mem_pct > 95:
            alerts.append(AnomalyAlert(
                metric="memory_percent", value=mem_pct,
                expected_range=(0, 90), severity="critical",
                message=f"Memory at {mem_pct:.1f}% — OOM killer may activate",
            ))

        # Disk space
        for part in snapshot.disk.get("partitions", []):
            if part.get("percent", 0) > 90:
                alerts.append(AnomalyAlert(
                    metric=f"disk_{part['mountpoint']}", value=part["percent"],
                    expected_range=(0, 85), severity="critical" if part["percent"] > 95 else "warning",
                    message=f"Disk {part['mountpoint']} at {part['percent']}%",
                ))

        return alerts


class IsolationForestDetector:
    """ML-based anomaly detection using Isolation Forest."""

    def __init__(self, contamination: float = 0.05):
        self.contamination = contamination
        self.model = None
        self.feature_history: list[list[float]] = []
        self.min_samples = 50

    def train(self, features: list[list[float]]):
        """Train the isolation forest model."""
        try:
            from sklearn.ensemble import IsolationForest
            self.model = IsolationForest(
                contamination=self.contamination,
                random_state=42,
                n_estimators=100,
            )
            self.model.fit(features)
            logger.info(f"Trained Isolation Forest on {len(features)} samples")
        except ImportError:
            logger.warning("scikit-learn not available for ML anomaly detection")

    def predict(self, features: list[float]) -> bool:
        """Predict if a sample is anomalous."""
        self.feature_history.append(features)

        if not self.model and len(self.feature_history) >= self.min_samples:
            self.train(self.feature_history)

        if self.model:
            prediction = self.model.predict([features])
            return prediction[0] == -1  # -1 = anomaly

        return False

    def snapshot_to_features(self, snapshot) -> list[float]:
        """Convert a metric snapshot to feature vector."""
        return [
            snapshot.cpu.get("overall_percent", 0),
            snapshot.memory.get("percent", 0),
            snapshot.load_average[0] if snapshot.load_average else 0,
            snapshot.network.get("active_connections", 0),
            len(snapshot.processes),
        ]
