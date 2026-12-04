<<<<<<< HEAD
=======
"""Consultas y operaciones a la base de datos MongoDB en MQL (MongoDB Query Language)."""
>>>>>>> origin/rama-prueba/dgraph
#!/usr/bin/env python3
"""
Capa de modelo de base de datos para MongoDB.

Plantilla para implementar fácilmente cualquier modelo de datos basado en documentos.
Permite insertar y consultar diccionarios directamente sin esquemas rígidos.
"""
import logging
import time
from bson.objectid import ObjectId
from pymongo import MongoClient

<<<<<<< HEAD
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Conexión a MongoDB
# ---------------------------------------------------------------------------

class MongoConnection:

    def __init__(self, host='localhost', port=27017, database='pokemon_db'):
        self.host = host
        self.port = port
        self.database_name = database
        self.client = None
        self.db = None

    def connect(self, retries=5, delay=5):
        last_exc = None
        for attempt in range(1, retries + 1):
            try:
                log.info(f"Conectando a MongoDB en {self.host}:{self.port} (intento {attempt}/{retries})")
                self.client = MongoClient(
                    host=self.host,
                    port=self.port,
                    serverSelectionTimeoutMS=5000,
                )
                # Verificar conectividad inmediata con ping
                self.client.admin.command('ping')
                self.db = self.client[self.database_name]
                return True
            except Exception as e:
                last_exc = e
                log.warning(f"Fallo de conexión ({attempt}/{retries}): {e}")
                if attempt < retries:
                    time.sleep(delay)
        raise last_exc

    def close(self):
        if self.client:
            try:
                self.client.close()
            except Exception:
                pass

    def is_connected(self):
        if self.client is None:
            return False
        try:
            self.client.admin.command('ping')
            return True
        except Exception:
            return False


=======
>>>>>>> origin/rama-prueba/dgraph
# ---------------------------------------------------------------------------
# Definición de Colecciones e Índices
# ---------------------------------------------------------------------------

DEFAULT_COLLECTION = 'sample_items'

# # Lista de configuraciones de índices de ejemplo: (colección, campos_o_clave, opciones)
# ALL_INDEXES = [
#     (DEFAULT_COLLECTION, [('nombre', 1)], {'name': 'idx_nombre'}),
# ]

def create_indexes(db):
    """
    Crea los indices utilizados por los requerimientos
    funcionales del sistema.
    """

    indexes = [
        (
            'pokemon',
            [('name', 1)],
            'idx_pokemon_name',
            {}
        ),
        (
            'pokemon',
            [('pokedex_number', 1)],
            'idx_pokemon_pokedex',
            {'unique': True}
        ),
        (
            'pokemon',
            [('types', 1)],
            'idx_pokemon_types',
            {}
        ),
        (
            'entrenadores',
            [('region', 1)],
            'idx_entrenadores_region',
            {}
        ),
        (
            'entrenadores',
            [('name', 1)],
            'idx_entrenadores_name',
            {}
        ),
        (
            'entrenadores',
            [('organization_id', 1)],
            'idx_entrenadores_organization',
            {}
        ),
        (
            'organizaciones',
            [('name', 1)],
            'idx_organizaciones_name',
            {'unique': True}
        )
    ]

    created = []

    for collection_name, keys, index_name, options in indexes:

        collection = db[collection_name]

        result = collection.create_index(
            keys,
            name=index_name,
            **options
        )

        created.append({
            'collection': collection_name,
            'index': result
        })

        log.info(
            f"Indice creado: {collection_name} - {index_name}"
        )

    return created

# ---------------------------------------------------------------------------
# Utilidad para convertir ObjectId a String
# ---------------------------------------------------------------------------

def serialize_document(document):
    """
    Convierte los ObjectId de MongoDB a String para permitir
    la serializacion de los resultados como JSON.
    """

    if isinstance(document, ObjectId):
        return str(document)

    if isinstance(document, list):
        return [serialize_document(item) for item in document]

    if isinstance(document, dict):
        return {
            key: serialize_document(value)
            for key, value in document.items()
        }

    return document


# ---------------------------------------------------------------------------
# RF-MON-01: Consultar informacion de un Pokemon
# ---------------------------------------------------------------------------

def get_pokemon(db, name=None, pokedex_number=None):
    """Consulta un Pokemon mediante su nombre o numero de Pokedex."""

    collection = db['pokemon']

    if name is not None:
        query = {'name': name}
    else:
        query = {'pokedex_number': pokedex_number}

    result = collection.find_one(query)

    return serialize_document(result) if result else None


# ---------------------------------------------------------------------------
# RF-MON-02 y RF-MON-03: Consultar entrenadores
# ---------------------------------------------------------------------------

def get_trainers(db, region=None, name=None):
    """
    Consulta entrenadores por region o nombre.
    Los dos criterios se utilizan de forma independiente.
    """

    collection = db['entrenadores']

    if region is not None:
        query = {'region': region}
    else:
        query = {'name': name}

    cursor = collection.find(
        query,
        {
            'name': 1,
            'region': 1,
            'organization_id': 1
        }
    )

    results = list(cursor)

    return serialize_document(results)


# ---------------------------------------------------------------------------
# RF-MON-04: Consultar entrenadores por organizacion
# ---------------------------------------------------------------------------

def get_trainers_by_organization(db, organization_name):
    """
    Busca una organizacion y obtiene los entrenadores relacionados
    mediante una aggregation pipeline y $lookup.
    """

    organization = db['organizaciones'].find_one(
        {'name': organization_name},
        {'_id': 1}
    )

    if not organization:
        return None

    pipeline = [
        {
            '$match': {
                'organization_id': organization['_id']
            }
        },
        {
            '$lookup': {
                'from': 'organizaciones',
                'localField': 'organization_id',
                'foreignField': '_id',
                'as': 'organizacion'
            }
        },
        {
            '$unwind': '$organizacion'
        },
        {
            '$project': {
                '_id': 0,
                'name': 1,
                'region': 1,
                'organization': '$organizacion.name'
            }
        }
    ]

    results = list(
        db['entrenadores'].aggregate(pipeline)
    )

    return serialize_document(results)


# ---------------------------------------------------------------------------
# RF-MON-05: Consultar Pokemon por tipo
# ---------------------------------------------------------------------------

def get_pokemon_by_type(db, pokemon_type):
    """Obtiene los nombres de Pokemon que pertenecen a un tipo."""

    collection = db['pokemon']

    cursor = collection.find(
        {'types': pokemon_type},
        {
            '_id': 0,
            'name': 1
        }
    )

    return list(cursor)


# ---------------------------------------------------------------------------
# RF-MON-06: Consultar tipos de un Pokemon
# ---------------------------------------------------------------------------

def get_pokemon_types(db, name):
    """Obtiene los tipos asociados a un Pokemon."""

    collection = db['pokemon']

    result = collection.find_one(
        {'name': name},
        {
            '_id': 0,
            'name': 1,
            'types': 1
        }
    )

    return result


# ---------------------------------------------------------------------------
# RF-MON-07: Consultar equipo de un entrenador
# ---------------------------------------------------------------------------

def get_trainer_team(db, name):
    """
    Recupera los Pokemon de un entrenador mediante
    una aggregation pipeline y $lookup.
    """

    pipeline = [
        {
            '$match': {
                'name': name
            }
        },
        {
            '$lookup': {
                'from': 'pokemon',
                'localField': 'current_pokemon',
                'foreignField': '_id',
                'as': 'equipo'
            }
        },
        {
            '$project': {
                '_id': 0,
                'entrenador': '$name',
                'region': 1,
                'equipo': {
                    '$map': {
                        'input': {
                            '$ifNull': ['$equipo', []]
                        },
                        'as': 'p',
                        'in': {
                            'pokedex_number': '$$p.pokedex_number',
                            'name': '$$p.name',
                            'types': '$$p.types',
                            'base_stats': '$$p.base_stats',
                            'abilities': '$$p.abilities'
                        }
                    }
                }
            }
        }
    ]

    results = list(
        db['entrenadores'].aggregate(pipeline)
    )

    return serialize_document(results)


# ---------------------------------------------------------------------------
# RF-MON-08: Comparar estadisticas de dos Pokemon
# ---------------------------------------------------------------------------

def compare_pokemon(db, pokedex_a, pokedex_b):
    """
    Compara las estadisticas base de dos Pokemon mediante
    una aggregation pipeline.
    """

    pipeline = [
        {
            '$match': {
                'pokedex_number': {
                    '$in': [pokedex_a, pokedex_b]
                }
            }
        },
        {
            '$group': {
                '_id': None,

                'pokemonA': {
                    '$max': {
                        '$cond': [
                            {
                                '$eq': [
                                    '$pokedex_number',
                                    pokedex_a
                                ]
                            },
                            {
                                'name': '$name',
                                'base_stats': '$base_stats'
                            },
                            None
                        ]
                    }
                },

                'pokemonB': {
                    '$max': {
                        '$cond': [
                            {
                                '$eq': [
                                    '$pokedex_number',
                                    pokedex_b
                                ]
                            },
                            {
                                'name': '$name',
                                'base_stats': '$base_stats'
                            },
                            None
                        ]
                    }
                }
            }
        },
        {
            '$project': {
                '_id': 0,

                'pokemonA': '$pokemonA.name',
                'pokemonB': '$pokemonB.name',

                'differences': {

                    'hp': {
                        '$subtract': [
                            '$pokemonA.base_stats.hp',
                            '$pokemonB.base_stats.hp'
                        ]
                    },

                    'attack': {
                        '$subtract': [
                            '$pokemonA.base_stats.attack',
                            '$pokemonB.base_stats.attack'
                        ]
                    },

                    'defense': {
                        '$subtract': [
                            '$pokemonA.base_stats.defense',
                            '$pokemonB.base_stats.defense'
                        ]
                    },

                    'special_attack': {
                        '$subtract': [
                            '$pokemonA.base_stats.special_attack',
                            '$pokemonB.base_stats.special_attack'
                        ]
                    },

                    'special_defense': {
                        '$subtract': [
                            '$pokemonA.base_stats.special_defense',
                            '$pokemonB.base_stats.special_defense'
                        ]
                    },

                    'speed': {
                        '$subtract': [
                            '$pokemonA.base_stats.speed',
                            '$pokemonB.base_stats.speed'
                        ]
                    }
                }
            }
        }
    ]

    results = list(
        db['pokemon'].aggregate(pipeline)
    )

    if not results:
        return None

    result = results[0]

    # Comprueba que existan los dos Pokemon.
    if not result.get('pokemonA') or not result.get('pokemonB'):
        return None
<<<<<<< HEAD

    return serialize_document(result)
=======
>>>>>>> origin/rama-prueba/dgraph
