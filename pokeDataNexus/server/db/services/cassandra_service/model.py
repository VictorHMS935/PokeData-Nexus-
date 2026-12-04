"""Consultas y operaciones a la base de datos Cassandra en CQL (Cassandra Query Language)."""
<<<<<<< HEAD
=======
"""Consultas y operaciones a la base de datos Cassandra en CQL (Cassandra Query Language)."""
>>>>>>> origin/rama-prueba/dgraph
import logging
from uuid import UUID
from datetime import datetime
from ... import cassandra_db

log = logging.getLogger(__name__)

class CassandraService:

    def __init__(self, session):
        self.session = session

    def _convert_results(self, rows):
        return cassandra_db.rows_to_dicts(rows)

    def _validate_limit(self, limit):
        limit = int(limit)

        if limit < 1 or limit > 500:
            raise ValueError("El límite debe estar entre 1 y 500")

        return limit

    def _validate_order(self, order):
        if order not in ("asc", "desc"):
            raise ValueError("El orden debe ser asc o desc")

        return order

    # ------------------------------------------------------------------
    # 1. CONSULTAR REGISTROS DE ACTIVIDAD
    # ------------------------------------------------------------------

    def get_pokemon_activity(self, pokemon_id, start_date, end_date):

        if start_date >= end_date:
            raise ValueError("La fecha inicial debe ser anterior a la final")

        query = """
            SELECT *
            FROM activity_by_pokemon
            WHERE pokemon_id = %s
            AND activity_date >= %s
            AND activity_date < %s
        """

        rows = self.session.execute(
            query,
            (
                UUID(str(pokemon_id)),
                start_date,
                end_date
            )
        )

        return self._convert_results(rows)

    # ------------------------------------------------------------------
    # 2. CONSULTAR CANTIDAD DE ATRAPADAS
    # ------------------------------------------------------------------

    def get_pokemon_capture_total(self, pokedex_number, pokemon_id):

        query = """
            SELECT score
            FROM pokemon_captures
            WHERE scope_type = 'pokemon'
            AND scope_id = %s
            AND metric = 'total'
            AND pokemon_id = %s
            AND pokemon_type = 'All'
        """

        rows = self.session.execute(
            query,
            (
                str(pokedex_number),
                UUID(str(pokemon_id))
            )
        )

        return self._convert_results(rows)

    # ------------------------------------------------------------------
    # 3. CONSULTAR APARIENCIA DE POKEMON
    # ------------------------------------------------------------------

    def get_pokemon_appearance(self, pokemon_name):

        query = """
            SELECT *
            FROM pokemon_appearance
            WHERE pokemon_name = %s
        """

        rows = self.session.execute(query, (pokemon_name,))

        return self._convert_results(rows)

    def get_pokemon_appearance_by_region(self, pokemon_name, region):

        query = """
            SELECT *
            FROM pokemon_appearance
            WHERE pokemon_name = %s
            AND region = %s
        """

        rows = self.session.execute(
            query,
            (pokemon_name, region)
        )

        return self._convert_results(rows)

    def get_pokemon_appearance_by_pokedex(
        self,
        pokedex_number,
        region=None
    ):

        query = """
            SELECT *
            FROM pokemon_appearance_by_pokedex
            WHERE pokedex_number = %s
        """

        params = [int(pokedex_number)]

        if region:
            query += " AND region = %s"
            params.append(region)

        rows = self.session.execute(query, tuple(params))

        return self._convert_results(rows)

    # ------------------------------------------------------------------
    # 4. CONSULTAR AVISTAMIENTOS CRONOLOGICOS
    # ------------------------------------------------------------------

    def get_pokemon_sightings(
        self,
        region,
        pokemon_id,
        year,
        month
    ):

        year = int(year)
        month = int(month)

        if month < 1 or month > 12:
            raise ValueError("El mes debe estar entre 1 y 12")

        query = """
            SELECT *
            FROM pokemon_sightings
            WHERE region = %s
            AND pokemon_id = %s
            AND year = %s
            AND month = %s
        """

        rows = self.session.execute(
            query,
            (
                region,
                UUID(str(pokemon_id)),
                year,
                month
            )
        )

        return self._convert_results(rows)

    # ------------------------------------------------------------------
    # 5. CONSULTAR ESTADISTICAS DE BATALLAS
    # ------------------------------------------------------------------

    def get_trainer_rankings(
        self,
        scope_type,
        scope_id,
        metric,
        limit=5,
        order="desc"
    ):

        if metric not in ("wins", "battles"):
            raise ValueError("Metric debe ser wins o battles")

        if scope_type not in ("pueblo", "region"):
            raise ValueError("Scope_type debe ser pueblo o region")

        limit = self._validate_limit(limit)
        order = self._validate_order(order)

        query = """
            SELECT trainer_name, score
            FROM trainer_rankings
            WHERE scope_type = %s
            AND scope_id = %s
            AND metric = %s
        """

        if order == "asc":
            query += " ORDER BY score ASC, trainer_id DESC"

        query += f" LIMIT {limit}"

        rows = self.session.execute(
            query,
            (scope_type, scope_id, metric)
        )

        return self._convert_results(rows)

    # ------------------------------------------------------------------
    # 6. CONSULTAR CAPTURAS POR ENTRENADOR
    # ------------------------------------------------------------------

    def get_captures_by_trainer(
        self,
        region,
        pokemon_id,
        limit=5,
        order="desc"
    ):

        limit = self._validate_limit(limit)
        order = self._validate_order(order)

        query = """
            SELECT entity_name, score
            FROM pokemon_captures
            WHERE scope_type = 'region'
            AND scope_id = %s
            AND metric = 'trainer'
            AND pokemon_id = %s
            AND pokemon_type = 'All'
        """

        if order == "asc":
            query += " ORDER BY score ASC, entity_id DESC"

        query += f" LIMIT {limit}"

        rows = self.session.execute(
            query,
            (region, UUID(str(pokemon_id)))
        )

        return self._convert_results(rows)

    # ------------------------------------------------------------------
    # 7.1 CONSULTAR CAPTURAS POR PUEBLO
    # ------------------------------------------------------------------

    def get_captures_by_town(
        self,
        region,
        pokemon_id,
        limit=5,
        order="desc"
    ):

        limit = self._validate_limit(limit)
        order = self._validate_order(order)

        query = """
            SELECT entity_name, score
            FROM pokemon_captures
            WHERE scope_type = 'region'
            AND scope_id = %s
            AND metric = 'town'
            AND pokemon_id = %s
            AND pokemon_type = 'All'
        """

        if order == "asc":
            query += " ORDER BY score ASC, entity_id DESC"

        query += f" LIMIT {limit}"

        rows = self.session.execute(
            query,
            (region, UUID(str(pokemon_id)))
        )

        return self._convert_results(rows)

    # ------------------------------------------------------------------
    # 7.2 CONSULTAR CAPTURAS GLOBALES POR TIPO
    # ------------------------------------------------------------------

    def get_captures_by_type(
        self,
        pokemon_type,
        limit=5,
        order="desc"
    ):

        limit = self._validate_limit(limit)
        order = self._validate_order(order)

        query = """
            SELECT entity_name, score
            FROM pokemon_captures
            WHERE scope_type = 'global'
            AND scope_id = 'global'
            AND metric = 'trainer'
            AND pokemon_id = %s
            AND pokemon_type = %s
        """
        if order == "asc":
            query += " ORDER BY score ASC, entity_id DESC"

        query += f" LIMIT {limit}"

        global_id = UUID(
            "00000000-0000-0000-0000-000000000000"
        )

        rows = self.session.execute(
            query,
            (global_id, pokemon_type)
        )

<<<<<<< HEAD
        return self._convert_results(rows)
=======
        return self._convert_results(rows)
>>>>>>> origin/rama-prueba/dgraph
