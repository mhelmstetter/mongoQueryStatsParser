"""
Self-contained HTML report generator for MongoDB $queryStats analysis.
"""
import json
from datetime import datetime


def write_html_report(shapes, output_path, source_file):
    shapes_data = {}
    for shape_id, shape in shapes.items():
        shapes_data[str(shape_id)] = {
            "id": shape_id,
            "hash": shape["hash"],
            "namespace": shape["namespace"],
            "command": shape["command"],
            "fieldNames": shape["field_names"],
            "queryShape": shape["query_shape"],
            "shardCount": shape["shard_count"],
            "shardEntries": shape["shard_entries"],
            "metrics": shape["metrics"],
        }

    total_shapes = len(shapes)
    total_execs = sum(s["metrics"]["execCount"] for s in shapes.values())
    unique_ns = len(set(s["namespace"] for s in shapes.values() if s["namespace"]))
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MongoDB Query Stats Report</title>
<link rel="stylesheet" href="https://cdn.datatables.net/1.13.6/css/jquery.dataTables.min.css">
<script src="https://code.jquery.com/jquery-3.7.0.min.js"></script>
<script src="https://cdn.datatables.net/1.13.6/js/jquery.dataTables.min.js"></script>
<style>
:root {{
    --primary:    #00684a;
    --primary-dk: #004d37;
    --accent:     #00ed64;
    --bg:         #0f172a;
    --card-bg:    rgba(255,255,255,0.05);
    --text:       #e2e8f0;
    --muted:      #94a3b8;
    --border:     rgba(255,255,255,0.08);
    --warn:       #f59e0b;
    --danger:     #ef4444;
    --info:       #3b82f6;
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    min-height: 100vh;
}}

/* ── Header ─────────────────────────────────────────────── */
.header {{
    background: linear-gradient(135deg, var(--primary-dk) 0%, var(--primary) 100%);
    padding: 2rem 2.5rem 1.5rem;
}}
.header h1 {{
    font-size: 1.8rem;
    font-weight: 700;
    color: #fff;
    display: flex;
    align-items: center;
    gap: 0.6rem;
}}
.header h1 span.leaf {{ color: var(--accent); font-size: 1.6rem; }}
.header-meta {{
    margin-top: 0.4rem;
    font-size: 0.82rem;
    color: rgba(255,255,255,0.65);
}}

/* ── Stat cards ──────────────────────────────────────────── */
.cards {{
    display: flex;
    gap: 1.2rem;
    padding: 1.5rem 2.5rem;
    flex-wrap: wrap;
}}
.card {{
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.1rem 1.5rem;
    min-width: 160px;
    flex: 1;
}}
.card-label {{
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    color: var(--muted);
    margin-bottom: 0.4rem;
}}
.card-value {{
    font-size: 1.8rem;
    font-weight: 700;
    color: var(--accent);
}}

/* ── Main table section ──────────────────────────────────── */
.section {{
    padding: 0 2.5rem 2rem;
}}
.section-title {{
    font-size: 1rem;
    font-weight: 600;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 0.8rem;
}}

/* DataTables overrides */
.dataTables_wrapper {{
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1rem 1.2rem;
}}
.dataTables_filter input,
.dataTables_length select {{
    background: rgba(255,255,255,0.07);
    border: 1px solid var(--border);
    color: var(--text);
    border-radius: 6px;
    padding: 4px 8px;
}}
.dataTables_filter label,
.dataTables_length label,
.dataTables_info {{
    color: var(--muted);
    font-size: 0.82rem;
}}
table.dataTable {{
    border-collapse: collapse !important;
    width: 100% !important;
}}
table.dataTable thead th {{
    background: rgba(255,255,255,0.04);
    color: var(--muted);
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    border-bottom: 1px solid var(--border) !important;
    padding: 10px 12px;
    white-space: nowrap;
}}
table.dataTable tbody tr {{
    border-bottom: 1px solid var(--border);
    cursor: pointer;
    transition: background 0.15s;
}}
table.dataTable tbody tr:hover {{
    background: rgba(0, 237, 100, 0.05) !important;
}}
table.dataTable tbody tr.selected {{
    background: rgba(0, 104, 74, 0.25) !important;
}}
table.dataTable tbody td {{
    color: var(--text);
    padding: 9px 12px;
    font-size: 0.88rem;
    border: none !important;
}}
.paginate_button {{
    color: var(--muted) !important;
    border-radius: 4px !important;
}}
.paginate_button.current, .paginate_button:hover {{
    background: var(--primary) !important;
    color: #fff !important;
    border: none !important;
}}
.dt-right {{ text-align: right !important; }}

/* ── Detail panel ────────────────────────────────────────── */
#detailPanel {{
    display: none;
    margin-top: 1.5rem;
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.5rem;
}}
#detailPanel h2 {{
    font-size: 1rem;
    font-weight: 600;
    color: var(--accent);
    margin-bottom: 1.2rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}}
.detail-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 0.8rem;
    margin-bottom: 1.2rem;
}}
.detail-item {{ }}
.detail-label {{
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: var(--muted);
    margin-bottom: 0.25rem;
}}
.detail-val {{
    font-size: 0.9rem;
    color: var(--text);
    word-break: break-all;
}}
.hash-val {{
    font-family: monospace;
    font-size: 0.78rem;
    background: rgba(255,255,255,0.06);
    padding: 4px 8px;
    border-radius: 4px;
    word-break: break-all;
}}
.fields-val {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
}}
.field-chip {{
    background: rgba(0,104,74,0.35);
    border: 1px solid rgba(0,237,100,0.2);
    color: var(--accent);
    padding: 2px 8px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-family: monospace;
}}
.subsection-title {{
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: var(--muted);
    margin: 1.2rem 0 0.6rem;
}}

/* Shard breakdown inner table */
.shard-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.82rem;
}}
.shard-table th {{
    text-align: right;
    color: var(--muted);
    font-size: 0.72rem;
    text-transform: uppercase;
    padding: 6px 10px;
    border-bottom: 1px solid var(--border);
}}
.shard-table th:first-child {{ text-align: left; }}
.shard-table td {{
    text-align: right;
    padding: 6px 10px;
    border-bottom: 1px solid rgba(255,255,255,0.04);
    color: var(--text);
}}
.shard-table td:first-child {{ text-align: left; color: var(--muted); }}

/* JSON viewer */
.json-block {{
    background: rgba(0,0,0,0.3);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 1rem;
    font-family: 'SFMono-Regular', Consolas, monospace;
    font-size: 0.78rem;
    line-height: 1.55;
    overflow-x: auto;
    white-space: pre;
    color: #93c5fd;
    max-height: 360px;
    overflow-y: auto;
}}
.json-key   {{ color: #86efac; }}
.json-str   {{ color: #fca5a5; }}
.json-num   {{ color: #c4b5fd; }}
.json-bool  {{ color: var(--warn); }}
.json-null  {{ color: var(--muted); }}

/* Toggle for query shape */
.toggle-btn {{
    background: rgba(255,255,255,0.07);
    border: 1px solid var(--border);
    color: var(--muted);
    padding: 4px 12px;
    border-radius: 5px;
    font-size: 0.78rem;
    cursor: pointer;
    margin-bottom: 0.5rem;
}}
.toggle-btn:hover {{ background: rgba(255,255,255,0.12); color: var(--text); }}

/* ── Badge colours by command ───────────────────────────── */
.badge {{
    display: inline-block;
    padding: 1px 7px;
    border-radius: 20px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.3px;
}}
.badge-find      {{ background: rgba(59,130,246,0.2); color: #93c5fd; }}
.badge-aggregate {{ background: rgba(0,104,74,0.3);  color: var(--accent); }}
.badge-update    {{ background: rgba(245,158,11,0.2); color: #fcd34d; }}
.badge-delete    {{ background: rgba(239,68,68,0.2);  color: #fca5a5; }}
.badge-other     {{ background: rgba(148,163,184,0.15); color: var(--muted); }}

/* Ratio warning colours */
.ratio-ok   {{ color: var(--accent); }}
.ratio-warn {{ color: var(--warn); }}
.ratio-bad  {{ color: var(--danger); }}
</style>
</head>
<body>

<div class="header">
  <h1><span class="leaf">&#9679;</span> MongoDB Query Stats Report</h1>
  <div class="header-meta">Source: {source_file} &nbsp;|&nbsp; Generated: {generated_at}</div>
</div>

<div class="cards">
  <div class="card">
    <div class="card-label">Query Shapes</div>
    <div class="card-value">{total_shapes:,}</div>
  </div>
  <div class="card">
    <div class="card-label">Total Executions</div>
    <div class="card-value">{total_execs:,}</div>
  </div>
  <div class="card">
    <div class="card-label">Namespaces</div>
    <div class="card-value">{unique_ns:,}</div>
  </div>
</div>

<div class="section">
  <div class="section-title">Query Shape Summary</div>
  <div class="dataTables_wrapper" style="padding:0">
    <table id="shapesTable" class="dataTable" style="width:100%">
      <thead>
        <tr>
          <th>Shape</th>
          <th>Namespace</th>
          <th>Command</th>
          <th>Shards</th>
          <th class="dt-right">Exec Count</th>
          <th class="dt-right">Avg Exec (ms)</th>
          <th class="dt-right">Total Exec (ms)</th>
          <th class="dt-right">Docs Returned</th>
          <th class="dt-right">Keys Examined</th>
          <th class="dt-right">Docs Examined</th>
          <th class="dt-right">Exam/Ret Ratio</th>
        </tr>
      </thead>
      <tbody></tbody>
    </table>
  </div>

  <div id="detailPanel">
    <h2 id="detailTitle">&#9679; Shape Details</h2>
    <div class="detail-grid">
      <div class="detail-item">
        <div class="detail-label">Namespace</div>
        <div class="detail-val" id="dNs">—</div>
      </div>
      <div class="detail-item">
        <div class="detail-label">Command</div>
        <div class="detail-val" id="dCmd">—</div>
      </div>
      <div class="detail-item" style="grid-column: 1 / -1">
        <div class="detail-label">Hash</div>
        <div class="hash-val" id="dHash">—</div>
      </div>
      <div class="detail-item" style="grid-column: 1 / -1">
        <div class="detail-label">Filter Fields</div>
        <div class="fields-val" id="dFields">—</div>
      </div>
    </div>

    <div class="subsection-title" id="shardLabel">Per-Shard Metrics</div>
    <table class="shard-table">
      <thead>
        <tr>
          <th>Shard</th>
          <th>Exec Count</th>
          <th>Avg (ms)</th>
          <th>Total (ms)</th>
          <th>Docs Ret.</th>
          <th>Keys Exam.</th>
          <th>Docs Exam.</th>
        </tr>
      </thead>
      <tbody id="shardBody"></tbody>
    </table>

    <div class="subsection-title" style="margin-top:1.5rem">
      Query Shape JSON
      <button class="toggle-btn" id="toggleJson" style="margin-left:0.5rem">show</button>
    </div>
    <div id="queryShapeJson" class="json-block" style="display:none"></div>
  </div>
</div>

<script>
const SHAPES = {json.dumps(shapes_data)};

function badge(cmd) {{
  const cls = ['find','aggregate','update','delete'].includes(cmd) ? 'badge-'+cmd : 'badge-other';
  return '<span class="badge '+cls+'">'+cmd+'</span>';
}}

function ratioClass(ratio) {{
  if (ratio <= 2)  return 'ratio-ok';
  if (ratio <= 10) return 'ratio-warn';
  return 'ratio-bad';
}}

function fmt(n) {{
  if (n === null || n === undefined) return '—';
  if (typeof n === 'number') return n.toLocaleString();
  return n;
}}

function syntaxHighlight(json) {{
  if (typeof json !== 'string') json = JSON.stringify(json, null, 2);
  return json
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
    .replace(/("(\\u[a-zA-Z0-9]{{4}}|\\[^u]|[^\\"])*"(\\s*:)?|\\b(true|false|null)\\b|-?\\d+(?:\\.\\d*)?(?:[eE][+\\-]?\\d+)?)/g, m => {{
      let cls = 'json-num';
      if (/^"/.test(m)) cls = /:$/.test(m) ? 'json-key' : 'json-str';
      else if (/true|false/.test(m)) cls = 'json-bool';
      else if (/null/.test(m))       cls = 'json-null';
      return '<span class="'+cls+'">'+ m +'</span>';
    }});
}}

const tableData = Object.values(SHAPES).map(s => {{
  const m = s.metrics;
  const ratio = m.docsReturned > 0
    ? ((m.keysExamined + m.docsExamined) / m.docsReturned).toFixed(1)
    : '—';
  return {{
    id:          s.id,
    shapeLabel:  'Shape ' + s.id,
    namespace:   s.namespace || '—',
    command:     s.command || '—',
    shardCount:  s.shardCount,
    execCount:   m.execCount,
    avgExecMs:   m.avgExecMs,
    totalExecMs: m.totalExecMs,
    docsReturned: m.docsReturned,
    keysExamined: m.keysExamined,
    docsExamined: m.docsExamined,
    ratio:       ratio,
    _ratioNum:   m.docsReturned > 0 ? (m.keysExamined + m.docsExamined) / m.docsReturned : 0,
  }};
}});

$(function() {{
  const dt = $('#shapesTable').DataTable({{
    data: tableData,
    columns: [
      {{ data: 'shapeLabel' }},
      {{ data: 'namespace' }},
      {{ data: 'command',  render: d => badge(d) }},
      {{ data: 'shardCount', className: 'dt-right' }},
      {{ data: 'execCount',  className: 'dt-right', render: d => fmt(d) }},
      {{ data: 'avgExecMs',  className: 'dt-right' }},
      {{ data: 'totalExecMs', className: 'dt-right', render: d => fmt(d) }},
      {{ data: 'docsReturned', className: 'dt-right', render: d => fmt(d) }},
      {{ data: 'keysExamined', className: 'dt-right', render: d => fmt(d) }},
      {{ data: 'docsExamined', className: 'dt-right', render: d => fmt(d) }},
      {{ data: 'ratio', className: 'dt-right',
         render: (d, t, row) => t === 'display'
           ? '<span class="'+ratioClass(row._ratioNum)+'">'+d+'</span>'
           : row._ratioNum }},
    ],
    order: [[4, 'desc']],
    pageLength: 25,
    lengthMenu: [10, 25, 50, 100],
    language: {{ search: 'Filter:' }},
  }});

  let selectedId = null;

  $('#shapesTable tbody').on('click', 'tr', function() {{
    const row = dt.row(this).data();
    if (!row) return;

    $('#shapesTable tbody tr').removeClass('selected');
    $(this).addClass('selected');

    const s = SHAPES[String(row.id)];
    selectedId = row.id;

    $('#detailTitle').html('&#9679; Shape ' + s.id + ' &nbsp;<span style="color:var(--muted);font-size:0.8rem;font-weight:400">' + s.namespace + '</span>');
    $('#dNs').text(s.namespace || '—');
    $('#dCmd').html(badge(s.command));
    $('#dHash').text(s.hash);

    const fields = s.fieldNames.length
      ? s.fieldNames.map(f => '<span class="field-chip">'+f+'</span>').join('')
      : '<span style="color:var(--muted)">(none extracted)</span>';
    $('#dFields').html(fields);

    $('#shardLabel').text(s.shardCount > 1 ? 'Per-Shard Metrics' : 'Metrics');
    const shardRows = s.shardEntries.map((e, i) => `
      <tr>
        <td>${{s.shardCount > 1 ? 'Shard '+(i+1) : 'Single'}}</td>
        <td>${{fmt(e.execCount)}}</td>
        <td>${{e.avgExecMs}}</td>
        <td>${{fmt(e.totalExecMs)}}</td>
        <td>${{fmt(e.docsReturned)}}</td>
        <td>${{fmt(e.keysExamined)}}</td>
        <td>${{fmt(e.docsExamined)}}</td>
      </tr>`).join('');
    $('#shardBody').html(shardRows);

    $('#queryShapeJson').html(syntaxHighlight(s.queryShape)).hide();
    $('#toggleJson').text('show');

    $('#detailPanel').slideDown(160);
    $('html, body').animate({{ scrollTop: $('#detailPanel').offset().top - 20 }}, 200);
  }});

  $('#toggleJson').on('click', function() {{
    const vis = $('#queryShapeJson').is(':visible');
    $('#queryShapeJson').slideToggle(120);
    $(this).text(vis ? 'show' : 'hide');
  }});
}});
</script>
</body>
</html>"""

    with open(output_path, "w") as f:
        f.write(html)

    print(f"HTML report written to {output_path}")
