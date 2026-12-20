// 00_inicializar_cluster.js
// Inicializa o cluster do docker-compose.cluster.yml (Passo 1 do Capitulo 7):
//   1. replica set dos servidores de configuracao
//   2. replica set de cada shard
//   3. registro dos shards no roteador
// Idempotente: o que ja estiver inicializado ou registrado e mantido.
//
// Execucao, na mesma rede do cluster:
//   docker run --rm --network macksun-cluster -v "$PWD":/scripts -w /scripts mongo:8.0 \
//     mongosh --nodb --quiet --file 00_inicializar_cluster.js
//
// Variaveis opcionais, para nomes diferentes dos do compose de referencia:
//   CONFIG_RS      nome do replica set de configuracao      (padrao configReplSet)
//   CONFIG_MEMBROS membros, separados por virgula            (padrao configsvr1:27017,configsvr2:27017,configsvr3:27017)
//   SHARDS         replSet/host:porta de cada shard, por virgula
//                  (padrao shard1ReplSet/shard1:27017,...,shard4ReplSet/shard4:27017)
//   ROTEADOR       host:porta do mongos                       (padrao mongos:27017)

const env = (n, d) => ((process.env[n] || d) + "").trim();
const CONFIG_RS = env("CONFIG_RS", "configReplSet");
const CONFIG_MEMBROS = env("CONFIG_MEMBROS", "configsvr1:27017,configsvr2:27017,configsvr3:27017").split(",");
const SHARDS = env("SHARDS", [1, 2, 3, 4].map(i => `shard${i}ReplSet/shard${i}:27017`).join(",")).split(",");
const ROTEADOR = env("ROTEADOR", "mongos:27017");

const conectar = (host, tentativas = 60) => {
  for (let i = 1; i <= tentativas; i++) {
    try {
      const c = new Mongo(`mongodb://${host}/?directConnection=true`);
      c.getDB("admin").runCommand({ ping: 1 });
      return c.getDB("admin");
    } catch (e) {
      if (i === tentativas) throw new Error(`${host} nao respondeu: ${e.message}`);
      sleep(2000);
    }
  }
};

const iniciarReplicaSet = (nome, membros, configsvr) => {
  const adm = conectar(membros[0]);
  let iniciado = false;
  try { iniciado = adm.runCommand({ replSetGetStatus: 1 }).ok === 1; } catch (e) { iniciado = false; }
  if (iniciado) { print(`ok        ${nome} ja inicializado`); }
  else {
    const cfg = { _id: nome, members: membros.map((h, i) => ({ _id: i, host: h })) };
    if (configsvr) cfg.configsvr = true;
    const r = adm.runCommand({ replSetInitiate: cfg });
    if (r.ok !== 1) throw new Error(`${nome}: ${r.errmsg}`);
    print(`criado    ${nome} com ${membros.length} membro(s)`);
  }
  for (let i = 0; i < 60; i++) {
    const h = adm.runCommand({ hello: 1 });
    if (h.isWritablePrimary) return;
    sleep(2000);
  }
  throw new Error(`${nome}: nenhum primario eleito`);
};

print("== Servidores de configuracao");
for (const h of CONFIG_MEMBROS) conectar(h);
iniciarReplicaSet(CONFIG_RS, CONFIG_MEMBROS, true);

print("== Shards");
for (const s of SHARDS) {
  const [nome, hosts] = s.split("/");
  iniciarReplicaSet(nome, hosts.split(";"), false);
}

print("== Roteador");
const rot = conectar(ROTEADOR);
const atuais = (rot.runCommand({ listShards: 1 }).shards || []).map(s => s._id);
for (const s of SHARDS) {
  const nome = s.split("/")[0];
  if (atuais.includes(nome)) { print(`ok        ${nome} ja registrado`); continue; }
  const r = rot.runCommand({ addShard: s.replace(/;/g, ","), name: nome });
  if (r.ok !== 1) throw new Error(`addShard ${nome}: ${r.errmsg}`);
  print(`registrado ${nome}`);
}
const lista = rot.runCommand({ listShards: 1 }).shards.map(s => s._id);
print(`== Cluster com ${lista.length} shard(s): ${lista.join(", ")}`);
