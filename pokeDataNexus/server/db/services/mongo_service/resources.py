<<<<<<< HEAD
=======
"""Endpoints y lógica de rutas del servicio de MongoDB."""
>>>>>>> origin/rama-prueba/dgraph
#!/usr/bin/env python3
"""
Clases de recursos Falcon para la API REST con MongoDB.
Expone endpoints estándar para comprobación de salud, inicialización de índices y CRUD base.
"""
import logging
import falcon
import model

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Health: Comprobar conexion con MongoDB
# ---------------------------------------------------------------------------

<<<<<<< HEAD
class HealthResource:
=======
class mHealthResource:
>>>>>>> origin/rama-prueba/dgraph
    """Endpoint para comprobar la disponibilidad de MongoDB."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp):
        """GET /health"""

        try:
            connected = self.conn.is_connected()

            if not connected:
                resp.media = {
                    'status': 'error',
                    'message': 'No existe conexion con MongoDB'
                }
                resp.status = falcon.HTTP_503
                return

            resp.media = {
                'status': 'success',
                'message': 'Servidor conectado correctamente con MongoDB'
            }

        except Exception as e:
            log.exception("Error al comprobar conexion")

            resp.media = {
                'status': 'error',
                'message': str(e)
            }

            resp.status = falcon.HTTP_500

#Creacion de indices
<<<<<<< HEAD
class SetupResource:
=======
class mSetupResource:
>>>>>>> origin/rama-prueba/dgraph
    """Endpoint administrativo para inicializar los indices."""

    def __init__(self, conn):
        self.conn = conn

    async def on_post(self, req, resp):
        """POST /setup"""

        try:
            indexes = model.create_indexes(self.conn.db)
            resp.media = {
                'status': 'success',
                'message': 'Indices creados exitosamente',
                'indexes': indexes
            }
            resp.status = falcon.HTTP_201

        except Exception as e:
            log.exception("Error al crear indices")
            resp.media = {
                'status': 'error',
                'message': str(e)
            }

            resp.status = falcon.HTTP_500


# ---------------------------------------------------------------------------
# RF-MON-01: Consultar informacion de un Pokemon
# ---------------------------------------------------------------------------
<<<<<<< HEAD
class PokemonResource:
=======
class mPokemonResource:
>>>>>>> origin/rama-prueba/dgraph
    """Recurso para consultar informacion de Pokemon."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp):
        """GET /pokemon?name=... o /pokemon?pokedex_number=..."""

        try:
            name = req.get_param('name')
            pokedex_number = req.get_param('pokedex_number')

            # Se debe proporcionar un solo criterio de busqueda.
            if bool(name) == bool(pokedex_number):

                resp.media = {
                    'error': 'Proporciona un nombre o numero de Pokedex'
                }

                resp.status = falcon.HTTP_400
                return

            if pokedex_number is not None:

                try:
                    pokedex_number = int(pokedex_number)

                except ValueError:

                    resp.media = {
                        'error': 'El numero de Pokedex debe ser entero'
                    }

                    resp.status = falcon.HTTP_400
                    return

            pokemon = model.get_pokemon(
                self.conn.db,
                name=name,
                pokedex_number=pokedex_number
            )

            if not pokemon:

                resp.media = {
                    'error': 'Pokemon no encontrado'
                }

                resp.status = falcon.HTTP_404
                return

            resp.media = {
                'status': 'success',
                'pokemon': pokemon
            }

        except Exception as e:
            log.exception("Error al consultar Pokemon")

            resp.media = {
                'error': str(e)
            }

            resp.status = falcon.HTTP_500


# ---------------------------------------------------------------------------
# RF-MON-05: Consultar Pokemon por tipo
# ---------------------------------------------------------------------------
<<<<<<< HEAD
class PokemonTypeResource:
=======
class mPokemonTypeResource:
>>>>>>> origin/rama-prueba/dgraph
    """Recurso para consultar Pokemon pertenecientes a un tipo."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp):
        """GET /pokemon/tipo?type=Electric"""

        try:
            pokemon_type = req.get_param('type')

            if not pokemon_type:

                resp.media = {
                    'error': 'El tipo de Pokemon es obligatorio'
                }

                resp.status = falcon.HTTP_400
                return

            results = model.get_pokemon_by_type(
                self.conn.db,
                pokemon_type
            )

            resp.media = {
                'status': 'success',
                'count': len(results),
                'data': results
            }

        except Exception as e:
            log.exception("Error al consultar Pokemon por tipo")

            resp.media = {
                'error': str(e)
            }

            resp.status = falcon.HTTP_500

# ---------------------------------------------------------------------------
# RF-MON-06: Consultar tipos de un Pokemon
# ---------------------------------------------------------------------------
<<<<<<< HEAD
class PokemonTypesResource:
=======
class mPokemonTypesResource:
>>>>>>> origin/rama-prueba/dgraph
    """Recurso para consultar los tipos de un Pokemon."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp):
        """GET /pokemon/tipos?name=Pikachu"""

        try:
            name = req.get_param('name')

            if not name:

                resp.media = {
                    'error': 'El nombre del Pokemon es obligatorio'
                }

                resp.status = falcon.HTTP_400
                return

            result = model.get_pokemon_types(
                self.conn.db,
                name
            )

            if not result:

                resp.media = {
                    'error': 'Pokemon no encontrado'
                }

                resp.status = falcon.HTTP_404
                return

            resp.media = {
                'status': 'success',
                'data': result
            }

        except Exception as e:
            log.exception("Error al consultar tipos de Pokemon")

            resp.media = {
                'error': str(e)
            }

            resp.status = falcon.HTTP_500

# ---------------------------------------------------------------------------
# RF-MON-08: Comparar estadisticas de dos Pokemon
# ---------------------------------------------------------------------------
<<<<<<< HEAD
class PokemonCompareResource:
=======
class mPokemonCompareResource:
>>>>>>> origin/rama-prueba/dgraph
    """Recurso para comparar estadisticas base de dos Pokemon."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp):
        """GET /pokemon/comparar?pokedex_a=25&pokedex_b=6"""

        try:
            pokedex_a = req.get_param('pokedex_a')
            pokedex_b = req.get_param('pokedex_b')

            if not pokedex_a or not pokedex_b:

                resp.media = {
                    'error': 'Se requieren los numeros de ambos Pokemon'
                }

                resp.status = falcon.HTTP_400
                return

            try:
                pokedex_a = int(pokedex_a)
                pokedex_b = int(pokedex_b)

            except ValueError:

                resp.media = {
                    'error': 'Los numeros de Pokedex deben ser enteros'
                }

                resp.status = falcon.HTTP_400
                return

            if pokedex_a == pokedex_b:

                resp.media = {
                    'error': 'Debes seleccionar dos Pokemon diferentes'
                }

                resp.status = falcon.HTTP_400
                return

            result = model.compare_pokemon(
                self.conn.db,
                pokedex_a,
                pokedex_b
            )

            if not result:

                resp.media = {
                    'error': 'No se encontraron ambos Pokemon'
                }

                resp.status = falcon.HTTP_404
                return

            resp.media = {
                'status': 'success',
                'comparison': result
            }

        except Exception as e:
            log.exception("Error al comparar Pokemon")

            resp.media = {
                'error': str(e)
            }

            resp.status = falcon.HTTP_500


# ---------------------------------------------------------------------------
# RF-MON-02 y RF-MON-03: Consultar entrenadores
# ---------------------------------------------------------------------------

<<<<<<< HEAD
class TrainersResource:
=======
class mTrainersResource:
>>>>>>> origin/rama-prueba/dgraph
    """Recurso para consultar entrenadores por region o nombre."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp):
        """GET /entrenadores?region=... o ?name=..."""

        try:
            region = req.get_param('region')
            name = req.get_param('name')

            # Se debe proporcionar solamente un criterio.
            if bool(region) == bool(name):

                resp.media = {
                    'error': 'Proporciona una region o nombre de entrenador'
                }

                resp.status = falcon.HTTP_400
                return

            results = model.get_trainers(
                self.conn.db,
                region=region,
                name=name
            )

            resp.media = {
                'status': 'success',
                'count': len(results),
                'data': results
            }

        except Exception as e:
            log.exception("Error al consultar entrenadores")

            resp.media = {
                'error': str(e)
            }

            resp.status = falcon.HTTP_500


# ---------------------------------------------------------------------------
# RF-MON-04: Consultar entrenadores por organizacion
# ---------------------------------------------------------------------------

<<<<<<< HEAD
class TrainersByOrganizationResource:
=======
class mTrainersByOrganizationResource:
>>>>>>> origin/rama-prueba/dgraph
    """Recurso para consultar entrenadores de una organizacion."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp):
        """GET /entrenadores/organizacion?name=Team Rocket"""

        try:
            organization_name = req.get_param('name')

            if not organization_name:

                resp.media = {
                    'error': 'El nombre de la organizacion es obligatorio'
                }

                resp.status = falcon.HTTP_400
                return

            results = model.get_trainers_by_organization(
                self.conn.db,
                organization_name
            )

            if results is None:

                resp.media = {
                    'error': 'Organizacion no encontrada'
                }

                resp.status = falcon.HTTP_404
                return

            resp.media = {
                'status': 'success',
                'count': len(results),
                'data': results
            }

        except Exception as e:
            log.exception("Error al consultar organizacion")

            resp.media = {
                'error': str(e)
            }

            resp.status = falcon.HTTP_500


# ---------------------------------------------------------------------------
# RF-MON-07: Consultar equipo de un entrenador
# ---------------------------------------------------------------------------
<<<<<<< HEAD
class TrainerTeamResource:
=======
class mTrainerTeamResource:
>>>>>>> origin/rama-prueba/dgraph
    """Recurso para consultar los Pokemon actuales de un entrenador."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp):
        """GET /entrenadores/equipo?name=Ash Ketchum"""

        try:
            name = req.get_param('name')

            if not name:

                resp.media = {
                    'error': 'El nombre del entrenador es obligatorio'
                }

                resp.status = falcon.HTTP_400
                return

            results = model.get_trainer_team(
                self.conn.db,
                name
            )

            if not results:

                resp.media = {
                    'error': 'Entrenador no encontrado'
                }

                resp.status = falcon.HTTP_404
                return

            resp.media = {
                'status': 'success',
                'data': results
            }

        except Exception as e:
            log.exception("Error al consultar equipo de entrenador")

            resp.media = {
                'error': str(e)
            }

            resp.status = falcon.HTTP_500

<<<<<<< HEAD

=======
>>>>>>> origin/rama-prueba/dgraph
