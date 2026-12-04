<<<<<<< HEAD
#!/usr/bin/env python3
"""
Aplicación Falcon ASGI para la API REST con MongoDB.
"""
import logging
import os
import falcon.asgi

from model import MongoConnection
from resources import (
    HealthResource,
    SetupResource,
    PokemonResource,
    PokemonTypeResource,
    PokemonTypesResource,
    PokemonCompareResource,
    TrainersResource,
    TrainersByOrganizationResource,
    TrainerTeamResource
)

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
log = logging.getLogger(__name__)

# Lectura de variables de entorno
MONGODB_HOST = os.getenv('MONGODB_HOST', 'localhost')
MONGODB_PORT = int(os.getenv('MONGODB_PORT', '27017'))
MONGODB_DATABASE = os.getenv('MONGODB_DATABASE', 'pokemon_db')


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
    connection = MongoConnection(
        host=MONGODB_HOST,
        port=MONGODB_PORT,
        database=MONGODB_DATABASE,
    )

    try:
        connection.connect()
        log.info(f"Conexión exitosa a MongoDB en {MONGODB_HOST}:{MONGODB_PORT}")
    except Exception as e:
        log.error(f"Fallo al conectar con MongoDB: {e}")
        raise

    app = falcon.asgi.App(middleware=[
        LoggingMiddleware(),
        CORSMiddleware(),
    ])

    # Instanciación de recursos
    health_resource = HealthResource(connection)
    setup_resource = SetupResource(connection)

    pokemon_resource = PokemonResource(connection)
    pokemon_type_resource = PokemonTypeResource(connection)
    pokemon_types_resource = PokemonTypesResource(connection)
    pokemon_compare_resource = PokemonCompareResource(connection)

    trainers_resource = TrainersResource(connection)
    trainers_organization_resource = TrainersByOrganizationResource(connection)
    trainer_team_resource = TrainerTeamResource(connection)

    # Registro de rutas REST
    app.add_route('/health', health_resource)
    app.add_route('/setup', setup_resource)

    # Consultas de Pokemon
    app.add_route('/pokemon', pokemon_resource)
    app.add_route('/pokemon/tipo', pokemon_type_resource)
    app.add_route('/pokemon/tipos', pokemon_types_resource)
    app.add_route('/pokemon/comparar', pokemon_compare_resource)

    # Consultas de entrenadores
    app.add_route('/entrenadores', trainers_resource)
    app.add_route('/entrenadores/organizacion', trainers_organization_resource)
    app.add_route('/entrenadores/equipo', trainer_team_resource)

    log.info("Rutas registradas:")
    log.info("  GET  /health")
    log.info("  POST /setup")
    log.info("  GET  /pokemon")
    log.info("  GET  /pokemon/tipo")
    log.info("  GET  /pokemon/tipos")
    log.info("  GET  /pokemon/comparar")
    log.info("  GET  /entrenadores")
    log.info("  GET  /entrenadores/organizacion")
    log.info("  GET  /entrenadores/equipo")

    return app


app = create_app()

=======

import logging
import time
from bson.objectid import ObjectId
from pymongo import MongoClient

log = logging.getLogger(__name__)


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
>>>>>>> origin/rama-prueba/dgraph
