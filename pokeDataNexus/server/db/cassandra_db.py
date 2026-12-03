"""Configuración y conexión a la base de datos Cassandra."""
import logging
import os

import pydgraph

log = logging.getLogger(__name__)


class DgraphConnection:

    def __init__(self):
        # Lee las variables de entorno; si no existen, usa los valores por defecto
        self.host = os.getenv("DGRAPH_HOST", "localhost")
        self.port = int(os.getenv("DGRAPH_PORT", "9080"))
        self.stub = None
        self.client = None

    def connect(self):
        # El stub es el canal de comunicación con Dgraph
        self.stub = pydgraph.DgraphClientStub(f"{self.host}:{self.port}")
        # El client es el que usas en los model.py para hacer queries y mutaciones
        self.client = pydgraph.DgraphClient(self.stub)
        log.info("Conectado a Dgraph en %s:%s", self.host, self.port)

    def close(self):
        if self.stub:
            self.stub.close()

    def is_connected(self):
        return self.client is not None