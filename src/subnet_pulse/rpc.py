"""Optional live chain-health probe against a public Subtensor RPC.

Read-only JSON-RPC (system_health / chain_getHeader /
chain_getFinalizedHead / state_getRuntimeVersion). No wallet, no key.
Default endpoint is the public Finney entrypoint; override with
--endpoint or SUBNET_PULSE_RPC. All network/HTTP/JSON failures are
wrapped in RpcError with a clean, actionable message — never a raw
traceback for the operator.
"""
from __future__ import annotations
import json, os, time, urllib.error, urllib.request

DEFAULT = "https://entrypoint-finney.opentensor.ai:443"

class RpcError(RuntimeError):
    """Clean, user-facing RPC failure."""

def _call(endpoint: str, method: str, params=None, timeout: float = 10.0):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                       "params": params or []}).encode()
    req = urllib.request.Request(endpoint, data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        raise RpcError(f"{method}: endpoint returned HTTP {e.code} ({endpoint})") from None
    except urllib.error.URLError as e:
        raise RpcError(f"{method}: cannot reach {endpoint} ({e.reason})") from None
    except TimeoutError:
        raise RpcError(f"{method}: timed out after {timeout}s ({endpoint})") from None
    except OSError as e:
        raise RpcError(f"{method}: network error talking to {endpoint} ({e})") from None
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise RpcError(f"{method}: endpoint returned non-JSON response ({endpoint})") from None
    if not isinstance(data, dict):
        raise RpcError(f"{method}: unexpected response shape from {endpoint}")
    if data.get("error"):
        err = data["error"]
        msg = err.get("message", err) if isinstance(err, dict) else err
        raise RpcError(f"{method}: RPC error: {msg}")
    if "result" not in data:
        raise RpcError(f"{method}: response missing 'result' from {endpoint}")
    return data["result"], round((time.time() - t0) * 1000, 1)

def chain_health(endpoint: str | None = None, timeout: float = 10.0) -> dict:
    if timeout <= 0:
        raise RpcError("timeout must be > 0 seconds")
    ep = endpoint or os.environ.get("SUBNET_PULSE_RPC", DEFAULT)
    if not ep.startswith(("https://", "http://", "wss://", "ws://")):
        raise RpcError(f"endpoint must start with https:// or http://, got {ep!r}")
    if ep.startswith(("ws://", "wss://")):
        raise RpcError("websocket endpoints are not supported by this probe; use the https:// entrypoint")
    health, ms1 = _call(ep, "system_health", timeout=timeout)
    header, ms2 = _call(ep, "chain_getHeader", timeout=timeout)
    finalized, ms3 = _call(ep, "chain_getFinalizedHead", timeout=timeout)
    version, ms4 = _call(ep, "state_getRuntimeVersion", timeout=timeout)
    head_block = None
    if isinstance(header, dict) and isinstance(header.get("number"), str):
        try:
            head_block = int(header["number"], 16)
        except ValueError:
            raise RpcError("chain_getHeader: unparseable block number") from None
    return {"endpoint": ep,
            "peers": (health or {}).get("peers") if isinstance(health, dict) else None,
            "is_syncing": (health or {}).get("isSyncing") if isinstance(health, dict) else None,
            "head_block": head_block, "finalized_head": finalized,
            "spec_name": (version or {}).get("specName") if isinstance(version, dict) else None,
            "spec_version": (version or {}).get("specVersion") if isinstance(version, dict) else None,
            "latency_ms": {"system_health": ms1, "chain_getHeader": ms2,
                           "chain_getFinalizedHead": ms3,
                           "state_getRuntimeVersion": ms4}}
