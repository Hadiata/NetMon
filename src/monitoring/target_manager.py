from src.models.target import Target, TargetGroup, PingProtocol

class TargetManager:
    def __init__(self, db):
        self.db = db
        self.targets = {}

    def load_targets_sync(self):
        rows = self.db.get_all_targets_sync()
        for r in rows:
            t = Target(
                id=r[0], hostname=r[1], address=r[2],
                group=TargetGroup[r[3]] if r[3] in TargetGroup.__members__ else TargetGroup.CUSTOM,
                enabled=bool(r[4]), notes=r[5] if len(r) > 5 else "",
                ping_rate_ms=r[6] if len(r) > 6 else 1000,
                port=r[7] if len(r) > 7 else 80,
                protocol=PingProtocol(r[8]) if r[8] in ['ICMP','TCP'] else PingProtocol.ICMP,
                resolved_ipv4=r[9] if len(r) > 9 else None,
                resolved_ipv6=r[10] if len(r) > 10 else None
            )
            self.targets[t.id] = t

    def get_all_enabled(self):
        return [t for t in self.targets.values() if t.enabled]

    def get_target(self, tid):
        return self.targets.get(tid)

    def add_target(self, hostname, address, group, port=80, rate=1000, protocol='ICMP'):
        cur = self.db.conn.cursor()
        cur.execute(
            "INSERT INTO targets (hostname, address, group_name, enabled, ping_rate_ms, port, protocol) VALUES (?,?,?,1,?,?,?)",
            (hostname, address, group.value if isinstance(group, TargetGroup) else group, rate, port, protocol)
        )
        self.db.conn.commit()
        tid = cur.lastrowid
        t = Target(
            id=tid, hostname=hostname, address=address,
            group=group if isinstance(group, TargetGroup) else TargetGroup.CUSTOM,
            enabled=True, ping_rate_ms=rate, port=port,
            protocol=PingProtocol(protocol) if protocol in ['ICMP','TCP'] else PingProtocol.ICMP
        )
        self.targets[tid] = t
        return t

    def update_target(self, tid, hostname, address, protocol, port):
        target = self.targets.get(tid)
        if not target:
            return
        target.hostname = hostname
        target.address = address
        target.protocol = PingProtocol(protocol)
        target.port = port
        c = self.db.conn.cursor()
        c.execute("UPDATE targets SET hostname=?, address=?, protocol=?, port=? WHERE id=?",
                  (hostname, address, protocol, port, tid))
        self.db.conn.commit()

    def delete_target(self, tid):
        if tid in self.targets:
            self.db.conn.execute("DELETE FROM targets WHERE id=?", (tid,))
            self.db.conn.commit()
            del self.targets[tid]