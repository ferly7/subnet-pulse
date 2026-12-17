"""Deterministic subnet-health analytics over a metagraph snapshot.

Snapshot schema (JSON):
{
  "netuid": 1, "block": 9700000, "captured_at": "2026-12-17T04:00:00Z",
  "neurons": [
    {"uid":0,"hotkey":"5...","stake":123.4,"incentive":0.01,
     "emission":0.5,"trust":0.9,"consensus":0.8,"validator_permit":true,
     "active":true,"last_update":9699900,"rank":0.02}
  ]
}
All fields except uid are optional; missing values default to 0/False.
No wallet, no keys, no signing — read-only analytics.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field

@dataclass
class Neuron:
    uid: int
    hotkey: str = ""
    stake: float = 0.0
    incentive: float = 0.0
    emission: float = 0.0
    trust: float = 0.0
    consensus: float = 0.0
    validator_permit: bool = False
    active: bool = False
    last_update: int = 0
    rank: float = 0.0

    @classmethod
    def from_dict(cls, d: dict) -> "Neuron":
        return cls(
            uid=int(d["uid"]), hotkey=str(d.get("hotkey", "")),
            stake=float(d.get("stake", 0) or 0),
            incentive=float(d.get("incentive", 0) or 0),
            emission=float(d.get("emission", 0) or 0),
            trust=float(d.get("trust", 0) or 0),
            consensus=float(d.get("consensus", 0) or 0),
            validator_permit=bool(d.get("validator_permit", False)),
            active=bool(d.get("active", False)),
            last_update=int(d.get("last_update", 0) or 0),
            rank=float(d.get("rank", 0) or 0),
        )

@dataclass
class Snapshot:
    netuid: int
    block: int
    captured_at: str = ""
    neurons: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "Snapshot":
        if "neurons" not in d:
            raise ValueError("snapshot missing 'neurons' list")
        return cls(netuid=int(d.get("netuid", 0)), block=int(d.get("block", 0)),
                   captured_at=str(d.get("captured_at", "")),
                   neurons=[Neuron.from_dict(n) for n in d["neurons"]])

def hhi(values) -> float:
    """Herfindahl-Hirschman index of shares, 0..1 (1 = one holder)."""
    total = sum(values)
    if total <= 0:
        return 0.0
    return sum((v / total) ** 2 for v in values)

def gini(values) -> float:
    xs = sorted(v for v in values if v >= 0)
    n = len(xs)
    if n == 0 or sum(xs) == 0:
        return 0.0
    cum = sum((i + 1) * x for i, x in enumerate(xs))
    return (2 * cum) / (n * sum(xs)) - (n + 1) / n

def top_share(values, k: int = 5) -> float:
    total = sum(values)
    if total <= 0:
        return 0.0
    return sum(sorted(values, reverse=True)[:k]) / total

STALE_BLOCKS = 7200  # ~24h at 12s/block

def analyze(snap: Snapshot, stale_blocks: int = STALE_BLOCKS) -> dict:
    ns = snap.neurons
    n = len(ns)
    if n == 0:
        raise ValueError("snapshot has zero neurons")
    active = [x for x in ns if x.active]
    validators = [x for x in ns if x.validator_permit]
    stale = [x for x in ns if snap.block and x.last_update
             and snap.block - x.last_update > stale_blocks]
    zero_incentive_active = [x for x in active if x.incentive == 0]
    # trust far below consensus = possible weight-copying / divergence flag
    divergent = [x for x in validators if x.consensus - x.trust > 0.3]
    metrics = {
        "netuid": snap.netuid, "block": snap.block, "neurons": n,
        "active": len(active), "active_ratio": round(len(active) / n, 4),
        "validators": len(validators),
        "total_stake": round(sum(x.stake for x in ns), 4),
        "stake_hhi": round(hhi([x.stake for x in ns]), 4),
        "stake_gini": round(gini([x.stake for x in ns]), 4),
        "stake_top5_share": round(top_share([x.stake for x in ns]), 4),
        "incentive_hhi": round(hhi([x.incentive for x in ns]), 4),
        "incentive_top5_share": round(top_share([x.incentive for x in ns]), 4),
        "emission_top5_share": round(top_share([x.emission for x in ns]), 4),
        "stale_neurons": len(stale),
        "zero_incentive_active": len(zero_incentive_active),
        "divergent_validators": len(divergent),
    }
    alerts = []
    if metrics["active_ratio"] < 0.5:
        alerts.append(f"LOW_ACTIVITY active_ratio={metrics['active_ratio']} (<0.50)")
    if metrics["validators"] < 4:
        alerts.append(f"FEW_VALIDATORS validators={metrics['validators']} (<4)")
    if metrics["stake_top5_share"] > 0.8:
        alerts.append(f"STAKE_CONCENTRATION top5={metrics['stake_top5_share']} (>0.80)")
    if metrics["incentive_top5_share"] > 0.8:
        alerts.append(f"INCENTIVE_CONCENTRATION top5={metrics['incentive_top5_share']} (>0.80)")
    if stale:
        alerts.append(f"STALE_NEURONS count={len(stale)} uids={[x.uid for x in stale[:10]]}")
    if divergent:
        alerts.append(f"DIVERGENT_VALIDATORS uids={[x.uid for x in divergent[:10]]} (consensus-trust>0.3)")
    if zero_incentive_active and len(zero_incentive_active) > 0.5 * max(len(active), 1):
        alerts.append(f"MOST_ACTIVE_UNPAID zero_incentive_active={len(zero_incentive_active)}/{len(active)}")
    # Deterministic health score 0-100, documented weights.
    score = 100.0
    score -= 30 * (1 - metrics["active_ratio"])
    score -= 20 * metrics["stake_hhi"]
    score -= 20 * metrics["incentive_hhi"]
    score -= min(15, 15 * len(stale) / n)
    score -= min(15, 5 * len(divergent))
    metrics["health_score"] = round(max(0.0, min(100.0, score)), 1)
    metrics["alerts"] = alerts
    return metrics

def diff(old: Snapshot, new: Snapshot, top: int = 5) -> dict:
    o = {x.uid: x for x in old.neurons}
    nw = {x.uid: x for x in new.neurons}
    joined = sorted(set(nw) - set(o))
    left = sorted(set(o) - set(nw))
    movers = []
    for uid in set(o) & set(nw):
        di = nw[uid].incentive - o[uid].incentive
        ds = nw[uid].stake - o[uid].stake
        if di or ds:
            movers.append({"uid": uid, "incentive_delta": round(di, 6),
                           "stake_delta": round(ds, 4)})
    movers.sort(key=lambda m: abs(m["incentive_delta"]), reverse=True)
    return {"netuid": new.netuid, "from_block": old.block, "to_block": new.block,
            "joined_uids": joined, "left_uids": left,
            "top_incentive_movers": movers[:top],
            "health_before": analyze(old)["health_score"],
            "health_after": analyze(new)["health_score"]}

def render_markdown(m: dict) -> str:
    lines = [f"# Subnet Pulse — SN{m['netuid']} @ block {m['block']}",
             f"\n**Health score: {m['health_score']}/100**\n",
             "| Metric | Value |", "|---|---|"]
    for k, v in m.items():
        if k not in ("alerts", "health_score", "netuid", "block"):
            lines.append(f"| {k} | {v} |")
    lines.append("\n## Alerts")
    lines += [f"- ⚠️ {a}" for a in m["alerts"]] or ["- ✅ none"]
    return "\n".join(lines) + "\n"
