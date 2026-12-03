"""Endpoints y lógica de rutas del servicio de Dgraph."""



import logging
import falcon
import model

log = logging.getLogger(__name__)


class HealthResource:
    """Endpoint para verificar el estado de salud de la API y de Dgraph."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp):
        """GET /health"""
        if self.conn.is_connected():
            resp.media = {'status': 'healthy', 'database': 'connected'}
        else:
            resp.media = {'status': 'unhealthy', 'database': 'disconnected'}
            resp.status = falcon.HTTP_503


class SetupResource:
    """Endpoint administrativo para definir y aplicar el esquema del grafo en Dgraph."""

    def __init__(self, conn):
        self.conn = conn

    async def on_post(self, req, resp):
        """POST /setup"""
        try:
            model.set_schema(self.conn.client)
            resp.media = {
                'status': 'success',
                'message': 'Esquema de Dgraph aplicado exitosamente',
                'types': model.ALL_TYPES,
                'predicates': model.ALL_PREDICATES,
            }
            resp.status = falcon.HTTP_201
        except Exception as e:
            log.exception("Fallo al ejecutar setup")
            resp.media = {'status': 'error', 'message': str(e)}
            resp.status = falcon.HTTP_500


class DropResource:
    """Endpoint administrativo para eliminar todos los datos y el esquema de Dgraph."""

    def __init__(self, conn):
        self.conn = conn

    async def on_post(self, req, resp):
        """POST /drop"""
        try:
            model.drop_all(self.conn.client)
            resp.media = {
                'status': 'success',
                'message': 'Todos los datos y el esquema fueron eliminados exitosamente',
            }
        except Exception as e:
            log.exception("Fallo al ejecutar drop")
            resp.media = {'status': 'error', 'message': str(e)}
            resp.status = falcon.HTTP_500



# ---------------------------------------------------------------------------
# Nuevos resource
# ---------------------------------------------------------------------------
 

 class PokemonResource:
    """Recurso para consultas de Pokemon."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp, name):
        consulta = req.get_param('consulta')
        opcion = req.get_param_as_int('opcion')

        try:
            if consulta == 'evoluciones':
                data = model.get_pokemon_evoluciones(self.conn.client, name)
            elif consulta == 'preevolucion':
                data = model.get_pokemon_preevolucion(self.conn.client, name)
            elif consulta == 'eficiencia':
                data = model.get_pokemon_eficiencia(self.conn.client, name, opcion)
            else:
                raise ValueError('consulta invalida')
            if not data:
                resp.media = {'error': f'No se encontraron resultados para Pokemon "{name}"'}
                resp.status = falcon.HTTP_404
                return
            resp.media = {'status': 'success', 'data': data}
        except ValueError:
            resp.media = {'error': 'Parametros invalidos: consulta (evoluciones, preevolucion, eficiencia) u opcion (1 a 4)'}
            resp.status = falcon.HTTP_400
        except Exception as e:
            log.exception(f"Error en PokemonResource para {name}")
            resp.media = {'error': str(e)}
            resp.status = falcon.HTTP_500


class TrainerResource:
    """Recurso para consultas de entrenadores."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp, name):
        consulta = req.get_param('consulta')
        opcion = req.get_param_as_int('opcion')

        if opcion > 4 or opcion < 1:
            resp.medio = {'error': f'Valores de opcion fuera de rango {opcion}'}

        try:
            if consulta == 'afiliaciones':
                data = model.get_entrenador_afi(self.conn.client, name)
            elif consulta == 'enemistad_org':
                data = model.get_entrenador_enemistad_org(self.conn.client, name)
            elif consulta == 'conocidos':
                data = model.get_entrenador_conocidos(self.conn.client, name)
            elif consulta == 'amistades':
                data = model.get_entrenador_amistad(self.conn.client, name)
            elif consulta == 'enemigos':
                data = model.get_entrenador_enemigos(self.conn.client, name)
            elif consulta == 'pokemon_favorito':
                data = model.get_entrenador_pokemon_favorito(self.conn.client, name, opcion)
            elif consulta == 'tipo_preferido':
                data = model.get_entrenador_tipo_preferido(self.conn.client, name, opcion)
            else:
                raise ValueError('consulta invalida')
            if not data:
                resp.media = {'error': f'No se encontraron datos para el entrenador "{name}"'}
                resp.status = falcon.HTTP_404
                return
            resp.media = {'status': 'success', 'data': data}
        except ValueError:
            resp.media = {'error': 'Parametros invalidos: consulta (afiliaciones, enemistad_org, conocidos, amistades, enemigos, pokemon_favorito, tipo_preferido) u opcion (1 a 4)'}
            resp.status = falcon.HTTP_400
        except Exception as e:
            log.exception(f"Error en TrainerResource para {name}")
            resp.media = {'error': str(e)}
            resp.status = falcon.HTTP_500


class TypeResource:
    """Recurso para consultas de tipos de Pokemon."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp, name):
        opcion = req.get_param_as_int('opcion')

        try:
            data = model.get_tipo_eficiencia(self.conn.client, name, opcion)
            if not data:
                resp.media = {'error': f'No se encontraron resultados para el tipo "{name}"'}
                resp.status = falcon.HTTP_404
                return
            resp.media = {'status': 'success', 'data': data}
        except ValueError:
            resp.media = {'error': 'El parametro opcion debe ser un entero entre 1 y 4'}
            resp.status = falcon.HTTP_400
        except Exception as e:
            log.exception(f"Error en TypeResource para {name}")
            resp.media = {'error': str(e)}
            resp.status = falcon.HTTP_500


class OrganizationResource:
    """Recurso para consultas de organizaciones."""

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp, name):
        try:
            data = model.get_org_efectivos(self.conn.client, name)
            if not data:
                resp.media = {'error': f'No se encontraron resultados para la organizacion "{name}"'}
                resp.status = falcon.HTTP_404
                return
            resp.media = {'status': 'success', 'data': data}
        except Exception as e:
            log.exception(f"Error en OrganizationResource para {name}")
            resp.media = {'error': str(e)}
            resp.status = falcon.HTTP_500