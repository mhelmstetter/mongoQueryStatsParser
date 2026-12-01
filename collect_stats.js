// MongoDB Query Stats Collector (mongosh)
//
// Runs $queryStats against a MongoDB instance and writes all results to a JSON
// file in the same format as collect_stats.py, so main.py can read it directly.
// The cursor is drained with toArray(), which issues getMore calls as needed.
//
// Usage:
//   mongosh "$MONGO_URI" --quiet collect_stats.js
//   QS_OUTPUT=query_stats_1103.json QS_BATCH_SIZE=1000 mongosh "$MONGO_URI" --quiet collect_stats.js
//
// Environment variables:
//   QS_OUTPUT      output file path        (default: query_stats.json)
//   QS_BATCH_SIZE  cursor batch size       (default: 1000)
//
// Requires MongoDB 7.0+ and the queryStatsRead privilege (included in clusterMonitor).

const fs = require('fs');

const outputFile = process.env.QS_OUTPUT || 'query_stats.json';
const batchSize = parseInt(process.env.QS_BATCH_SIZE || '1000', 10);
if (!Number.isInteger(batchSize) || batchSize <= 0) {
  print(`Error: QS_BATCH_SIZE must be a positive integer, got "${process.env.QS_BATCH_SIZE}"`);
  quit(1);
}

const admin = db.getSiblingDB('admin');

let results;
try {
  results = admin.aggregate([{ $queryStats: {} }], { cursor: { batchSize: batchSize } }).toArray();
} catch (e) {
  print(`Error running $queryStats: ${e.message}`);
  print('Note: $queryStats requires MongoDB 7.0+ and the queryStatsRead privilege.');
  quit(1);
}

// Never write credentials into the output file.
const source = db.getMongo()._uri.replace(/(:\/\/[^:@\/]+):[^@]*@/, '$1:****@');

const output = {
  collectedAt: new Date().toISOString(),
  source: source,
  count: results.length,
  // Relaxed Extended JSON, matching pymongo's json_util.dumps default.
  entries: JSON.parse(EJSON.stringify(results, { relaxed: true })),
};

fs.writeFileSync(outputFile, JSON.stringify(output, null, 2));
print(`Collected ${results.length} query shape entries -> ${outputFile}`);
