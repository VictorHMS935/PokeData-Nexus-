#!/usr/bin/env python3
"""
Seeder para poblar la base de datos Cassandra.
Carga los 1025 Pokémon de la Pokédex Nacional desde un CSV público y
genera datos para todas las tablas analíticas.
"""

import csv
import logging
import random
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import NAMESPACE_DNS, UUID, uuid5

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from server.db.cassandra_db import (
    CassandraConnection,
    create_keyspace,
    create_schema,
    insert_record,
)

# ---------------------------------------------------------------------------
# CONFIGURACION
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

log = logging.getLogger(__name__)

CASSANDRA_HOST = "localhost"
CASSANDRA_PORT = 9042
CASSANDRA_KEYSPACE = "pokedata"
CASSANDRA_REPLICATION_FACTOR = 1

DATA_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = DATA_DIR / "pokemon_national_dex.csv"
CSV_URL = (
    "https://raw.githubusercontent.com/"
    "cristobalmitchell/pokedex/main/data/pokemon_utf8.csv"
)

GLOBAL_POKEMON_ID = UUID("00000000-0000-0000-0000-000000000000")

SAMPLE_TRAINERS = [
    "Ash Ketchum",
    "Misty",
    "Brock",
    "Cynthia",
    "Leon",
]

SAMPLE_TOWNS = [
    "Pallet Town",
    "Cerulean City",
    "Pewter City",
    "Goldenrod City",
    "Celestic Town",
]

# Región asociada a la generación de introducción.
GENERATION_REGIONS = {
    "I": "Kanto",
    "II": "Johto",
    "III": "Hoenn",
    "IV": "Sinnoh",
    "V": "Unova",
    "VI": "Kalos",
    "VII": "Alola",
    "VIII": "Galar",
    "IX": "Paldea",
}

GENERATION_RELEASE_DATES = {
    "I": datetime(1996, 2, 27, tzinfo=timezone.utc),
    "II": datetime(1999, 11, 21, tzinfo=timezone.utc),
    "III": datetime(2002, 11, 21, tzinfo=timezone.utc),
    "IV": datetime(2006, 9, 28, tzinfo=timezone.utc),
    "V": datetime(2010, 9, 18, tzinfo=timezone.utc),
    "VI": datetime(2013, 10, 12, tzinfo=timezone.utc),
    "VII": datetime(2016, 11, 18, tzinfo=timezone.utc),
    "VIII": datetime(2019, 11, 15, tzinfo=timezone.utc),
    "IX": datetime(2022, 11, 18, tzinfo=timezone.utc),
}


# ---------------------------------------------------------------------------
# DESCARGAR Y LEER DATASET
# ---------------------------------------------------------------------------

def download_dataset():
    """Descarga el CSV si todavía no existe localmente."""
    if CSV_PATH.exists():
        log.info("Utilizando CSV existente: %s", CSV_PATH)
        return

    log.info("Descargando dataset de Pokémon...")

    request = urllib.request.Request(
        CSV_URL,
        headers={"User-Agent": "PokeDataNexus/1.0"},
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        content = response.read()

    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(CSV_PATH, "wb") as file:
        file.write(content)

    log.info("Dataset descargado correctamente.")


def load_pokemon():
    """Lee los Pokémon del CSV y verifica sus registros."""
    download_dataset()

    pokemon = {}

    with open(CSV_PATH, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required_columns = {
            "national_number",
            "gen",
            "english_name",
            "color",
            "height_m",
            "weight_kg",
            "percent_male",
            "percent_female",
        }

        missing = required_columns - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Faltan columnas en el CSV: {missing}")

        for row in reader:
            number = int(row["national_number"])
            if number in pokemon:
                continue
            pokemon[number] = row

    if len(pokemon) < 1000:
        raise ValueError(
            f"El dataset solamente contiene {len(pokemon)} Pokémon. "
            "Se requieren al menos 1000."
        )

    log.info("Pokémon diferentes encontrados: %s", len(pokemon))
    return pokemon


# ---------------------------------------------------------------------------
# UTILIDADES
# ---------------------------------------------------------------------------

def make_pokemon_id(pokedex_number):
    """Genera un UUID estable en formato string a partir del número de Pokédex."""
    return str(
        uuid5(NAMESPACE_DNS, f"pokedata-nexus:pokemon:{pokedex_number}")
    )


def make_capture_entity_id(tag):
    """Genera un UUID estable para entity_id en pokemon_captures."""
    return uuid5(NAMESPACE_DNS, f"pokedata-nexus:capture:{tag}")


def get_region(row, number):
    """Obtiene la región asociada a la generación del Pokémon."""
    if 899 <= number <= 905:
        return "Hisui"
    generation = row["gen"].strip().upper()
    return GENERATION_REGIONS.get(generation, "Desconocida")


def get_pokemon_type(row):
    """Obtiene el tipo principal del Pokémon desde el CSV si existe."""
    for col in ("type1", "type_1", "primary_type", "type"):
        val = (row.get(col) or "").strip()
        if val:
            return val.capitalize()
    return "Normal"


def get_appearance_date(row, number):
    """Devuelve un datetime UTC compatible con la columna timestamp de Cassandra."""
    if 899 <= number <= 905:
        return datetime(2022, 1, 28, tzinfo=timezone.utc)
    gen = row["gen"].strip().upper()
    return GENERATION_RELEASE_DATES.get(
        gen, datetime(1996, 2, 27, tzinfo=timezone.utc)
    )


def get_pose(row):
    """Devuelve una cadena de texto para la columna pose."""
    return "Standard stance"


def format_number(value):
    """Formatea números sin agregar decimales innecesarios."""
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return str(number)


def get_gender(row):
    """Obtiene las proporciones de género del dataset."""
    male = row["percent_male"].strip()
    female = row["percent_female"].strip()

    if not male and not female:
        return "Sin género"

    if male and female:
        return (
            f"Masculino: {format_number(male)}%, "
            f"Femenino: {format_number(female)}%"
        )

    return f"Masculino: {male or 'N/D'}%, Femenino: {female or 'N/D'}%"


def get_size(row):
    """Obtiene las dimensiones reales del Pokémon."""
    height = row["height_m"].strip()
    weight = row["weight_kg"].strip()

    if height and weight:
        return f"{height} m / {weight} kg"

    return "No disponible"


# ---------------------------------------------------------------------------
# 1. INSERTAR APARIENCIAS (pokemon_appearance y pokemon_appearance_by_pokedex)
# ---------------------------------------------------------------------------

def seed_appearances(session, pokemon):
    """Inserta los 1025 Pokémon en las dos tablas de apariencia."""
    inserted = 0

    for number, row in pokemon.items():
        pokemon_name = row["english_name"].strip()
        pokemon_id = make_pokemon_id(number)
        region = get_region(row, number)
        color = row["color"].strip() or "No disponible"
        size = get_size(row)
        gender = get_gender(row)

        # Tabla: pokemon_appearance
        insert_record(
            session,
            {
                "pokemon_name": pokemon_name,
                "region": region,
                "pokemon_id": pokemon_id,
                "color": color,
                "size": size,
                "gender": gender,
            },
            "pokemon_appearance",
        )

        # Tabla: pokemon_appearance_by_pokedex
        insert_record(
            session,
            {
                "pokedex_number": number,
                "region": region,
                "pokemon_id": pokemon_id,
                "appearance_date": get_appearance_date(row, number),
                "pokemon_name": pokemon_name,
                "color": color,
                "size": size,
                "gender": gender,
                "pose": get_pose(row),
            },
            "pokemon_appearance_by_pokedex",
        )

        inserted += 1
        if inserted % 100 == 0:
            log.info("%s Pokémon procesados en apariencias...", inserted)

    log.info("======================================")
    log.info("Pokémon diferentes insertados: %s", inserted)
    log.info("Registros de apariencia insertados: %s", inserted * 2)
    log.info("======================================")


# ---------------------------------------------------------------------------
# 2. INSERTAR CAPTURAS (pokemon_captures)
# ---------------------------------------------------------------------------

def seed_captures(session, pokemon):
    """Pobla pokemon_captures para todas las consultas analíticas de model.py."""
    inserted = 0
    seen_global_types = set()

    for number, row in pokemon.items():
        pokemon_name = row["english_name"].strip()
        pokemon_uuid = UUID(make_pokemon_id(number))
        region = get_region(row, number)
        pokemon_type = get_pokemon_type(row)

        # 2.1 Total por Pokémon (get_pokemon_capture_total)
        insert_record(
            session,
            {
                "scope_type": "pokemon",
                "scope_id": str(number),
                "metric": "total",
                "pokemon_id": pokemon_uuid,
                "pokemon_type": "All",
                "score": random.randint(40, 400),
                "entity_id": make_capture_entity_id(f"total:{number}"),
                "entity_name": pokemon_name,
            },
            "pokemon_captures",
        )
        inserted += 1

        # 2.2 Capturas por entrenador en la región (get_captures_by_trainer)
        for trainer in SAMPLE_TRAINERS:
            insert_record(
                session,
                {
                    "scope_type": "region",
                    "scope_id": region,
                    "metric": "trainer",
                    "pokemon_id": pokemon_uuid,
                    "pokemon_type": "All",
                    "score": random.randint(1, 45),
                    "entity_id": make_capture_entity_id(
                        f"trainer:{number}:{region}:{trainer}"
                    ),
                    "entity_name": trainer,
                },
                "pokemon_captures",
            )
            inserted += 1

        # 2.3 Capturas por pueblo en la región (get_captures_by_town)
        for town in SAMPLE_TOWNS:
            insert_record(
                session,
                {
                    "scope_type": "region",
                    "scope_id": region,
                    "metric": "town",
                    "pokemon_id": pokemon_uuid,
                    "pokemon_type": "All",
                    "score": random.randint(1, 60),
                    "entity_id": make_capture_entity_id(
                        f"town:{number}:{region}:{town}"
                    ),
                    "entity_name": town,
                },
                "pokemon_captures",
            )
            inserted += 1

        # 2.4 Capturas globales por tipo (get_captures_by_type)
        if pokemon_type not in seen_global_types:
            seen_global_types.add(pokemon_type)
            for idx, trainer in enumerate(SAMPLE_TRAINERS):
                insert_record(
                    session,
                    {
                        "scope_type": "global",
                        "scope_id": "global",
                        "metric": "trainer",
                        "pokemon_id": GLOBAL_POKEMON_ID,
                        "pokemon_type": pokemon_type,
                        "score": random.randint(10, 120) - idx * 5,
                        "entity_id": make_capture_entity_id(
                            f"global_type:{pokemon_type}:{trainer}"
                        ),
                        "entity_name": trainer,
                    },
                    "pokemon_captures",
                )
                inserted += 1

    log.info("Registros insertados en pokemon_captures: %s", inserted)


# ---------------------------------------------------------------------------
# 3. RANKINGS DE ENTRENADORES (trainer_rankings)
# ---------------------------------------------------------------------------

def seed_trainer_rankings(session):
    """Pobla trainer_rankings para scope_type 'region' y 'pueblo' (wins y battles)."""
    inserted = 0
    regions = list(GENERATION_REGIONS.values()) + ["Hisui"]

    scopes = [
        ("region", region) for region in regions
    ] + [
        ("pueblo", town) for town in SAMPLE_TOWNS
    ]

    for scope_type, scope_id in scopes:
        for metric in ("wins", "battles"):
            for idx, trainer in enumerate(SAMPLE_TRAINERS):
                base_score = (
                    random.randint(20, 150)
                    if metric == "battles"
                    else random.randint(10, 100)
                )
                record = {
                    "scope_type": scope_type,
                    "scope_id": scope_id,
                    "metric": metric,
                    "score": base_score + (len(SAMPLE_TRAINERS) - idx) * 3,
                    "trainer_id": uuid5(
                        NAMESPACE_DNS, f"pokedata-nexus:trainer:{trainer}"
                    ),
                    "trainer_name": trainer,
                }
                insert_record(session, record, "trainer_rankings")
                inserted += 1

    log.info("Registros insertados en trainer_rankings: %s", inserted)


# ---------------------------------------------------------------------------
# 4. ACTIVIDAD POR POKEMON (activity_by_pokemon)
# ---------------------------------------------------------------------------

def seed_activity(session, pokemon):
    """Pobla activity_by_pokemon con eventos recientes por Pokémon."""
    inserted = 0
    activity_types = ["battle", "capture", "sighting", "training"]
    base_date = datetime(2025, 1, 1, 12, 0, tzinfo=timezone.utc)

    for number, row in pokemon.items():
        pokemon_uuid = UUID(make_pokemon_id(number))

        for i in range(3):
            activity_date = base_date + timedelta(days=i * 30 + (number % 25))
            act_type = activity_types[(number + i) % len(activity_types)]
            trainer = SAMPLE_TRAINERS[(number + i) % len(SAMPLE_TRAINERS)]

            record = {
                "pokemon_id": pokemon_uuid,
                "activity_date": activity_date,
                "activity_id": uuid5(
                    NAMESPACE_DNS, f"pokedata-nexus:activity:{number}:{i}"
                ),
                "trainer_id": uuid5(
                    NAMESPACE_DNS, f"pokedata-nexus:trainer:{trainer}"
                ),
                "activity_type": act_type,
            }
            insert_record(session, record, "activity_by_pokemon")
            inserted += 1

    log.info("Registros insertados en activity_by_pokemon: %s", inserted)


# ---------------------------------------------------------------------------
# 5. AVISTAMIENTOS CRONOLOGICOS (pokemon_sightings)
# ---------------------------------------------------------------------------

def seed_sightings(session, pokemon):
    """Pobla pokemon_sightings por región, Pokémon, año y mes."""
    inserted = 0
    year = 2025

    for number, row in pokemon.items():
        pokemon_uuid = UUID(make_pokemon_id(number))
        region = get_region(row, number)

        for month in (1, 2):
            day = (number % 27) + 1
            sighting_date = datetime(
                year, month, day, 15, 30, tzinfo=timezone.utc
            )
            town = SAMPLE_TOWNS[(number + month) % len(SAMPLE_TOWNS)]

            record = {
                "region": region,
                "pokemon_id": pokemon_uuid,
                "year": year,
                "month": month,
                "sighting_date": sighting_date,
                "sighting_id": uuid5(
                    NAMESPACE_DNS, f"pokedata-nexus:sighting:{number}:{month}"
                ),
                "location": town,
            }
            insert_record(session, record, "pokemon_sightings")
            inserted += 1

    log.info("Registros insertados en pokemon_sightings: %s", inserted)


# ---------------------------------------------------------------------------
# EJECUTAR SEEDER
# ---------------------------------------------------------------------------

def run_seeder():
    connection = CassandraConnection(
        hosts=[CASSANDRA_HOST],
        port=CASSANDRA_PORT,
        keyspace=CASSANDRA_KEYSPACE,
        replication_factor=CASSANDRA_REPLICATION_FACTOR,
    )

    try:
        log.info("Conectando a Cassandra...")
        connection.connect()

        log.info("Creando Keyspace...")
        create_keyspace(
            connection.session,
            connection.keyspace,
            connection.replication_factor,
        )

        connection.session.set_keyspace(connection.keyspace)

        log.info("Creando tablas...")
        create_schema(connection.session)

        log.info("Leyendo Pokédex Nacional...")
        pokemon = load_pokemon()

        log.info("Insertando apariencias en Cassandra...")
        seed_appearances(connection.session, pokemon)

        log.info("Insertando capturas en Cassandra...")
        seed_captures(connection.session, pokemon)

        log.info("Insertando rankings de entrenadores en Cassandra...")
        seed_trainer_rankings(connection.session)

        log.info("Insertando actividad por Pokémon en Cassandra...")
        seed_activity(connection.session, pokemon)

        log.info("Insertando avistamientos en Cassandra...")
        seed_sightings(connection.session, pokemon)

        log.info("SEEDER COMPLETADO CORRECTAMENTE")

    except Exception:
        log.exception("Error ejecutando el seeder")
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    run_seeder()