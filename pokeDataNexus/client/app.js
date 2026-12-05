// Cambio de pestañas
document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
  });
});

// Monitoreo de salud de las 3 bases de datos
async function loadHealth() {
  try {
    const res = await fetch("/health");
    const data = await res.json();
    const dbs = data.databases || {};
    const container = document.getElementById("health-badges");
    container.innerHTML = [
      ["MongoDB", dbs.mongodb],
      ["Dgraph", dbs.dgraph],
      ["Cassandra", dbs.cassandra],
    ]
      .map(
        ([label, ok]) =>
          `<span class="badge ${ok ? "ok" : "err"}">${label}: ${ok ? "OK" : "OFF"}</span>`
      )
      .join("");
  } catch {
    // El servidor aún no responde
  }
}

async function fetchJson(url, outputId, endpointId, visualId = null) {
  const out = document.getElementById(outputId);
  const tag = document.getElementById(endpointId);
  if (tag) tag.textContent = `GET ${url}`;
  out.textContent = "Consultando...";
  if (visualId) document.getElementById(visualId).innerHTML = "";

  try {
    const res = await fetch(url);
    const text = await res.text();
    let parsed;
    try {
      parsed = JSON.parse(text);
      out.textContent = JSON.stringify(parsed, null, 2);
      if (visualId) renderMongoCards(parsed, visualId);
    } catch {
      out.textContent = `HTTP ${res.status}\n${text}`;
    }
  } catch (err) {
    out.textContent = `Error de red: ${err.message}`;
  }
}

function renderMongoCards(data, visualId) {
  const el = document.getElementById(visualId);
  const list = Array.isArray(data) ? data : data?.pokemon || (data?.name && data?.base_stats ? [data] : []);
  if (!list.length || !list[0]?.base_stats) return;

  el.innerHTML = `<div class="stat-grid">${list
    .slice(0, 6)
    .map((p) => {
      const types = (p.types || []).map((t) => `<span class="pill">${t}</span>`).join("");
      const s = p.base_stats || {};
      return `
        <div class="stat-card">
          <h4>#${p.pokedex_number ?? ""} ${p.name}</h4>
          <div>${types}</div>
          <small style="color:#94a3b8;display:block;margin-top:6px;">
            HP ${s.hp} · ATK ${s.attack} · DEF ${s.defense} · SPD ${s.speed}
          </small>
        </div>`;
    })
    .join("")}</div>`;
}

// --- MongoDB ---
function queryMongoPokemonByName() {
  const name = encodeURIComponent(document.getElementById("mongo-pk-name").value.trim());
  fetchJson(`/pokemon?name=${name}`, "mongo-output", "mongo-endpoint", "mongo-visual");
}
function queryMongoPokemonByDex() {
  const dex = encodeURIComponent(document.getElementById("mongo-pk-dex").value.trim());
  fetchJson(`/pokemon?pokedex_number=${dex}`, "mongo-output", "mongo-endpoint", "mongo-visual");
}
function queryMongoPokemonByType() {
  const type = encodeURIComponent(document.getElementById("mongo-pk-type").value.trim());
  fetchJson(`/pokemon/tipo?type=${type}`, "mongo-output", "mongo-endpoint", "mongo-visual");
}
function comparePokemon() {
  const a = encodeURIComponent(document.getElementById("cmp-a").value.trim());
  const b = encodeURIComponent(document.getElementById("cmp-b").value.trim());
  fetchJson(`/pokemon/comparar?pokedex_a=${a}&pokedex_b=${b}`, "mongo-output", "mongo-endpoint", "mongo-visual");
}
function queryTrainerTeam() {
  const name = encodeURIComponent(document.getElementById("mongo-tr-name").value.trim());
  fetchJson(`/entrenadores/equipo?name=${name}`, "mongo-output", "mongo-endpoint", "mongo-visual");
}
function queryTrainersByOrg() {
  const name = encodeURIComponent(document.getElementById("mongo-org-name").value.trim());
  fetchJson(`/entrenadores/organizacion?name=${name}`, "mongo-output", "mongo-endpoint", "mongo-visual");
}

// --- Dgraph ---
function queryDgraphPokemon() {
  const name = encodeURIComponent(document.getElementById("dg-pk-name").value.trim());
  const consulta = encodeURIComponent(document.getElementById("dg-pk-query").value);
  const opcion = encodeURIComponent(document.getElementById("dg-pk-opt").value);
  const qs = consulta === "eficiencia" ? `?consulta=${consulta}&opcion=${opcion}` : `?consulta=${consulta}`;
  fetchJson(`/dgraph/pokemons/${name}${qs}`, "dgraph-output", "dgraph-endpoint");
}
function queryDgraphType() {
  const name = encodeURIComponent(document.getElementById("dg-type-name").value.trim());
  const opcion = encodeURIComponent(document.getElementById("dg-type-opt").value);
  fetchJson(`/dgraph/types/${name}?opcion=${opcion}`, "dgraph-output", "dgraph-endpoint");
}
function queryDgraphTrainer() {
  const name = encodeURIComponent(document.getElementById("dg-tr-name").value.trim());
  const consulta = encodeURIComponent(document.getElementById("dg-tr-query").value);
  fetchJson(`/dgraph/trainers/${name}?consulta=${consulta}`, "dgraph-output", "dgraph-endpoint");
}
function queryDgraphOrg() {
  const name = encodeURIComponent(document.getElementById("dg-org-name").value.trim());
  fetchJson(`/dgraph/organizations/${name}`, "dgraph-output", "dgraph-endpoint");
}

// --- Cassandra ---
function queryCassandra() {
  const path = document.getElementById("cass-path").value.trim() || "/cassandra/analytics";
  fetchJson(path, "cassandra-output", "cassandra-endpoint");
}

loadHealth();