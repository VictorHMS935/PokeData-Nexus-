"""Endpoints y lógica de rutas del servicio de Dgraph."""

#!/usr/bin/env python3
"""
Clases de recursos Falcon para la API REST con Dgraph (Esqueleto Genérico).
Expone endpoints estándar para comprobación de salud, inicialización de esquema,
operaciones CRUD de nodos y creación de relaciones (aristas con facets).
"""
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


class DataResource:
    """
    Recurso plantilla para operaciones del modelo de datos en Dgraph.
    Personalizable según los requerimientos de la aplicación.
    """

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp):
        """GET /data — Consulta nodos con límite opcional y filtro por nombre"""
        try:
            name = req.get_param('name') or req.get_param('nombre')
            node_type = req.get_param('type')
            limit = req.get_param_as_int('limit') or 100
            if name:
                items = model.get_records_by_name(self.conn.client, name, limit=limit)
            else:
                items = model.get_all_records(self.conn.client, node_type=node_type, limit=limit)
            resp.media = {'count': len(items), 'data': items}
        except Exception as e:
            log.exception("Error al consultar registros")
            resp.media = {'error': str(e)}
            resp.status = falcon.HTTP_500

    async def on_post(self, req, resp):
        """POST /data — Inserta un nodo directamente desde el JSON recibido"""
        try:
            body = await req.get_media() or {}
            if not body:
                resp.media = {'error': "Cuerpo JSON requerido"}
                resp.status = falcon.HTTP_400
                return

            resultado = model.insert_record(self.conn.client, body)
            resp.media = {'status': 'created', 'item': resultado}
            resp.status = falcon.HTTP_201
        except Exception as e:
            log.exception("Error al insertar registro")
            resp.media = {'error': str(e)}
            resp.status = falcon.HTTP_500


class ItemResource:
    """
    Recurso para consultar o eliminar nodos específicos por UID.
    """

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp, item_id):
        """GET /data/{item_id} — Consulta un nodo específico por su UID"""
        try:
            item = model.get_record_by_id(self.conn.client, item_id)
            if not item:
                resp.media = {'error': f'Nodo con UID {item_id} no encontrado'}
                resp.status = falcon.HTTP_404
                return
            resp.media = {'status': 'success', 'item': item}
        except Exception as e:
            log.exception(f"Error al consultar nodo {item_id}")
            resp.media = {'error': str(e)}
            resp.status = falcon.HTTP_500

    async def on_delete(self, req, resp, item_id):
        """DELETE /data/{item_id} — Elimina un nodo específico por su UID"""
        try:
            deleted = model.delete_record_by_id(self.conn.client, item_id)
            if not deleted:
                resp.media = {'error': f'Nodo con UID {item_id} no encontrado'}
                resp.status = falcon.HTTP_404
                return
            resp.media = {'status': 'success', 'message': f'Nodo {item_id} eliminado exitosamente'}
        except Exception as e:
            log.exception(f"Error al eliminar nodo {item_id}")
            resp.media = {'error': str(e)}
            resp.status = falcon.HTTP_500


class NameResource:
    """
    Recurso para consultar nodos específicos por su predicado 'nombre'.
    """

    def __init__(self, conn):
        self.conn = conn

    async def on_get(self, req, resp, name):
        """GET /data/name/{name} — Consulta un nodo por nombre"""
        try:
            item = model.get_record_by_name(self.conn.client, name)
            if not item:
                resp.media = {'error': f'Nodo con nombre "{name}" no encontrado'}
                resp.status = falcon.HTTP_404
                return
            resp.media = {'status': 'success', 'item': item}
        except Exception as e:
            log.exception(f"Error al consultar nodo por nombre {name}")
            resp.media = {'error': str(e)}
            resp.status = falcon.HTTP_500




class RelationshipResource:
    """
    Recurso para crear relaciones (aristas) entre dos nodos en Dgraph,
    con soporte opcional para metadatos en la arista (facets).
    """

    def __init__(self, conn):
        self.conn = conn

    async def on_post(self, req, resp, item_id):
        """
        POST /data/{item_id}/relationships — Crea una arista desde {item_id} hacia otro UID.

        Body esperado:
        {
            "to_uid": "0x2",
            "predicate": "relacionado_con",
            "facets": { "nota": "ejemplo", "peso": 1 }
        }
        """
        try:
            body = await req.get_media() or {}
            to_uid = (body.get('to_uid') or '').strip()
            predicate = (body.get('predicate') or 'relacionado_con').strip()
            facets = body.get('facets')

            if not to_uid:
                resp.media = {'error': 'El campo "to_uid" es requerido'}
                resp.status = falcon.HTTP_400
                return

            resultado = model.add_relationship(
                self.conn.client,
                from_uid=item_id,
                to_uid=to_uid,
                predicate=predicate,
                facets=facets,
            )
            resp.media = {
                'status': 'created',
                'message': f'Relación ({predicate}) creada: {item_id} -> {to_uid}',
                'relationship': resultado,
            }
            resp.status = falcon.HTTP_201
        except ValueError as e:
            resp.media = {'error': str(e)}
            resp.status = falcon.HTTP_404
        except Exception as e:
            log.exception(f"Error al crear relación desde {item_id}")
            resp.media = {'error': str(e)}
            resp.status = falcon.HTTP_500


# ---------------------------------------------------------------------------
# Nuevos resource
# ---------------------------------------------------------------------------
 

 