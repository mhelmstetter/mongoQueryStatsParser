# mongoQueryStatsParser

A Python tool for analyzing and visualizing MongoDB `$queryStats` output. It groups queries by shape, aggregates performance metrics, and surfaces them in either a terminal table or an interactive web UI.

## Background

MongoDB's [`$queryStats`](https://www.mongodb.com/docs/manual/reference/operator/aggregation/queryStats/) aggregation stage (available from MongoDB 7.0+) captures runtime statistics for every distinct query shape seen since the last mongod restart. Each entry records how many times that shape ran, how long it took, how many documents and index keys were examined, and so on.

The raw output can contain hundreds or thousands of entries. This tool collapses them into human-readable shape groups so you can quickly identify expensive or frequently-executed query patterns.

## How It Works

### Input

The tool reads a JSON file that is the output of:

```javascript
db.adminCommand({
  aggregate: 1,
  pipeline: [{ $queryStats: {} }],
  cursor: {}
})
```

Save the output to a file (e.g. with `mongosh --eval '...' --json=relaxed > stats.json`).

The expected top-level structure is:
```json
{
  "cursor": {
    "firstBatch": [ ... ]
  }
}
```

Each entry in `firstBatch` contains:
- `key.queryShape.pipeline` — the aggregation pipeline (with literal values replaced by type placeholders)
- `key.queryShape.cmdNs` — the namespace (`{ "db": "mydb", "coll": "mycollection" }`)
- `queryShapeHash` — MongoDB's hex hash identifying this exact parameterized shape
- `metrics` — performance counters: `execCount`, `totalExecMicros`, `docsReturned`, `keysExamined`, `docsExamined`

### Shape Grouping

MongoDB assigns a unique `queryShapeHash` per distinct parameterized shape — two queries that filter on the same fields but use different operators or different field order may get different hashes. This tool goes one level higher: it groups hashes by the **sorted set of field names** found in `$match` stages, ignoring operators. This means queries that filter on the same fields (regardless of what operators or values are used) are treated as one logical shape.

For example, these two queries would be grouped under the same shape:
```json
{ "$match": { "status": { "$eq": "active" }, "age": { "$gt": 18 } } }
{ "$match": { "age": { "$lt": 65 }, "status": { "$in": ["active", "pending"] } } }
```
Both have shape `age, status`.

Logical operators (`$and`, `$or`, `$nor`) are traversed transparently; pure operator keys (`$gt`, `$lt`, etc.) are skipped.

Queries against the `admin` database are always excluded.

### Metrics Calculation

For each shape group the tool computes:

| Metric | How it's calculated |
|---|---|
| **Shapes Count** | Total number of `$queryStats` entries (hashes) in this group |
| **Exec Count (total)** | Sum of `execCount` across all entries |
| **Avg Exec (ms)** | Mean of per-entry `(totalExecMicros.sum / execCount) / 1000` |
| **Avg Total Exec (ms)** | Mean of per-entry `totalExecMicros.sum / 1000` |
| **Docs Returned** | Sum and per-entry average of `docsReturned.sum` |
| **Keys Examined** | Sum and per-entry average of `keysExamined.sum` |
| **Docs Examined** | Sum and per-entry average of `docsExamined.sum` |

### Output Modes

#### Console (default)

Prints two tables using `prettytable`:

1. **Metrics Summary Table** — one row per shape, sorted descending by total execution count.
2. **Query Shape Reference** — maps each Shape ID to its namespace and the field names that define the shape.

#### Web UI (`--web`)

Starts a Flask server on `http://localhost:5000` and opens your browser automatically. The UI has three levels of drill-down:

1. **Summary (`/`)** — sortable/filterable DataTable with all shape groups and their aggregated metrics. Click any row to drill down.
2. **Shape Details (`/shape/<id>`)** — shows the field names and namespace for the selected shape, plus a per-hash breakdown of metrics. Each hash links to the next level.
3. **Query Details (`/query/<hash>`)** — shows the full query pipeline and complete `queryShape` JSON (collapsible, rendered with `jquery.json-viewer`), plus navigation back up the hierarchy.

## Requirements

```
prettytable
flask
pymongo
```

Install with:
```bash
pip install prettytable flask pymongo
```

Python 3.7+ required.

## Collecting Stats

Use `collect_stats.py` to connect to MongoDB, run `$queryStats`, and write all results to a JSON file. pymongo's cursor iteration automatically issues `getMore` calls so the full result set is always captured regardless of size.

```bash
python collect_stats.py [--uri URI] [--output FILE] [--batch-size N]
```

| Argument | Default | Description |
|---|---|---|
| `--uri` | `mongodb://localhost:27017` | MongoDB connection URI |
| `--output` | `query_stats.json` | Output file path |
| `--batch-size` | `1000` | Cursor batch size per `getMore` call |

Examples:
```bash
# Local instance
python collect_stats.py

# Atlas or remote with auth
python collect_stats.py --uri "mongodb+srv://user:pass@cluster.mongodb.net" --output atlas_stats.json
```

The output file is a JSON object:
```json
{
  "collectedAt": "2026-05-22T14:00:00+00:00",
  "source": "mongodb://localhost:27017",
  "count": 342,
  "entries": [ ... ]
}
```

### Legacy: capturing via mongosh

If you captured stats manually with mongosh before, those files are still supported:
```bash
mongosh "mongodb://localhost:27017" --eval \
  'JSON.stringify(db.adminCommand({ aggregate: 1, pipeline: [{ $queryStats: {} }], cursor: {} }))' \
  --quiet > stats.json
```
**Note:** mongosh's `adminCommand` returns only the first cursor batch (`cursor.firstBatch`). For large deployments with many query shapes you may miss entries. Use `collect_stats.py` to avoid this.

## Analyzing Stats

```bash
# Console output (default)
python main.py stats.json

# Web UI
python main.py stats.json --web
```

### Arguments

| Argument | Description |
|---|---|
| `file` | Path to the JSON file (output of `collect_stats.py` or legacy mongosh format) |
| `--web` | Launch the interactive web UI instead of printing to console |

## Example

```bash
# Collect then analyze
python collect_stats.py --output stats.json
python main.py stats.json
```

Console output:
```
Metrics Summary Table:
+----------+------------------+--------------+--------------------+---------------+---------------------+----------------------+---------------------+----------------------+---------------------+----------------------+---------------------+
| Shape ID |    Namespace     | Shapes Count | Exec Count (total) | Avg Exec (ms) | Avg Total Exec (ms) | Docs Returned (total)| Docs Returned (avg) | Keys Examined (total)| Keys Examined (avg) | Docs Examined (total)| Docs Examined (avg) |
+----------+------------------+--------------+--------------------+---------------+---------------------+----------------------+---------------------+----------------------+---------------------+----------------------+---------------------+
|  Shape 3 |  mydb.orders     |      12      |       48302        |      2.41     |        116.34       |        48302         |        1.00         |        48302         |        1.00         |        48302         |        1.00         |
|  Shape 1 |  mydb.users      |       4      |       12055        |      0.87     |         10.48       |        12055         |        1.00         |        12055         |        1.00         |        12055         |        1.00         |
|  Shape 2 |  mydb.products   |       3      |        3201        |     18.92     |         60.54       |        96030         |       30.00         |        3201          |        1.00         |        96030         |       30.00         |
+----------+------------------+--------------+--------------------+---------------+---------------------+----------------------+---------------------+----------------------+---------------------+----------------------+---------------------+

Query Shape Reference:
+----------+------------------+---------------------------+
| Shape ID |    Namespace     |        Field Names        |
+----------+------------------+---------------------------+
|  Shape 1 |  mydb.users      |  email, status            |
|  Shape 2 |  mydb.products   |  category, price          |
|  Shape 3 |  mydb.orders     |  customerId, status       |
+----------+------------------+---------------------------+
```

```bash
# Web UI
python main.py stats.json --web
```

Opens `http://localhost:5000` in your browser with a sortable table. Clicking a row shows the per-hash breakdown; clicking a hash shows the full pipeline JSON.

## Project Structure

```
mongoQueryStatsParser/
├── collect_stats.py    # Connects to MongoDB, runs $queryStats, writes JSON file
├── main.py             # Entry point; argument parsing, orchestration
├── analyzer.py         # Core logic: shape extraction, grouping, metric aggregation
├── console_output.py   # prettytable-based console rendering
├── web_server.py       # Flask app with REST API and route handlers
└── templates/
    ├── index.html          # Summary DataTable
    ├── shape_details.html  # Per-shape drill-down
    └── query_details.html  # Per-hash query pipeline viewer
```

## Notes on `docs examined` vs `keys examined`

A high **docs examined / docs returned** ratio on a shape indicates a collection scan or a poorly selective index — a candidate for index optimization. Similarly, a high **keys examined / docs returned** ratio suggests index selectivity issues. These ratios are visible in both the console and web views.
