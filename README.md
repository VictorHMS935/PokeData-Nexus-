# iteso-bdnr-final-project-template

Plantilla (template) para el proyecto final de la materia de **Bases de Datos No Relacionales (BDNR)** en ITESO.

---

## Integrantes del Equipo

| Nombre | Expediente |
| :--- | :--- |
| Daniel Isrrael Contreras Mendoza | 757541 |
| Victor Hugo Magallan Salas  | 759484 |
| Paulina Campillo Baldwin  | 756993 |

---

## Descripción del Proyecto

DataPK es un proyecto que busca ofrecer al gobierno del mundo de Pokemon una forma de guardar, organizar y extraer inofrmacion importante de pokemons, entrendaores, enfrentamientos, capturas, etc.

Utiliza:
1. Cassandra: diseniada con la intencion de guardar registros. Pueden ser registros
   Tanto de aparicion, captura y caracteristicas.

2. Mongo: su proposito es construir y almacenar todo tipo de entidades como los 
   pokemones, entrenadores y organizaciones.

3. Dgprah> su proposita va hacia la extraccion de datos por relaciones. El
   Usuario podra ver que entrenadores se conocen, como los pokemones se 
   contrarestan entre si y como las organizaciones se relacionan con el 
   entrenaor,

---

## Estructura del Repositorio

```text
iteso-bdnr-final-project-template/
├── data/
│   ├── data1.csv
│   ├── data2.csv
│   ├── dataX.csv
│   └── seeders/                        # Se extraen datos de un csv o se generan datos sintéticos.
│       ├── generator.py             
│       ├── cassandra_seeder.py
│       ├── mongo_seeder.py
│       ├── dgraph_seeder.py
│       ├── chroma_seeder.py          
│       └── seed.py                   
│
├── client/
│   └── menu.py                         # UN SOLO CLIENTE (cli, página, app de escritorio, etc.)
│
├── server/
│   ├── app.py                          # Punto de entrada
│   └── db/
│       ├── cassandra_db.py             # Conexión a Cassandra
│       ├── mongo_db.py                 # Conexión a MongoDB
│       ├── dgraph_db.py                # Conexión a Dgraph
│       ├── chroma_db.py                # EXTRA: Conexión a ChromaDB
│       │
│       └── services/                   # Un servicio por cada base de datos.
│           ├── cassandra_service/
│           │   ├── model.py            # Consultas en CQL
│           │   └── resources.py        # Endpoints del servicio de Cassandra
│           ├── mongo_service/
│           │   ├── model.py            # Consultas en MQL
│           │   └── resources.py        # Endpoints del servicio de MongoDB
│           ├── dgraph_service/
│           │   ├── model.py            # Consultas en DQL
│           │   └── resources.py        # Endpoints del servicio de Dgraph
│           ├── chroma_service/         # EXTRA
│           │   ├── model.py         
│           │   └── resources.py      
│           └── extra_service/          # EXTRA: Servicio que utilice bases de datos combinadas.
│               ├── model.py          
│               └── resources.py
│
├── README.md                           # Descripción del proyecto.
└── requirements.txt                    # cassandra-driver, pymongo, pydgraph, ...
```

## Elementos diseniados puramente con IA

1. Seeders
2. Cliente

## Requisitos y Configuración

1. **Crear entorno virtual**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Cargar datos (seeders)**:
   ```bash
   python data/seeders/seed.py
   ```

4. **Iniciar servidor**:
   ```bash
   python server/app.py
   ```

5. **Iniciar cliente**:
   ```bash
   python client/menu.py
   ```
