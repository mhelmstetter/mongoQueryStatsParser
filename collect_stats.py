#!/usr/bin/env python3
"""
MongoDB Query Stats Collector

Runs $queryStats against a MongoDB instance and writes all results to a JSON file.
Uses pymongo's cursor iteration so all pages are fetched automatically via getMore.
"""
import argparse
import json
import sys
from datetime import datetime, timezone

try:
    from pymongo import MongoClient
    from pymongo.errors import ConnectionFailure, OperationFailure
    from bson import json_util
except ImportError:
    print("Error: pymongo is required. Install it with: pip install pymongo")
    sys.exit(1)


def collect_query_stats(uri: str, output_file: str, batch_size: int) -> None:
    client = MongoClient(uri, serverSelectionTimeoutMS=10000)

    try:
        client.admin.command("ping")
    except ConnectionFailure as e:
        print(f"Error: Could not connect to MongoDB at {uri}: {e}")
        sys.exit(1)

    try:
        cursor = client.admin.aggregate(
            [{"$queryStats": {}}],
            batchSize=batch_size,
        )
        results = list(cursor)
    except OperationFailure as e:
        print(f"Error running $queryStats: {e}")
        print("Note: $queryStats requires MongoDB 7.0+ and the queryStatsRead privilege.")
        sys.exit(1)

    # bson json_util handles ObjectId, Decimal128, etc.
    output = {
        "collectedAt": datetime.now(timezone.utc).isoformat(),
        "source": uri,
        "count": len(results),
        "entries": json.loads(json_util.dumps(results)),
    }

    with open(output_file, "w") as f:
        json.dump(output, f, indent=2)

    print(f"Collected {len(results)} query shape entries -> {output_file}")


def main():
    parser = argparse.ArgumentParser(description="Collect MongoDB $queryStats output to a JSON file")
    parser.add_argument(
        "--uri",
        default="mongodb://localhost:27017",
        help="MongoDB connection URI (default: mongodb://localhost:27017)",
    )
    parser.add_argument(
        "--output",
        default="query_stats.json",
        help="Output file path (default: query_stats.json)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
        help="Cursor batch size for getMore calls (default: 1000)",
    )
    args = parser.parse_args()

    collect_query_stats(args.uri, args.output, args.batch_size)


if __name__ == "__main__":
    main()
