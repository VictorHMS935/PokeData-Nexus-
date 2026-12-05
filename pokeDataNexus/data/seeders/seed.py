"""Script principal para ejecutar y orquestar los seeders."""
#!/usr/bin/env python3
"""Orquestador principal para poblar MongoDB, Dgraph y Cassandra."""
import argparse
import os
import subprocess
import sys

SEEDERS_DIR = os.path.dirname(os.path.abspath(__file__))


def run_seeder(script_name, extra_args=None):
    script_path = os.path.join(SEEDERS_DIR, script_name)
    if not os.path.exists(script_path):
        print(f"[AVISO] No se encontró {script_name}, se omite.")
        return True

    cmd = [sys.executable, "-u", script_path] + (extra_args or [])
    print(f"\n{'=' * 60}\n[EJECUTANDO] {' '.join(cmd)}\n{'=' * 60}")
    result = subprocess.run(cmd, cwd=SEEDERS_DIR)
    if result.returncode != 0:
        print(f"[ERROR] {script_name} terminó con código {result.returncode}")
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description="Poblar MongoDB, Dgraph y Cassandra.")
    parser.add_argument("--reset", action="store_true", help="Reinicia colecciones/esquemas antes de cargar.")
    parser.add_argument("--trainers", type=int, default=450, help="Cantidad de entrenadores para MongoDB.")
    parser.add_argument("--skip-cassandra", action="store_true", help="Omitir carga de Cassandra.")
    args = parser.parse_args()

    mongo_args = ["--trainers", str(args.trainers)]
    dgraph_args = ["--no-mongo-seed"]
    if args.reset:
        mongo_args.append("--reset")
        dgraph_args.append("--reset")

    if not run_seeder("mongo_seeder.py", mongo_args):
        return 1
    if not run_seeder("dgraph_seeder.py", dgraph_args):
        return 1
    if not args.skip_cassandra:
        if not run_seeder("cassandra_seeder.py"):
            return 1

    print("\n[OK] Todas las bases de datos fueron pobladas correctamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())