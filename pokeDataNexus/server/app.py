App
 · PY
"""Punto de entrada principal del servidor backend."""
 
import logging
import os
import falcon.asgi
 
from model import CassandraConnection, DgraphConnection, MongoConnection
from resources import (
    # Rutas Mongo
    MongoHealthResource,
    MongoSetupResource,
    PokemonResource,
    PokemonTypeResource,
    PokemonTypesResource,
    PokemonCompareResource,
    TrainersResource,
    TrainersByOrganizationResource,
    TrainerTeamResource,
 
    # Rutas Dgraph
    DgraphHealthResource,
    DgraphSetupResource,
    DgraphDropResource,
    DgraphPokemonResource,
    DgraphTrainerResource,
    DgraphTypeResource,
    DgraphOrganizationResource,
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
    mongo_health_resource = MongoHealthResource(mongo_connection)
    mongo_setup_resource = MongoSetupResource(mongo_connection)
 
    pokemon_resource = PokemonResource(mongo_connection)
    pokemon_type_resource = PokemonTypeResource(mongo_connection)
    pokemon_types_resource = PokemonTypesResource(mongo_connection)
    pokemon_compare_resource = PokemonCompareResource(mongo_connection)
 
    trainers_resource = TrainersResource(mongo_connection)
    trainers_organization_resource = TrainersByOrganizationResource(mongo_connection)
    trainer_team_resource = TrainerTeamResource(mongo_connection)
 
    # Dgraph
    dgraph_health_resource = DgraphHealthResource(dgraph_connection)
    dgraph_setup_resource = DgraphSetupResource(dgraph_connection)
    dgraph_drop_resource = DgraphDropResource(dgraph_connection)
 
    dgraph_pokemon_resource = DgraphPokemonResource(dgraph_connection)
    dgraph_trainer_resource = DgraphTrainerResource(dgraph_connection)
    dgraph_type_resource = DgraphTypeResource(dgraph_connection)
    dgraph_organization_resource = DgraphOrganizationResource(dgraph_connection)
 
    # ------------------------------------------------------------------
    # Registro de rutas REST
    # ------------------------------------------------------------------
 
    # ================== MongoDB (prefijo /mongo) ==================
 
    # Estado y administración
    app.add_route('/mongo/health', mongo_health_resource)
    app.add_route('/mongo/setup', mongo_setup_resource)
    app.add_route('/mongo/pokemon', pokemon_resource)
    app.add_route('/mongo/pokemon/tipo', pokemon_type_resource)
    app.add_route('/mongo/pokemon/tipos', pokemon_types_resource)
    app.add_route('/mongo/pokemon/comparar', pokemon_compare_resource)
    app.add_route('/mongo/entrenadores', trainers_resource)
    app.add_route('/mongo/entrenadores/organizacion', trainers_organization_resource)
    app.add_route('/mongo/entrenadores/equipo', trainer_team_resource)
 
    # ================== Dgraph (prefijo /dgraph) ==================
 
    # Estado y administración
    app.add_route('/dgraph/health', dgraph_health_resource)
    app.add_route('/dgraph/setup', dgraph_setup_resource)
    app.add_route('/dgraph/drop', dgraph_drop_resource)
    app.add_route('/dgraph/pokemons/{name}', dgraph_pokemon_resource)
    app.add_route('/dgraph/trainers/{name}', dgraph_trainer_resource)
    app.add_route('/dgraph/types/{name}', dgraph_type_resource)
    app.add_route('/dgraph/organizations/{name}', dgraph_organization_resource)
 
    # ================== Cassandra (prefijo /cassandra) ==================

 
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