from __future__ import annotations

import logging
import os
import sys
from datetime import datetime

import requests
from apscheduler.schedulers.blocking import BlockingScheduler


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("vekafer.keepalive")


def _url() -> str:
    url = os.environ.get("KEEPALIVE_URL", "").strip()
    if not url:
        log.error("KEEPALIVE_URL no definida. Ejemplo: "
                  "https://vekafer-pdss.onrender.com")
        sys.exit(2)
    return url


def _interval_min() -> int:
    return max(1, int(os.environ.get("KEEPALIVE_INTERVAL_MIN", "10")))


def _timeout() -> int:
    return max(5, int(os.environ.get("KEEPALIVE_TIMEOUT_SEC", "30")))


def ping() -> None:
    url, to = _url(), _timeout()
    try:
        r = requests.get(url, timeout=to,
                         headers={"User-Agent": "VekaferKeepAlive/1.0"})
        log.info("PING %s → HTTP %s en %.2fs",
                 url, r.status_code, r.elapsed.total_seconds())
    except requests.RequestException as e:
        log.warning("PING %s falló: %s", url, e)


def main() -> None:
    url = _url()
    interval = _interval_min()
    log.info("Vekafer keep-alive iniciado — url=%s intervalo=%d min",
             url, interval)

    # Un primer ping inmediato para saber si el servicio responde
    ping()

    sched = BlockingScheduler(timezone="America/Mexico_City")
    sched.add_job(ping, "interval", minutes=interval,
                  next_run_time=datetime.now())
    try:
        sched.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("Cerrando keep-alive.")


if __name__ == "__main__":
    main()
