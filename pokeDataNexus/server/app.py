"""Punto de entrada principal del servidor backend."""

import logging
import os
import falcon.asgi

from model import CassandraConnection, DgraphConnection, MongoConnection
from resources import (
    # Rutas Mongo
    mHealthResource,
    mSetupResource,
    mPokemonResource,
    mPokemonTypeResource,
    mPokemonTypesResource,
    mPokemonCompareResource,
    mTrainersResource,
    mTrainersByOrganizationResource,
    mTrainerTeamResource,

    # Rutas Dgraph
    pHealthResource,
    pSetupResource,
    pDropResource,
    pPokemonResource,
    pTrainerResource,
    pTypeResource,
    pOrganizationResource,
)

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
log = logging.getLogger(__name__)

# Lectura de variables de entorno
DGRAPH_HOST = os.getenv('DGRAPH_HOST', 'localhost')
DGRAPH_PORT = int(os.getenv('DGRAPH_PORT', '9080'))

MONGODB_HOST = os.getenv('MONGODB_HOST', 'localhost')
MONGODB_PORT = int(os.getenv('MONGODB_PORT', '27017'))
MONGODB_DATABASE = os.getenv('MONGODB_DATABASE', 'pokemon_db')

CASSANDRA_HOST = os.getenv('CASSANDRA_HOST', 'localhost')
CASSANDRA_PORT = int(os.getenv('CASSANDRA_PORT', '9042'))
CASSANDRA_KEYSPACE = os.getenv('CASSANDRA_KEYSPACE', 'app_keyspace')
CASSANDRA_REPLICATION_FACTOR = int(os.getenv('CASSANDRA_REPLICATION_FACTOR', '1'))


class LoggingMiddleware:
    """Middleware para registro de peticiones y respuestas."""

    async def process_request(self, req, resp):
        log.info(f"Petición: {req.method} {req.uri}")

    async def process_response(self, req, resp, resource, req_succeeded):
        log.info(f"Respuesta: {resp.status} para {req.method} {req.uri}")


class CORSMiddleware:
    """Middleware para encabezados CORS."""

    async def process_response(self, req, resp, resource, req_succeeded):
        resp.set_header('Access-Control-Allow-Origin', '*')
        resp.set_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS, PUT, DELETE')
        resp.set_header('Access-Control-Allow-Headers', 'Content-Type')


def create_app():
    """Crea y configura la aplicación Falcon ASGI."""

    dgraph_connection = DgraphConnection(
        host=DGRAPH_HOST,
        port=DGRAPH_PORT,
    )

    mongo_connection = MongoConnection(
        host=MONGODB_HOST,
        port=MONGODB_PORT,
        database=MONGODB_DATABASE,
    )

    cassandra_connection = CassandraConnection(
        hosts=[CASSANDRA_HOST],
        port=CASSANDRA_PORT,
        keyspace=CASSANDRA_KEYSPACE,
        replication_factor=CASSANDRA_REPLICATION_FACTOR,
    )

    # Por cada base de datos, desempaqueta sus componentes
    # para mandar información exitosa o fallida.
    for name, connection, endpoint in [
        ("Dgraph", dgraph_connection, f"{DGRAPH_HOST}:{DGRAPH_PORT}"),
        ("MongoDB", mongo_connection, f"{MONGODB_HOST}:{MONGODB_PORT}/{MONGODB_DATABASE}"),
        ("Cassandra", cassandra_connection, f"{CASSANDRA_HOST}:{CASSANDRA_PORT}/{CASSANDRA_KEYSPACE}"),
    ]:
        try:
            connection.connect()
            log.info("Conexión exitosa a %s en %s", name, endpoint)
        except Exception as e:
            log.error("Fallo al conectar con %s: %s", name, e)
            raise

    app = falcon.asgi.App(middleware=[
        LoggingMiddleware(),
        CORSMiddleware(),
    ])

    # ------------------------------------------------------------------
    # Instanciación de recursos
    # ------------------------------------------------------------------

    # MongoDB
    m_health_resource = mHealthResource(mongo_connection)
    m_setup_resource = mSetupResource(mongo_connection)

    m_pokemon_resource = mPokemonResource(mongo_connection)
    m_pokemon_type_resource = mPokemonTypeResource(mongo_connection)
    m_pokemon_types_resource = mPokemonTypesResource(mongo_connection)
    m_pokemon_compare_resource = mPokemonCompareResource(mongo_connection)

    m_trainers_resource = mTrainersResource(mongo_connection)
    m_trainers_organization_resource = mTrainersByOrganizationResource(mongo_connection)
    m_trainer_team_resource = mTrainerTeamResource(mongo_connection)

    # Dgraph
    p_health_resource = pHealthResource(dgraph_connection)
    p_setup_resource = pSetupResource(dgraph_connection)
    p_drop_resource = pDropResource(dgraph_connection)

    p_pokemon_resource = pPokemonResource(dgraph_connection, mongo_connection)
    p_trainer_resource = pTrainerResource(dgraph_connection, mongo_connection)
    p_type_resource = pTypeResource(dgraph_connection, mongo_connection)
    p_organization_resource = pOrganizationResource(dgraph_connection, mongo_connection)

    # ------------------------------------------------------------------
    # Registro de rutas REST
    # ------------------------------------------------------------------

    # ================== MongoDB ==================

    # Estado y administración
    app.add_route('/mongo/health', m_health_resource)
    app.add_route('/mongo/setup', m_setup_resource)
    app.add_route('/mongo/pokemon', m_pokemon_resource)
    app.add_route('/mongo/pokemon/tipo', m_pokemon_type_resource)
    app.add_route('/mongo/pokemon/tipos', m_pokemon_types_resource)
    app.add_route('/mongo/pokemon/comparar', m_pokemon_compare_resource)
    app.add_route('/mongo/entrenadores', m_trainers_resource)
    app.add_route('/mongo/entrenadores/organizacion', m_trainers_organization_resource)
    app.add_route('/mongo/entrenadores/equipo', m_trainer_team_resource)

    # ================== Dgraph ==================

    # Estado y administración
    app.add_route('/dgraph/health', p_health_resource)
    app.add_route('/dgraph/setup', p_setup_resource)
    app.add_route('/dgraph/drop', p_drop_resource)
    app.add_route('/dgraph/pokemons/{name}', p_pokemon_resource)
    app.add_route('/dgraph/trainers/{name}', p_trainer_resource)
    app.add_route('/dgraph/types/{name}', p_type_resource)
    app.add_route('/dgraph/organizations/{name}', p_organization_resource)

    # ================== Cassandra ==================

    log.info("Rutas registradas:")
    log.info("  [MongoDB]")
    log.info("  GET  /mongo/health")
    log.info("  POST /mongo/setup")
    log.info("  GET  /mongo/pokemon")
    log.info("  GET  /mongo/pokemon/tipo")
    log.info("  GET  /mongo/pokemon/tipos")
    log.info("  GET  /mongo/pokemon/comparar")
    log.info("  GET  /mongo/entrenadores")
    log.info("  GET  /mongo/entrenadores/organizacion")
    log.info("  GET  /mongo/entrenadores/equipo")
    log.info("  [Dgraph]")
    log.info("  GET  /dgraph/health")
    log.info("  POST /dgraph/setup")
    log.info("  POST /dgraph/drop")
    log.info("  GET  /dgraph/pokemons/{name}?consulta=...")
    log.info("  GET  /dgraph/trainers/{name}?consulta=...")
    log.info("  GET  /dgraph/types/{name}?opcion=...")
    log.info("  GET  /dgraph/organizations/{name}")
    log.info("  [Cassandra]")

    return app


app = create_app()