# 📊 SysWatch — Linux System Monitor Dashboard

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![Bash](https://img.shields.io/badge/Bash-5.0+-green?logo=gnubash)
![License](https://img.shields.io/badge/License-MIT-green)

> **Fusion: Linux + Web Dashboard + ML Anomaly Detection**

A real-time Linux system monitoring dashboard with web UI, alerting system, historical data storage, and ML-driven anomaly detection. Tracks CPU, memory, disk, network, processes, and custom metrics.

## ✨ Features

- **Real-time Monitoring** — CPU, RAM, disk I/O, network, GPU, processes
- **Web Dashboard** — FastAPI + WebSocket live updates with D3.js charts
- **Alerting** — Slack, Discord, Email, PagerDuty integrations
- **Historical Data** — SQLite/InfluxDB time-series storage with retention policies
- **Anomaly Detection** — ML-based unusual pattern detection (Isolation Forest)
- **Process Monitor** — Top processes, zombie detection, resource hogs
- **Custom Metrics** — Plugin system for custom monitoring scripts
- **Auto-Discovery** — Detect services, ports, containers

## 🚀 Quick Start

```bash
pip install -r requirements.txt
# CLI monitoring
python -m src.main monitor --interval 5
# Start web dashboard
python -m src.main dashboard --port 9000
# Configure alerts
python -m src.main alerts --config config/alerts.yaml
```

## 📦 Structure

```
SysWatch/
├── src/
│   ├── main.py
│   ├── collectors/
│   │   ├── cpu_collector.py
│   │   ├── memory_collector.py
│   │   ├── disk_collector.py
│   │   ├── network_collector.py
│   │   └── process_collector.py
│   ├── storage/
│   │   └── time_series.py
│   ├── alerting/
│   │   ├── alert_engine.py
│   │   └── channels.py
│   ├── anomaly/
│   │   └── detector.py
│   └── dashboard/
│       └── server.py
├── scripts/
│   ├── install.sh
│   └── syswatch.service
├── config/
│   └── alerts.yaml
├── requirements.txt
└── LICENSE
```
