// MongoDB 8.x / mongosh
// POEMAS 10 ms infrastructure diagnostics.

const COLLECTION = "data_POEMAS_file_10ms";
const DATABASE = db.getName();
const BUCKET_COLLECTION = `system.buckets.${COLLECTION}`;

const ARCHITECTURE = process.env.BENCHMARK_ARCHITECTURE;
const VOLUME = process.env.BENCHMARK_VOLUME;

if (!["standalone", "sharded"].includes(ARCHITECTURE)) {
  throw new Error('Set BENCHMARK_ARCHITECTURE to "standalone" or "sharded".');
}

if (!["15M", "150M", "500M"].includes(VOLUME)) {
  throw new Error('Set BENCHMARK_VOLUME to "15M", "150M" or "500M".');
}

function output(section, data) {
  print(JSON.stringify({
    type: "infrastructure",
    architecture: ARCHITECTURE,
    volume: VOLUME,
    database: DATABASE,
    collection: COLLECTION,
    section,
    timestamp: new Date().toISOString(),
    ...data
  }));
}

function sumField(value, field) {
  let total = 0;
  let found = false;

  function visit(node) {
    if (!node || typeof node !== "object") return;

    if (typeof node[field] === "number") {
      total += node[field];
      found = true;
    }

    if (Array.isArray(node)) {
      node.forEach(visit);
    } else {
      Object.keys(node).forEach((key) => visit(node[key]));
    }
  }

  visit(value);
  return found ? total : null;
}

const status = db.serverStatus();
const cmdLine = db.adminCommand({ getCmdLineOpts: 1 });

output("configuration", {
  process: status.process ?? null,
  storageEngine: status.storageEngine?.name ?? null,
  wiredTigerCacheMaxBytes:
    status.wiredTiger?.cache?.["maximum bytes configured"] ?? null,
  configuredCacheSizeGB:
    cmdLine.parsed?.storage?.wiredTiger?.engineConfig?.cacheSizeGB ?? null
});

const collectionInfo = db.getCollectionInfos({ name: COLLECTION })[0] ?? null;
output("collection_options", {
  options: collectionInfo?.options ?? null
});

const indexes = db.getCollection(COLLECTION).getIndexes();
output("indexes", { indexes });

const stats = db.getCollection(COLLECTION).stats();

const sizeBytes = typeof stats.size === "number" ? stats.size : null;
const storageSizeBytes =
  typeof stats.storageSize === "number" ? stats.storageSize : null;

output("collection_stats", {
  count: typeof stats.count === "number" ? stats.count : null,
  sizeBytes,
  storageSizeBytes,
  totalIndexSizeBytes:
    typeof stats.totalIndexSize === "number" ? stats.totalIndexSize : null,
  compressionReductionPercent:
    sizeBytes && storageSizeBytes !== null
      ? (1 - storageSizeBytes / sizeBytes) * 100
      : null,
  bucketCount: sumField(stats.timeseries || stats.shards || {}, "bucketCount")
});

try {
  const bucketStats = db.getCollection(BUCKET_COLLECTION).stats();

  output("bucket_stats", {
    count: typeof bucketStats.count === "number" ? bucketStats.count : null,
    sizeBytes: typeof bucketStats.size === "number" ? bucketStats.size : null,
    storageSizeBytes:
      typeof bucketStats.storageSize === "number"
        ? bucketStats.storageSize
        : null,
    totalIndexSizeBytes:
      typeof bucketStats.totalIndexSize === "number"
        ? bucketStats.totalIndexSize
        : null
  });
} catch (error) {
  output("bucket_stats", {
    available: false,
    error: error.message
  });
}

const hello = db.hello();
const isMongos = hello.msg === "isdbgrid";

output("topology", {
  isMongos,
  host: hello.me ?? null,
  setName: hello.setName ?? null
});

if (isMongos) {
  const config = db.getSiblingDB("config");
  const shards = config.shards.find({}).sort({ _id: 1 }).toArray();

  output("shards", {
    count: shards.length,
    names: shards.map((item) => item._id)
  });

  if (stats.shards && typeof stats.shards === "object") {
    const distribution = Object.keys(stats.shards)
      .sort()
      .map((name) => ({
        shard: name,
        buckets: sumField(stats.shards[name], "bucketCount")
      }));

    output("bucket_distribution", {
      shards: distribution,
      totalBuckets:
        distribution.every((item) => typeof item.buckets === "number")
          ? distribution.reduce((sum, item) => sum + item.buckets, 0)
          : null
    });
  }

  try {
    output("balancer", {
      enabled: sh.getBalancerState()
    });
  } catch (error) {
    output("balancer", {
      available: false,
      error: error.message
    });
  }
}
