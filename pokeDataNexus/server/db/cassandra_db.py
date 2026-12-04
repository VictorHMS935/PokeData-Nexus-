"""Configuración y conexión a la base de datos Cassandra."""
<<<<<<< HEAD
=======
"""Configuración y conexión a la base de datos Cassandra."""
>>>>>>> origin/rama-prueba/dgraph
import logging
import re
import time

from uuid import UUID
from datetime import datetime
from cassandra.cluster import Cluster

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# CONEXION A CASSANDRA
# ---------------------------------------------------------------------------

class CassandraConnection:

    def __init__(
        self,
        hosts=None,
        port=9042,
        keyspace='pokedata',
        replication_factor=1
    ):
        self.hosts = hosts or ['localhost']
        self.port = port
        self.keyspace = keyspace
        self.replication_factor = replication_factor
        self.cluster = None
        self.session = None

    def connect(self, retries=5, delay=5):
        last_exc = None

        for attempt in range(1, retries + 1):
            try:
                log.info(
                    f"Conectando a Cassandra en "
                    f"{self.hosts}:{self.port} "
                    f"(intento {attempt}/{retries})"
                )
                self.cluster = Cluster(self.hosts, port=self.port)
                self.session = self.cluster.connect()
                return True

            except Exception as e:
                last_exc = e
                log.warning(
                    f"Fallo de conexión ({attempt}/{retries}): {e}"
                )

                if attempt < retries:
                    time.sleep(delay)

        raise last_exc

    def close(self):
        for obj in (self.session, self.cluster):
            if obj:
                try:
                    obj.shutdown()
                except Exception:
                    pass

    def is_connected(self):
        return (
            self.session is not None
            and not self.session.is_shutdown
        )


# ---------------------------------------------------------------------------
# DDL - DEFINICION DE TABLAS
# ---------------------------------------------------------------------------

CREATE_KEYSPACE = """
    CREATE KEYSPACE IF NOT EXISTS {keyspace}
    WITH replication = {{
        'class': 'SimpleStrategy',
        'replication_factor': {replication_factor}
    }}
"""


CREATE_TRAINER_RANKINGS = """
    CREATE TABLE IF NOT EXISTS trainer_rankings (
        scope_type text,
        scope_id text,
        metric text,
        score int,
        trainer_id uuid,
        trainer_name text,
        PRIMARY KEY ((scope_type, scope_id, metric), score, trainer_id)
    ) WITH CLUSTERING ORDER BY (score DESC, trainer_id ASC)
"""

CREATE_POKEMON_CAPTURES = """
    CREATE TABLE IF NOT EXISTS pokemon_captures (
        scope_type text,
        scope_id text,
        metric text,
        pokemon_id uuid,
        pokemon_type text,
        score int,
        entity_id uuid,
        entity_name text,
        PRIMARY KEY (
            (scope_type, scope_id, metric, pokemon_id, pokemon_type),
            score,
            entity_id
        )
    ) WITH CLUSTERING ORDER BY (score DESC, entity_id ASC)
"""

CREATE_ACTIVITY_BY_POKEMON = """
    CREATE TABLE IF NOT EXISTS activity_by_pokemon (
        pokemon_id uuid,
        activity_date timestamp,
        activity_id uuid,
        trainer_id uuid,
        activity_type text,
        PRIMARY KEY (pokemon_id, activity_date, activity_id)
    ) WITH CLUSTERING ORDER BY (
        activity_date DESC,
        activity_id DESC
    )
"""

CREATE_POKEMON_APPEARANCE = """
    CREATE TABLE IF NOT EXISTS pokemon_appearance (
        pokemon_name text,
        region text,
        pokemon_id uuid,
        color text,
        size text,
        gender text,
        pose text,
        appearance_date timestamp,
        PRIMARY KEY (pokemon_name, region, pokemon_id)
    ) WITH CLUSTERING ORDER BY (region ASC, pokemon_id ASC)
"""

CREATE_POKEMON_SIGHTINGS = """
    CREATE TABLE IF NOT EXISTS pokemon_sightings (
        region text,
        pokemon_id uuid,
        year int,
        month int,
        sighting_date timestamp,
        sighting_id uuid,
        location text,
        PRIMARY KEY (
            (region, pokemon_id, year, month),
            sighting_date,
            sighting_id
        )
    ) WITH CLUSTERING ORDER BY (
        sighting_date DESC,
        sighting_id ASC
    )
"""

CREATE_APPEARANCE_BY_POKEDEX = """
    CREATE TABLE IF NOT EXISTS pokemon_appearance_by_pokedex (
        pokedex_number int,
        region text,
        pokemon_id uuid,
        pokemon_name text,
        color text,
        size text,
        gender text,
        pose text,
        appearance_date timestamp,
        PRIMARY KEY (pokedex_number, region, pokemon_id)
    ) WITH CLUSTERING ORDER BY (region ASC, pokemon_id ASC)
"""

ALL_TABLES = [
    ('trainer_rankings', CREATE_TRAINER_RANKINGS),
    ('pokemon_captures', CREATE_POKEMON_CAPTURES),
    ('activity_by_pokemon', CREATE_ACTIVITY_BY_POKEMON),
    ('pokemon_appearance', CREATE_POKEMON_APPEARANCE),
    ('pokemon_sightings', CREATE_POKEMON_SIGHTINGS),
    ('pokemon_appearance_by_pokedex', CREATE_APPEARANCE_BY_POKEDEX),
]

# ---------------------------------------------------------------------------
# VALIDACION DE COLUMNAS
# ---------------------------------------------------------------------------

TABLE_COLUMNS = {
    'trainer_rankings': {
        'scope_type', 'scope_id', 'metric',
        'score', 'trainer_id', 'trainer_name'
    },

    'pokemon_captures': {
        'scope_type', 'scope_id', 'metric',
        'pokemon_id', 'pokemon_type', 'score',
        'entity_id', 'entity_name'
    },

    'activity_by_pokemon': {
        'pokemon_id', 'activity_date', 'activity_id',
        'trainer_id', 'activity_type'
    },

    'pokemon_appearance': {
        'pokemon_name', 'region', 'pokemon_id',
        'color', 'size', 'gender', 'pose',
        'appearance_date'
    },

    'pokemon_sightings': {
        'region', 'pokemon_id', 'year', 'month',
        'sighting_date', 'sighting_id', 'location'
    },

    'pokemon_appearance_by_pokedex': {
        'pokedex_number', 'region', 'pokemon_id',
        'pokemon_name', 'color', 'size', 'gender',
        'pose', 'appearance_date'
    }
}

PRIMARY_KEYS = {
    'trainer_rankings': {
        'scope_type', 'scope_id', 'metric', 'score', 'trainer_id'
    },

    'pokemon_captures': {
        'scope_type', 'scope_id', 'metric', 'pokemon_id',
        'pokemon_type', 'score', 'entity_id'
    },

    'activity_by_pokemon': {
        'pokemon_id', 'activity_date', 'activity_id'
    },

    'pokemon_appearance': {
        'pokemon_name', 'region', 'pokemon_id'
    },

    'pokemon_sightings': {
        'region', 'pokemon_id', 'year', 'month',
        'sighting_date', 'sighting_id'
    },

    'pokemon_appearance_by_pokedex': {
        'pokedex_number', 'region', 'pokemon_id'
    }
}

UUID_COLUMNS = {
    'pokemon_id',
    'trainer_id',
    'activity_id',
    'sighting_id',
    'entity_id'
}

TIMESTAMP_COLUMNS = {
    'activity_date',
    'appearance_date',
    'sighting_date'
}

# ---------------------------------------------------------------------------
# EJECUCION DE SENTENCIAS CQL
# ---------------------------------------------------------------------------

def _exec(session, cql, retries=3, delay=3):
    for attempt in range(1, retries + 1):
        try:
            session.execute(cql, timeout=30)
            time.sleep(0.1)
            return

        except Exception as e:
            log.warning(f"Error CQL ({attempt}/{retries}): {e}")

            if attempt < retries:
                time.sleep(delay * attempt)
            else:
                raise

def create_keyspace(session, keyspace, replication_factor):
    """Crea el keyspace si no existe"""

    if not re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_]*', keyspace):
        raise ValueError("Nombre de keyspace no válido")

    query = CREATE_KEYSPACE.format(
        keyspace=keyspace,
        replication_factor=int(replication_factor)
    )
    _exec(session, query)

def create_schema(session):
    """Crea todas las tablas registradas"""

    for name, ddl in ALL_TABLES:
        log.info(f"Creando tabla: {name}")
        _exec(session, ddl)

# ---------------------------------------------------------------------------
# INSERCION DE DATOS
# ---------------------------------------------------------------------------

def convert_value(column, value):
    """Convierte los valores recibidos a tipos Cassandra"""

    if value is None:
        return None

    if column in UUID_COLUMNS:
        return value if isinstance(value, UUID) else UUID(str(value))

    if column in TIMESTAMP_COLUMNS:
        if isinstance(value, str):
            return datetime.fromisoformat(
                value.replace('Z', '+00:00')
            )
        return value

    if column in {'year', 'month', 'score', 'pokedex_number'}:
        return int(value)

    return value

def insert_dict(session, table: str, data: dict):
    """
    Inserta un diccionario en una tabla Cassandra
    """

    if table not in TABLE_COLUMNS:
        raise ValueError(f"Tabla no permitida: {table}")

    if not isinstance(data, dict) or not data:
        raise ValueError("Los datos deben ser un diccionario no vacío")

    unknown_columns = set(data.keys()) - TABLE_COLUMNS[table]
    if unknown_columns:
        raise ValueError(
            f"Columnas no permitidas: {list(unknown_columns)}"
        )

    missing_keys = PRIMARY_KEYS[table] - set(data.keys())
    if missing_keys:
        raise ValueError(
            f"Faltan llaves primarias: {list(missing_keys)}"
        )

    converted_data = {
        column: convert_value(column, value)
        for column, value in data.items()
    }
    cols = ", ".join(converted_data.keys())
    placeholders = ", ".join(['%s'] * len(converted_data))

    query = (
        f"INSERT INTO {table} "
        f"({cols}) VALUES ({placeholders})"
    )
    stmt = session.prepare(query)
    session.execute(stmt, list(converted_data.values()))

def insert_record(session, data: dict, table=None):
    """Inserta un registro individual"""

    if not table:
        raise ValueError("Se debe especificar una tabla")

    insert_dict(session, table, data)

    return data

# ---------------------------------------------------------------------------
# CONSULTA GENERICA
# ---------------------------------------------------------------------------

def get_all_records(session, table, limit=100):
    """Consulta registros de la tabla especificada"""

    if table not in TABLE_COLUMNS:
        raise ValueError(f"Tabla no permitida: {table}")
    limit = max(1, min(int(limit), 500))
    rows = session.execute(
        f"SELECT * FROM {table} LIMIT {limit}"
    )

    return rows_to_dicts(rows)

def rows_to_dicts(rows):
    """Convierte resultados Cassandra a diccionarios compatibles con JSON"""
    results = []

    for row in rows:
        record = {}
        for key, value in row._asdict().items():
            if isinstance(value, UUID):
                value = str(value)

            elif isinstance(value, datetime):
                value = value.isoformat()
            record[key] = value

        results.append(record)
    return results
<<<<<<< HEAD

=======
>>>>>>> origin/rama-prueba/dgraph
