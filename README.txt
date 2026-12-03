PokéLab Análisis — Solemne 3, Taller de Programación II

Integrantes: Martín Vásquez y Lizandro Delgado.

Propósito
Aplicación web interactiva para explorar estadísticas base de los primeros 151 Pokémon. Permite filtrar datos, revisar indicadores y visualizaciones, y comparar entre dos y cuatro Pokémon.

Modalidad de datos
API REST. Los datos se obtienen desde PokéAPI mediante requests.get() y se organizan en un DataFrame de pandas.

Fuente
PokéAPI: https://pokeapi.co/api/v2/pokemon/
Documentación: https://pokeapi.co/docs/v2

Aplicación publicada
https://streamlistejemplo.streamlit.app/

Ejecución local
1. Instalar Python 3.10 o superior.
2. Ejecutar: pip install -r requirements.txt
3. Ejecutar: streamlit run app.py

Archivos principales
- app.py: interfaz Streamlit, filtros, indicadores, gráficos y comparador.
- data_utils.py: consultas REST, transformación y limpieza de datos.
- requirements.txt: dependencias de ejecución.

Limitaciones
La aplicación analiza los primeros 151 identificadores de la Pokédex Nacional. Los datos corresponden a estadísticas base de videojuegos y no representan daño real de combate. La disponibilidad depende de PokéAPI.