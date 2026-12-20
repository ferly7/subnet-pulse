"""CLI: subnet-pulse analyze|diff|validate|chain [--json]

Exit codes: 0 ok · 1 input/RPC error · 2 health below --fail-under
(useful as a CI / cron gate).
"""
from __future__ import annotations
import argparse, json, sys
from .core import Snapshot, analyze, diff, render_markdown, validate_snapshot
from .rpc import RpcError, chain_health

def _load_raw(path: str) -> dict:
    """Load snapshot JSON from a file, or stdin when path is '-'."""
    try:
        text = sys.stdin.read() if path == "-" else open(path).read()
    except OSError as e:
        raise ValueError(f"cannot read {path}: {e.strerror or e}") from None
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        where = "stdin" if path == "-" else path
        raise ValueError(f"{where}: invalid JSON ({e.msg} at line {e.lineno})") from None

def _load(path: str) -> Snapshot:
    return Snapshot.from_dict(_load_raw(path))

def _emit(text: str, output: str | None) -> None:
    if output:
        try:
            with open(output, "w") as f:
                f.write(text if text.endswith("\n") else text + "\n")
        except OSError as e:
            raise ValueError(f"cannot write {output}: {e.strerror or e}") from None
    else:
        print(text, end="" if text.endswith("\n") else "\n")

def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="subnet-pulse",
        description="Bittensor subnet health & anomaly CLI (read-only, no wallet)")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze", help="health report for one snapshot ('-' = stdin)")
    a.add_argument("snapshot"); a.add_argument("--json", action="store_true")
    a.add_argument("--stale-blocks", type=int, default=7200)
    a.add_argument("--fail-under", type=float, default=None, metavar="SCORE",
                   help="exit 2 if health score is below SCORE (CI/cron gate)")
    a.add_argument("--output", "-o", default=None, help="write report to this file")
    d = sub.add_parser("diff", help="diff two snapshots (joined/left/movers/alerts)")
    d.add_argument("old"); d.add_argument("new")
    d.add_argument("--top", type=int, default=5)
    d.add_argument("--output", "-o", default=None)
    v = sub.add_parser("validate", help="validate a snapshot file ('-' = stdin)")
    v.add_argument("snapshot")
    c = sub.add_parser("chain", help="live public-RPC chain health probe")
    c.add_argument("--endpoint", default=None); c.add_argument("--timeout", type=float, default=10)
    c.add_argument("--output", "-o", default=None)
    args = p.parse_args(argv)
    try:
        if args.cmd == "analyze":
            if args.fail_under is not None and not 0 <= args.fail_under <= 100:
                raise ValueError("--fail-under must be between 0 and 100")
            m = analyze(_load(args.snapshot), stale_blocks=args.stale_blocks)
            _emit(json.dumps(m, indent=2) if args.json else render_markdown(m), args.output)
            if args.fail_under is not None and m["health_score"] < args.fail_under:
                print(f"health {m['health_score']} is below --fail-under {args.fail_under}",
                      file=sys.stderr)
                return 2
        elif args.cmd == "diff":
            _emit(json.dumps(diff(_load(args.old), _load(args.new), top=args.top), indent=2),
                  args.output)
        elif args.cmd == "validate":
            print(json.dumps(validate_snapshot(_load_raw(args.snapshot)), indent=2))
        elif args.cmd == "chain":
            _emit(json.dumps(chain_health(args.endpoint, args.timeout), indent=2), args.output)
    except (ValueError, RpcError) as e:
        print(f"error: {e}", file=sys.stderr); return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
