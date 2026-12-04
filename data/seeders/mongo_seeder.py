"""Seeder para poblar la base de datos MongoDB."""
#!/usr/bin/env python3
"""
Carga de datos de prueba para el proyecto Pokemon + MongoDB.

Genera por defecto exactamente 1,000 documentos:
  - 500 Pokemon reales tomados de un CSV publico.
  - 450 entrenadores sinteticos con equipos relacionados por ObjectId.
  - 50 organizaciones.

Para generar exactamente 10,000 documentos:
    python server/seed_data.py --trainers 9450 --reset

Ejecutar desde la raiz del proyecto. Requiere pandas y pymongo.
"""

import argparse
import logging
import os
import random
import sys
from typing import Dict, List

import pandas as pd
from pymongo import MongoClient

# CSV publico con numero de Pokedex, nombre, tipos, habilidades y seis stats.
DATASET_URL = (
    "https://raw.githubusercontent.com/"
    "SparkNJU/databases-for-kaggle/main/pokemon_data.csv"
)

SEED = 42
NUM_POKEMON = 500
NUM_ORGANIZATIONS = 50
DEFAULT_TRAINERS = 450
COLLECTIONS = ("pokemon", "entrenadores", "organizaciones")

REGIONS = [
    "Kanto", "Johto", "Hoenn", "Sinnoh", "Unova",
    "Kalos", "Alola", "Galar", "Paldea"
]

KNOWN_TRAINER_REGIONS = {
    "Ash Ketchum": "Kanto", "Misty": "Kanto", "Brock": "Kanto",
    "Gary Oak": "Kanto", "Jessie": "Kanto", "James": "Kanto",
    "May": "Hoenn", "Max": "Hoenn", "Dawn": "Sinnoh",
    "Paul": "Sinnoh", "Iris": "Unova", "Cilan": "Unova",
    "Serena": "Kalos", "Clemont": "Kalos", "Bonnie": "Kalos",
    "Lillie": "Alola", "Kiawe": "Alola", "Mallow": "Alola",
    "Lana": "Alola", "Sophocles": "Alola", "Goh": "Kanto",
    "Chloe Cerise": "Kanto", "Leon": "Galar", "Hop": "Galar",
    "Red": "Kanto", "Blue": "Kanto", "Ethan": "Johto",
    "Silver": "Johto", "Brendan": "Hoenn", "Cynthia": "Sinnoh",
}

# Se garantizan estas especies para que los ejemplos del proyecto funcionen.
# Incluye Pikachu (25), Charizard (6) y Pokemon para equipos de prueba.
MANDATORY_DEX = {
    1, 3, 4, 6, 7, 9, 18, 24, 25, 52, 54, 74, 95, 110, 121, 143
}

ORGANIZATION_NAMES = [
    "Team Rocket",
    "Liga Pokemon de Kanto",
    "Gimnasio de Ciudad Celeste",
    "Gimnasio de Ciudad Plateada",
    "Team Magma",
    "Team Aqua",
    "Team Galactic",
    "Team Plasma",
    "Team Flare",
    "Team Skull",
    "Fundacion Aether",
    "Team Yell",
    "Macro Cosmos",
    "Team Star",
    "Liga Pokemon de Johto",
    "Liga Pokemon de Hoenn",
    "Liga Pokemon de Sinnoh",
    "Liga Pokemon de Unova",
    "Liga Pokemon de Kalos",
    "Liga Pokemon de Alola",
    "Liga Pokemon de Galar",
    "Liga Pokemon de Paldea",
    "Policia Internacional",
    "Asociacion de Criadores",
    "Club de Combate",
]

CLOTHING_COLORS = [
    "Rojo", "Azul", "Negro", "Blanco", "Verde", "Amarillo",
    "Morado", "Naranja", "Gris", "Turquesa"
]

KNOWN_TRAINERS = [
    "Ash Ketchum", "Misty", "Brock", "Gary Oak", "Jessie", "James",
    "May", "Max", "Dawn", "Paul", "Iris", "Cilan", "Serena",
    "Clemont", "Bonnie", "Lillie", "Kiawe", "Mallow", "Lana",
    "Sophocles", "Goh", "Chloe Cerise", "Leon", "Hop", "Red",
    "Blue", "Ethan", "Silver", "Brendan", "Cynthia"
]

FIRST_NAMES = [
    "Alex", "Daniel", "Sofia", "Valeria", "Diego", "Camila", "Luis",
    "Andrea", "Mateo", "Emma", "Carlos", "Lucia", "Miguel", "Elena",
    "Javier", "Sara", "Hugo", "Mariana", "Leo", "Paula", "Adrian",
    "Regina", "Pablo", "Natalia", "Ivan", "Renata", "Marco", "Julia"
]

LAST_NAMES = [
    "Rivera", "Torres", "Lopez", "Garcia", "Martinez", "Hernandez",
    "Castro", "Flores", "Reyes", "Mendoza", "Vargas", "Cruz",
    "Morales", "Navarro", "Ramos", "Ortega", "Santos", "Rojas",
    "Aguilar", "Delgado", "Silva", "Romero", "Medina", "Campos"
]

REGION_DEX_RANGES = {
    "Kanto": (1, 151),
    "Johto": (152, 251),
    "Hoenn": (252, 386),
    "Sinnoh": (387, 493),
    "Unova": (494, 649),
    "Kalos": (650, 721),
    "Alola": (722, 809),
    "Galar": (810, 898),
    "Paldea": (899, 1025),
}

CUSTOM_TEAMS = {
    "Ash Ketchum": [25, 6, 1, 7, 143, 18],
    "Misty": [54, 121, 7, 25],
    "Brock": [95, 74, 143, 6],
    "Jessie": [52, 24, 110],
    "James": [52, 110, 24],
    "Gary Oak": [3, 6, 9, 25],
    "Red": [25, 6, 9, 143],
    "Blue": [3, 9, 18, 95],
}

PREFERRED_ORGANIZATIONS = {
    "Ash Ketchum": "Liga Pokemon de Kanto",
    "Misty": "Gimnasio de Ciudad Celeste",
    "Brock": "Gimnasio de Ciudad Plateada",
    "Jessie": "Team Rocket",
    "James": "Team Rocket",
    "Gary Oak": "Liga Pokemon de Kanto",
    "Red": "Liga Pokemon de Kanto",
    "Blue": "Liga Pokemon de Kanto",
}


def parse_args():
    parser = argparse.ArgumentParser(
        description="Genera y carga datos de prueba para MongoDB Pokemon."
    )
    parser.add_argument(
        "--trainers",
        type=int,
        default=DEFAULT_TRAINERS,
        help=(
            "Cantidad de entrenadores. Por defecto 450 (1,000 documentos "
            "totales). Usa 9450 para llegar a 10,000."
        ),
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help=(
            "Borra los documentos existentes en pokemon, entrenadores y "
            "organizaciones antes de insertar. Usar con cuidado."
        ),
    )
    return parser.parse_args()


def clean_value(value):
    """Convierte valores vacios/NaN del CSV en None y limpia texto."""
    if pd.isna(value):
        return None
    value = str(value).strip()
    return value if value else None


def int_value(value, field_name):
    """Convierte un valor numerico del CSV a int con error claro."""
    try:
        return int(float(value))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Valor invalido en la columna {field_name}: {value}") from exc


def load_pokemon_from_csv(limit=NUM_POKEMON):
    """Descarga el CSV, selecciona especies variadas y adapta el esquema."""
    print("[INFO] Descargando y leyendo el CSV publico de Pokemon...")
    df = pd.read_csv(DATASET_URL, dtype={"dexnum": str})

    required = {
        "dexnum", "name", "generation", "type1", "type2", "species",
        "ability1", "ability2", "hidden_ability", "hp", "attack",
        "defense", "sp_atk", "sp_def", "speed"
    }
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Faltan columnas en el CSV: {sorted(missing)}")

    df["dex_num"] = (
        df["dexnum"].astype(str).str.strip().str.lstrip("0").replace("", "0").astype(int)
    )
    df = df.drop_duplicates(subset="dex_num")

    if len(df) < limit:
        raise ValueError(
            f"El CSV solo contiene {len(df)} especies unicas; se solicitaron {limit}."
        )

    mandatory = df[df["dex_num"].isin(MANDATORY_DEX)].copy()
    if len(mandatory) != len(MANDATORY_DEX):
        missing_dex = sorted(MANDATORY_DEX.difference(set(mandatory["dex_num"])))
        raise ValueError(f"El CSV no contiene los numeros de Pokedex requeridos: {missing_dex}")

    remaining = df[~df["dex_num"].isin(MANDATORY_DEX)]
    sampled = remaining.sample(
        n=limit - len(mandatory),
        random_state=SEED
    )
    selected = pd.concat([mandatory, sampled]).sort_values("dex_num")

    documents = []
    for _, row in selected.iterrows():
        types = [
            item for item in (clean_value(row["type1"]), clean_value(row["type2"]))
            if item
        ]
        abilities = [
            item for item in (
                clean_value(row["ability1"]),
                clean_value(row["ability2"]),
                clean_value(row["hidden_ability"]),
            ) if item
        ]

        species = clean_value(row["species"]) or "Pokemon"
        generation = int_value(row["generation"], "generation")

        documents.append({
            "pokedex_number": int(row["dex_num"]),
            "name": clean_value(row["name"]),
            "description": f"{species}. Generacion {generation}.",
            "types": types,
            "base_stats": {
                "hp": int_value(row["hp"], "hp"),
                "attack": int_value(row["attack"], "attack"),
                "defense": int_value(row["defense"], "defense"),
                "special_attack": int_value(row["sp_atk"], "sp_atk"),
                "special_defense": int_value(row["sp_def"], "sp_def"),
                "speed": int_value(row["speed"], "speed"),
            },
            "abilities": abilities,
        })

    return documents


def build_organizations():
    """Crea 50 organizaciones con nombres unicos."""
    names = list(ORGANIZATION_NAMES)
    next_number = 1
    while len(names) < NUM_ORGANIZATIONS:
        names.append(f"Asociacion de Entrenadores {next_number:02d}")
        next_number += 1

    documents = []
    for index, name in enumerate(names[:NUM_ORGANIZATIONS]):
        documents.append({
            "name": name,
            "motto": f"Entrenamos juntos, crecemos juntos. Grupo {index + 1:02d}.",
            "clothing_color": CLOTHING_COLORS[index % len(CLOTHING_COLORS)],
        })
    return documents


def make_trainer_name(index):
    """Genera nombres unicos para los entrenadores de prueba."""
    if index < len(KNOWN_TRAINERS):
        return KNOWN_TRAINERS[index]

    first = FIRST_NAMES[index % len(FIRST_NAMES)]
    last = LAST_NAMES[(index * 7) % len(LAST_NAMES)]
    return f"{first} {last} {index + 1:05d}"


def build_region_pools(pokemon_documents, pokemon_id_by_dex, rng):
    """Prepara grupos regionales para que los equipos compartan especies."""
    pools = {}
    for region, (minimum, maximum) in REGION_DEX_RANGES.items():
        candidates = [
            doc["pokedex_number"]
            for doc in pokemon_documents
            if minimum <= doc["pokedex_number"] <= maximum
        ]

        if len(candidates) < 12:
            candidates = [doc["pokedex_number"] for doc in pokemon_documents]

        pool_size = min(30, len(candidates))
        selected_dex = rng.sample(candidates, pool_size)
        pools[region] = [pokemon_id_by_dex[dex] for dex in selected_dex]

    return pools


def build_trainers(
    number_of_trainers,
    pokemon_documents,
    pokemon_id_by_dex,
    organization_id_by_name,
):
    """Genera entrenadores con referencias ObjectId a Pokemon y organizaciones."""
    rng = random.Random(SEED)
    region_pools = build_region_pools(pokemon_documents, pokemon_id_by_dex, rng)
    all_pokemon_ids = list(pokemon_id_by_dex.values())
    all_organization_names = list(organization_id_by_name.keys())

    documents = []
    for index in range(number_of_trainers):
        name = make_trainer_name(index)

        if name in KNOWN_TRAINER_REGIONS:
            region = KNOWN_TRAINER_REGIONS[name]
        else:
            generated_index = max(0, index - len(KNOWN_TRAINERS))
            region = REGIONS[generated_index % len(REGIONS)]

        preferred_org = PREFERRED_ORGANIZATIONS.get(name)
        if preferred_org and preferred_org in organization_id_by_name:
            organization_name = preferred_org
        elif name in ("Jessie", "James"):
            organization_name = "Team Rocket"
        elif index % 19 == 0:
            organization_name = "Team Rocket"
        else:
            organization_name = all_organization_names[(index * 7) % len(all_organization_names)]

        if name in CUSTOM_TEAMS:
            team_dex = [
                dex for dex in CUSTOM_TEAMS[name]
                if dex in pokemon_id_by_dex
            ]
            team_ids = [pokemon_id_by_dex[dex] for dex in team_dex]
        else:
            pool = region_pools.get(region) or all_pokemon_ids
            team_size = rng.randint(3, min(6, len(pool)))
            team_ids = rng.sample(pool, team_size)

        # Evita equipos vacios aun si cambia el CSV o la seleccion de especies.
        if not team_ids:
            team_ids = rng.sample(all_pokemon_ids, min(3, len(all_pokemon_ids)))

        documents.append({
            "name": name,
            "region": region,
            "organization_id": organization_id_by_name[organization_name],
            "current_pokemon": team_ids,
        })

    return documents


def insert_in_batches(collection, documents, batch_size=1000):
    """Inserta documentos en lotes para no enviar una carga demasiado grande."""
    inserted = 0
    for start in range(0, len(documents), batch_size):
        batch = documents[start:start + batch_size]
        if batch:
            collection.insert_many(batch, ordered=True)
            inserted += len(batch)
    return inserted


def main():
    args = parse_args()
    if args.trainers < 1:
        raise SystemExit("La cantidad de entrenadores debe ser mayor que cero.")

    logging.basicConfig(level=logging.INFO)

    host = os.getenv("MONGODB_HOST", "localhost")
    port = int(os.getenv("MONGODB_PORT", "27017"))
    database_name = os.getenv("MONGODB_DATABASE", "pokemon_db")

    client = None
    try:
        client = MongoClient(
            host=host,
            port=port,
            serverSelectionTimeoutMS=5000,
        )
        client.admin.command("ping")
        db = client[database_name]

        existing_counts = {
            name: db[name].count_documents({})
            for name in COLLECTIONS
        }
        has_existing_data = any(existing_counts.values())

        if has_existing_data and not args.reset:
            print("[ERROR] Ya existen datos en las colecciones objetivo:")
            for collection_name, count in existing_counts.items():
                print(f"  {collection_name}: {count}")
            print("Vuelve a ejecutar con --reset para reemplazarlos.")
            return 1

        if args.reset:
            print("[AVISO] Se eliminaran los documentos de estas colecciones:")
            for collection_name in COLLECTIONS:
                print(f"  - {collection_name}")
                db[collection_name].delete_many({})

        pokemon_documents = load_pokemon_from_csv(NUM_POKEMON)
        print(f"[INFO] Pokemon preparados: {len(pokemon_documents)}")

        pokemon_collection = db["pokemon"]
        insert_in_batches(pokemon_collection, pokemon_documents)

        # Recupera los ObjectId generados por MongoDB para crear referencias.
        pokemon_id_by_dex = {
            doc["pokedex_number"]: doc["_id"]
            for doc in pokemon_collection.find(
                {}, {"_id": 1, "pokedex_number": 1}
            )
        }

        organization_documents = build_organizations()
        organization_collection = db["organizaciones"]
        insert_in_batches(organization_collection, organization_documents)

        organization_id_by_name = {
            doc["name"]: doc["_id"]
            for doc in organization_collection.find({}, {"_id": 1, "name": 1})
        }

        trainer_documents = build_trainers(
            args.trainers,
            pokemon_documents,
            pokemon_id_by_dex,
            organization_id_by_name,
        )
        trainer_collection = db["entrenadores"]
        insert_in_batches(trainer_collection, trainer_documents)

        # Crea los mismos indices definidos en server/model.py.
        # Se importa al final para mantener este script alineado con el modelo.
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.abspath(os.path.join(script_dir, "..", ".."))
        mongo_service_dir = os.path.join(project_root, "server", "db", "services", "mongo_service")
        if mongo_service_dir not in sys.path:
            sys.path.insert(0, mongo_service_dir)
        from model import create_indexes
        created_indexes = create_indexes(db)

        total = sum(db[name].count_documents({}) for name in COLLECTIONS)
        print("\n[OK] Carga completada.")
        print(f"  pokemon:        {db['pokemon'].count_documents({}):>6}")
        print(f"  entrenadores:   {db['entrenadores'].count_documents({}):>6}")
        print(f"  organizaciones: {db['organizaciones'].count_documents({}):>6}")
        print(f"  TOTAL:          {total:>6}")
        print(f"  Indices verificados/creados: {len(created_indexes)}")
        print("\nEjemplos que puedes probar:")
        print("  GET /pokemon?name=Pikachu")
        print("  GET /pokemon?pokedex_number=25")
        print("  GET /entrenadores?region=Kanto")
        print("  GET /entrenadores?name=Ash%20Ketchum")
        print("  GET /entrenadores/organizacion?name=Team%20Rocket")
        print("  GET /pokemon/tipo?type=Electric")
        print("  GET /pokemon/tipos?name=Pikachu")
        print("  GET /entrenadores/equipo?name=Ash%20Ketchum")
        print("  GET /pokemon/comparar?pokedex_a=25&pokedex_b=6")
        return 0

    except Exception as exc:
        logging.exception("No se pudo completar la carga de datos: %s", exc)
        return 1
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())