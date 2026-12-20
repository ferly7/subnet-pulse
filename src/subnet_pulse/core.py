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
Validation is strict: wrong types, negative amounts, non-finite numbers,
duplicate UIDs and out-of-range ratios raise ValueError with the exact
field path, so a malformed export fails loudly instead of silently
producing a wrong health score.
No wallet, no keys, no signing — read-only analytics.
"""
from __future__ import annotations
import math
import statistics
from dataclasses import dataclass, field

def _num(value, path: str, *, minimum: float = 0.0, maximum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{path}: expected a number, got {type(value).__name__}")
    v = float(value)
    if not math.isfinite(v):
        raise ValueError(f"{path}: value must be finite, got {value!r}")
    if v < minimum:
        raise ValueError(f"{path}: value {v} is below minimum {minimum}")
    if maximum is not None and v > maximum:
        raise ValueError(f"{path}: value {v} exceeds maximum {maximum}")
    return v

def _int(value, path: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{path}: expected an integer, got {type(value).__name__}")
    if value < minimum:
        raise ValueError(f"{path}: value {value} is below minimum {minimum}")
    return value

def _bool(value, path: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{path}: expected true/false, got {type(value).__name__}")
    return value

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
    def from_dict(cls, d: dict, index: int = 0) -> "Neuron":
        base = f"neurons[{index}]"
        if not isinstance(d, dict):
            raise ValueError(f"{base}: expected an object, got {type(d).__name__}")
        if "uid" not in d:
            raise ValueError(f"{base}.uid: missing required field")
        hotkey = d.get("hotkey", "")
        if not isinstance(hotkey, str):
            raise ValueError(f"{base}.hotkey: expected a string")
        return cls(
            uid=_int(d["uid"], f"{base}.uid"), hotkey=hotkey,
            stake=_num(d.get("stake", 0), f"{base}.stake"),
            incentive=_num(d.get("incentive", 0), f"{base}.incentive", maximum=1.0),
            emission=_num(d.get("emission", 0), f"{base}.emission"),
            trust=_num(d.get("trust", 0), f"{base}.trust", maximum=1.0),
            consensus=_num(d.get("consensus", 0), f"{base}.consensus", maximum=1.0),
            validator_permit=_bool(d.get("validator_permit", False), f"{base}.validator_permit"),
            active=_bool(d.get("active", False), f"{base}.active"),
            last_update=_int(d.get("last_update", 0), f"{base}.last_update"),
            rank=_num(d.get("rank", 0), f"{base}.rank", maximum=1.0),
        )

@dataclass
class Snapshot:
    netuid: int
    block: int
    captured_at: str = ""
    neurons: list = field(default_factory=list)
    note: str = ""

    @classmethod
    def from_dict(cls, d: dict) -> "Snapshot":
        if not isinstance(d, dict):
            raise ValueError(f"snapshot: expected a JSON object, got {type(d).__name__}")
        if "neurons" not in d:
            raise ValueError("snapshot missing 'neurons' list")
        if not isinstance(d["neurons"], list):
            raise ValueError("neurons: expected a list")
        if not d["neurons"]:
            raise ValueError("neurons: list is empty")
        neurons = [Neuron.from_dict(n, i) for i, n in enumerate(d["neurons"])]
        seen: set[int] = set()
        for n in neurons:
            if n.uid in seen:
                raise ValueError(f"neurons: duplicate uid {n.uid}")
            seen.add(n.uid)
        block = _int(d.get("block", 0), "block")
        for n in neurons:
            if block and n.last_update > block:
                raise ValueError(
                    f"neurons: uid {n.uid} last_update {n.last_update} is after snapshot block {block}")
        captured = d.get("captured_at", "")
        if not isinstance(captured, str):
            raise ValueError("captured_at: expected a string")
        note = d.get("note", "")
        if not isinstance(note, str):
            raise ValueError("note: expected a string")
        return cls(netuid=_int(d.get("netuid", 0), "netuid"), block=block,
                   captured_at=captured, neurons=neurons, note=note)

def validate_snapshot(d: dict) -> dict:
    """Validate a raw snapshot dict; returns a small summary or raises ValueError."""
    snap = Snapshot.from_dict(d)
    return {"valid": True, "netuid": snap.netuid, "block": snap.block,
            "neurons": len(snap.neurons),
            "validators": sum(1 for n in snap.neurons if n.validator_permit),
            "active": sum(1 for n in snap.neurons if n.active),
            "synthetic_fixture": "synthetic" in snap.note.lower()}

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

def median(values) -> float:
    xs = [v for v in values]
    return float(statistics.median(xs)) if xs else 0.0

def grade(score: float) -> str:
    if score >= 90: return "A"
    if score >= 80: return "B"
    if score >= 70: return "C"
    if score >= 60: return "D"
    return "F"

STALE_BLOCKS = 7200  # ~24h at 12s/block

def analyze(snap: Snapshot, stale_blocks: int = STALE_BLOCKS) -> dict:
    if stale_blocks < 0:
        raise ValueError("stale_blocks must be >= 0")
    ns = snap.neurons
    n = len(ns)
    if n == 0:
        raise ValueError("snapshot has zero neurons")
    active = [x for x in ns if x.active]
    validators = [x for x in ns if x.validator_permit]
    miners = [x for x in ns if not x.validator_permit]
    stale = [x for x in ns if snap.block and x.last_update
             and snap.block - x.last_update > stale_blocks]
    zero_incentive_active = [x for x in active if x.incentive == 0]
    divergent = [x for x in validators if x.consensus - x.trust > 0.3]
    total_stake = sum(x.stake for x in ns)
    validator_stake = sum(x.stake for x in validators)
    metrics = {
        "netuid": snap.netuid, "block": snap.block, "neurons": n,
        "active": len(active), "active_ratio": round(len(active) / n, 4),
        "validators": len(validators), "miners": len(miners),
        "validator_ratio": round(len(validators) / n, 4),
        "total_stake": round(total_stake, 4),
        "validator_stake_share": round(validator_stake / total_stake, 4) if total_stake else 0.0,
        "stake_hhi": round(hhi([x.stake for x in ns]), 4),
        "stake_gini": round(gini([x.stake for x in ns]), 4),
        "stake_top5_share": round(top_share([x.stake for x in ns]), 4),
        "stake_top1_share": round(top_share([x.stake for x in ns], 1), 4),
        "stake_median": round(median([x.stake for x in ns]), 4),
        "incentive_hhi": round(hhi([x.incentive for x in ns]), 4),
        "incentive_gini": round(gini([x.incentive for x in ns]), 4),
        "incentive_top5_share": round(top_share([x.incentive for x in ns]), 4),
        "incentive_median": round(median([x.incentive for x in ns]), 6),
        "emission_hhi": round(hhi([x.emission for x in ns]), 4),
        "emission_gini": round(gini([x.emission for x in ns]), 4),
        "emission_top5_share": round(top_share([x.emission for x in ns]), 4),
        "emission_top1_share": round(top_share([x.emission for x in ns], 1), 4),
        "emission_median": round(median([x.emission for x in ns]), 6),
        "total_emission": round(sum(x.emission for x in ns), 4),
        "trust_median": round(median([x.trust for x in validators]), 4) if validators else 0.0,
        "consensus_median": round(median([x.consensus for x in validators]), 4) if validators else 0.0,
        "stale_neurons": len(stale),
        "stale_ratio": round(len(stale) / n, 4),
        "zero_incentive_active": len(zero_incentive_active),
        "divergent_validators": len(divergent),
    }
    alerts: list[dict] = []
    def alert(severity: str, code: str, detail: str):
        alerts.append({"severity": severity, "code": code, "detail": detail})
    if metrics["active_ratio"] < 0.3:
        alert("critical", "LOW_ACTIVITY", f"active_ratio={metrics['active_ratio']} (<0.30)")
    elif metrics["active_ratio"] < 0.5:
        alert("warning", "LOW_ACTIVITY", f"active_ratio={metrics['active_ratio']} (<0.50)")
    if metrics["validators"] == 0:
        alert("critical", "NO_VALIDATORS", "no validator permits in snapshot")
    elif metrics["validators"] < 4:
        alert("warning", "FEW_VALIDATORS", f"validators={metrics['validators']} (<4)")
    if metrics["stake_top5_share"] > 0.9:
        alert("critical", "STAKE_CONCENTRATION", f"top5={metrics['stake_top5_share']} (>0.90)")
    elif metrics["stake_top5_share"] > 0.8:
        alert("warning", "STAKE_CONCENTRATION", f"top5={metrics['stake_top5_share']} (>0.80)")
    if metrics["incentive_top5_share"] > 0.8:
        alert("warning", "INCENTIVE_CONCENTRATION", f"top5={metrics['incentive_top5_share']} (>0.80)")
    if metrics["emission_top5_share"] > 0.8:
        alert("warning", "EMISSION_CONCENTRATION", f"top5={metrics['emission_top5_share']} (>0.80)")
    if metrics["validator_stake_share"] > 0.95 and validators:
        alert("info", "VALIDATOR_STAKE_DOMINANT", f"validator_stake_share={metrics['validator_stake_share']} (>0.95)")
    if stale:
        sev = "critical" if metrics["stale_ratio"] > 0.5 else "warning"
        alert(sev, "STALE_NEURONS", f"count={len(stale)} uids={[x.uid for x in stale[:10]]}")
    if divergent:
        alert("warning", "DIVERGENT_VALIDATORS",
              f"uids={[x.uid for x in divergent[:10]]} (consensus-trust>0.3)")
    if zero_incentive_active and len(zero_incentive_active) > 0.5 * max(len(active), 1):
        alert("warning", "MOST_ACTIVE_UNPAID",
              f"zero_incentive_active={len(zero_incentive_active)}/{len(active)}")
    # Deterministic health score 0-100, documented weights, with breakdown.
    components = {
        "activity": round(-30 * (1 - metrics["active_ratio"]), 2),
        "stake_concentration": round(-20 * metrics["stake_hhi"], 2),
        "incentive_concentration": round(-20 * metrics["incentive_hhi"], 2),
        "emission_concentration": round(-10 * metrics["emission_hhi"], 2),
        "stale": round(-min(10, 10 * len(stale) / n), 2),
        "divergent_validators": round(-min(10, 5 * len(divergent)), 2),
    }
    score = max(0.0, min(100.0, 100.0 + sum(components.values())))
    metrics["health_score"] = round(score, 1)
    metrics["grade"] = grade(score)
    metrics["score_components"] = components
    metrics["alerts"] = alerts
    metrics["alert_counts"] = {
        sev: sum(1 for a in alerts if a["severity"] == sev)
        for sev in ("critical", "warning", "info")}
    return metrics

def diff(old: Snapshot, new: Snapshot, top: int = 5) -> dict:
    if old.netuid != new.netuid:
        raise ValueError(f"netuid mismatch: {old.netuid} vs {new.netuid}")
    o = {x.uid: x for x in old.neurons}
    nw = {x.uid: x for x in new.neurons}
    joined = sorted(set(nw) - set(o))
    left = sorted(set(o) - set(nw))
    movers = []
    for uid in set(o) & set(nw):
        di = nw[uid].incentive - o[uid].incentive
        ds = nw[uid].stake - o[uid].stake
        de = nw[uid].emission - o[uid].emission
        if di or ds or de:
            movers.append({"uid": uid, "incentive_delta": round(di, 6),
                           "stake_delta": round(ds, 4),
                           "emission_delta": round(de, 6)})
    movers.sort(key=lambda m: abs(m["incentive_delta"]), reverse=True)
    before, after = analyze(old), analyze(new)
    codes_before = {a["code"] for a in before["alerts"]}
    codes_after = {a["code"] for a in after["alerts"]}
    return {"netuid": new.netuid, "from_block": old.block, "to_block": new.block,
            "block_delta": new.block - old.block,
            "joined_uids": joined, "left_uids": left,
            "joined_count": len(joined), "left_count": len(left),
            "top_incentive_movers": movers[:top],
            "health_before": before["health_score"],
            "health_after": after["health_score"],
            "health_delta": round(after["health_score"] - before["health_score"], 1),
            "grade_before": before["grade"], "grade_after": after["grade"],
            "active_before": before["active"], "active_after": after["active"],
            "active_delta": after["active"] - before["active"],
            "validators_before": before["validators"],
            "validators_after": after["validators"],
            "validator_delta": after["validators"] - before["validators"],
            "neurons_before": before["neurons"], "neurons_after": after["neurons"],
            "stake_top5_before": before["stake_top5_share"],
            "stake_top5_after": after["stake_top5_share"],
            "alerts_new": sorted(codes_after - codes_before),
            "alerts_resolved": sorted(codes_before - codes_after),
            "alerts_persistent": sorted(codes_before & codes_after)}

_ICON = {"critical": "🛑", "warning": "⚠️", "info": "ℹ️"}

def render_markdown(m: dict) -> str:
    lines = [f"# Subnet Pulse — SN{m['netuid']} @ block {m['block']}",
             f"\n**Health score: {m['health_score']}/100 (grade {m['grade']})**\n",
             "| Metric | Value |", "|---|---|"]
    skip = ("alerts", "health_score", "grade", "netuid", "block",
            "score_components", "alert_counts")
    for k, v in m.items():
        if k not in skip:
            lines.append(f"| {k} | {v} |")
    lines.append("\n## Score components (deductions from 100)")
    lines.append("| Component | Points |")
    lines.append("|---|---|")
    for k, v in m["score_components"].items():
        lines.append(f"| {k} | {v} |")
    lines.append("\n## Alerts")
    if m["alerts"]:
        for a in m["alerts"]:
            lines.append(f"- {_ICON.get(a['severity'], '•')} [{a['severity']}] {a['code']} {a['detail']}")
    else:
        lines.append("- ✅ none")
    return "\n".join(lines) + "\n"
