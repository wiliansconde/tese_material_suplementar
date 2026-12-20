// MongoDB 8.x / mongosh
// POEMAS 10 ms benchmark: 1 warm-up + 5 measured runs per query.

const COLLECTION = "data_POEMAS_file_10ms";
const WARMUP_RUNS = 1;
const MEASURED_RUNS = 5;

const ARCHITECTURE = process.env.BENCHMARK_ARCHITECTURE;
const VOLUME = process.env.BENCHMARK_VOLUME;

if (!["standalone", "sharded"].includes(ARCHITECTURE)) {
  throw new Error('Set BENCHMARK_ARCHITECTURE to "standalone" or "sharded".');
}

if (!["15M", "150M", "500M"].includes(VOLUME)) {
  throw new Error('Set BENCHMARK_VOLUME to "15M", "150M" or "500M".');
}

const Q2_START = ISODate("2011-11-28T00:00:00Z");
const Q2_END   = ISODate("2011-11-29T00:00:00Z");

const Q3_START = ISODate("2011-11-28T00:00:00Z");
const Q3_END   = ISODate("2011-11-28T00:10:00Z");

const Q6_START = ISODate("2011-11-28T00:00:00Z");
const Q6_END   = ISODate("2011-12-06T00:00:00Z");

const Q9_START = ISODate("2012-01-01T00:00:00Z");
const Q9_END   = ISODate("2013-01-01T00:00:00Z");

const Q9_THRESHOLD = 700;
const Q11_FREQ1 = "45.0000";
const Q11_LIMIT = 100;

const numericTBR45 = {
  $convert: {
    input: "$TBR45",
    to: "double",
    onError: null,
    onNull: null
  }
};

function mean(values) {
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}

function sampleStdDev(values) {
  if (values.length < 2) return 0;
  const avg = mean(values);
  const variance =
    values.reduce((sum, value) => sum + Math.pow(value - avg, 2), 0) /
    (values.length - 1);
  return Math.sqrt(variance);
}

function walk(value, visit, path = "root") {
  if (!value || typeof value !== "object") return;

  visit(value, path);

  if (Array.isArray(value)) {
    value.forEach((item, index) => walk(item, visit, `${path}[${index}]`));
    return;
  }

  Object.keys(value).forEach((key) => walk(value[key], visit, `${path}.${key}`));
}

function executionStats(explain) {
  if (explain.executionStats &&
      typeof explain.executionStats.executionTimeMillis === "number") {
    return explain.executionStats;
  }

  const candidates = [];
  walk(explain, (node, path) => {
    if (node.executionStats &&
        typeof node.executionStats.executionTimeMillis === "number" &&
        !path.includes(".shards")) {
      candidates.push(node.executionStats);
    }
  });

  if (candidates.length === 1) return candidates[0];

  if (candidates.length > 1) {
    return candidates.reduce((best, current) =>
      current.executionTimeMillis > best.executionTimeMillis ? current : best
    );
  }

  throw new Error("executionStats not found in explain output.");
}

function diskStats(explain) {
  let usedDisk = false;
  let spills = 0;

  walk(explain, (node) => {
    if (node.usedDisk === true) usedDisk = true;
    if (typeof node.spills === "number") spills += node.spills;
  });

  return { usedDisk, spills };
}

function explain(command) {
  const result = db.runCommand({
    explain: command,
    verbosity: "executionStats"
  });

  if (!result || result.ok !== 1) {
    throw new Error(`Explain failed: ${JSON.stringify(result)}`);
  }

  return result;
}

function findCommand(filter = {}, options = {}) {
  const command = {
    find: COLLECTION,
    filter
  };

  if (options.projection) command.projection = options.projection;
  if (options.sort) command.sort = options.sort;
  if (options.limit !== undefined) command.limit = options.limit;

  return command;
}

function aggregateCommand(pipeline) {
  return {
    aggregate: COLLECTION,
    pipeline,
    cursor: {}
  };
}

function countCommand(filter = {}) {
  return {
    count: COLLECTION,
    query: filter
  };
}

function distinctCommand(field, filter = {}) {
  return {
    distinct: COLLECTION,
    key: field,
    query: filter
  };
}

function measure(commandFactory) {
  const plan = explain(commandFactory());
  const stats = executionStats(plan);
  const disk = diskStats(plan);

  return {
    executionTimeMillis: stats.executionTimeMillis,
    totalDocsExamined: stats.totalDocsExamined ?? null,
    totalKeysExamined: stats.totalKeysExamined ?? null,
    nReturned: stats.nReturned ?? null,
    usedDisk: disk.usedDisk,
    spills: disk.spills
  };
}

function run(query) {
  for (let i = 0; i < WARMUP_RUNS; i++) {
    measure(query.command);
  }

  const measurements = [];

  for (let runNumber = 1; runNumber <= MEASURED_RUNS; runNumber++) {
    const metrics = measure(query.command);
    measurements.push(metrics);

    print(JSON.stringify({
      type: "measurement",
      architecture: ARCHITECTURE,
      volume: VOLUME,
      query: query.id,
      run: runNumber,
      timestamp: new Date().toISOString(),
      ...metrics
    }));
  }

  const times = measurements.map((item) => item.executionTimeMillis);

  print(JSON.stringify({
    type: "summary",
    architecture: ARCHITECTURE,
    volume: VOLUME,
    query: query.id,
    meanExecutionTimeMillis: mean(times),
    sampleStdDevExecutionTimeMillis: sampleStdDev(times),
    minExecutionTimeMillis: Math.min(...times),
    maxExecutionTimeMillis: Math.max(...times),
    usedDisk: measurements.some((item) => item.usedDisk),
    spills: measurements.reduce((sum, item) => sum + item.spills, 0)
  }));
}

const queries = [
  {
    id: "Q1",
    command: () => countCommand({})
  },
  {
    id: "Q2",
    command: () => countCommand({
      UTC_TIME: { $gte: Q2_START, $lt: Q2_END }
    })
  },
  {
    id: "Q3",
    command: () => findCommand({
      UTC_TIME: { $gte: Q3_START, $lt: Q3_END }
    }, {
      limit: 100
    })
  },
  {
    id: "Q4",
    command: () => aggregateCommand([
      {
        $group: {
          _id: {
            $dateTrunc: {
              date: "$UTC_TIME",
              unit: "minute",
              timezone: "UTC"
            }
          },
          avgTBR45: { $avg: numericTBR45 }
        }
      }
    ])
  },
  {
    id: "Q5",
    command: () => distinctCommand("FREQ1")
  },
  {
    id: "Q6",
    command: () => findCommand({
      UTC_TIME: { $gte: Q6_START, $lt: Q6_END }
    }, {
      limit: 100
    })
  },
  {
    id: "Q7",
    command: () => findCommand({}, {
      sort: { UTC_TIME: 1 },
      limit: 1000
    })
  },
  {
    id: "Q8",
    command: () => aggregateCommand([
      {
        $group: {
          _id: {
            year: { $year: { date: "$UTC_TIME", timezone: "UTC" } },
            freq: "$FREQ1"
          },
          maxTBR45: { $max: numericTBR45 },
          minTBR45: { $min: numericTBR45 }
        }
      },
      {
        $project: {
          _id: 0,
          year: "$_id.year",
          freq: "$_id.freq",
          amplitude: { $subtract: ["$maxTBR45", "$minTBR45"] }
        }
      }
    ])
  },
  {
    id: "Q9",
    command: () => findCommand({
      UTC_TIME: { $gte: Q9_START, $lt: Q9_END },
      $expr: { $gt: [numericTBR45, Q9_THRESHOLD] }
    }, {
      limit: 100
    })
  },
  {
    id: "Q10",
    command: () => aggregateCommand([
      {
        $group: {
          _id: "$DATE",
          total: { $sum: 1 }
        }
      }
    ])
  },
  {
    id: "Q11",
    command: () => aggregateCommand([
      { $match: { FREQ1: Q11_FREQ1 } },
      { $set: { __tbr45: numericTBR45 } },
      { $match: { __tbr45: { $ne: null } } },
      { $sort: { __tbr45: -1 } },
      { $limit: Q11_LIMIT },
      {
        $project: {
          _id: 0,
          DATE: 1,
          TBR45: 1
        }
      }
    ])
  }
];

print(JSON.stringify({
  type: "benchmark",
  architecture: ARCHITECTURE,
  volume: VOLUME,
  collection: COLLECTION,
  warmupRuns: WARMUP_RUNS,
  measuredRuns: MEASURED_RUNS,
  metric: "executionTimeMillis",
  startedAt: new Date().toISOString()
}));

queries.forEach(run);

print(JSON.stringify({
  type: "finished",
  architecture: ARCHITECTURE,
  volume: VOLUME,
  finishedAt: new Date().toISOString()
}));
