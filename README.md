# Asteroides cercanos a la Tierra · NASA NeoWs

Tablero en Streamlit para Herramientas de Visualización (UPQ).
Consume la API NeoWs de la NASA con llave y muestra los acercamientos
de asteroides a la Tierra entre el 6 de octubre y el 7 de diciembre
de 2026: 372 registros después de limpiar.

## Qué muestra

- 4 gráficas (distribución, comparación, relación y evolución).
- 2 controles que cambian de verdad lo que se ve: rango de fechas
  y clase de tamaño.
- 3 tarjetas con `st.metric`: acercamientos en el rango, velocidad
  promedio y porcentaje de potencialmente peligrosos.
- La consulta a la API va con `@st.cache_data` y el tablero avisa
  con un mensaje claro si falta el token, si la API falla o si no
  hay datos en el rango elegido.

## El token

El código va al repositorio, el token va a la plataforma. En local,
copia `secrets.toml.ejemplo` como `.streamlit/secrets.toml` y pon tu
llave de la NASA. Ese archivo **no** se sube (está en `.gitignore`).
Al publicar en Streamlit Cloud, pega la misma línea en la sección
Secrets de la app. El código no cambia: `TOKEN = st.secrets["mi_token"]`.

## Correr en local

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Publicar

Repositorio público con `app.py`, `requirements.txt`, `.gitignore`
y `secrets.toml.ejemplo`. En share.streamlit.io, crear la app
señalando el repositorio, la rama y el archivo principal, y pegar
el token en Secrets.
