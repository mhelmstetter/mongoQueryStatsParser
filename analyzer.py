"""
MongoDB Query Metrics Analyzer - Analysis Module
"""
from collections import defaultdict
from typing import Dict, List


def _get_entries(data) -> List[Dict]:
    """Extract the list of query stat entries from either input format.

    Accepts:
      - The collect_stats.py format: {"entries": [...]}
      - The legacy mongosh cursor format: {"cursor": {"firstBatch": [...]}}
      - A raw list

    Raises ValueError for unrecognised structures so callers fail loudly.
    """
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        if "entries" in data:
            return data["entries"]
        if "cursor" in data and "firstBatch" in data["cursor"]:
            return data["cursor"]["firstBatch"]
    raise ValueError(
        "Unrecognised input format: expected a list of entries, "
        '{"entries": [...]}, or {"cursor": {"firstBatch": [...]}}'
    )


def _get_field_names(obj: Dict, prefix="") -> List[str]:
    """Recursively collect filter field names, skipping operator keys."""
    names = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key.startswith("$"):
                if key in ("$and", "$or", "$nor"):
                    for item in value:
                        names.extend(_get_field_names(item, prefix))
                continue
            full = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict) and any(k.startswith("$") for k in value):
                names.append(full)
            names.extend(_get_field_names(value, full))
    elif isinstance(obj, list):
        for item in obj:
            names.extend(_get_field_names(item, prefix))
    return names


def _extract_field_names(query_shape: Dict) -> List[str]:
    """Return sorted, deduplicated filter field names for display."""
    command = query_shape.get("command", "")
    if command == "find":
        raw = _get_field_names(query_shape.get("filter", {}))
    else:
        raw = []
        for stage in query_shape.get("pipeline", []):
            if "$match" in stage:
                raw = _get_field_names(stage["$match"])
                break
    return sorted(set(raw))


def _ns_string(ns) -> str:
    if isinstance(ns, dict) and "db" in ns and "coll" in ns:
        return f"{ns['db']}.{ns['coll']}"
    return str(ns) if ns else ""


def _sum_metric(metric: Dict, key: str) -> int:
    return metric.get(key, {}).get("sum", 0)


def analyze_metrics(data) -> Dict:
    """Group entries by queryShapeHash, aggregate metrics across shard entries.

    Returns a dict keyed by integer shape_id:
    {
        "hash": str,
        "namespace": str,         # "db.coll"
        "command": str,           # "find" | "aggregate" | ...
        "field_names": list[str], # filter fields, for display only
        "query_shape": dict,      # raw queryShape from the first entry
        "shard_count": int,       # number of shard entries for this hash
        "shard_entries": list,    # per-shard metric rows
        "metrics": {              # totals across all shards
            "execCount": int,
            "avgExecMs": float,
            "totalExecMs": float,
            "docsReturned": int,
            "keysExamined": int,
            "docsExamined": int,
        }
    }
    """
    # Collect all entries per hash (multiple entries = multiple shards)
    by_hash: Dict[str, list] = defaultdict(list)
    for entry in _get_entries(data):
        h = entry.get("queryShapeHash", "")
        if h and "metrics" in entry:
            by_hash[h].append(entry)

    shapes = {}
    for shape_id, (hash_val, entries) in enumerate(by_hash.items(), start=1):
        query_shape = entries[0].get("key", {}).get("queryShape", {})
        ns = query_shape.get("cmdNs", {})
        ns_str = _ns_string(ns)

        # Skip internal admin shapes
        if isinstance(ns, dict) and ns.get("db") == "admin":
            continue

        shard_entries = []
        total_exec_count = 0
        total_exec_micros = 0
        total_docs_returned = 0
        total_keys_examined = 0
        total_docs_examined = 0

        for entry in entries:
            m = entry["metrics"]
            exec_count = m.get("execCount", 0)
            exec_micros = _sum_metric(m, "totalExecMicros")
            docs_returned = _sum_metric(m, "docsReturned")
            keys_examined = _sum_metric(m, "keysExamined")
            docs_examined = _sum_metric(m, "docsExamined")

            avg_ms = (exec_micros / exec_count / 1000.0) if exec_count > 0 else 0.0

            shard_entries.append({
                "execCount": exec_count,
                "avgExecMs": round(avg_ms, 2),
                "totalExecMs": round(exec_micros / 1000.0, 2),
                "docsReturned": docs_returned,
                "keysExamined": keys_examined,
                "docsExamined": docs_examined,
            })

            total_exec_count += exec_count
            total_exec_micros += exec_micros
            total_docs_returned += docs_returned
            total_keys_examined += keys_examined
            total_docs_examined += docs_examined

        avg_exec_ms = (total_exec_micros / total_exec_count / 1000.0) if total_exec_count > 0 else 0.0

        shapes[shape_id] = {
            "hash": hash_val,
            "namespace": ns_str,
            "command": query_shape.get("command", ""),
            "field_names": _extract_field_names(query_shape),
            "query_shape": query_shape,
            "shard_count": len(entries),
            "shard_entries": shard_entries,
            "metrics": {
                "execCount": total_exec_count,
                "avgExecMs": round(avg_exec_ms, 2),
                "totalExecMs": round(total_exec_micros / 1000.0, 2),
                "docsReturned": total_docs_returned,
                "keysExamined": total_keys_examined,
                "docsExamined": total_docs_examined,
            },
        }

    return shapes
