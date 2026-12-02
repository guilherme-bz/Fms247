"""
Fms247 - Inicializacao do banco SQLite.
Cria o schema e aplica migracoes simples por versao.
"""

import sqlite3
import os
import logging

log = logging.getLogger("fms.database")

SCHEMA_VERSION = 4

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY
);

-- Computadores descobertos (rede + AD)
CREATE TABLE IF NOT EXISTS hosts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    hostname        TEXT NOT NULL,
    ip              TEXT,
    mac             TEXT,
    domain          TEXT,
    os              TEXT,
    ou              TEXT,
    classification  TEXT,
    source          TEXT,
    first_seen      TIMESTAMP NOT NULL,
    last_seen       TIMESTAMP,
    status          TEXT,
    manual_override INTEGER DEFAULT 0,
    notes           TEXT,
    -- Hardware info (v2): preenchido pelo agente/WMI
    manufacturer    TEXT,
    model           TEXT,
    cpu_model       TEXT,
    cpu_cores       INTEGER,
    cpu_threads     INTEGER,
    mem_total_bytes INTEGER,
    -- Sessoes (v3): JSON de usuarios logados no momento, atualizado a cada
    -- checkin de metricas. logged_users_at = quando o agente enviou o ultimo.
    logged_users    TEXT,
    logged_users_at TIMESTAMP,
    -- Vendor por MAC (v4): resolvido via ARP + OUI lookup no scan completo.
    -- NULL pra hosts em outra subnet ou sem MAC conhecido.
    mac_vendor      TEXT,
    UNIQUE(hostname)
);
CREATE INDEX IF NOT EXISTS idx_hosts_ip ON hosts(ip);
CREATE INDEX IF NOT EXISTS idx_hosts_class ON hosts(classification);

-- Checks configurados por host
CREATE TABLE IF NOT EXISTS checks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    host_id         INTEGER NOT NULL REFERENCES hosts(id) ON DELETE CASCADE,
    kind            TEXT NOT NULL,
    params_json     TEXT,
    interval_sec    INTEGER NOT NULL DEFAULT 120,
    enabled         INTEGER NOT NULL DEFAULT 1,
    last_run        TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_checks_host ON checks(host_id);

-- Resultados de checks (time-series)
CREATE TABLE IF NOT EXISTS check_results (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    check_id        INTEGER NOT NULL REFERENCES checks(id) ON DELETE CASCADE,
    ts              TIMESTAMP NOT NULL,
    status          TEXT NOT NULL,
    value_num       REAL,
    value_text      TEXT,
    raw             TEXT
);
CREATE INDEX IF NOT EXISTS idx_results_check_ts ON check_results(check_id, ts DESC);

-- Agentes instalados
CREATE TABLE IF NOT EXISTS agents (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    host_id         INTEGER NOT NULL REFERENCES hosts(id) ON DELETE CASCADE,
    token           TEXT UNIQUE NOT NULL,
    version         TEXT,
    enrolled_at     TIMESTAMP NOT NULL,
    last_checkin    TIMESTAMP,
    revoked         INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_agents_token ON agents(token);

-- Metricas do agente
CREATE TABLE IF NOT EXISTS agent_metrics (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id        INTEGER NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    ts              TIMESTAMP NOT NULL,
    metric          TEXT NOT NULL,
    value           REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_am_agent_metric_ts ON agent_metrics(agent_id, metric, ts DESC);

-- Eventos do agente
CREATE TABLE IF NOT EXISTS agent_events (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id        INTEGER NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    ts              TIMESTAMP NOT NULL,
    severity        TEXT,
    source          TEXT,
    message         TEXT
);
CREATE INDEX IF NOT EXISTS idx_ae_agent_ts ON agent_events(agent_id, ts DESC);

-- Cofre de credenciais (blob DPAPI)
CREATE TABLE IF NOT EXISTS credentials (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT UNIQUE NOT NULL,
    kind            TEXT NOT NULL,
    encrypted_blob  BLOB NOT NULL,
    created_at      TIMESTAMP NOT NULL
);

-- Usuarios do dashboard
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT UNIQUE NOT NULL,
    password_hash   TEXT NOT NULL,
    role            TEXT NOT NULL DEFAULT 'viewer',
    created_at      TIMESTAMP NOT NULL
);

-- Sessoes do dashboard
CREATE TABLE IF NOT EXISTS sessions (
    token           TEXT PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at      TIMESTAMP NOT NULL,
    last_activity   TIMESTAMP NOT NULL
);

-- Config key-value
CREATE TABLE IF NOT EXISTS config (
    key             TEXT PRIMARY KEY,
    value           TEXT
);

-- Historico de varreduras
CREATE TABLE IF NOT EXISTS scans (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at      TIMESTAMP NOT NULL,
    finished_at     TIMESTAMP,
    duration_sec    REAL,
    hosts_total     INTEGER,
    hosts_new       INTEGER,
    status          TEXT
);
"""


def connect(db_path: str) -> sqlite3.Connection:
    """Conecta e configura o SQLite."""
    conn = sqlite3.connect(db_path, check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    return conn


def init(db_path: str) -> sqlite3.Connection:
    """Cria o banco se nao existir, aplica schema e migracoes."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = connect(db_path)
    conn.executescript(SCHEMA_SQL)

    cur = conn.execute("SELECT version FROM schema_version LIMIT 1")
    row = cur.fetchone()
    if row is None:
        conn.execute("INSERT INTO schema_version(version) VALUES (?)", (SCHEMA_VERSION,))
        conn.commit()
        log.info("Schema v%d criado", SCHEMA_VERSION)
    elif row["version"] < SCHEMA_VERSION:
        _migrate(conn, from_v=row["version"], to_v=SCHEMA_VERSION)
        conn.execute("UPDATE schema_version SET version = ?", (SCHEMA_VERSION,))
        conn.commit()
        log.info("Schema atualizado para v%d", SCHEMA_VERSION)

    # Seed de config padrao
    defaults = {
        "subnets":            "192.168.2.0/24",
        "ad_enabled":         "1",
        "ad_domain":          "dominio.local",
        "ad_server":          "",
        "scan_interval_min":  "1440",
        "ping_interval_sec":  "300",
        "wmi_interval_sec":   "300",
        "retention_metrics_days":  "7",
        "retention_events_days":   "180",
        "retention_results_days":  "30",
    }
    for k, v in defaults.items():
        conn.execute(
            "INSERT OR IGNORE INTO config(key, value) VALUES (?, ?)", (k, v)
        )
    conn.commit()
    return conn


def _migrate(conn: sqlite3.Connection, from_v: int, to_v: int) -> None:
    """Aplica migracoes incrementais. Usa IF NOT EXISTS via PRAGMA pra ser idempotente."""
    log.info("Migrando schema v%d -> v%d", from_v, to_v)
    if from_v < 2:
        _add_columns_if_missing(conn, "hosts", [
            ("manufacturer",    "TEXT"),
            ("model",           "TEXT"),
            ("cpu_model",       "TEXT"),
            ("cpu_cores",       "INTEGER"),
            ("cpu_threads",     "INTEGER"),
            ("mem_total_bytes", "INTEGER"),
        ])
        log.info("Migracao v2: colunas de hardware adicionadas em hosts")
    if from_v < 3:
        _add_columns_if_missing(conn, "hosts", [
            ("logged_users",    "TEXT"),
            ("logged_users_at", "TIMESTAMP"),
        ])
        log.info("Migracao v3: colunas de sessoes adicionadas em hosts")
    if from_v < 4:
        _add_columns_if_missing(conn, "hosts", [
            ("mac_vendor", "TEXT"),
        ])
        log.info("Migracao v4: coluna mac_vendor adicionada em hosts")


def _add_columns_if_missing(conn: sqlite3.Connection, table: str, cols: list) -> None:
    """Para cada (name, sql_type), faz ALTER TABLE ADD COLUMN se nao existir."""
    existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    for name, coltype in cols:
        if name not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {coltype}")
            log.info("Coluna %s.%s adicionada", table, name)


def get_config(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM config WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_config(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO config(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
    conn.commit()
