"""Tablero: Asteroides cercanos a la Tierra (NASA NeoWs).

Herramientas de Visualización · Evaluación: tablero publicado con tu propia API.
Consume la API NeoWs de la NASA con llave (token en .streamlit/secrets.toml,
nunca en el repositorio) y muestra los acercamientos de asteroides a la Tierra
entre el 6 de octubre y el 7 de diciembre de 2026.

Paleta del curso: gris B9C3D1 (contexto), azul 1C4C9A (destacado),
E69F00, 56B4E9, 009E73, 0072B2 (varios colores).
"""

import datetime as _dt
import time

import matplotlib.pyplot as plt
import pandas as pd
import requests
import streamlit as st

GRIS = "#B9C3D1"
AZUL = "#1C4C9A"
ACENTOS = ["#56B4E9", "#1C4C9A", "#E69F00"]
NARANJA = "#E69F00"

FECHA_INICIO = _dt.date(2026, 10, 6)
FECHA_FIN = _dt.date(2026, 12, 7)

st.set_page_config(
    page_title="Asteroides cercanos a la Tierra · NASA NeoWs",
    layout="wide",
)

st.title("Asteroides cercanos a la Tierra")
st.markdown(
    "Tablero con datos reales de la **API NeoWs de la NASA** "
    "(api.nasa.gov): cada registro es un acercamiento de un asteroide a la "
    "Tierra. La API necesita una llave gratuita, que vive en los Secrets de "
    "la plataforma y nunca en el repositorio."
)


def _clase_tamano(diametro_km: float) -> str:
    if diametro_km < 0.05:
        return "Pequeño (<50 m)"
    if diametro_km <= 0.2:
        return "Mediano (50-200 m)"
    return "Grande (>200 m)"


@st.cache_data(ttl=3600)
def cargar_datos(token: str) -> pd.DataFrame:
    """Descarga los acercamientos en bloques de 7 días y los limpia.

    La API NeoWs solo acepta rangos de 7 días por petición, así que se
    consultan 9 bloques para cubrir del 6 de octubre al 7 de diciembre
    de 2026. La consulta va con caché para no agotar el límite de la llave.
    """
    filas = []
    sesion = requests.Session()
    sesion.headers.update({"User-Agent": "tablero-nasa-neows/1.0"})
    dia = FECHA_INICIO
    while dia <= FECHA_FIN:
        fin_bloque = min(dia + _dt.timedelta(days=6), FECHA_FIN)
        resp = None
        for intento in range(3):
            try:
                resp = sesion.get(
                    "https://api.nasa.gov/neo/rest/v1/feed",
                    params={
                        "start_date": str(dia),
                        "end_date": str(fin_bloque),
                        "api_key": token,
                    },
                    timeout=60,
                )
            except requests.RequestException as exc:
                if intento == 2:
                    raise RuntimeError(f"no se pudo conectar con la API ({exc})")
                time.sleep(2)
                continue
            if resp.status_code == 200:
                break
            if resp.status_code in (429, 500, 502, 503) and intento < 2:
                time.sleep(2)
                continue
            raise RuntimeError(
                f"la API respondió con el código {resp.status_code}"
            )
        for neos in resp.json().get("near_earth_objects", {}).values():
            for neo in neos:
                for ca in neo.get("close_approach_data", []):
                    dia_km = neo["estimated_diameter"]["kilometers"]
                    filas.append(
                        {
                            "fecha": ca["close_approach_date"],
                            "nombre": neo["name"],
                            "diametro_km": (
                                dia_km["estimated_diameter_min"]
                                + dia_km["estimated_diameter_max"]
                            )
                            / 2,
                            "velocidad_km_h": float(
                                ca["relative_velocity"]["kilometers_per_hour"]
                            ),
                            "distancia_km": float(ca["miss_distance"]["kilometers"]),
                            "peligroso": (
                                "Sí"
                                if neo["is_potentially_hazardous_asteroid"]
                                else "No"
                            ),
                        }
                    )
        dia = fin_bloque + _dt.timedelta(days=1)
    df = pd.DataFrame(filas)
    df = df.dropna().drop_duplicates(subset=["nombre", "fecha"])
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["clase"] = df["diametro_km"].apply(_clase_tamano)
    return df


# --- Token: vive en Secrets, nunca en el código ni en el repositorio. ---
try:
    TOKEN = st.secrets["mi_token"]
except Exception:
    st.error(
        "Falta el token de la NASA. Configúralo en los Secrets de la app "
        "como mi_token y vuelve a cargar."
    )
    st.stop()

try:
    df = cargar_datos(TOKEN)
except Exception as exc:
    st.error(
        f"La API de la NASA no respondió ({exc}). Revisa tu conexión "
        "o el token y vuelve a intentarlo."
    )
    st.stop()

if df.empty:
    st.warning("La API no devolvió acercamientos para este periodo.")
    st.stop()

# --- Controles en la barra lateral (los dos cambian lo que se muestra). ---
st.sidebar.header("Filtros")
fecha_min = df["fecha"].min().date()
fecha_max = df["fecha"].max().date()
rango = st.sidebar.date_input(
    "Rango de fechas",
    value=(fecha_min, fecha_max),
    min_value=fecha_min,
    max_value=fecha_max,
)
clases = ["Pequeño (<50 m)", "Mediano (50-200 m)", "Grande (>200 m)"]
clases_elegidas = st.sidebar.multiselect(
    "Clase de tamaño", options=clases, default=clases
)
st.sidebar.caption(
    "Fuente: NASA NeoWs (api.nasa.gov), "
    "6 oct – 7 dic 2026. Los datos se actualizan cada hora."
)

if isinstance(rango, (list, tuple)) and len(rango) == 2:
    inicio, fin = rango
else:
    inicio, fin = fecha_min, fecha_max

df_f = df[
    (df["fecha"].dt.date >= inicio)
    & (df["fecha"].dt.date <= fin)
    & (df["clase"].isin(clases_elegidas))
]

if df_f.empty:
    st.warning(
        "No hay acercamientos en el rango y la clase elegidos. "
        "Amplía las fechas o marca más clases de tamaño."
    )
    st.stop()

# --- Indicadores arriba. ---
c1, c2, c3 = st.columns(3)
c1.metric("Acercamientos en el rango", f"{len(df_f):,}")
c2.metric("Velocidad promedio", f"{df_f['velocidad_km_h'].mean():,.0f} km/h")
c3.metric(
    "Potencialmente peligrosos",
    f"{(df_f['peligroso'] == 'Sí').mean() * 100:.1f} %",
)

plt.rcParams.update({"axes.edgecolor": GRIS, "axes.labelcolor": "#222222"})

# --- Gráfica 1 · Distribución. ---
st.subheader("Más de la mitad de los asteroides mide menos de 100 metros")
st.markdown(
    "Pregunta: ¿cómo se reparten los tamaños? ¿Hay casos extremos? "
    "La mayoría es pequeña, pero hay un asteroide de casi 2 km, "
    "mucho mayor que el resto."
)
fig1, ax1 = plt.subplots(figsize=(8, 4.2))
ax1.hist(
    df_f["diametro_km"] * 1000,
    bins=18,
    color=AZUL,
    edgecolor="white",
)
ax1.set_xscale("log")
ax1.set_xlabel("Diámetro (m, escala logarítmica)")
ax1.set_ylabel("Número de acercamientos")
ax1.grid(axis="y", color=GRIS, linewidth=0.5)
ax1.spines[["top", "right"]].set_visible(False)
fig1.tight_layout()
st.pyplot(fig1)

# --- Gráfica 2 · Comparación. ---
st.subheader("Los tres tamaños se reparten casi en partes iguales")
st.markdown(
    "Pregunta: ¿qué grupo tiene más? ¿Cuál se comporta distinto? "
    "Ningún tamaño domina: medianos, pequeños y grandes llegan en "
    "cantidades muy parecidas."
)
orden = ["Pequeño (<50 m)", "Mediano (50-200 m)", "Grande (>200 m)"]
conteo = df_f["clase"].value_counts().reindex(orden).fillna(0)
fig2, ax2 = plt.subplots(figsize=(8, 4.2))
barras = ax2.bar(conteo.index, conteo.values, color=ACENTOS)
for barra in barras:
    ax2.text(
        barra.get_x() + barra.get_width() / 2,
        barra.get_height() + 4,
        f"{int(barra.get_height())}",
        ha="center",
    )
ax2.set_xlabel("Clase de tamaño")
ax2.set_ylabel("Número de acercamientos")
ax2.grid(axis="y", color=GRIS, linewidth=0.5)
ax2.spines[["top", "right"]].set_visible(False)
fig2.tight_layout()
st.pyplot(fig2)

# --- Gráfica 3 · Relación. ---
st.subheader("La velocidad apenas depende de la distancia de paso")
st.markdown(
    "Pregunta: ¿estas dos variables se mueven juntas? "
    "Casi no: los puntos no siguen una línea clara, y los asteroides "
    "potencialmente peligrosos (naranja) no son los que pasan más cerca."
)
fig3, ax3 = plt.subplots(figsize=(8, 4.2))
for etiqueta, color in [("Sí", NARANJA), ("No", GRIS)]:
    sub = df_f[df_f["peligroso"] == etiqueta]
    ax3.scatter(
        sub["velocidad_km_h"],
        sub["distancia_km"] / 1_000_000,
        c=color,
        label=f"Peligroso: {etiqueta}",
        alpha=0.8,
    )
ax3.set_xlabel("Velocidad relativa (km/h)")
ax3.set_ylabel("Distancia mínima (millones de km)")
ax3.legend(title="Potencialmente peligroso")
ax3.grid(color=GRIS, linewidth=0.5)
ax3.spines[["top", "right"]].set_visible(False)
fig3.tight_layout()
st.pyplot(fig3)

# --- Gráfica 4 · Evolución. ---
st.subheader("Llegan entre 1 y 11 asteroides al día, sin tendencia clara")
st.markdown(
    "Pregunta: ¿cómo cambió esto con el tiempo? "
    "El flujo es parejo durante las 9 semanas: no hay una semana con "
    "muchos más acercamientos que las demás."
)
por_dia = df_f.groupby(df_f["fecha"].dt.date).size()
por_dia = por_dia.reindex(
    pd.date_range(inicio, fin, freq="D").date, fill_value=0
)
fig4, ax4 = plt.subplots(figsize=(8, 4.2))
ax4.plot(por_dia.index, por_dia.values, color=AZUL, marker="o", markersize=3)
ax4.set_xlabel("Fecha")
ax4.set_ylabel("Acercamientos por día")
ax4.grid(color=GRIS, linewidth=0.5)
ax4.spines[["top", "right"]].set_visible(False)
fig4.autofmt_xdate()
fig4.tight_layout()
st.pyplot(fig4)

st.caption(
    "Datos: NASA NeoWs (api.nasa.gov). Rango: 6 de octubre al 7 de "
    "diciembre de 2026. Tablero hecho con Streamlit para Herramientas "
    "de Visualización, UPQ."
)
