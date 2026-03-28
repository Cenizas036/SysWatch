"""SysWatch CLI."""
import click
import time
import json


@click.group()
def cli():
    """SysWatch — Linux System Monitor Dashboard"""
    pass

@cli.command()
@click.option("--interval", default=5, help="Collection interval in seconds")
@click.option("--json-output", is_flag=True)
@click.option("--anomaly-detection", is_flag=True, default=True)
def monitor(interval, json_output, anomaly_detection):
    """Start real-time system monitoring."""
    from .collectors.system_collector import SystemCollector
    from .anomaly.detector import StatisticalAnomalyDetector 

    collector = SystemCollector()
    detector = StatisticalAnomalyDetector() if anomaly_detection else None

    click.echo("📊 SysWatch — Monitoring started (Ctrl+C to stop)")
    try:
        while True:
            snapshot = collector.collect()
            if json_output:
                click.echo(json.dumps({"timestamp": snapshot.timestamp, "cpu": snapshot.cpu, 
                                       "memory": snapshot.memory}, indent=2))
            else:
                cpu = snapshot.cpu.get("overall_percent", 0)
                mem = snapshot.memory.get("percent", 0)
                load = snapshot.load_average
                procs = len(snapshot.processes)
                click.echo(f"\r⏱  CPU: {cpu:5.1f}% | RAM: {mem:5.1f}% | Load: {load[0]:.2f} | Procs: {procs}", nl=False)

            if detector:
                alerts = detector.check_snapshot(snapshot)
                for alert in alerts:
                    click.echo(f"\n🚨 [{alert.severity.upper()}] {alert.message}")

            time.sleep(interval)
    except KeyboardInterrupt:
        click.echo("\n\n✅ Monitoring stopped.")

@cli.command()
@click.option("--port", default=9000)
@click.option("--host", default="0.0.0.0")
def dashboard(port, host):
    """Start web monitoring dashboard."""
    click.echo(f"🌐 Starting dashboard on http://{host}:{port}")
    import uvicorn
    uvicorn.run("src.dashboard.server:app", host=host, port=port, reload=True)

if __name__ == "__main__":
    cli()
