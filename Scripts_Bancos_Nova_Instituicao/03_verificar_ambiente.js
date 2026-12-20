// 03_verificar_ambiente.js
// Conferencia somente leitura do banco. Nao altera nada.
// Use nos Passos 4 e 7 do Capitulo 7, apos o cadastro do catalogo, e sempre que quiser comparar um ambiente com o esperado.
//
//   mongosh "mongodb://<host>:<porta>" --file 03_verificar_ambiente.js

const MASTER = (process.env.DB_MASTER_NAME || "craam_master").trim();
const dbm = db.getSiblingDB(MASTER);
let falhas = 0;
const ok = (m) => print(`  OK     ${m}`);
const no = (m) => { falhas++; print(`  FALHA  ${m}`); };

print("== Cluster");
const hello = db.hello();
if (hello.msg === "isdbgrid") {
  const shards = db.adminCommand({ listShards: 1 }).shards || [];
  shards.length ? ok(`${shards.length} shard(s): ${shards.map(s => s._id).join(", ")}`) : no("nenhum shard registrado");
} else {
  print("  conectado a uma instancia unica (sem mongos)");
}
print(`  MongoDB ${db.version()}`);

print(`== Banco de sistema ${MASTER}`);
const esperado = {
  global_data_statistics: ["instrument_1_resolution_1_date_1"],
  instrument_catalog: ["instrument_1"],
  partition_map: ["INSTRUMENT_1_MODE_1_RESOLUTION_1_LEVEL_1_START_DATE_1_END_DATE_1"],
  processed_file_trace: [],
  queue_file_ingestion: ["FILEPATH_1", "STATUS_1_START_TIMESTAMP_1", "STATUS_1_LAST_UPDATED_TIMESTAMP_1"],
  queue_generate_file_to_export_to_cloud: ["instrument_1_resolution_1_date_1"]
};
const cols = dbm.getCollectionNames();
for (const [c, ixs] of Object.entries(esperado)) {
  if (!cols.includes(c)) { no(`colecao ${c} ausente`); continue; }
  const atuais = dbm.getCollection(c).getIndexes();
  for (const n of ixs) {
    atuais.some(i => i.name === n) ? ok(`${c}.${n}`) : no(`${c}.${n} ausente`);
  }
  const extras = atuais.filter(i => i.name !== "_id_" && !ixs.includes(i.name));
  for (const e of extras) print(`  INFO   ${c} tem indice adicional ${e.name} ${JSON.stringify(e.key)}${e.unique ? " unico" : ""}`);
}

print("== Instrument Catalog");
const inst = dbm.instrument_catalog.find({}, { instrument: 1, status: 1, database: 1, partitioning: 1 }).toArray();
if (!inst.length) no("nenhum instrumento cadastrado");
for (const i of inst) {
  const L = i.partitioning && i.partitioning.target_docs_per_collection;
  const H = i.partitioning && i.partitioning.sun_hours_per_day;
  const h = i.database && i.database.connection && i.database.connection.host;
  (i.status === "active") ? ok(`${i.instrument} active, L=${L}, H=${H}, banco=${i.database && i.database.db_name}, host=${h}`)
                          : print(`  INFO   ${i.instrument} status=${i.status}`);
  if (h === "localhost" || h === "127.0.0.1") no(`${i.instrument}: host ${h} nao alcanca o banco a partir do conteiner dos jobs`);
}

print("== Estado das filas");
for (const q of ["queue_file_ingestion", "queue_generate_file_to_export_to_cloud"]) {
  if (!cols.includes(q)) continue;
  const g = dbm.getCollection(q).aggregate([{ $group: { _id: "$STATUS", n: { $sum: 1 } } }]).toArray();
  print(`  ${q}: ${g.length ? g.map(x => `${x._id}=${x.n}`).join(" ") : "vazia"}`);
}

print(falhas === 0 ? "== Ambiente conforme." : `== ${falhas} falha(s).`);
