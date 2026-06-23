import sqlite3

class DatabaseManager:
    def __init__(self, db_path="netmon.db"):
        self.db_path = db_path
        self.conn = None

    def initialize_sync(self):
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self._create_tables()

    def _create_tables(self):
        c = self.conn
        c.execute("""CREATE TABLE IF NOT EXISTS targets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hostname TEXT,
            address TEXT,
            group_name TEXT DEFAULT 'CUSTOM',
            enabled INTEGER DEFAULT 1,
            notes TEXT DEFAULT '',
            ping_rate_ms INTEGER DEFAULT 1000,
            port INTEGER DEFAULT 80,
            protocol TEXT DEFAULT 'ICMP',
            resolved_ipv4 TEXT,
            resolved_ipv6 TEXT
        )""")
        try:
            c.execute("ALTER TABLE targets ADD COLUMN port INTEGER DEFAULT 80")
        except:
            pass
        try:
            c.execute("ALTER TABLE targets ADD COLUMN protocol TEXT DEFAULT 'ICMP'")
        except:
            pass
        c.commit()

    def get_all_targets_sync(self):
        c = self.conn.execute(
            "SELECT id, hostname, address, group_name, enabled, notes, ping_rate_ms, port, protocol, resolved_ipv4, resolved_ipv6 FROM targets"
        )
        return c.fetchall()