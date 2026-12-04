#!/usr/bin/env python3
"""
Menú simple de consola en Python para realizar peticiones REST (Esqueleto Genérico).
Permite interactuar de forma interactiva y llamar a funciones para probar la API con Dgraph.
"""
import os
import sys
import requests

API_URL = os.getenv('API_URL', 'http://localhost:8001')


def verificar_salud():
    """Realiza una petición GET para comprobar el estado de la API."""
    url = f"{API_URL}/health"
    print(f"\n[INFO] Consultando estado en: {url}")
    try:
        response = requests.get(url, timeout=10)
        print(f"Código de estado: {response.status_code}")
        print("Respuesta:", response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text)
    except requests.exceptions.RequestException as err:
        print(f"[ERROR] No se pudo conectar con el servidor: {err}")


def inicializar_bd():
    """Realiza una petición POST para inicializar el esquema (tipos y predicados) en Dgraph."""
    url = f"{API_URL}/setup"
    print(f"\n[INFO] Solicitando setup en: {url}")
    try:
        response = requests.post(url, timeout=30)
        print(f"Código de estado: {response.status_code}")
        print("Respuesta:", response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text)
    except requests.exceptions.RequestException as err:
        print(f"[ERROR] Error al realizar la petición: {err}")


def consultar_registros():
    """Realiza una petición GET para consultar nodos existentes."""
    url = f"{API_URL}/data"
    print(f"\n[INFO] Consultando datos en: {url}")
    try:
        response = requests.get(url, timeout=10)
        print(f"Código de estado: {response.status_code}")
        print("Respuesta:", response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text)
    except requests.exceptions.RequestException as err:
        print(f"[ERROR] Error en petición REST: {err}")


def insertar_registro():
    """Realiza una petición POST para insertar un nuevo nodo."""
    url = f"{API_URL}/data"
    print(f"\n[INFO] Insertar nodo en: {url}")
    nombre = input("Nombre: ").strip()
    categoria = input("Categoría: ").strip()
    valor = input("Valor: ").strip()

    payload = {
        "nombre": nombre,
        "categoria": categoria,
        "valor": valor,
    }
    # Enviar solo campos con valor
    payload = {k: v for k, v in payload.items() if v}
    try:
        response = requests.post(url, json=payload, timeout=10)
        print(f"Código de estado: {response.status_code}")
        print("Respuesta:", response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text)
    except requests.exceptions.RequestException as err:
        print(f"[ERROR] Error en petición REST: {err}")


def consultar_por_id():
    """Realiza una petición GET para consultar un nodo específico por UID."""
    item_id = input("UID del nodo (ej. 0x1): ").strip()
    if not item_id:
        print("[AVISO] El UID no puede estar vacío.")
        return
    url = f"{API_URL}/data/{item_id}"
    print(f"\n[INFO] Consultando nodo en: {url}")
    try:
        response = requests.get(url, timeout=10)
        print(f"Código de estado: {response.status_code}")
        print("Respuesta:", response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text)
    except requests.exceptions.RequestException as err:
        print(f"[ERROR] Error en petición REST: {err}")


def consultar_por_nombre():
    """Realiza una petición GET para consultar un nodo por su nombre."""
    nombre = input("Nombre del nodo a buscar: ").strip()
    if not nombre:
        print("[AVISO] El nombre no puede estar vacío.")
        return
    url = f"{API_URL}/data/name/{nombre}"
    print(f"\n[INFO] Consultando nodo en: {url}")
    try:
        response = requests.get(url, timeout=10)
        print(f"Código de estado: {response.status_code}")
        print("Respuesta:", response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text)
    except requests.exceptions.RequestException as err:
        print(f"[ERROR] Error en petición REST: {err}")


def crear_relacion():
    """Realiza una petición POST para crear una arista (relación) entre dos nodos."""
    from_uid = input("UID del nodo origen (ej. 0x1): ").strip()
    to_uid = input("UID del nodo destino (ej. 0x2): ").strip()
    if not from_uid or not to_uid:
        print("[AVISO] Ambos UIDs (origen y destino) son obligatorios.")
        return

    predicado = input("Predicado de la relación [relacionado_con]: ").strip() or "relacionado_con"
    nota = input("Facet 'nota' en la arista (opcional): ").strip()

    payload = {
        "to_uid": to_uid,
        "predicate": predicado,
    }
    if nota:
        payload["facets"] = {"nota": nota}

    url = f"{API_URL}/data/{from_uid}/relationships"
    print(f"\n[INFO] Creando relación en: {url}")
    try:
        response = requests.post(url, json=payload, timeout=10)
        print(f"Código de estado: {response.status_code}")
        print("Respuesta:", response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text)
    except requests.exceptions.RequestException as err:
        print(f"[ERROR] Error en petición REST: {err}")


def eliminar_por_id():
    """Realiza una petición DELETE para eliminar un nodo específico por UID."""
    item_id = input("UID del nodo a eliminar (ej. 0x1): ").strip()
    if not item_id:
        print("[AVISO] El UID no puede estar vacío.")
        return
    url = f"{API_URL}/data/{item_id}"
    print(f"\n[INFO] Eliminando nodo en: {url}")
    try:
        response = requests.delete(url, timeout=10)
        print(f"Código de estado: {response.status_code}")
        print("Respuesta:", response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text)
    except requests.exceptions.RequestException as err:
        print(f"[ERROR] Error en petición REST: {err}")


def limpiar_bd():
    """Realiza una petición POST para eliminar todos los datos y el esquema (drop_all)."""
    confirm = input("¿Eliminar TODOS los datos y el esquema? Escribe 'si' para confirmar: ").strip().lower()
    if confirm not in ('si', 'sí', 'yes'):
        print("[INFO] Operación cancelada.")
        return
    url = f"{API_URL}/drop"
    print(f"\n[INFO] Ejecutando drop en: {url}")
    try:
        response = requests.post(url, timeout=30)
        print(f"Código de estado: {response.status_code}")
        print("Respuesta:", response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text)
    except requests.exceptions.RequestException as err:
        print(f"[ERROR] Error en petición REST: {err}")


def mostrar_menu():
    """Despliega el menú de opciones en pantalla."""
    print("\n" + "=" * 55)
    print("          MENÚ PRINCIPAL - REST CLIENT (DGRAPH)")
    print("=" * 55)
    print(f" Servidor objetivo: {API_URL}")
    print("-" * 55)
    print(" 1. Verificar estado del servidor (GET /health)")
    print(" 2. Inicializar esquema del grafo (POST /setup)")
    print(" 3. Consultar nodos (GET /data)")
    print(" 4. Insertar un nuevo nodo (POST /data)")
    print(" 5. Consultar un nodo por UID (GET /data/{uid})")
    print(" 6. Consultar un nodo por nombre (GET /data/name/{name})")
    print(" 7. Crear relación / arista entre nodos (POST /data/{uid}/relationships)")
    print(" 8. Eliminar un nodo por UID (DELETE /data/{uid})")
    print(" 9. Limpiar toda la base de datos y esquema (POST /drop)")
    print(" 0. Salir")
    print("=" * 55)


def main():
    while True:
        mostrar_menu()
        opcion = input("Selecciona una opción [0-9]: ").strip()

        if opcion == '1':
            verificar_salud()
        elif opcion == '2':
            inicializar_bd()
        elif opcion == '3':
            consultar_registros()
        elif opcion == '4':
            insertar_registro()
        elif opcion == '5':
            consultar_por_id()
        elif opcion == '6':
            consultar_por_nombre()
        elif opcion == '7':
            crear_relacion()
        elif opcion == '8':
            eliminar_por_id()
        elif opcion == '9':
            limpiar_bd()
        elif opcion == '0':
            print("\nSaliendo del programa. ¡Hasta luego!")
            sys.exit(0)
        else:
            print("\n[AVISO] Opción no válida. Por favor, ingresa un número del 0 al 9.")


if __name__ == '__main__':
    main()