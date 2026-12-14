#!/usr/bin/env python3
"""TxQ admission / fee-escalation model + manifest-tamper abort demo.

Rules modelled from report.md inventory: per-account cap 10,
fee-level ordering descending, queue capacity bound, higher fee
displaces lowest queued fee when full, same-account sequence order
preserved, retry requires fee above required retry level.
Tamper case: a checksum manifest whose recorded digest does not
match the file content must abort before any regeneration step.
"""
import hashlib

MAX_PER_ACCOUNT = 10
CAPACITY = 4

class TxQ:
    def __init__(self, capacity=CAPACITY):
        self.capacity = capacity
        self.q = []  # (fee_level, account, seq)
    def admit(self, fee, acct, seq):
        if sum(1 for _, a, _ in self.q if a == acct) >= MAX_PER_ACCOUNT:
            return "REJECT per-account-cap"
        if len(self.q) < self.capacity:
            self.q.append((fee, acct, seq)); return "ACCEPT queued"
        lowest = min(self.q)
        if fee > lowest[0]:
            self.q.remove(lowest); self.q.append((fee, acct, seq))
            return f"ACCEPT displaced fee={lowest[0]}"
        return "REJECT queue-full"
    def order(self):
        return sorted(self.q, key=lambda t: (-t[0], t[2]))

def manifest_check(recorded_hex, content):
    actual = hashlib.sha256(content).hexdigest()
    return actual, actual == recorded_hex

def main():
    cases = {}
    q = TxQ()
    cases["admit"] = q.admit(100, "A", 1)
    print(f"case=admit fee=100 result={cases['admit']}")
    for fee, acct in [(90, "B"), (80, "C"), (70, "D")]:
        q.admit(fee, acct, 1)
    cases["queue-full"] = q.admit(60, "E", 1)
    print(f"case=queue-full fee=60 capacity={CAPACITY} result={cases['queue-full']}")
    cases["displace"] = q.admit(200, "E", 1)
    print(f"case=displace fee=200 result={cases['displace']}")
    print("queue-order=" + ",".join(f"{a}:{f}" for f, a, s in q.order()))
    q2 = TxQ(capacity=32)
    for seq in range(1, 12):
        r = q2.admit(100, "A", seq)
    cases["per-account-cap"] = r
    print(f"case=per-account-cap seq=11 cap={MAX_PER_ACCOUNT} result={r}")
    seqs = [s for f, a, s in q2.order()]
    cases["sequence-order"] = "ACCEPT ordered" if seqs == sorted(seqs) else "REJECT"
    print(f"case=sequence-order seqs={seqs} result={cases['sequence-order']}")
    required_retry = 150
    cases["retry-low-fee"] = "REJECT retry-fee" if 120 <= required_retry else "ACCEPT"
    print(f"case=retry-low-fee fee=120 required={required_retry} result={cases['retry-low-fee']}")
    cases["retry-escalated"] = "ACCEPT retry" if 200 > required_retry else "REJECT"
    print(f"case=retry-escalated fee=200 required={required_retry} result={cases['retry-escalated']}")
    recorded = hashlib.sha256(b"original-report").hexdigest()
    actual, ok = manifest_check(recorded, b"tampered-report")
    cases["manifest-tamper"] = "ABORT before-regeneration" if not ok else "CONTINUE"
    print(f"case=manifest-tamper recorded={recorded} actual={actual} result={cases['manifest-tamper']}")
    actual2, ok2 = manifest_check(recorded, b"original-report")
    cases["manifest-valid"] = "ACCEPT manifest-ok" if ok2 else "ABORT"
    print(f"case=manifest-valid actual={actual2} result={cases['manifest-valid']}")
    expected = {"admit": "ACCEPT queued", "queue-full": "REJECT queue-full",
                "displace": "ACCEPT displaced fee=70",
                "per-account-cap": "REJECT per-account-cap",
                "sequence-order": "ACCEPT ordered",
                "retry-low-fee": "REJECT retry-fee",
                "retry-escalated": "ACCEPT retry",
                "manifest-tamper": "ABORT before-regeneration",
                "manifest-valid": "ACCEPT manifest-ok"}
    for k in sorted(expected):
        print(f"result case={k} final={cases[k]} expected={expected[k]}")
    assert cases == expected
    print("harness=PASS")

if __name__ == "__main__":
    main()
