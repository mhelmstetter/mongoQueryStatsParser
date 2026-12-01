"""
MongoDB Query Metrics Analyzer - Console Output Module
"""
from prettytable import PrettyTable


def print_console_tables(shapes):
    """Print results as console tables"""
    table = PrettyTable()
    table.field_names = [
        "Shape ID",
        "Namespace",
        "Command",
        "Shards",
        "Exec Count",
        "Avg Exec (ms)",
        "Total Exec (ms)",
        "Docs Returned",
        "Keys Examined",
        "Docs Examined",
    ]
    for field in table.field_names:
        if field not in ("Shape ID", "Namespace", "Command"):
            table.align[field] = "r"

    for shape_id, shape in shapes.items():
        m = shape["metrics"]
        table.add_row([
            f"Shape {shape_id}",
            shape["namespace"],
            shape["command"],
            shape["shard_count"],
            m["execCount"],
            f"{m['avgExecMs']:.2f}",
            f"{m['totalExecMs']:.2f}",
            m["docsReturned"],
            m["keysExamined"],
            m["docsExamined"],
        ])

    table.sortby = "Exec Count"
    table.reversesort = True

    print("\nMetrics Summary Table:")
    print(table)

    print("\nQuery Shape Reference:")
    ref_table = PrettyTable()
    ref_table.field_names = ["Shape ID", "Namespace", "Command", "Filter Fields"]
    for shape_id, shape in shapes.items():
        field_str = ", ".join(shape["field_names"]) if shape["field_names"] else "(none)"
        ref_table.add_row([f"Shape {shape_id}", shape["namespace"], shape["command"], field_str])
    print(ref_table)
