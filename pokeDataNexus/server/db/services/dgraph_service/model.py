"""Consultas y mutaciones a la base de datos Dgraph en DQL (Dgraph Query Language)."""
#!/usr/bin/env python3
"""
Capa de modelo de base de datos para Dgraph (Esqueleto Genérico).

Plantilla para implementar fácilmente cualquier modelo de datos basado en grafos.
Permite definir esquemas, insertar nodos a partir de diccionarios, crear aristas
(relaciones con soporte de facets) y consultar en DQL.
"""
import json
import logging
import time
from services.mongo_service import model as mongo_model

import pydgraph

# ---------------------------------------------------------------------------
# Definición de Esquema: Tipos y Predicados (Personalizable para tu modelo)
# ---------------------------------------------------------------------------

DEFAULT_TYPE = 'PokemonData'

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

ALL_TYPES = [
  'trainer_name: string @index(exact) .'
  'organization_name: @index(exact) .'
  'pokemon_name: string @index(exact) .'
  'p.type_name: string @index(exact) .'

  'AMISTOSO_A: [uid] .'
  'HOSTIL_A: [uid] .'
  'CONOCE_A: [uid] .'

  'PREFERENCIA_POR_TIPO: [uid] .'
  'AFILIADO_A: [uid] .'
  'PREFERENCIA_DE_POKEMON: [uid] .'

  'INCLINACION_POR: [uid] .'
  'AFILIADO_A_ORG: [uid] .'
  'ENEMISTADO_A_ORG: [uid] .'

  'SUPER_EFICAZ_HACIA: [uid] .'
  'EFICAZ_HACIA: [uid] .'
  'POCO_EFICAZ_HACIA: [uid] .'
  'INMUNE_HACIA: [uid] .'
  'ES_TIPO: [uid] .'
  'EVOLUCIONA_A: [uid] .'
  'MEGA_EVOLUCIONA_A: [uid] .'
  'VARIANTE_A: [uid] .'
]

ALL_PREDICATES = [
  'nombre: string @index(exact, term)',
  'categoria: string @index(exact)',
  'valor: string',
  'relacionado_con: [uid] @reverse',
]



def set_schema(client, schema=None):
  """
  Aplica el esquema (tipos, predicados e índices) en Dgraph.
  Equivalente al DDL en bases de datos relacionales/Cassandra.
  """
  target_schema = schema or SCHEMA
  log.info("Aplicando esquema en Dgraph")
  return client.alter(pydgraph.Operation(schema=target_schema))


def drop_all(client):
  """Elimina todos los datos y el esquema almacenados en Dgraph."""
  log.info("Eliminando todos los datos y esquema en Dgraph (drop_all)")
  return client.alter(pydgraph.Operation(drop_all=True))

#-----------------------------------------------------------------
# FUNCIONES INDISPENSABLES.
#-----------------------------------------------------------------

def M_buscar_pokemon(db, nombre):
    return mongo_model.get_pokemon(db, name=nombre)

def M_buscar_trainer(db, nombre):
    resultados = mongo_model.get_trainers(db, name=nombre)
    return resultados[0] if resultados else None

def M_buscar_organization(db, nombre):
    return mongo_model.get_organization(db, name=nombre)


#-----------------------------------------------------------------
# NUEVAS DEFINICIONES
#-----------------------------------------------------------------



NAME_VARS = """
  trainerName as var(func: eq(triner_name, $name))
  organizationName as var(func: eq(organization_name, $name))
  pokemonName as var(func: eq(pokemon_name, $name))
  pkemonTypeName as var(func: eq(ptype_name, $name))
"""

EFICACIA = {
  1: "SUPER_EFICAZ_HACIA",
  2: "EFICAZ_HACIA",
  3: "POCO_EFICAZ_HACIA",
  4: "INMUNE_HACIA",
}

BUSQUEDAS_MONGO = {
    "Pokemon":      ("pokemon_name",      M_buscar_pokemon),
    "Trainer":      ("trainer_name",      M_buscar_trainer),
    "Organization": ("organization_name", M_buscar_organization),
}

# ---------------------------------------------------------------------------
# Inserción, Relaciones y Operaciones Simplificadas
# ---------------------------------------------------------------------------

def _is_valid_uid(uid: str) -> bool:
  """Verifica si una cadena tiene el formato hexadecimal de UID de Dgraph (ej. '0x1')."""
  if not uid or not isinstance(uid, str):
    return False
  uid = uid.strip()
  if not uid.startswith('0x'):
    return False
  try:
    int(uid, 16)
    return True
  except ValueError:
    return False


def insert_record(client, data: dict, node_type=None):
  """
  Inserta un registro individual (nodo) en el grafo con el tipo especificado o por defecto.
  Retorna el diccionario del nodo con su 'uid' asignado por Dgraph.
  """
  target_type = node_type or data.get('dgraph.type') or DEFAULT_TYPE
  node = dict(data)
  node['dgraph.type'] = target_type

  txn = client.txn()
  try:
    resp = txn.mutate(set_obj=node, commit_now=True)
    uid = list(resp.uids.values())[0] if resp.uids else node.get('uid')
    node['uid'] = uid
    return node
  finally:
    txn.discard()

def get_all_records(client, node_type=None, limit=100):
  """
  Consulta los nodos del tipo especificado o por defecto.
  Incluye propiedades y aristas salientes/entrantes con sus facets.
  """
  target_type = node_type or DEFAULT_TYPE
  query = f"""{{
    all(func: type({target_type}), first: {int(limit)}) {{
      uid
      dgraph.type
      expand(_all_) {{
        uid
        dgraph.type
        expand(_all_)
      }}
    }}
  }}
  """
  txn = client.txn(read_only=True)
  try:
    response = txn.query(query)
    return json.loads(response.json).get('all', [])
  finally:
    txn.discard()d()


def get_record_by_id(client, item_id: str):
  """Consulta un nodo específico por su UID (ej. '0x1')."""
  if not _is_valid_uid(item_id):
      return None

  query = """query record_by_id($id: string) {
    all(func: uid($id)) {
      uid
      dgraph.type
      expand(_all_) {
        uid
        dgraph.type
        expand(_all_)
      }
    }
  }
  """


  txn = client.txn(read_only=True)
  try:
      response = txn.query(query, variables={'$id': item_id.strip()})
      matches = json.loads(response.json).get('all', [])
      if not matches:
          return None
      node = matches[0]
      # En Dgraph, uid(0x...) devuelve {'uid': '0x...'} incluso si el nodo no existe
      if len(node.keys()) <= 1:
          return None
      return node
  finally:
      txn.discard()


def get_records_by_name(client, name: str, limit=100):
  """Consulta todos los nodos que coincidan con el predicado 'nombre'."""
  query = f"""query records_by_name($name: string) {{
      {_BY_NAME_VARS}
      all(func: uid(t, r, ty, p, m), first: {safe_limit}) {{
        uid
        dgraph.type
        expand(_all_) {{
          uid
          expand(_all_)
        }}
      }}
  }}"""
  txn = client.txn(read_only=True)
  try:
    response = txn.query(query, variables={'$name': name.strip()})
    return json.loads(response.json).get('all', [])
  finally:
    txn.discard()


def get_record_by_name(client, name: str):
  """Consulta el primer nodo que coincida con el predicado 'nombre'."""
  matches = get_records_by_name(client, name, limit=1)
  return matches[0] if matches else None


def add_relationship(client, from_uid: str, to_uid: str, predicate='relacionado_con', facets: dict = None):
  """
  Crea una arista (relación) entre dos nodos existentes usando sus UIDs.
  Si el predicado cuenta con la directiva @reverse en el esquema, la relación
  podrá consultarse en ambas direcciones automáticamente.
  """
  source = get_record_by_id(client, from_uid)
  if not source:
    raise ValueError(f"Nodo origen con UID '{from_uid}' no encontrado")

  target = get_record_by_id(client, to_uid)
  if not target:
    raise ValueError(f"Nodo destino con UID '{to_uid}' no encontrado")

  target_ref = {'uid': to_uid.strip()}
  if facets and isinstance(facets, dict):
    for k, v in facets.items():
      if v is not None and v != '':
        target_ref[f"{predicate}|{k}"] = v

  mutation = {
    'uid': from_uid.strip(),
    predicate: [target_ref],
  }

  txn = client.txn()
  try:
    txn.mutate(set_obj=mutation, commit_now=True)
    return {
      'from_uid': from_uid.strip(),
      'to_uid': to_uid.strip(),
      'predicate': predicate,
      'facets': facets or {},
    }
  finally:
    txn.discard()


def delete_record_by_id(client, item_id: str):
"""Elimina un nodo del grafo por su UID."""
existing = get_record_by_id(client, item_id)
if not existing:
    return False

txn = client.txn()
try:
    txn.mutate(del_obj={'uid': item_id.strip()}, commit_now=True)
    return True
finally:
    txn.discard()

#----------------------------------------------------------------------------
#   FUNCIONE dgprah x mongo
#----------------------------------------------------------------------------    
def seguir_ruta(nodos, ruta):
    nodos_actuales = nodos

    for clave in ruta:
      siguientes_nodos = []
      for nodo in nodos_actuales:
        hijos = nodo.get(clave, [])
        for hijo in hijos:
          siguientes_nodos.append(hijo)
      nodos_actuales = siguientes_nodos

    return nodos_actuales


def consulta_con_desglose(client, mongo_db, consulta, valor, rutas, tipo, *extra):

  relaciones = consulta(client, valor, *extra)

  if callable(rutas):
    rutas = rutas(*extra)

  campo, buscar = BUSQUEDAS_MONGO[tipo]

  nombres = []
  for ruta in rutas:
    nodos_alcanzados = seguir_ruta(relaciones, ruta)
    for nodo in nodos_alcanzados:
      if campo in nodo:
        nombres.append(nodo[campo])

  nombres_unicos = []
  for nombre in nombres:
    if nombre not in nombres_unicos:
        nombres_unicos.append(nombre)

  fichas = []
  for nombre in nombres_unicos:
    ficha = buscar(mongo_db, nombre)
    if ficha:
      fichas.append(ficha)

  return {
    "relaciones": relaciones,
    "desglose": fichas,
  }

#----------------------------------------------------------------------------
#   FUNCIONES DE RUTAS
#----------------------------------------------------------------------------

def consultar_pokemon_evoluciones(client, mongo_db, nombre):
  return consulta_con_desglose(client, mongo_db, get_pokemon_evoluciones, nombre,
    [["EVOLUCIONA_A"], ["EVOLUCIONA_A", "EVOLUCIONA_A"]], "Pokemon")

def consultar_pokemon_preevolucion(client, mongo_db, nombre):
  return consulta_con_desglose(client, mongo_db, get_pokemon_preevolucion, nombre,
    [["~EVOLUCIONA_A"], ["~EVOLUCIONA_A", "~EVOLUCIONA_A"]], "Pokemon")

def consultar_entrenador_afi(client, mongo_db, nombre):
  return consulta_con_desglose(client, mongo_db, get_entrenador_afi, nombre,
    [["AFILIADO_A", "~AFILIADO_A"], ["AFILIADO_A", "~AFILIADO_A_ORG"]], "Trainer")

def consultar_entrenador_enemistad_org(client, mongo_db, nombre):
  return consulta_con_desglose(client, mongo_db, get_entrenador_enemistad_org, nombre,
    [["ENEMISTADO_A_ORG", "~AFILIADO_A"], ["ENEMISTADO_A_ORG", "~AFILIADO_A_ORG"]], "Trainer")

def consultar_org_efectivos(client, mongo_db, nombre):
  return consulta_con_desglose(client, mongo_db, get_org_efectivos, nombre,
    [["INCLINACION_POR", "~SUPER_EFICAZ_HACIA", "~ES_TIPO"]], "Pokemon")

def consultar_entrenador_conocidos(client, mongo_db, nombre):
  return consulta_con_desglose(client, mongo_db, get_entrenador_conocidos, nombre,
    [["CONOCE_A"], ["CONOCE_A", "CONOCE_A"]], "Trainer")

def consultar_entrenador_amistad(client, mongo_db, nombre):
  return consulta_con_desglose(client, mongo_db, get_entrenador_amistad, nombre,
    [["AMISTOSO_A"], ["AMISTOSO_A", "AMISTOSO_A"]], "Trainer")

def consultar_entrenador_enemigos(client, mongo_db, nombre):
  return consulta_con_desglose(client, mongo_db, get_entrenador_enemigos, nombre,
    [["HOSTIL_A"], ["HOSTIL_A", "AMISTOSO_A"]], "Trainer")

def consultar_tipo_eficiencia(client, mongo_db, nombre, opcion):
  return _consulta_con_desglose(client, mongo_db, get_tipo_eficiencia, nombre,
    [[EFICACIA[opcion], "~ES_TIPO"]], "Pokemon", opcion)

def consultar_pokemon_eficiencia(client, mongo_db, nombre, opcion):
  return _consulta_con_desglose(client, mongo_db, get_pokemon_eficiencia, nombre,
    [["ES_TIPO", EFICACIA[opcion], "~ES_TIPO"]], "Pokemon", opcion)

def consultar_entrenador_pokemon_favorito(client, mongo_db, nombre, opcion):
  return _consulta_con_desglose(client, mongo_db, get_entrenador_pokemon_favorito, nombre,
    [["PREFERENCIA_DE_POKEMON"]], "Pokemon", opcion)

#----------------------------------------------------------------------------
#   NUEVAS CONSULTAS
#----------------------------------------------------------------------------


"""
query {
  pokemon_evoluciones(func: eq(name_pokemon, "name")) {
    name_pokemon
    EVOLUCIONA_A {
      name_pokemon
      EVOLUCIONA_A {
        name_pokemon
      }
    }
  }
}

"""


def get_pokemon_evoluciones(client, pokemon_name_var):
    ##Consulta: Ver las evoluciones de un pokemon.
    query = """
    query ($pokemon_name_var: string) {
      pokemon_evoluciones(func: eq(pokemon_name, $pokemon_name_var)) {
        pokemon_name
        EVOLUCIONA_A {
          pokemon_name
          EVOLUCIONA_A {
            pokemon_name
          }
        }
      }
    }
    """
    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$pokemon_name_var': pokemon_name_var.strip()})
        return json.loads(response.json).get('pokemon_evoluciones', [])
    finally:
        txn.discard()
#----------------------------------------------------------------------------

"""
query {
  pokemon_preevolucion(func: eq(name_pokemon, "name")) {
    name_pokemon
    ~EVOLUCIONA_A {
      name_pokemon
        ~EVOLUCIONA_A {
           name_pokemon
         }
    }
  }
}

"""

def get_pokemon_preevolucion(client, pokemon_name_var):
    ##Consulta: Ver desde que pokemon evoluciono un pokemon.
    query = """
    query ($pokemon_name_var: string) {
      pokemon_preevolucion(func: eq(pokemon_name, $pokemon_name_var)) {
        pokemon_name
        ~EVOLUCIONA_A {
          pokemon_name
          ~EVOLUCIONA_A {
            pokemon_name
          }
        }
      }
    }
    """
    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$pokemon_name_var': pokemon_name_var.strip()})
        return json.loads(response.json).get('pokemon_preevolucion', [])
    finally:
        txn.discard()

#----------------------------------------------------------------------------

"""
query {
  entrenador_afi(func: eq(name_trainer, "name")) {
    name_trainer
    AFILIADO_A {
      org_name
      ~AFILIADO_A {
        name_trainer
      }
    }
  }
}

"""

def get_entrenador_afi(client, trainer_name_var):
    ##Consulta: Ver los entrenadores afiliados a x org y entrenadores afiliados.
    query = """
    query ($trainer_name_var: string) {
      entrenador_afi(func: eq(trainer_name, $trainer_name_var)) {
        trainer_name
        AFILIADO_A {
          organization_name
          ~AFILIADO_A {
            trainer_name
          }
          ~AFILIADO_A_ORG {
            trainer_name
          }
        }
      }
    }
    """
    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$trainer_name_var': trainer_name_var.strip()})
        return json.loads(response.json).get('entrenador_afi', [])
    finally:
        txn.discard
#----------------------------------------------------------------------------

"""
query {
  entrenador_enemistad_org(func: eq(name_trainer, "name")) {
    name_trainer
    ENEMISTADO_CON {
      org_name
      ~AFILIADO_A {
        name_trainer
      }
    }
  }
}

"""

def get_entrenador_enemistad_org(client, trainer_name_var):
    ##Consulta: Ver los entrenadores enemistados a x org y entrenadores afiliados.
    query = """
    query ($trainer_name_var: string) {
      entrenador_enemistad_org(func: eq(trainer_name, $trainer_name_var)) {
        trainer_name
        ENEMISTADO_A_ORG {
          organization_name
          ~AFILIADO_A {
            trainer_name
          }
          ~AFILIADO_A_ORG {
            trainer_name
          }
        }
      }
    }
    """
    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$trainer_name_var': trainer_name_var.strip()})
        return json.loads(response.json).get('entrenador_enemistad_org', [])
    finally:
        txn.discard()

#----------------------------------------------------------------------------

"""
query {
  tipo_eficiencia(func: eq(name_type, "name")) {
    name_type
    <TIPO DE EFICACIA> {
      name_type
      ~ES_TIPO {
        name_pokemon
      }
    }
  }
}

"""
def get_tipo_eficiencia(client, ptype_name_var, opcion):
    ##Consulta: Ver que tan eficiente es un tipo frente a otro y sus pokemons.
    predicado = EFICACIA.get(opcion)
    if not predicado:
        raise ValueError(f"Opción de eficacia inválida: {opcion}")

    query = """
    query ($ptype_name_var: string) {
      tipo_eficiencia(func: eq(ptype_name, $ptype_name_var)) {
        ptype_name
        __PREDICADO__ {
          ptype_name
          ~ES_TIPO {
            pokemon_name
          }
        }
      }
    }
    """.replace("__PREDICADO__", predicado)

    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$ptype_name_var': ptype_name_var.strip()})
        return json.loads(response.json).get('tipo_eficiencia', [])
    finally:
        txn.discard()
#----------------------------------------------------------------------------

"""
query {
  pokemon_eficiencia(func: eq(name_pokemon, "name")) {
    name_pokemon
    ES_TIPO {
      name_type
      <TIPO DE EFICACIA> {
        name_type
        ~ES_TIPO {
          name_pokemon
        }
      }
    }
  }
}

"""

def get_pokemon_eficiencia(client, pokemon_name_var, opcion):
    ##Consulta: Ver que tan eficiente es un pokemon frente otro a otro tipo y sus pokemons.
    predicado = EFICACIA.get(opcion)
    if not predicado:
        raise ValueError(f"Opción de eficacia inválida: {opcion}")

    query = """
    query ($pokemon_name_var: string) {
      pokemon_eficiencia(func: eq(pokemon_name, $pokemon_name_var)) {
        pokemon_name
        ES_TIPO {
          ptype_name
          __PREDICADO__ {
            ptype_name
            ~ES_TIPO {
              pokemon_name
            }
          }
        }
      }
    }
    """.replace("__PREDICADO__", predicado)

    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$pokemon_name_var': pokemon_name_var.strip()})
        return json.loads(response.json).get('pokemon_eficiencia', [])
    finally:
        txn.discard()
#----------------------------------------------------------------------------

"""
query {
  org_efectivos(func: eq(org_name, "name")) {
    org_name
    INCLINACION_POR {
      name_type
      ~SUPER_EFICAZ_HACIA {
        name_type
        ~ES_TIPO {
          name_pokemon
        }
      }
    }
  }
}

"""

def get_org_efectivos(client, organization_name_var: str):
    ##Consulta: Ver los pokemones que más efectivos frente a una organización.
    query = """
    query ($organization_name_var: string) {
      org_efectivos(func: eq(organization_name, $organization_name_var)) {
        organization_name
        INCLINACION_POR {
          ptype_name
          ~SUPER_EFICAZ_HACIA {
            ptype_name
            ~ES_TIPO {
              pokemon_name
            }
          }
        }
      }
    }
    """
    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$organization_name_var': organization_name_var.strip()})
        return json.loads(response.json).get('org_efectivos', [])
    finally:
        txn.discard()

#----------------------------------------------------------------------------

"""
query {
  entrenador_conocidos(func: eq(name_trainer, “name”)) {
    name_trainer
    CONOCE_A {
      name_trainer
      CONOCE_A {
        name_trainer
      }
    }
  }
}

"""

def get_entrenador_conocidos(client, trainer_name_var: str):
    ##Consulta: Ver que entrenadores conoce a un entrenador y quienes conocen a sus conocidos.
    query = """
    query ($trainer_name_var: string) {
      entrenador_conocidos(func: eq(trainer_name, $trainer_name_var)) {
        trainer_name
        CONOCE_A {
          trainer_name
          CONOCE_A {
            trainer_name
          }
        }
      }
    }
    """
    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$trainer_name_var': trainer_name_var.strip()})
        return json.loads(response.json).get('entrenador_conocidos', [])
    finally:
        txn.discard()
#----------------------------------------------------------------------------

"""
query {
  entrenador_amistad(func: eq(name_trainer, “name”)) {
    name_trainer
    AMISTOSO_A {
      name_trainer
      AMISTOSO_A {
        name_trainer
      }
    }
  }
}

"""

def get_entrenador_amistad(client, trainer_name_var: str):
    ##Consulta: Ver que entrenadores conoce a un entrenador y quienes son amistosos con un entrenador y quienes son amistosos a estos.
    query = """
    query ($trainer_name_var: string) {
      entrenador_amistad(func: eq(trainer_name, $trainer_name_var)) {
        trainer_name
        AMISTOSO_A {
          trainer_name
          AMISTOSO_A {
            trainer_name
          }
        }
      }
    }
    """
    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$trainer_name_var': trainer_name_var.strip()})
        return json.loads(response.json).get('entrenador_amistad', [])
    finally:
        txn.discard()

#----------------------------------------------------------------------------

"""
query {
  entrenador_enemigos(func: eq(name_trainer, “name”)) {
    name_trainer
    HOSTIL_A {
      name_trainer
      AMISTOSO_A {
        name_trainer
      }
    }
  }
}

"""

def get_entrenador_enemigos(client, trainer_name_var: str):
    ##Consulta: Ver que entrenadores están enemistados a un entrenador y cuales son alidaos a estos enemigos.
    query = """
    query ($trainer_name_var: string) {
      entrenador_enemigos(func: eq(trainer_name, $trainer_name_var)) {
        trainer_name
        HOSTIL_A {
          trainer_name
          AMISTOSO_A {
            trainer_name
          }
        }
      }
    }
    """
    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$trainer_name_var': trainer_name_var.strip()})
        return json.loads(response.json).get('entrenador_enemigos', [])
    finally:
        txn.discard()

#----------------------------------------------------------------------------

"""
query {
  entrenador_pokemon_favorito(func: eq(name_trainer, "name")) {
    name_trainer
    PREFERENCIA_DE_POKEMON {
      name_pokemon
      ES_TIPO {
        name_type
        <EFICACIA> {
          name_type
        }
      }
    }
  }
}

"""
def get_entrenador_pokemon_favorito(client, trainer_name_var, opcion):
    ##Consulta: El sistema deberá permitir al usuario ver que pokémons son los que prefiere X entrenador y su eficacia.
    predicado = EFICACIA.get(opcion)
    if not predicado:
        raise ValueError(f"Opción de eficacia inválida: {opcion}")

    query = """
    query ($trainer_name_var: string) {
      entrenador_pokemon_favorito(func: eq(trainer_name, $trainer_name_var)) {
        trainer_name
        PREFERENCIA_DE_POKEMON {
          pokemon_name
          ES_TIPO {
            ptype_name
            __PREDICADO__ {
              ptype_name
            }
          }
        }
      }
    }
    """.replace("__PREDICADO__", predicado)

    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$trainer_name_var': trainer_name_var.strip()})
        return json.loads(response.json).get('entrenador_pokemon_favorito', [])
    finally:
        txn.discard()
#----------------------------------------------------------------------------

"""
query {
  entrenador_tipo_preferido(func: eq(name_trainer, "name")) {
    name_trainer
    PREFERENCIA_POR_TIPO {
      name_type
      <EFICACIA> {
        name_type
      }
    }
  }
}

"""

def get_entrenador_tipo_preferido(client, trainer_name_var, opcion):
    ##Consulta: Permite ver el tipo las preferencias de tipo de un entrenador y su eficacia.
    predicado = EFICACIA.get(opcion)
    if not predicado:
        raise ValueError(f"Opción de eficacia inválida: {opcion}")

    query = """
    query ($trainer_name_var: string) {
      entrenador_tipo_preferido(func: eq(trainer_name, $trainer_name_var)) {
        trainer_name
        PREFERENCIA_POR_TIPO {
          ptype_name
          __PREDICADO__ {
            ptype_name
          }
        }
      }
    }
    """.replace("__PREDICADO__", predicado)

    txn = client.txn(read_only=True)
    try:
        response = txn.query(query, variables={'$trainer_name_var': trainer_name_var.strip()})
        return json.loads(response.json).get('entrenador_tipo_preferido', [])
    finally:
        txn.discard()