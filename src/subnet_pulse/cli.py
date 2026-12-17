"""CLI: subnet-pulse analyze|diff|chain [--json]"""
from __future__ import annotations
import argparse, json, sys
from .core import Snapshot, analyze, diff, render_markdown
from .rpc import chain_health

def _load(path: str) -> Snapshot:
    with open(path) as f:
        return Snapshot.from_dict(json.load(f))

def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="subnet-pulse",
        description="Bittensor subnet health & anomaly CLI (read-only, no wallet)")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze", help="health report for one snapshot")
    a.add_argument("snapshot"); a.add_argument("--json", action="store_true")
    a.add_argument("--stale-blocks", type=int, default=7200)
    d = sub.add_parser("diff", help="diff two snapshots (joined/left/movers)")
    d.add_argument("old"); d.add_argument("new")
    c = sub.add_parser("chain", help="live public-RPC chain health probe")
    c.add_argument("--endpoint", default=None); c.add_argument("--timeout", type=float, default=10)
    args = p.parse_args(argv)
    try:
        if args.cmd == "analyze":
            m = analyze(_load(args.snapshot), stale_blocks=args.stale_blocks)
            print(json.dumps(m, indent=2) if args.json else render_markdown(m))
        elif args.cmd == "diff":
            print(json.dumps(diff(_load(args.old), _load(args.new)), indent=2))
        elif args.cmd == "chain":
            print(json.dumps(chain_health(args.endpoint, args.timeout), indent=2))
    except (OSError, ValueError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr); return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
