"""Seeder para poblar la base de datos Cassandra."""

#!/usr/bin/env python3
"""
Carga los 1025 Pokemon de la Pokedex Nacional desde un CSV público.
"""

import csv
import logging
import urllib.request
import sys
import random
from uuid import UUID, uuid5, NAMESPACE_DNS
from pathlib import Path
from uuid import uuid5, NAMESPACE_DNS
from datetime import datetime, timezone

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


def make_capture_entity_id(tag):
    """Genera un UUID estable para entity_id en pokemon_captures."""
    return uuid5(NAMESPACE_DNS, f"pokedata-nexus:capture:{tag}")


def get_pokemon_type(row):
    """Obtiene el tipo principal del Pokémon desde el CSV si existe."""
    for col in ("type1", "type_1", "primary_type", "type"):
        val = (row.get(col) or "").strip()
        if val:
            return val.capitalize()
    return "Normal"


def seed_captures(session, pokemon):
    """Pobla pokemon_captures para todas las consultas analíticas de model.py."""
    inserted = 0
    seen_global_types = set()

    for number, row in pokemon.items():
        pokemon_name = row["english_name"].strip()
        pokemon_uuid = UUID(make_pokemon_id(number))
        region = get_region(row, number)
        pokemon_type = get_pokemon_type(row)

        # 1. Total por Pokémon (get_pokemon_capture_total)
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

        # 2. Capturas por entrenador en la región (get_captures_by_trainer)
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

        # 3. Capturas por pueblo en la región (get_captures_by_town)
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

        # 4. Capturas globales por tipo (get_captures_by_type)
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


def get_appearance_date(row, number):
    if 899 <= number <= 905:
        return datetime(2022, 1, 28, tzinfo=timezone.utc)
    gen = row["gen"].strip().upper()
    return GENERATION_RELEASE_DATES.get(gen, datetime(1996, 2, 27, tzinfo=timezone.utc))


def get_pose(row):
    color = (row["color"] or "").strip()
    return f"Standard stance" 



PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from server.db.cassandra_db import (
    CassandraConnection,
    create_keyspace,
    create_schema,
    insert_record
)


# ---------------------------------------------------------------------------
# CONFIGURACION
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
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

# Region asociada a la generacion de introduccion.
GENERATION_REGIONS = {
    "I": "Kanto",
    "II": "Johto",
    "III": "Hoenn",
    "IV": "Sinnoh",
    "V": "Unova",
    "VI": "Kalos",
    "VII": "Alola",
    "VIII": "Galar",
    "IX": "Paldea"
}

GENERATION_RELEASE_DATES = {
    "I": datetime(2004, 2, 27, tzinfo=timezone.utc),
    "II": datetime(2005, 11, 21, tzinfo=timezone.utc),
    "III": datetime(2002, 11, 21, tzinfo=timezone.utc),
    "IV": datetime(2006, 9, 28, tzinfo=timezone.utc),
    "V": datetime(2010, 9, 18, tzinfo=timezone.utc),
    "VI": datetime(2013, 10, 12, tzinfo=timezone.utc),
    "VII": datetime(2016, 11, 18, tzinfo=timezone.utc),
    "VIII": datetime(2019, 11, 15, tzinfo=timezone.utc),
    "IX": datetime(2022, 11, 18, tzinfo=timezone.utc),
}

def get_appearance_date(row, number):
    """Devuelve un datetime UTC compatible con la columna timestamp de Cassandra."""
    if 899 <= number <= 905:
        return datetime(2022, 1, 28, tzinfo=timezone.utc)
    gen = row["gen"].strip().upper()
    return GENERATION_RELEASE_DATES.get(gen, datetime(1996, 2, 27, tzinfo=timezone.utc))

def get_pose(row):
    """Devuelve una cadena de texto para la columna pose."""
    color = (row["color"] or "").strip()
    return f"Standard stance" 
# ---------------------------------------------------------------------------
# DESCARGAR DATASET
# ---------------------------------------------------------------------------

def download_dataset():
    """Descarga el CSV si todavía no existe localmente."""

    if CSV_PATH.exists():
        log.info("Utilizando CSV existente: %s", CSV_PATH)
        return

    log.info("Descargando dataset de Pokemon...")

    request = urllib.request.Request(
        CSV_URL,
        headers={"User-Agent": "PokeDataNexus/1.0"}
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        content = response.read()

    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(CSV_PATH, "wb") as file:
        file.write(content)

    log.info("Dataset descargado correctamente.")


# ---------------------------------------------------------------------------
# LEER DATASET
# ---------------------------------------------------------------------------

def load_pokemon():
    """Lee los Pokémon del CSV y verifica sus registros."""

    download_dataset()

    pokemon = {}

    with open(
        CSV_PATH,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "national_number",
            "gen",
            "english_name",
            "color",
            "height_m",
            "weight_kg",
            "percent_male",
            "percent_female"
        }

        missing = required_columns - set(reader.fieldnames or [])

        if missing:
            raise ValueError(
                f"Faltan columnas en el CSV: {missing}"
            )

        for row in reader:

            number = int(row["national_number"])

            # Evitar especies duplicadas.
            if number in pokemon:
                continue

            pokemon[number] = row

    if len(pokemon) < 1000:
        raise ValueError(
            f"El dataset solamente contiene {len(pokemon)} Pokemon. "
            "Se requieren al menos 1000."
        )

    log.info("Pokémon diferentes encontrados: %s", len(pokemon))

    return pokemon


# ---------------------------------------------------------------------------
# UTILIDADES
# ---------------------------------------------------------------------------

def make_pokemon_id(pokedex_number):
    """Genera un UUID estable a partir del número de Pokédex."""

    return str(
        uuid5(
            NAMESPACE_DNS,
            f"pokedata-nexus:pokemon:{pokedex_number}"
        )
    )


def get_region(row, number):
    """Obtiene la región asociada a la generación del Pokémon."""

    generation = row["gen"].strip().upper()

    # Estos Pokemon fueron introducidos en Hisui.
    if 899 <= number <= 905:
        return "Hisui"

    return GENERATION_REGIONS.get(
        generation,
        "Desconocida"
    )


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
# INSERTAR APARIENCIAS
# ---------------------------------------------------------------------------

def seed_appearances(session, pokemon):
    """
    Inserta los 1025 Pokémon en las dos tablas de apariencia.
    """

    inserted = 0

    for number, row in pokemon.items():

        pokemon_name = row["english_name"]
        pokemon_id = make_pokemon_id(number)

        region = get_region(row, number)

        color = row["color"].strip() or "No disponible"
        size = get_size(row)
        gender = get_gender(row)

        # ---------------------------------------------------
        # TABLA 1: pokemon_appearance
        # ---------------------------------------------------

        appearance_record = {
            "pokemon_name": pokemon_name,
            "region": region,
            "pokemon_id": pokemon_id,
            "color": color,
            "size": size,
            "gender": gender
        }

        insert_record(
            session,
            appearance_record,
            "pokemon_appearance"
        )

        # ---------------------------------------------------
        # TABLA 2: pokemon_appearance_by_pokedex
        # ---------------------------------------------------
        appearance_date = get_appearance_date(row, number)
        pose = get_pose(row)
        pokedex_record = {
            "pokedex_number": number,
            "region": region,
            "pokemon_id": pokemon_id,
            "appearance_date": appearance_date,
            "pokemon_name": pokemon_name,
            "color": color,
            "size": size,
            "gender": gender,
            "pose": pose,
        }

        insert_record(
            session,
            pokedex_record,
            "pokemon_appearance_by_pokedex"
        )

        inserted += 1

        if inserted % 100 == 0:
            log.info("%s Pokemon procesados...", inserted)

    log.info("======================================")
    log.info("Pokemon diferentes insertados: %s", inserted)
    log.info("Registros insertados en Cassandra: %s", inserted * 2)
    log.info("======================================")


# ---------------------------------------------------------------------------
# EJECUTAR SEEDER
# ---------------------------------------------------------------------------

def run_seeder():

    connection = CassandraConnection(
        hosts=[CASSANDRA_HOST],
        port=CASSANDRA_PORT,
        keyspace=CASSANDRA_KEYSPACE,
        replication_factor=CASSANDRA_REPLICATION_FACTOR
    )

    try:
        log.info("Conectando a Cassandra...")

        connection.connect()

        log.info("Creando Keyspace...")

        create_keyspace(
            connection.session,
            connection.keyspace,
            connection.replication_factor
        )

        connection.session.set_keyspace(
            connection.keyspace
        )

        log.info("Creando tablas...")

        create_schema(connection.session)

        log.info("Leyendo Pokédex Nacional...")

        pokemon = load_pokemon()

        log.info("Insertando Pokémon en Cassandra...")

        seed_appearances(
            connection.session,
            pokemon
        )

        log.info("SEEDER COMPLETADO CORRECTAMENTE")

    except Exception:
        log.exception("Error ejecutando el seeder")
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    run_seeder()
