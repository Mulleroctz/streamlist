"""PokéLab Análisis · Solemne 3 · Martín Vásquez y Lizandro Delgado."""
import html
from datetime import date
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from data_utils import load,clean,filter_data,findings,STATS

st.set_page_config(page_title="PokéLab | Análisis",page_icon="⚡",layout="wide",initial_sidebar_state="expanded")
st.markdown("""<style>
.stApp{background:radial-gradient(ellipse at 88% 0%,#26355b 0%,transparent 32%),linear-gradient(140deg,#0a1120,#10182a 65%,#111d32);color:#f7fbff}
.block-container{max-width:1500px;padding-top:1.3rem}
[data-testid="stSidebar"]{background:#101a2e;border-right:1px solid #45658e}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3{color:#f7fbff!important;font-weight:700!important}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,[data-testid="stSidebar"] small{color:#d5e5ff!important}
[data-testid="stMetric"]{background:linear-gradient(135deg,#1d2a46,#17243b);border:1px solid #5576a1;border-radius:18px;padding:17px}
[data-testid="stMetricLabel"] p{color:#dbeaff!important;font-weight:700}
[data-testid="stMetricValue"]{color:#ffffff!important}
[data-testid="stTabs"] button{font-size:1rem;color:#eef6ff!important;font-weight:650}
.hero{padding:28px 34px;border-radius:24px;background:linear-gradient(115deg,#5b3678,#263e81 55%,#106378);border:1px solid #8fa9e1;margin-bottom:18px}
.hero h1{color:#fff;font-size:2.65rem;letter-spacing:-.055em;margin:0}
.hero p{color:#f4f8ff;font-size:1rem;margin:8px 0 0}
.pokemon-card{background:#18243b;border:1px solid #5576a1;border-radius:20px;overflow:hidden;margin-bottom:14px;min-height:330px}
.pokemon-card img{display:block;height:185px;width:100%;object-fit:contain;background:radial-gradient(circle,#32456f 0%,#18243b 68%)}
.question{padding:12px 16px;border-left:4px solid #7bd9e9;background:#1c3552;color:#f7fbff;border-radius:0 12px 12px 0;margin:15px 0}
</style>""",unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>⚡ PokéLab <span style="color:#99f2ff">Análisis</span></h1><p>Una Pokédex interactiva para investigar estadísticas, tipos y diferencias entre Pokémon · Martín Vásquez & Lizandro Delgado</p></div>',unsafe_allow_html=True)
st.caption("Fuente: [PokéAPI](https://pokeapi.co/) · [Documentación oficial](https://pokeapi.co/docs/v2). Los indicadores corresponden a estadísticas base de los videojuegos, no al daño de combate.")
st.info("**Cómo usar este dashboard:** 1. Elige cuántos Pokémon quieres cargar. 2. Usa los filtros de la izquierda para buscar o comparar. 3. Revisa las pestañas para ver gráficos, datos y resultados. Cada filtro actualiza la información automáticamente.")

@st.cache_data(ttl=86400,show_spinner=False)
def get_pokemon(count):
    return load(count)

with st.sidebar:
    st.header("🎮 Configura tu exploración")
    st.caption("Paso 1: elige cuántos Pokémon deseas cargar. Para una presentación rápida, 151 es una buena opción.")
    n=st.selectbox("¿Cuántos Pokémon quieres analizar?",[30,60,100,151,251,386],index=3,help="Se cargarán los primeros Pokémon de la Pokédex. No es una muestra aleatoria.")
    if st.button("🔄 Recargar datos desde PokéAPI",use_container_width=True):
        get_pokemon.clear()
        st.rerun()
try:
    with st.spinner("Obteniendo datos oficiales de PokéAPI…"):
        raw,failed=get_pokemon(n)
    source="PokéAPI"
except Exception as exc:
    st.error(f"PokéAPI no respondió: {exc}")
    st.info("Para trabajar sin internet, carga un CSV real previamente exportado desde esta aplicación. No se inventan registros.")
    uploaded=st.file_uploader("CSV real de respaldo",type="csv")
    if uploaded is None:st.stop()
    try:raw=clean(pd.read_csv(uploaded))
    except Exception as exc:st.error(f"CSV inválido: {exc}");st.stop()
    source="CSV de respaldo"
    failed=[]

if raw.empty:st.warning("La fuente no contiene registros útiles.");st.stop()
if failed:st.warning(f"Consulta parcial: {len(failed)} IDs no respondieron. Los gráficos utilizan exclusivamente los {len(raw)} registros recibidos.")

all_types=sorted(set(raw["Tipo principal"]) | (set(raw["Tipo secundario"])-{""}))
max_weight=max(1,int(raw["Peso (kg)"].max())+1)
with st.sidebar:
    st.divider()
    st.subheader("🔎 Paso 2: elige qué Pokémon ver")
    st.caption("Estos filtros cambian las tarjetas, los gráficos y la tabla automáticamente.")
    selected_types=st.multiselect("Tipo de Pokémon (puedes elegir más de uno)",all_types,help="Por ejemplo: elige Planta para ver solo Pokémon de ese tipo.")
    search=st.text_input("Buscar un Pokémon por nombre",placeholder="Ej.: pikachu")
    atk=st.slider("Ataque mínimo (0 = sin filtro)",0,200,0,5)
    speed=st.slider("Velocidad mínima (0 = sin filtro)",0,200,0,5)
    dual=st.checkbox("Ver solo Pokémon con dos tipos")
    weight=st.number_input("Peso máximo en kg",min_value=1,max_value=max_weight,value=max_weight)
    sort=st.selectbox("Ordenar los Pokémon por",["ID","Total","Ataque","Velocidad","Defensa"],index=0)
    descending=st.toggle("Mostrar de mayor a menor",value=False)
    cards_per_page=st.select_slider("Pokémon que se muestran por página",options=[6,9,12,18],value=9)
    show_art=st.checkbox("Mostrar ilustraciones",value=True)

    with st.expander("Opciones avanzadas: generaciones y fecha"):
        st.caption("Úsalas solo si quieres un análisis más específico.")
        available_generations=sorted(raw["Generación"].dropna().astype(int).unique().tolist())
        gen_selection=st.multiselect("Generaciones que quieres incluir",available_generations,default=available_generations,
            help="La generación indica en qué etapa de los videojuegos apareció el Pokémon.")
        available_years=sorted(raw["Año debut generación"].dropna().astype(int).unique().tolist())
        debut_range=st.select_slider("Años de lanzamiento de las generaciones",options=available_years,
            value=(available_years[0],available_years[-1]),
            help="Estos años corresponden al lanzamiento de cada generación, no a una fecha individual del Pokémon.")
        report_date=st.date_input("Fecha que aparecerá en el informe",value=date.today())

    with st.expander("Personalizar los gráficos"):
        main_stat=st.selectbox("Estadística principal que quieres destacar",STATS,index=1)
        top_n=st.slider("Cantidad de Pokémon en la clasificación",5,25,10)
        show_average=st.checkbox("Mostrar el promedio de esa estadística",value=True)

df=filter_data(raw,selected_types,search,atk,speed,dual,weight)
df=df[df["Generación"].isin(gen_selection) & df["Año debut generación"].between(*debut_range)]
df=df.sort_values(sort,ascending=not descending,na_position="last")
st.caption(f"Datos: {source} · {len(raw)} Pokémon cargados · {len(df)} visibles con tus filtros · Informe: {report_date.strftime('%d/%m/%Y')} · IDs 1–{n}")
metrics=st.columns(5)
values=[str(len(df)),f"{df['Ataque'].mean():.1f}" if len(df) else "—",f"{df['Defensa'].mean():.1f}" if len(df) else "—",f"{df['Velocidad'].mean():.1f}" if len(df) else "—",f"{df['Total'].mean():.1f}" if len(df) else "—"]
for col,label,value in zip(metrics,["🎮 Pokémon","⚔️ Ataque medio","🛡️ Defensa media","💨 Velocidad media","⭐ Total medio"],values):col.metric(label,value)
tabs=st.tabs(["🏠 Ver Pokémon","📊 Ver gráficos","⚔️ Comparar Pokémon","🔬 Relación de estadísticas","🗂️ Datos y descarga","🎓 Practicar defensa"])

with tabs[0]:
    st.subheader("Pokédex visual · explora los registros")
    st.markdown('<div class="question">¿Qué Pokémon quedan cuando combinas varios filtros?</div>',unsafe_allow_html=True)
    if df.empty:st.warning("No hay Pokémon con estos criterios. Modifica los filtros.")
    else:
        total_pages=max(1,(len(df)+cards_per_page-1)//cards_per_page)
        page=st.number_input("Página del catálogo",min_value=1,max_value=total_pages,value=1)
        selection=df.iloc[(page-1)*cards_per_page:page*cards_per_page]
        for offset in range(0,len(selection),3):
            columns=st.columns(3)
            for c,(_,p) in zip(columns,selection.iloc[offset:offset+3].iterrows()):
                image_url=str(p["Imagen"])
                with c:
                    with st.container(border=True):
                        if show_art:
                            if image_url.startswith("https://"):
                                st.image(image_url, use_container_width=True)
                            else:
                                st.caption("Ilustración no disponible")
                        st.markdown(f"**N.º {int(p['ID']):03d} · {p['Nombre']}**")
                        st.caption(f"Tipos: {p['Tipos']}")
                        st.write(f"⚔️ Ataque: **{p['Ataque']:.0f}** · 🛡️ Defensa: **{p['Defensa']:.0f}**")
                        st.write(f"💨 Velocidad: **{p['Velocidad']:.0f}** · ⭐ Total: **{p['Total']:.0f}**")

with tabs[1]:
    st.subheader("Análisis descriptivo · preguntas que responden los gráficos")
    if df.empty:st.info("Selecciona al menos un Pokémon.")
    else:
        st.markdown('<div class="question">Pregunta 1: ¿Qué tipo principal predomina entre los Pokémon filtrados?</div>',unsafe_allow_html=True)
        counts=df["Tipo principal"].value_counts().rename_axis("Tipo").reset_index(name="Cantidad")
        st.plotly_chart(px.bar(counts,x="Tipo",y="Cantidad",color="Tipo",title="Frecuencia por tipo principal",labels={"Cantidad":"Cantidad de Pokémon"},template="plotly_dark"),use_container_width=True)
        st.markdown('<div class="question">Pregunta 2: ¿Cómo se distribuye el ataque en esta muestra?</div>',unsafe_allow_html=True)
        nbins=st.slider("Intervalos del histograma",5,30,12)
        fig=px.histogram(df,x="Ataque",nbins=nbins,title="Distribución de ataque base",template="plotly_dark")
        fig.update_layout(xaxis_title="Ataque (puntos base)",yaxis_title="Número de Pokémon")
        st.plotly_chart(fig,use_container_width=True)
        st.markdown('<div class="question">Pregunta 3: ¿Cómo se reparten los tipos principales?</div>',unsafe_allow_html=True)
        st.plotly_chart(px.pie(counts,names="Tipo",values="Cantidad",hole=.52,title="Proporción de tipos principales",template="plotly_dark"),use_container_width=True)
        st.markdown('<div class="question">Pregunta 4: ¿Cuántos Pokémon pertenecen a cada año de debut generacional?</div>',unsafe_allow_html=True)
        generation_counts=df.groupby(["Generación","Año debut generación"],as_index=False).size().rename(columns={"size":"Pokémon"})
        st.plotly_chart(px.bar(generation_counts,x="Año debut generación",y="Pokémon",color="Generación",
            title="Pokémon por año de debut de su generación",template="plotly_dark"),use_container_width=True)
        st.caption("Estos años son hitos de debut de generaciones en videojuegos, no fechas particulares de cada Pokémon.")
        st.subheader(f"Clasificación: los {top_n} por {main_stat.lower()}")
        ranking=df.nlargest(top_n,main_stat)
        st.plotly_chart(px.bar(ranking,x=main_stat,y="Nombre",orientation="h",color=main_stat,
            title=f"Los {top_n} Pokémon con mayor {main_stat}",template="plotly_dark").update_layout(yaxis={"categoryorder":"total ascending"}),use_container_width=True)
        if show_average:st.metric(f"Promedio de {main_stat}",f"{df[main_stat].mean():.1f} puntos base")
        st.subheader("Hallazgos automáticos basados en tus filtros")
        for result in findings(df):st.write("• "+result)

with tabs[2]:
    st.subheader("Comparación entre 2 y 4 Pokémon")
    choices=st.multiselect("Pokémon para comparar",df["Nombre"].tolist(),default=df["Nombre"].tolist()[:2],max_selections=4)
    winner_stat=st.selectbox("Estadística que define al ganador",STATS)
    if len(choices)<2:st.info("Elige al menos dos Pokémon.")
    else:
        chosen=df[df["Nombre"].isin(choices)]
        melted=chosen.melt(id_vars="Nombre",value_vars=STATS,var_name="Estadística",value_name="Puntos")
        st.plotly_chart(px.bar(melted,x="Estadística",y="Puntos",color="Nombre",barmode="group",title="Comparación de seis estadísticas base",template="plotly_dark"),use_container_width=True)
        best=chosen.nlargest(1,winner_stat).iloc[0]
        st.success(f"Mayor {winner_stat.lower()}: {best['Nombre']} ({best[winner_stat]:.0f} puntos).")
        for column,(_,p) in zip(st.columns(len(chosen)),chosen.iterrows()):
            with column:
                image_url=str(p["Imagen"])
                if show_art:
                    if image_url.startswith("https://"):
                        st.image(image_url, use_container_width=True)
                    else:
                        st.caption("Ilustración no disponible")
                st.write(f"**{p['Nombre']}** · {p['Tipos']}")
        st.dataframe(chosen[["Nombre","Tipos",*STATS,"Total"]],hide_index=True,use_container_width=True)

with tabs[3]:
    st.subheader("Relaciones y variabilidad")
    if df.empty:st.info("Selecciona filtros menos restrictivos.")
    else:
        st.markdown('<div class="question">Pregunta 4: ¿El ataque y la velocidad se relacionan?</div>',unsafe_allow_html=True)
        a,b=st.columns(2)
        with a:x=st.selectbox("Variable horizontal",STATS,index=1)
        with b:y=st.selectbox("Variable vertical",STATS,index=5)
        st.plotly_chart(px.scatter(df,x=x,y=y,color="Tipo principal",hover_name="Nombre",size="Total",size_max=19,title=f"Relación descriptiva: {x} y {y}",template="plotly_dark"),use_container_width=True)
        if len(df)>2 and x!=y:
            corr=df[[x,y]].corr().iloc[0,1]
            if pd.notna(corr):st.metric("Correlación de Pearson",f"{corr:.2f}")
        st.caption("La correlación indica asociación lineal; no demuestra que una estadística provoque la otra.")
        st.markdown('<div class="question">Pregunta 5: ¿Qué tipos presentan más diferencias en el total de estadísticas?</div>',unsafe_allow_html=True)
        st.plotly_chart(px.box(df,x="Tipo principal",y="Total",points="outliers",title="Distribución del total por tipo principal",template="plotly_dark"),use_container_width=True)
        st.markdown('<div class="question">Pregunta 6: ¿Cómo varía el ataque promedio entre tipos?</div>',unsafe_allow_html=True)
        grouped=df.groupby("Tipo principal",as_index=False).agg(Cantidad=("ID","count"),Ataque_promedio=("Ataque","mean"),Velocidad_promedio=("Velocidad","mean")).round(1)
        st.dataframe(grouped.sort_values("Ataque_promedio",ascending=False),hide_index=True,use_container_width=True)
        st.caption("Los grupos pequeños se interpretan con cautela: el promedio puede variar mucho.")

with tabs[4]:
    st.subheader("Control de calidad, tabla y descarga")
    options=["Imagen","ID","Nombre","Tipos","Generación","Año debut generación","Tipo principal","Tipo secundario",*STATS,"Total","Altura (m)","Peso (kg)","Habilidades"]
    visible=st.multiselect("Columnas visibles",options,default=["Imagen","ID","Nombre","Tipos","Ataque","Defensa","Velocidad","Total"])
    if visible:
        st.dataframe(
            df[visible],
            hide_index=True,
            use_container_width=True,
            column_config={"Imagen": st.column_config.ImageColumn("Imagen oficial",width="medium",help="Ilustración oficial obtenida desde PokéAPI")}
        )
    st.download_button("⬇️ Respaldo CSV real (todos los datos cargados)",raw.to_csv(index=False).encode("utf-8-sig"),file_name="pokemon_respaldo_real.csv",mime="text/csv")
    st.download_button("⬇️ Exportar selección filtrada",df.to_csv(index=False).encode("utf-8-sig"),file_name="pokemon_filtrado.csv",mime="text/csv")
    quality=pd.DataFrame({"Columna":raw.columns,"Tipo":[str(raw[c].dtype) for c in raw.columns],"Faltantes":[int(raw[c].isna().sum()) for c in raw.columns]})
    st.dataframe(quality,hide_index=True,use_container_width=True)
    st.metric("Identificadores duplicados",int(raw["ID"].duplicated().sum()))
    with st.expander("¿Qué limpieza se hizo?"):
        st.write("Pandas convierte las estadísticas a números, comprueba valores ausentes, elimina IDs duplicados y calcula el total sumando las seis estadísticas base. Si una estadística está ausente, no se calcula un total engañoso.")

    st.subheader("📚 Diccionario de variables: nombre, tipo y significado")
    dictionary = {
        "ID": ("Entero", "Identificador numérico del Pokémon en PokéAPI", "PokéAPI"),
        "Nombre": ("Texto", "Nombre de la especie Pokémon", "PokéAPI"),
        "Generación": ("Categoría numérica", "Generación a la que pertenece según su ID en la Pokédex Nacional", "Derivado del ID"),
        "Año debut generación": ("Año", "Año de lanzamiento inicial de los videojuegos de esa generación; no es fecha individual del Pokémon", "Tabla histórica de referencia"),
        "Tipo principal": ("Categoría", "Primer tipo registrado para el Pokémon", "PokéAPI"),
        "Tipo secundario": ("Categoría", "Segundo tipo, si existe", "PokéAPI"),
        "Tipos": ("Texto", "Lista de tipos en un solo campo", "Derivado de PokéAPI"),
        "Habilidades": ("Texto", "Habilidades registradas, separadas por coma", "PokéAPI"),
        "PS": ("Número", "Puntos de salud base", "PokéAPI"),
        "Ataque": ("Número", "Estadística de ataque físico base", "PokéAPI"),
        "Defensa": ("Número", "Estadística de defensa física base", "PokéAPI"),
        "Ataque especial": ("Número", "Estadística de ataque especial base", "PokéAPI"),
        "Defensa especial": ("Número", "Estadística de defensa especial base", "PokéAPI"),
        "Velocidad": ("Número", "Estadística de velocidad base", "PokéAPI"),
        "Total": ("Número calculado", "Suma de las seis estadísticas base; requiere que estén todas presentes", "Calculado con pandas"),
        "Altura (m)": ("Decimal", "Altura informada por PokéAPI, convertida de decímetros a metros", "PokéAPI + conversión"),
        "Peso (kg)": ("Decimal", "Peso informado por PokéAPI, convertido de hectogramos a kilogramos", "PokéAPI + conversión"),
        "Imagen": ("URL", "Dirección de la ilustración oficial, si está disponible", "PokéAPI"),
    }
    dictionary_df = pd.DataFrame([
        {"Variable": name, "Tipo conceptual": info[0], "Qué significa": info[1], "Origen": info[2]}
        for name, info in dictionary.items()
    ])
    st.dataframe(dictionary_df, hide_index=True, use_container_width=True)
    selected_variable = st.selectbox("Explorar una variable y sus valores reales", list(dictionary))
    st.info(f"**{selected_variable}** · {dictionary[selected_variable][1]} · Origen: {dictionary[selected_variable][2]}")
    if selected_variable in raw.columns:
        st.write("**Ejemplos obtenidos de los registros cargados:**")
        examples = raw[selected_variable].dropna().astype(str).drop_duplicates().head(12)
        st.write(", ".join(examples.tolist()) if len(examples) else "No hay valores disponibles")
        st.metric("Valores distintos en la muestra", int(raw[selected_variable].nunique(dropna=True)))
        st.metric("Valores faltantes en la muestra", int(raw[selected_variable].isna().sum()))
    st.download_button(
        "⬇️ Descargar diccionario de variables",
        dictionary_df.to_csv(index=False).encode("utf-8-sig"),
        file_name="diccionario_variables_pokemon.csv", mime="text/csv"
    )
    st.caption("Diferencia importante: las variables de la API son datos observados; Total, Generación y el año son valores derivados o enriquecidos.")

with tabs[5]:
    st.subheader("Entrenamiento para la presentación y defensa")
    st.markdown("**Ruta fácil de recordar:** API → DataFrame → limpiar → filtrar → calcular → visualizar.")
    q=st.selectbox("Pregunta que podría hacer la profesora",["¿De dónde vienen los datos?","¿Qué es un DataFrame?","¿Cómo funciona el filtro de tipo?","¿Para qué sirve groupby?","¿Por qué un histograma?","¿Qué muestra la dispersión?","¿Por qué no se inventan datos?"])
    answers={
        "¿De dónde vienen los datos?":"requests.get consulta PokéAPI y transforma la respuesta JSON en un registro de pandas.",
        "¿Qué es un DataFrame?":"Una tabla de pandas: cada fila es un Pokémon y cada columna es una característica.",
        "¿Cómo funciona el filtro de tipo?":"El componente multiselect elige tipos y filter_data conserva filas que coinciden; indicadores y gráficos reciben la tabla filtrada.",
        "¿Para qué sirve groupby?":"Agrupa Pokémon por tipo y permite calcular promedios o cantidades de cada grupo.",
        "¿Por qué un histograma?":"Para ver cuántos Pokémon tienen valores de ataque dentro de intervalos.",
        "¿Qué muestra la dispersión?":"Cada punto es un Pokémon; compara dos estadísticas y ayuda a visualizar asociación.",
        "¿Por qué no se inventan datos?":"Los resultados provienen de PokéAPI; si la consulta falla se pide un CSV real exportado previamente."}
    if st.checkbox("Revelar respuesta"):st.info(answers[q])
    with st.form("practica"):
        answer=st.radio("¿Qué función permite seleccionar varios tipos?",["st.metric","st.multiselect","st.title"],index=None)
        personal=st.text_area("Explica en tus palabras qué ocurre al cambiar un filtro")
        submitted=st.form_submit_button("Comprobar")
    if submitted:
        if answer=="st.multiselect":st.success("Correcto: multiselect permite elegir varias opciones.")
        else:st.error("Correcta: st.multiselect.")
        if personal.strip():st.info("Ahora demuéstralo en vivo cambiando el filtro de ataque mínimo.")
    st.feedback("thumbs")
st.divider()
st.caption("PokéLab Análisis · Solemne 3 · Martín Vásquez y Lizandro Delgado · Fuente: PokéAPI")
