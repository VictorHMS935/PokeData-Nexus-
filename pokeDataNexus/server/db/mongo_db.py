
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
