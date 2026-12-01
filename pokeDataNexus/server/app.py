"""Punto de entrada principal del servidor backend."""

import logging
import os
import falcon.asgi

from model import CassandraConnection, DgraphConnection, MongoConnection
from resources import (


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
MONGODB_DATABASE = os.getenv('MONGODB_DATABASE', 'app_db')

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


    """Por cada base de datos, desenpaqueta sus componenetes 
    para mandarlos con informacion existosa o fallada."""
    for name, connection, endpoint in [
        ("Dgraph", dgraph_connection, f"{DGRAPH_HOST}:{DGRAPH_PORT}"),
        ("MongoDB", mongo_connection, f"{MONGODB_HOST}:{MONGODB_PORT}/{MONGODB_DATABASE}"),
        ("Cassandra", cassandra_connection, f"{CASSANDRA_HOST}:{CASSANDRA_PORT}/{CASSANDRA_KEYSPACE}"),
    ]:
        try:
            conn.connect()
            log.info("Conexión exitosa a %s en %s", name, endpoint)
        except Exception as e:
            log.error("Fallo al conectar con %s: %s", name, e)
            raise

    app = falcon.asgi.App(middleware=[
        LoggingMiddleware(),
        CORSMiddleware(),
    ])

    # Instanciación de recursos

app = create_app()