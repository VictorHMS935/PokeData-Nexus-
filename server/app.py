"""Punto de entrada de la API Falcon y del cliente web estático."""
import logging
import mimetypes
import os
import sys

import falcon

# Asegura imports relativos desde la carpeta server/
SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SERVER_DIR, ".."))
CLIENT_DIR = os.path.join(PROJECT_ROOT, "client")

if SERVER_DIR not in sys.path:
    sys.path.insert(0, SERVER_DIR)

from db.cassandra_db import CassandraConnection
from db.dgraph_db import DgraphConnection
from db.mongo_db import MongoConnection

from db.services.cassandra_service import resources as cassandra_res
from db.services.dgraph_service import resources as dgraph_res
from db.services.mongo_service import resources as mongo_res

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("server.app")


class CORSMiddleware:
    def process_response(self, req, resp, resource, req_succeeded):
        resp.set_header("Access-Control-Allow-Origin", "*")
        resp.set_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        resp.set_header("Access-Control-Allow-Headers", "Content-Type")


class HealthResource:
    def __init__(self, status_dict):
        self.status_dict = status_dict

    def on_get(self, req, resp):
        resp.media = {
            "status": "ok",
            "databases": self.status_dict,
        }


class StaticClientResource:
    """Sirve index.html y los assets (CSS/JS) desde la carpeta client/."""

    def on_get(self, req, resp, filename="index.html"):
        safe_name = os.path.basename(filename)
        file_path = os.path.join(CLIENT_DIR, safe_name)
        if not os.path.isfile(file_path):
            resp.status = falcon.HTTP_404
            resp.media = {"error": f"Archivo no encontrado: {safe_name}"}
            return

        content_type, _ = mimetypes.guess_type(file_path)
        resp.content_type = content_type or "application/octet-stream"
        with open(file_path, "rb") as fh:
            resp.data = fh.read()


def create_app():
    app = falcon.App(middleware=[CORSMiddleware()])
    db_status = {"mongodb": False, "dgraph": False, "cassandra": False}

# --- 1. MongoDB ---
    try:
        mongo_conn = MongoConnection(
            host=os.getenv("MONGODB_HOST", "localhost"),
            port=int(os.getenv("MONGODB_PORT", "27017")),
            database=os.getenv("MONGODB_DATABASE", "pokemon_db"),
        )
        mongo_conn.connect(retries=2, delay=2)

        app.add_route("/pokemon", mongo_res.mPokemonResource(mongo_conn))
        app.add_route("/pokemon/tipo", mongo_res.mPokemonTypeResource(mongo_conn))
        app.add_route("/pokemon/tipos", mongo_res.mPokemonTypesResource(mongo_conn))
        app.add_route("/pokemon/comparar", mongo_res.mPokemonCompareResource(mongo_conn))
        app.add_route("/entrenadores", mongo_res.mTrainersResource(mongo_conn))
        app.add_route("/entrenadores/organizacion", mongo_res.mTrainersByOrganizationResource(mongo_conn))
        app.add_route("/entrenadores/equipo", mongo_res.mTrainerTeamResource(mongo_conn))
        db_status["mongodb"] = True
        log.info("Servicio MongoDB montado correctamente.")
    except Exception as exc:
        log.error("No se pudo iniciar MongoDB: %s", exc)

    # --- 2. Dgraph ---
    try:
        dgraph_conn = DgraphConnection(
            host=os.getenv("DGRAPH_HOST", "localhost"),
            port=int(os.getenv("DGRAPH_PORT", "9080")),
        )
        dgraph_conn.connect(retries=2, delay=2)
        dg_client = dgraph_conn.client
        db_status["dgraph"] = True

        app.add_route("/dgraph/pokemons/{name}", dgraph_res.pPokemonResource(dgraph_conn, mongo_conn))
        app.add_route("/dgraph/trainers/{name}", dgraph_res.pTrainerResource(dgraph_conn, mongo_conn))
        app.add_route("/dgraph/types/{name}", dgraph_res.pTypeResource(dgraph_conn))
        app.add_route("/dgraph/organizations/{name}", dgraph_res.pOrganizationResource(dgraph_conn, mongo_conn))
        log.info("Servicio Dgraph montado correctamente.")
    except Exception as exc:
        log.error("No se pudo iniciar Dgraph: %s", exc)

    # --- 3. Cassandra ---
    try:
        cass_conn = CassandraConnection(
            hosts=os.getenv("CASSANDRA_HOSTS", "127.0.0.1").split(","),
            port=int(os.getenv("CASSANDRA_PORT", "9042")),
            keyspace=os.getenv("CASSANDRA_KEYSPACE", "pokedata"),
        )
        cass_conn.connect(retries=2, delay=2)
        db_status["cassandra"] = True

        app.add_route("/cassandra/analytics", cassandra_res.AnalyticsResource(cass_conn))
        log.info("Servicio Cassandra montado correctamente.")
    except Exception as exc:
        log.error("No se pudo iniciar Cassandra: %s", exc)

    # --- Health y Frontend Web ---
    app.add_route("/health", HealthResource(db_status))
    static_res = StaticClientResource()
    app.add_route("/", static_res)
    app.add_route("/static/{filename}", static_res)

    return app


app = create_app()

if __name__ == "__main__":
    from waitress import serve

    port = int(os.getenv("PORT", "8000"))
    log.info("Servidor iniciado en http://localhost:%s", port)
    serve(app, host="0.0.0.0", port=port)