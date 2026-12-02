"""
Fms247 - Rotina diaria de expurgo de dados antigos.
"""

import logging
from datetime import datetime, timedelta

log = logging.getLogger("fms.retention")


def run(conn, metrics_days: int = 7, events_days: int = 180, results_days: int = 30) -> dict:
    """Apaga registros mais antigos que a politica configurada."""
    now = datetime.utcnow()
    stats = {}

    cut = (now - timedelta(days=metrics_days)).isoformat()
    cur = conn.execute("DELETE FROM agent_metrics WHERE ts < ?", (cut,))
    stats["agent_metrics_deleted"] = cur.rowcount

    cut = (now - timedelta(days=events_days)).isoformat()
    cur = conn.execute("DELETE FROM agent_events WHERE ts < ?", (cut,))
    stats["agent_events_deleted"] = cur.rowcount

    cut = (now - timedelta(days=results_days)).isoformat()
    cur = conn.execute("DELETE FROM check_results WHERE ts < ?", (cut,))
    stats["check_results_deleted"] = cur.rowcount

    # Limpa sessoes expiradas (> 30d sem atividade - casa com SESSION_IDLE_HOURS
    # de app.py). Antes era 12h; o user era deslogado durante o dia se deixasse
    # o painel aberto numa aba mas sem interagir.
    cut = (now - timedelta(days=30)).isoformat()
    cur = conn.execute("DELETE FROM sessions WHERE last_activity < ?", (cut,))
    stats["sessions_expired"] = cur.rowcount

    conn.commit()
    conn.execute("VACUUM")
    log.info("Expurgo: %s", stats)
    return stats
