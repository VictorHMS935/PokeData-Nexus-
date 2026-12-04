"""Endpoints y lógica de rutas del servicio de Cassandra."""
"""Endpoints y lógica de rutas del servicio de Cassandra."""
import logging
from datetime import datetime

import falcon

from ... import cassandra_db
from .model import CassandraService

log = logging.getLogger(__name__)

# ------------------------------------------------------------------
# HEALTH RESOURCE
# ------------------------------------------------------------------

class HealthResource:
    """Verificar la conexión con Cassandra"""

    def __init__(self, connection):
        self.connection = connection

    def on_get(self, req, resp):
        if self.connection.is_connected():
            resp.media = {
                "status": "healthy",
                "database": "Cassandra connected"
            }
        else:
            resp.media = {
                "status": "unhealthy",
                "database": "Cassandra disconnected"
            }
            resp.status = falcon.HTTP_503

# ------------------------------------------------------------------
# SETUP RESOURCE
# ------------------------------------------------------------------

class SetupResource:
    """Crea el keyspace y las tablas"""

    def __init__(self, connection):
        self.connection = connection

    def on_post(self, req, resp):
        try:
            session = self.connection.session

            cassandra_db.create_keyspace(
                session,
                self.connection.keyspace,
                self.connection.replication_factor
            )

            session.set_keyspace(self.connection.keyspace)
            cassandra_db.create_schema(session)

            resp.media = {
                "status": "success",
                "message": "Cassandra configurado correctamente",
                "keyspace": self.connection.keyspace,
                "tables": [
                    name for name, _ in cassandra_db.ALL_TABLES
                ]
            }
            resp.status = falcon.HTTP_201

        except Exception as e:
            log.exception("Error al configurar Cassandra")
            resp.media = {
                "status": "error",
                "message": str(e)
            }
            resp.status = falcon.HTTP_500


# ------------------------------------------------------------------
# DATA RESOURCE
# ------------------------------------------------------------------

class DataResource:
    def __init__(self, connection):
        self.connection = connection

    def on_get(self, req, resp):
        try:
            table = req.get_param("table")
            limit = req.get_param_as_int("limit") or 100

            if not table:
                raise ValueError("Se debe especificar una tabla")

            session = self.connection.session
            session.set_keyspace(self.connection.keyspace)

            results = cassandra_db.get_all_records(
                session,
                table,
                limit
            )

            resp.media = {
                "count": len(results),
                "data": results
            }

        except ValueError as e:
            resp.media = {"error": str(e)}
            resp.status = falcon.HTTP_400

        except Exception as e:
            log.exception("Error al consultar registros")

            resp.media = {"error": str(e)}
            resp.status = falcon.HTTP_500

    def on_post(self, req, resp):
        try:
            body = req.get_media()

            if not isinstance(body, dict) or not body:
                raise ValueError("Se requiere un cuerpo JSON")

            table = body.get("table")
            data = body.get("data")

            if not table:
                raise ValueError("Se debe especificar una tabla")

            if data is None:
                data = {
                    key: value
                    for key, value in body.items()
                    if key != "table"
                }

            session = self.connection.session
            session.set_keyspace(self.connection.keyspace)

            result = cassandra_db.insert_record(
                session,
                data,
                table
            )

            resp.media = {
                "status": "created",
                "table": table,
                "item": result
            }

            resp.status = falcon.HTTP_201

        except ValueError as e:
            resp.media = {"error": str(e)}
            resp.status = falcon.HTTP_400

        except Exception as e:
            log.exception("Error al insertar registros")

            resp.media = {"error": str(e)}
            resp.status = falcon.HTTP_500

# ------------------------------------------------------------------
# ANALYTICS RESOURCE
# ------------------------------------------------------------------

class AnalyticsResource:

    def __init__(self, connection):
        self.connection = connection
        if getattr(connection, "keyspace", None):
            connection.session.set_keyspace(connection.keyspace)
        self.service = CassandraService(connection.session)

    def get_required(self, req, name):
        value = req.get_param(name)

        if value is None or value.strip() == "":
            raise ValueError(
                f"El parámetro {name} es obligatorio"
            )

        return value

    def get_date(self, value):
        try:
            return datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        except ValueError:
            raise ValueError("Formato de fecha incorrecto")

    def get_limit(self, req):
        limit = req.get_param_as_int("limit") or 5

        if limit < 1 or limit > 500:
            raise ValueError(
                "El límite debe estar entre 1 y 500"
            )

        return limit

    def get_order(self, req):
        order = req.get_param("order") or "desc"

        if order not in ("asc", "desc"):
            raise ValueError(
                "El orden debe ser asc o desc"
            )

        return order

    def on_get(self, req, resp):

        try:
            operation = self.get_required(req, "operation")

            results = []

            # 1. ACTIVIDAD HISTORICA

            if operation == "activity":

                results = self.service.get_pokemon_activity(
                    self.get_required(req, "pokemon_id"),
                    self.get_date(
                        self.get_required(req, "start")
                    ),
                    self.get_date(
                        self.get_required(req, "end")
                    )
                )

            # 2. CANTIDAD DE CAPTURAS

            elif operation == "capture_total":

                results = self.service.get_pokemon_capture_total(
                    int(self.get_required(req, "pokedex_number")),
                    self.get_required(req, "pokemon_id")
                )

            # 3. APARIENCIA POR NOMBRE

            elif operation == "appearance_name":

                results = self.service.get_pokemon_appearance(
                    self.get_required(req, "pokemon_name")
                )

            # 3.2 APARIENCIA POR REGION

            elif operation == "appearance_region":

                results = self.service.get_pokemon_appearance_by_region(
                    self.get_required(req, "pokemon_name"),
                    self.get_required(req, "region")
                )

            # APARIENCIA POR POKEDEX

            elif operation == "appearance_pokedex":

                results = self.service.get_pokemon_appearance_by_pokedex(
                    int(self.get_required(req, "pokedex_number")),
                    req.get_param("region")
                )

            # 4. AVISTAMIENTOS

            elif operation == "sightings":

                results = self.service.get_pokemon_sightings(
                    self.get_required(req, "region"),
                    self.get_required(req, "pokemon_id"),
                    int(self.get_required(req, "year")),
                    int(self.get_required(req, "month"))
                )

            # 5. RANKINGS DE ENTRENADORES

            elif operation == "ranking":

                results = self.service.get_trainer_rankings(
                    self.get_required(req, "scope_type"),
                    self.get_required(req, "scope_id"),
                    self.get_required(req, "metric"),
                    self.get_limit(req),
                    self.get_order(req)
                )

            # 6. CAPTURAS POR ENTRENADOR

            elif operation == "captures_trainer":

                results = self.service.get_captures_by_trainer(
                    self.get_required(req, "region"),
                    self.get_required(req, "pokemon_id"),
                    self.get_limit(req),
                    self.get_order(req)
                )

            # 7.1 CAPTURAS POR PUEBLO

            elif operation == "captures_town":

                results = self.service.get_captures_by_town(
                    self.get_required(req, "region"),
                    self.get_required(req, "pokemon_id"),
                    self.get_limit(req),
                    self.get_order(req)
                )

            # 7.2 CAPTURAS GLOBALES POR TIPO

            elif operation == "captures_type":

                results = self.service.get_captures_by_type(
                    self.get_required(req, "pokemon_type"),
                    self.get_limit(req),
                    self.get_order(req)
                )

            else:
                raise ValueError(
                    f"Operación desconocida: {operation}"
                )

            resp.media = {
                "operation": operation,
                "count": len(results),
                "data": results
            }

            resp.status = falcon.HTTP_200

        except (ValueError, TypeError) as e:
            resp.media = {"error": str(e)}
            resp.status = falcon.HTTP_400

        except Exception as e:
            log.exception("Error en consulta Cassandra")

            resp.media = {"error": str(e)}
            resp.status = falcon.HTTP_500