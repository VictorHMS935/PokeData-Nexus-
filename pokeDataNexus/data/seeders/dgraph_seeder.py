"""Seeder para poblar la base de datos Dgraph."""
"""Seeder para poblar la base de datos Dgraph."""
#!/usr/bin/env python3
"""
Carga de datos para el grafo Pokemon en Dgraph, basada en MongoDB.

Flujo:
  1. Verifica que MongoDB tenga datos (pokemon, entrenadores, organizaciones).
     Si esta vacio, ejecuta mongo_seeder.py automaticamente (se puede
     desactivar con --no-mongo-seed).
  2. Lee de MongoDB los nombres, tipos, equipos y organizaciones reales.
  3. Crea en Dgraph un nodo por cada documento de Mongo (mas un nodo por
     cada tipo de Pokemon que exista en Mongo).
  4. Crea las aristas:
       - ESTATICAS (no aleatorias): eficacia entre tipos, ES_TIPO,
         AFILIADO_A (usa el organization_id real de Mongo) y
         PREFERENCIA_DE_POKEMON (sale del equipo real de Mongo).
       - ALEATORIAS (con semilla fija, reproducibles): relaciones entre
         entrenadores, preferencias de tipo, enemistades con organizaciones,
         inclinacion de organizaciones, alianzas entre organizaciones.
       - HEURISTICAS: EVOLUCIONA_A (Mongo no guarda evoluciones).

Uso (desde data/seeders):
    python dgraph_seeder.py                 # Mongo vacio -> lo siembra solo
    python dgraph_seeder.py --reset         # borra Dgraph y vuelve a sembrar
    python dgraph_seeder.py --trainers 9450 # tamano de Mongo si hay que sembrarlo
    python dgraph_seeder.py --no-mongo-seed # exige que Mongo ya tenga datos

Variables de entorno (las mismas que app.py y mongo_seeder.py):
    DGRAPH_HOST, DGRAPH_PORT, MONGODB_HOST, MONGODB_PORT, MONGODB_DATABASE

Requiere pydgraph y pymongo.
"""

import argparse
import logging
import os
import random
import subprocess
import sys
import time
from collections import Counter, defaultdict

import pydgraph
from pymongo import MongoClient

log = logging.getLogger("dgraph_seeder")

SEED = 42
COLLECTIONS = ("pokemon", "entrenadores", "organizaciones")
MONGO_SEEDER_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "mongo_seeder.py"
)

# El esquema de model.py define AFILIADO_A_ORG dentro de Organization, pero las
# consultas lo recorren esperando entrenadores (~AFILIADO_A_ORG { trainer_name }).
#   "org"     -> Organization -> Organization (alianzas entre organizaciones)
#   "trainer" -> ademas, Trainer -> Organization (misma org que AFILIADO_A),
#                con lo que esas ramas de las consultas devuelven entrenadores.
AFILIADO_A_ORG_MODE = "org"

# ---------------------------------------------------------------------------
# ESQUEMA
# ---------------------------------------------------------------------------
# Se define aqui para que el seeder sea autonomo. Todos los predicados uid
# llevan @reverse porque las consultas de model.py usan aristas inversas
# (~ES_TIPO, ~EVOLUCIONA_A, ~AFILIADO_A, ~SUPER_EFICAZ_HACIA, ...).

SCHEMA = """
trainer_name: string @index(exact) .
organization_name: string @index(exact) .
pokemon_name: string @index(exact) .
ptype_name: string @index(exact) .
mongo_id: string @index(exact) .

AMISTOSO_A: [uid] @reverse .
HOSTIL_A: [uid] @reverse .
CONOCE_A: [uid] @reverse .
PREFERENCIA_POR_TIPO: [uid] @reverse .
AFILIADO_A: [uid] @reverse .
PREFERENCIA_DE_POKEMON: [uid] @reverse .
INCLINACION_POR: [uid] @reverse .
AFILIADO_A_ORG: [uid] @reverse .
ENEMISTADO_A_ORG: [uid] @reverse .
SUPER_EFICAZ_HACIA: [uid] @reverse .
EFICAZ_HACIA: [uid] @reverse .
POCO_EFICAZ_HACIA: [uid] @reverse .
INMUNE_HACIA: [uid] @reverse .
ES_TIPO: [uid] @reverse .
EVOLUCIONA_A: [uid] @reverse .
MEGA_EVOLUCIONA_A: [uid] @reverse .
VARIANTE_A: [uid] @reverse .

type Trainer {
  trainer_name
  mongo_id
  AMISTOSO_A
  HOSTIL_A
  CONOCE_A
  PREFERENCIA_POR_TIPO
  AFILIADO_A
  AFILIADO_A_ORG
  ENEMISTADO_A_ORG
  PREFERENCIA_DE_POKEMON
}

type Organization {
  organization_name
  mongo_id
  INCLINACION_POR
  AFILIADO_A_ORG
  ENEMISTADO_A_ORG
}

type P_Type {
  ptype_name
  SUPER_EFICAZ_HACIA
  EFICAZ_HACIA
  POCO_EFICAZ_HACIA
  INMUNE_HACIA
}

type Pokemon {
  pokemon_name
  mongo_id
  ES_TIPO
  EVOLUCIONA_A
  MEGA_EVOLUCIONA_A
  VARIANTE_A
}
"""

# ---------------------------------------------------------------------------
# DATOS ESTATICOS: TABLA DE EFICACIA DE TIPOS (Gen 6+, con Fairy)
# ---------------------------------------------------------------------------
# Por cada tipo atacante: (super eficaz x2, poco eficaz x0.5, inmune x0).
# EFICAZ_HACIA (opcion 2) se calcula como el resto de tipos: dano neutro x1.

TYPE_CHART = {
    "Normal":   ([], ["Rock", "Steel"], ["Ghost"]),
    "Fire":     (["Grass", "Ice", "Bug", "Steel"], ["Fire", "Water", "Rock", "Dragon"], []),
    "Water":    (["Fire", "Ground", "Rock"], ["Water", "Grass", "Dragon"], []),
    "Electric": (["Water", "Flying"], ["Electric", "Grass", "Dragon"], ["Ground"]),
    "Grass":    (["Water", "Ground", "Rock"],
                 ["Fire", "Grass", "Poison", "Flying", "Bug", "Dragon", "Steel"], []),
    "Ice":      (["Grass", "Ground", "Flying", "Dragon"],
                 ["Fire", "Water", "Ice", "Steel"], []),
    "Fighting": (["Normal", "Ice", "Rock", "Dark", "Steel"],
                 ["Poison", "Flying", "Psychic", "Bug", "Fairy"], ["Ghost"]),
    "Poison":   (["Grass", "Fairy"], ["Poison", "Ground", "Rock", "Ghost"], ["Steel"]),
    "Ground":   (["Fire", "Electric", "Poison", "Rock", "Steel"], ["Grass", "Bug"], ["Flying"]),
    "Flying":   (["Grass", "Fighting", "Bug"], ["Electric", "Rock", "Steel"], []),
    "Psychic":  (["Fighting", "Poison"], ["Psychic", "Steel"], ["Dark"]),
    "Bug":      (["Grass", "Psychic", "Dark"],
                 ["Fire", "Fighting", "Poison", "Flying", "Ghost", "Steel", "Fairy"], []),
    "Rock":     (["Fire", "Ice", "Flying", "Bug"], ["Fighting", "Ground", "Steel"], []),
    "Ghost":    (["Psychic", "Ghost"], ["Dark"], ["Normal"]),
    "Dragon":   (["Dragon"], ["Steel"], ["Fairy"]),
    "Dark":     (["Psychic", "Ghost"], ["Fighting", "Dark", "Fairy"], []),
    "Steel":    (["Ice", "Rock", "Fairy"], ["Fire", "Water", "Electric", "Steel"], []),
    "Fairy":    (["Fighting", "Dragon", "Dark"], ["Fire", "Poison", "Steel"], []),
}

# ---------------------------------------------------------------------------
# DATOS CURADOS (solo se usan si esos nombres existen en Mongo)
# ---------------------------------------------------------------------------

CURATED_FRIENDS = [
    ("Ash Ketchum", "Misty"), ("Ash Ketchum", "Brock"), ("Misty", "Brock"),
    ("May", "Max"), ("Dawn", "Ash Ketchum"), ("Serena", "Clemont"),
    ("Clemont", "Bonnie"), ("Iris", "Cilan"), ("Lillie", "Mallow"),
    ("Kiawe", "Lana"), ("Goh", "Chloe Cerise"), ("Goh", "Ash Ketchum"),
    ("Leon", "Hop"),
]

CURATED_RIVALS = [
    ("Jessie", "Ash Ketchum"), ("James", "Ash Ketchum"),
    ("Paul", "Ash Ketchum"), ("Gary Oak", "Ash Ketchum"),
    ("Silver", "Ethan"), ("Blue", "Red"),
]

CURATED_ENEMY_ORGS = [
    ("Ash Ketchum", "Team Rocket"), ("Misty", "Team Rocket"),
    ("Brock", "Team Rocket"), ("Gary Oak", "Team Rocket"),
    ("May", "Team Magma"), ("Brendan", "Team Aqua"),
]

ORG_TYPE_AFFINITY = {
    "Team Rocket": ["Poison", "Dark"],
    "Team Magma": ["Fire", "Ground"],
    "Team Aqua": ["Water"],
    "Team Galactic": ["Psychic", "Steel"],
    "Team Plasma": ["Dark", "Electric"],
    "Team Flare": ["Fire", "Fairy"],
    "Team Skull": ["Poison", "Dark"],
    "Fundacion Aether": ["Psychic", "Fairy"],
    "Team Yell": ["Dark"],
    "Gimnasio de Ciudad Celeste": ["Water"],
    "Gimnasio de Ciudad Plateada": ["Rock", "Ground"],
}


# ---------------------------------------------------------------------------
# MONGODB
# ---------------------------------------------------------------------------

def connect_mongo(retries=5, delay=5):
    host = os.getenv("MONGODB_HOST", "localhost")
    port = int(os.getenv("MONGODB_PORT", "27017"))
    database = os.getenv("MONGODB_DATABASE", "pokemon_db")

    last_exc = None
    for attempt in range(1, retries + 1):
        try:
            log.info("Conectando a MongoDB en %s:%s (intento %s/%s)", host, port, attempt, retries)
            client = MongoClient(host=host, port=port, serverSelectionTimeoutMS=5000)
            client.admin.command("ping")
            return client, client[database]
        except Exception as exc:
            last_exc = exc
            log.warning("Fallo de conexion a MongoDB: %s", exc)
            if attempt < retries:
                time.sleep(delay)
    raise last_exc


def mongo_counts(db):
    return {name: db[name].count_documents({}) for name in COLLECTIONS}


def ensure_mongo_data(db, auto_seed=True, trainers=450):
    """Garantiza que Mongo tenga datos; si no, ejecuta mongo_seeder.py."""
    counts = mongo_counts(db)
    if all(counts.values()):
        log.info("MongoDB ya tiene datos: %s", counts)
        return counts

    if not auto_seed:
        raise SystemExit(
            f"[ERROR] MongoDB no tiene datos suficientes {counts}. "
            "Ejecuta mongo_seeder.py primero o quita --no-mongo-seed."
        )

    if not os.path.exists(MONGO_SEEDER_PATH):
        raise SystemExit(f"[ERROR] No se encontro {MONGO_SEEDER_PATH}")

    cmd = [sys.executable, MONGO_SEEDER_PATH, "--trainers", str(trainers)]
    if any(counts.values()):
        log.warning("Mongo tiene datos parciales %s; se ejecutara mongo_seeder con --reset", counts)
        cmd.append("--reset")

    log.info("MongoDB vacio: ejecutando %s", " ".join(cmd))
    result = subprocess.run(cmd, cwd=os.path.dirname(MONGO_SEEDER_PATH))

    counts = mongo_counts(db)
    if not all(counts.values()):
        raise SystemExit(f"[ERROR] mongo_seeder no dejo datos en Mongo: {counts}")
    if result.returncode != 0:
        # mongo_seeder inserta primero y crea indices al final; si solo fallo
        # ese ultimo paso, los datos ya estan y se puede continuar.
        log.warning("mongo_seeder termino con codigo %s, pero los datos existen: %s",
                    result.returncode, counts)
    return counts


def norm_type(value):
    return str(value).strip().capitalize() if value else None


def load_from_mongo(db):
    """Lee de Mongo solo lo que Dgraph necesita."""
    pokemon = list(db["pokemon"].find(
        {}, {"name": 1, "pokedex_number": 1, "types": 1, "base_stats": 1}
    ))
    trainers = list(db["entrenadores"].find(
        {}, {"name": 1, "region": 1, "organization_id": 1, "current_pokemon": 1}
    ))
    orgs = list(db["organizaciones"].find({}, {"name": 1}))

    pokemon = _unique_by_name(pokemon, "pokemon")
    trainers = _unique_by_name(trainers, "entrenadores")
    orgs = _unique_by_name(orgs, "organizaciones")

    pokemon.sort(key=lambda d: d["pokedex_number"])
    trainers.sort(key=lambda d: d["name"])
    orgs.sort(key=lambda d: d["name"])
    return {"pokemon": pokemon, "trainers": trainers, "orgs": orgs}


def _unique_by_name(docs, label):
    """Las consultas de Dgraph buscan por nombre exacto: se exige unicidad."""
    seen, result = set(), []
    for doc in docs:
        name = doc.get("name")
        if not name:
            continue
        if name in seen:
            log.warning("Nombre duplicado en %s: '%s' (se omite)", label, name)
            continue
        seen.add(name)
        result.append(doc)
    return result


# ---------------------------------------------------------------------------
# CONSTRUCCION DEL GRAFO (en memoria, sin tocar Dgraph)
# ---------------------------------------------------------------------------

def _add(edges, src, pred, dst):
    if src != dst:
        edges[src][pred].add(dst)


def build_graph(data, seed=SEED):
    """
    Devuelve (nodes, edges):
      nodes: lista de dicts con 'uid': '_:blank' listos para mutar.
      edges: {blank_origen: {predicado: {blank_destino, ...}}}
    """
    rng = random.Random(seed)
    nodes = []
    edges = defaultdict(lambda: defaultdict(set))

    # -- Nodos P_Type: tipos que realmente existen en Mongo -----------------
    present_types = sorted({
        norm_type(t)
        for p in data["pokemon"] for t in p.get("types", []) if norm_type(t)
    })
    type_bn = {}
    for i, name in enumerate(present_types):
        bn = f"ty{i}"
        type_bn[name] = bn
        nodes.append({"uid": f"_:{bn}", "dgraph.type": "P_Type", "ptype_name": name})

    # -- Nodos Organization --------------------------------------------------
    org_bn, org_bn_by_name = {}, {}
    for i, org in enumerate(data["orgs"]):
        bn = f"or{i}"
        org_bn[str(org["_id"])] = bn
        org_bn_by_name[org["name"]] = bn
        nodes.append({
            "uid": f"_:{bn}", "dgraph.type": "Organization",
            "organization_name": org["name"], "mongo_id": str(org["_id"]),
        })

    # -- Nodos Pokemon -------------------------------------------------------
    pk_bn, pk_types = {}, {}
    for i, pk in enumerate(data["pokemon"]):
        bn = f"pk{i}"
        pk_bn[str(pk["_id"])] = bn
        nodes.append({
            "uid": f"_:{bn}", "dgraph.type": "Pokemon",
            "pokemon_name": pk["name"], "mongo_id": str(pk["_id"]),
        })
        pk_types[bn] = [norm_type(t) for t in pk.get("types", []) if norm_type(t) in type_bn]

    # -- Nodos Trainer -------------------------------------------------------
    tr_bn, tr_bn_by_name = {}, {}
    for i, tr in enumerate(data["trainers"]):
        bn = f"tr{i}"
        tr_bn[str(tr["_id"])] = bn
        tr_bn_by_name[tr["name"]] = bn
        nodes.append({
            "uid": f"_:{bn}", "dgraph.type": "Trainer",
            "trainer_name": tr["name"], "mongo_id": str(tr["_id"]),
        })

    # ======================================================================
    # ARISTAS ESTATICAS
    # ======================================================================

    # Eficacia entre tipos (solo entre tipos presentes en Mongo)
    for attacker, (strong, weak, immune) in TYPE_CHART.items():
        if attacker not in type_bn:
            continue
        strong, weak, immune = set(strong), set(weak), set(immune)
        for target in present_types:
            if target in strong:
                pred = "SUPER_EFICAZ_HACIA"
            elif target in weak:
                pred = "POCO_EFICAZ_HACIA"
            elif target in immune:
                pred = "INMUNE_HACIA"
            else:
                pred = "EFICAZ_HACIA"
            # Directo (sin _add): un tipo SI puede ser (in)eficaz contra si mismo
            edges[type_bn[attacker]][pred].add(type_bn[target])

    # Pokemon -> tipo (directo de Mongo)
    for bn, tlist in pk_types.items():
        for t in tlist:
            _add(edges, bn, "ES_TIPO", type_bn[t])

    # Entrenador -> organizacion (organization_id real de Mongo)
    trainer_org = {}
    for tr in data["trainers"]:
        tbn = tr_bn[str(tr["_id"])]
        obn = org_bn.get(str(tr.get("organization_id")))
        if obn:
            trainer_org[tbn] = obn
            _add(edges, tbn, "AFILIADO_A", obn)
            if AFILIADO_A_ORG_MODE == "trainer":
                _add(edges, tbn, "AFILIADO_A_ORG", obn)

    # ======================================================================
    # EVOLUCIONES (heuristica: Mongo no tiene datos de evolucion)
    # ======================================================================
    _build_evolutions(data["pokemon"], pk_bn, edges)

    # ======================================================================
    # ARISTAS ALEATORIAS: ENTRENADORES
    # ======================================================================
    all_tr = sorted(tr_bn.values(), key=lambda b: int(b[2:]))
    region_index = defaultdict(list)
    for tr in data["trainers"]:
        region_index[tr.get("region")].append(tr_bn[str(tr["_id"])])

    knows, friends, hostile = defaultdict(set), defaultdict(set), defaultdict(set)

    for a, b in CURATED_FRIENDS:
        if a in tr_bn_by_name and b in tr_bn_by_name:
            x, y = tr_bn_by_name[a], tr_bn_by_name[b]
            friends[x].add(y); friends[y].add(x)
            knows[x].add(y); knows[y].add(x)
    for a, b in CURATED_RIVALS:
        if a in tr_bn_by_name and b in tr_bn_by_name:
            x, y = tr_bn_by_name[a], tr_bn_by_name[b]
            hostile[x].add(y); hostile[y].add(x)
            knows[x].add(y); knows[y].add(x)

    # Conocidos: 70% de la misma region
    for tr in data["trainers"]:
        me = tr_bn[str(tr["_id"])]
        same = [x for x in region_index[tr.get("region")] if x != me]
        for _ in range(rng.randint(3, 8)):
            pool = same if same and rng.random() < 0.7 else all_tr
            other = rng.choice(pool)
            if other != me:
                knows[me].add(other)

    # Amistades: subconjunto de conocidos, a veces reciprocas
    for tr in data["trainers"]:
        me = tr_bn[str(tr["_id"])]
        candidates = sorted(knows[me] - hostile[me] - {me})
        if candidates:
            for other in rng.sample(candidates, min(rng.randint(1, 3), len(candidates))):
                friends[me].add(other)
                if rng.random() < 0.6:
                    friends[other].add(me)
                    knows[other].add(me)

    # Enemistades: 60% de los entrenadores tiene 1-2 rivales
    for tr in data["trainers"]:
        me = tr_bn[str(tr["_id"])]
        if rng.random() < 0.6:
            for _ in range(rng.randint(1, 2)):
                other = rng.choice(all_tr)
                if other != me and other not in friends[me]:
                    hostile[me].add(other)
                    if rng.random() < 0.3 and me not in friends[other]:
                        hostile[other].add(me)

    for me in all_tr:
        hostile[me] -= friends[me]
        knows[me] |= friends[me] | hostile[me]
        knows[me].discard(me)
        for other in knows[me]:
            _add(edges, me, "CONOCE_A", other)
        for other in friends[me]:
            _add(edges, me, "AMISTOSO_A", other)
        for other in hostile[me]:
            _add(edges, me, "HOSTIL_A", other)

    # Preferencia de pokemon (sale del equipo real) y de tipo (sale del equipo)
    all_pk = sorted(pk_bn.values(), key=lambda b: int(b[2:]))
    for tr in data["trainers"]:
        me = tr_bn[str(tr["_id"])]
        team = [pk_bn[str(pid)] for pid in tr.get("current_pokemon", []) if str(pid) in pk_bn]

        favs = set()
        if team:
            favs.update(rng.sample(team, min(rng.randint(1, 3), len(team))))
        if all_pk and (not favs or rng.random() < 0.15):
            favs.add(rng.choice(all_pk))
        for pk in favs:
            _add(edges, me, "PREFERENCIA_DE_POKEMON", pk)

        team_types = [t for pk in team for t in pk_types[pk]]
        liked = set()
        for _ in range(rng.randint(1, 3)):
            if team_types and rng.random() < 0.8:
                liked.add(rng.choice(team_types))
            else:
                liked.add(rng.choice(present_types))
        for t in liked:
            _add(edges, me, "PREFERENCIA_POR_TIPO", type_bn[t])

    # Enemistad con organizaciones (distinta a la propia)
    for a, o in CURATED_ENEMY_ORGS:
        if a in tr_bn_by_name and o in org_bn_by_name:
            if trainer_org.get(tr_bn_by_name[a]) != org_bn_by_name[o]:
                _add(edges, tr_bn_by_name[a], "ENEMISTADO_A_ORG", org_bn_by_name[o])

    all_orgs = sorted(org_bn.values(), key=lambda b: int(b[2:]))
    for tr in data["trainers"]:
        me = tr_bn[str(tr["_id"])]
        if rng.random() < 0.7:
            for _ in range(rng.randint(1, 2)):
                o = rng.choice(all_orgs)
                if o != trainer_org.get(me):
                    _add(edges, me, "ENEMISTADO_A_ORG", o)

    # ======================================================================
    # ARISTAS ALEATORIAS: ORGANIZACIONES
    # ======================================================================
    for org in data["orgs"]:
        me = org_bn[str(org["_id"])]

        preferred = [t for t in ORG_TYPE_AFFINITY.get(org["name"], []) if t in type_bn]
        if not preferred:
            preferred = rng.sample(present_types, min(rng.randint(1, 3), len(present_types)))
        for t in preferred:
            _add(edges, me, "INCLINACION_POR", type_bn[t])

        others = [o for o in all_orgs if o != me]
        if others:
            for o in rng.sample(others, min(rng.randint(1, 2), len(others))):
                _add(edges, me, "AFILIADO_A_ORG", o)

    return nodes, edges


def _build_evolutions(pokemon, pk_bn, edges):
    """
    Mongo no guarda evoluciones. Heuristica para que EVOLUCIONA_A sea creible:
    A evoluciona a B si B tiene un numero de Pokedex cercano (+1 o +2), comparte
    algun tipo, tiene stats totales mayores (sin saltos absurdos) y A no es un
    Pokemon ya muy fuerte. Maximo una evolucion por Pokemon y cadenas de hasta
    3 etapas.
    """
    def bst(pk):
        return sum((pk.get("base_stats") or {}).values())

    def types(pk):
        return {norm_type(t) for t in pk.get("types", []) if norm_type(t)}

    stage = {}
    has_pre = set()
    ordered = sorted(pokemon, key=lambda p: p["pokedex_number"])

    for i, a in enumerate(ordered):
        a_id = str(a["_id"])
        stage.setdefault(a_id, 0)
        if stage[a_id] >= 2 or bst(a) > 530:
            continue
        for b in ordered[i + 1:]:
            gap = b["pokedex_number"] - a["pokedex_number"]
            if gap > 2:
                break
            b_id = str(b["_id"])
            diff = bst(b) - bst(a)
            if b_id in has_pre or not (types(a) & types(b)) or not (20 <= diff <= 200):
                continue
            _add(edges, pk_bn[a_id], "EVOLUCIONA_A", pk_bn[b_id])
            has_pre.add(b_id)
            stage[b_id] = stage[a_id] + 1
            break


# ---------------------------------------------------------------------------
# ESCRITURA EN DGRAPH
# ---------------------------------------------------------------------------

def connect_dgraph(retries=5, delay=5):
    host = os.getenv("DGRAPH_HOST", "localhost")
    port = int(os.getenv("DGRAPH_PORT", "9080"))
    addr = f"{host}:{port}"

    last_exc = None
    for attempt in range(1, retries + 1):
        try:
            log.info("Conectando a Dgraph en %s (intento %s/%s)", addr, attempt, retries)
            stub = pydgraph.DgraphClientStub(addr)
            client = pydgraph.DgraphClient(stub)
            client.check_version()
            return stub, client
        except Exception as exc:
            last_exc = exc
            log.warning("Fallo de conexion a Dgraph: %s", exc)
            if attempt < retries:
                time.sleep(delay)
    raise last_exc


def dgraph_has_data(client):
    query = "{ t(func: type(Trainer), first: 1) { uid } p(func: type(Pokemon), first: 1) { uid } }"
    txn = client.txn(read_only=True)
    try:
        import json
        res = json.loads(txn.query(query).json)
        return bool(res.get("t") or res.get("p"))
    except Exception:
        return False
    finally:
        txn.discard()


def _mutate(client, payload, retries=5):
    for attempt in range(1, retries + 1):
        txn = client.txn()
        try:
            return txn.mutate(set_obj=payload, commit_now=True)
        except pydgraph.errors.AbortedError:
            if attempt == retries:
                raise
            time.sleep(0.5 * attempt)
        finally:
            txn.discard()


def write_nodes(client, nodes, batch_size=1000):
    """Inserta los nodos con blank nodes y devuelve {blank: uid_real}."""
    uid_of = {}
    for start in range(0, len(nodes), batch_size):
        chunk = nodes[start:start + batch_size]
        resp = _mutate(client, chunk)
        uid_of.update(dict(resp.uids))
    return uid_of


def write_edges(client, edges, uid_of, batch_size=500):
    """Un objeto por nodo origen con todos sus predicados; por lotes."""
    payloads = []
    for src, preds in edges.items():
        obj = {"uid": uid_of[src]}
        for pred, dsts in preds.items():
            obj[pred] = [{"uid": uid_of[d]} for d in sorted(dsts)]
        payloads.append(obj)

    for start in range(0, len(payloads), batch_size):
        _mutate(client, payloads[start:start + batch_size])
    return len(payloads)


def verify(client):
    import json
    txn = client.txn(read_only=True)
    try:
        counts = {}
        for t in ("Pokemon", "Trainer", "Organization", "P_Type"):
            res = json.loads(txn.query(f"{{ q(func: type({t})) {{ count(uid) }} }}").json)
            counts[t] = res["q"][0]["count"] if res.get("q") else 0
        return counts
    finally:
        txn.discard()


def seed_dgraph(client, data, reset=False, seed=SEED):
    if reset:
        log.warning("--reset: se eliminan TODOS los datos y el esquema de Dgraph")
        client.alter(pydgraph.Operation(drop_all=True))
        time.sleep(1)
    elif dgraph_has_data(client):
        raise SystemExit("[ERROR] Dgraph ya tiene datos. Vuelve a ejecutar con --reset para reemplazarlos.")

    log.info("Aplicando esquema")
    client.alter(pydgraph.Operation(schema=SCHEMA))

    nodes, edges = build_graph(data, seed)
    log.info("Grafo construido en memoria: %s nodos, %s nodos con aristas", len(nodes), len(edges))

    log.info("Insertando nodos")
    uid_of = write_nodes(client, nodes)

    log.info("Insertando aristas")
    write_edges(client, edges, uid_of)

    tally = Counter()
    for preds in edges.values():
        for pred, dsts in preds.items():
            tally[pred] += len(dsts)
    return verify(client), tally


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def parse_args():
    p = argparse.ArgumentParser(description="Genera el grafo de Dgraph a partir de MongoDB.")
    p.add_argument("--reset", action="store_true",
                   help="Borra datos y esquema de Dgraph antes de sembrar.")
    p.add_argument("--no-mongo-seed", action="store_true",
                   help="No ejecutar mongo_seeder.py automaticamente si Mongo esta vacio.")
    p.add_argument("--trainers", type=int, default=450,
                   help="Entrenadores a generar si hay que sembrar Mongo (default 450).")
    p.add_argument("--seed", type=int, default=SEED,
                   help="Semilla para las relaciones aleatorias.")
    return p.parse_args()


def main():
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    mongo_client = stub = None
    try:
        mongo_client, db = connect_mongo()
        ensure_mongo_data(db, auto_seed=not args.no_mongo_seed, trainers=args.trainers)
        data = load_from_mongo(db)
        log.info("Leido de Mongo: %s pokemon, %s entrenadores, %s organizaciones",
                 len(data["pokemon"]), len(data["trainers"]), len(data["orgs"]))

        stub, client = connect_dgraph()
        counts, tally = seed_dgraph(client, data, reset=args.reset, seed=args.seed)

        print("\n[OK] Carga de Dgraph completada.")
        print("  Nodos:")
        for name, n in counts.items():
            print(f"    {name:<13}{n:>6}")
        print("  Aristas:")
        for pred, n in sorted(tally.items()):
            print(f"    {pred:<24}{n:>6}")
        print("\nEjemplos que puedes probar:")
        print("  GET /dgraph/pokemons/Pikachu?consulta=evoluciones")
        print("  GET /dgraph/pokemons/Pikachu?consulta=eficiencia&opcion=1")
        print("  GET /dgraph/trainers/Ash%20Ketchum?consulta=amistades")
        print("  GET /dgraph/trainers/Ash%20Ketchum?consulta=afiliaciones")
        print("  GET /dgraph/types/Fire?opcion=1")
        print("  GET /dgraph/organizations/Team%20Rocket")
        return 0

    except SystemExit:
        raise
    except Exception as exc:
        logging.exception("No se pudo completar la carga de Dgraph: %s", exc)
        return 1
    finally:
        if stub is not None:
            try:
                stub.close()
            except Exception:
                pass
        if mongo_client is not None:
            mongo_client.close()


if __name__ == "__main__":
    raise SystemExit(main())