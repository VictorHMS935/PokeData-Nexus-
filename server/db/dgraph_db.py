"""Configuración y conexión a la base de datos Dgraph."""
import logging
import time

import pydgraph

log = logging.getLogger(__name__)

class DgraphConnection:

  def __init__(self, host='localhost', port=9080):
    self.host = host
    self.port = port
    self.stub = None
    self.client = None

  def connect(self, retries=5, delay=5):
    last_exc = None
    addr = f"{self.host}:{self.port}"
    for attempt in range(1, retries + 1):
        try:
            log.info(f"Conectando a Dgraph en {addr} (intento {attempt}/{retries})")
            self.stub = pydgraph.DgraphClientStub(addr)
            self.client = pydgraph.DgraphClient(self.stub)
            return True
        except Exception as e:
            last_exc = e
            log.warning(f"Fallo de conexión ({attempt}/{retries}): {e}")
            if attempt < retries:
                time.sleep(delay)
    raise last_exc

  def close(self):
    if self.stub:
        try:
            self.stub.close()
        except Exception:
            pass

  def is_connected(self):
      return self.client is not None