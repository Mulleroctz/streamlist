"""PokéLab Análisis · Solemne 3 · Martín Vásquez y Lizandro Delgado."""
import html
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from data_utils import load,clean,filter_data,findings,type_details,STATS

# Ruta del respaldo real para cuando PokéAPI no esté disponible.
BACKUP_CSV = Path(__file__).parent / "pokemon_respaldo_real.csv"

st.set_page_config(page_title="PokéLab | Análisis",page_icon="⚡",layout="wide",initial_sidebar_state="expanded")
st.markdown("""<style>
.stApp{background:radial-gradient(ellipse at 88% 0%,#26355b 0%,transparent 32%),linear-gradient(140deg,#0a1120,#10182a 65%,#111d32);color:#f7fbff}
.block-container{max-width:1500px;padding-top:1.3rem}
[data-testid="stSidebar"]{background:#f8fafc;border-right:1px solid #cbd5e1}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3,[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:#0f172a!important;font-weight:700!important}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{font-weight:500!important}
[data-testid="stSidebar"] .stButton button{background:#1d4ed8;color:#ffffff!important;border:0;font-weight:700}
[data-testid="stMetric"]{background:linear-gradient(135deg,#1d2a46,#17243b);border:1px solid #5576a1;border-radius:18px;padding:17px}
[data-testid="stMetricLabel"] p{color:#dbeaff!important;font-weight:700}
[data-testid="stMetricValue"]{color:#ffffff!important}
main [data-testid="stWidgetLabel"] p,main [data-testid="stWidgetLabel"] label,main [data-testid="stWidgetLabel"]{color:#f7fbff!important;font-weight:650!important}
main [data-testid="stExpander"] summary p{color:#f7fbff!important;font-weight:650!important}
main [data-testid="stSelectbox"] label p,main [data-testid="stMultiSelect"] label p,main [data-testid="stNumberInput"] label p{color:#f7fbff!important}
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
st.markdown('<div class="question"><strong>Propósito del análisis.</strong> Explorar las estadísticas base de los primeros 151 Pokémon para identificar la distribución de sus tipos, analizar el ataque y comparar atributos entre Pokémon seleccionados.</div>',unsafe_allow_html=True)

# Guardamos temporalmente la consulta para no repetir solicitudes.
@st.cache_data(ttl=86400,show_spinner=False)
def get_pokemon(count):
    return load(count)

@st.cache_data(ttl=86400,show_spinner=False)
def get_type_details(type_name):
    return type_details(type_name)

with st.sidebar:
    st.header("🔎 Fuente y muestra")
    st.write("Muestra: primeros **151 Pokémon** de la Pokédex Nacional.")
    st.caption("Fuente de datos: PokéAPI. La actualización consulta nuevamente la API y renueva los datos almacenados en caché.")
    if st.button("🔄 Actualizar datos desde PokéAPI",use_container_width=True):
        get_pokemon.clear()
        get_type_details.clear()
        st.rerun()
    n=151
# Consultamos la API; si falla, abrimos la copia real incluida en el proyecto.
try:
    with st.spinner("Obteniendo datos oficiales de PokéAPI…"):
        raw,failed=get_pokemon(n)
    source="PokéAPI"
except Exception as exc:
    if BACKUP_CSV.exists():
        raw=clean(pd.read_csv(BACKUP_CSV))
        source="CSV de respaldo real de PokéAPI"
        failed=[]
        st.warning("PokéAPI no respondió. Se está utilizando el respaldo real incluido en el proyecto.")
    else:
        st.error(f"PokéAPI no respondió: {exc}")
        st.info("No se encontró un respaldo local. Puedes cargar un CSV real exportado previamente.")
        uploaded=st.file_uploader("CSV real de respaldo",type="csv")
        if uploaded is None:st.stop()
        try:raw=clean(pd.read_csv(uploaded))
        except Exception as exc:st.error(f"CSV inválido: {exc}");st.stop()
        source="CSV de respaldo cargado"
        failed=[]

if raw.empty:st.warning("La fuente no contiene registros útiles.");st.stop()
if failed:st.warning(f"Consulta parcial: {len(failed)} IDs no respondieron. Los gráficos utilizan exclusivamente los {len(raw)} registros recibidos.")

all_types=sorted(set(raw["Tipo principal"]) | (set(raw["Tipo secundario"])-{""}))
max_weight=max(1,int(raw["Peso (kg)"].max())+1)
with st.sidebar:
    st.divider()
    st.subheader("Filtros del análisis")
    selected_type=st.selectbox(
        "Tipo de Pokémon",
        ["Todos los tipos",*all_types],
        help="Restringe el análisis a los Pokémon que poseen el tipo seleccionado."
    )
    selected_types=[] if selected_type=="Todos los tipos" else [selected_type]
    min_attack=st.slider(
        "Ataque base mínimo",
        min_value=0,max_value=200,value=0,step=5,
        help="Permite analizar solo Pokémon con un nivel de ataque base igual o superior al valor indicado."
    )
    only_dual=st.checkbox(
        "Solo Pokémon con dos tipos",
        help="Conserva únicamente los registros con tipo principal y tipo secundario."
    )
    st.caption("Las selecciones actualizan coherentemente la tabla, los indicadores y las visualizaciones.")
    atk=min_attack
    speed=0
    dual=only_dual
    weight=max_weight
    sort="ID"
    descending=False
    cards_per_page=9
    show_art=True
    gen_selection=sorted(raw["Generación"].dropna().astype(int).unique().tolist())
    available_years=sorted(raw["Año debut generación"].dropna().astype(int).unique().tolist())
    debut_range=(available_years[0],available_years[-1])
    main_stat="Ataque"
    top_n=10
    show_average=True

# Aplicamos los filtros antes de calcular indicadores, tabla y gráficos.
df=filter_data(raw,selected_types,"",atk,speed,dual,weight)
df=df[df["Generación"].isin(gen_selection) & df["Año debut generación"].between(*debut_range)]
df=df.sort_values(sort,ascending=not descending,na_position="last")
st.caption(f"Fuente: {source} · Cobertura: IDs 1–{n} · {len(df)} Pokémon incluidos en el análisis actual.")
# Los indicadores resumen el conjunto filtrado.
metrics=st.columns(5)
values=[str(len(df)),f"{df['Ataque'].mean():.1f}" if len(df) else "—",f"{df['Defensa'].mean():.1f}" if len(df) else "—",f"{df['Velocidad'].mean():.1f}" if len(df) else "—",f"{df['Total'].mean():.1f}" if len(df) else "—"]
for col,label,value in zip(metrics,["🎮 Pokémon","⚔️ Ataque medio","🛡️ Defensa media","💨 Velocidad media","⭐ Total medio"],values):col.metric(label,value)
# Separamos exploración, análisis, comparación y datos.
tabs=st.tabs(["🏠 Explorar Pokémon","📊 Análisis y gráficos","⚔️ Comparar Pokémon","🗂️ Datos"])

with tabs[0]:
    st.subheader("Pokédex visual · explora los registros")
    catalog_type="Todos los tipos" if selected_type=="Todos los tipos" else f"Tipo seleccionado: {selected_type}"
    st.caption(f"Catálogo actual: {catalog_type} · {len(df)} Pokémon visibles.")
    if selected_type!="Todos los tipos":
        details=get_type_details(selected_type)
        if details:
            st.subheader(f"Información del tipo {selected_type}")
            a,b,c=st.columns(3)
            a.info("**Sus ataques son fuertes contra:**\n\n"+(", ".join(details["fuerte_contra"]) if details["fuerte_contra"] else "No disponible"))
            b.warning("**Recibe más daño de:**\n\n"+(", ".join(details["debil_contra"]) if details["debil_contra"] else "No disponible"))
            c.success("**Resiste ataques de:**\n\n"+(", ".join(details["resiste"]) if details["resiste"] else "No disponible"))
            st.caption("Información obtenida de las relaciones de tipos de PokéAPI. Un Pokémon con dos tipos puede tener resultados distintos.")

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
    st.subheader("Resultados del análisis")
    if df.empty:
        st.info("No hay registros que cumplan los filtros seleccionados.")
    else:
        st.markdown('<div class="question">Pregunta 1: ¿Qué Pokémon tienen la suma más alta de sus seis estadísticas?</div>',unsafe_allow_html=True)
        ranking=df.nlargest(10,"Total").sort_values("Total")
        fig_rank=px.bar(
            ranking,x="Total",y="Nombre",orientation="h",color="Tipo principal",
            title="Diez Pokémon con mayor suma de estadísticas",
            labels={"Total":"Suma de puntos base","Nombre":"Pokémon"},
            template="plotly_dark"
        )
        st.plotly_chart(fig_rank,use_container_width=True)
        st.caption("El total suma PS (puntos de salud), ataque, defensa, ataque especial, defensa especial y velocidad. Los puntos base son valores definidos en los videojuegos; no representan daño final de combate.")

        st.markdown('<div class="question">Pregunta 2: ¿En qué nivel de ataque se concentran más Pokémon?</div>',unsafe_allow_html=True)
        fig_hist=px.histogram(
            df,x="Ataque",nbins=12,color="Tipo principal",
            title="Distribución del ataque base",template="plotly_dark",
            labels={"Ataque":"Ataque base","count":"Cantidad de Pokémon"}
        )
        st.plotly_chart(fig_hist,use_container_width=True)
        st.caption("Ataque base es el valor inicial de ataque definido para cada Pokémon en los videojuegos.")

        st.markdown('<div class="question">Pregunta 3: ¿Los Pokémon con más ataque también suelen tener más velocidad?</div>',unsafe_allow_html=True)
        fig_scatter=px.scatter(
            df,x="Ataque",y="Velocidad",color="Tipo principal",hover_name="Nombre",
            size="Total",size_max=18,title="Relación entre ataque y velocidad",
            template="plotly_dark",labels={"Ataque":"Ataque base","Velocidad":"Velocidad base"}
        )
        st.plotly_chart(fig_scatter,use_container_width=True)
        st.caption("Cada punto representa un Pokémon. El gráfico permite observar una relación, pero no demuestra que una estadística cause la otra.")

        st.subheader("Resultados destacados")
        for result in findings(df):
            st.write("• "+result)
        st.caption("Los gráficos muestran asociaciones y distribuciones; no demuestran causalidad entre las estadísticas.")

with tabs[2]:
    st.subheader("Comparación entre Pokémon")
    st.write("Seleccione entre dos y cuatro Pokémon del conjunto filtrado para comparar sus seis estadísticas base.")
    st.caption("PS significa puntos de salud. Las demás estadísticas representan ataque, defensa y velocidad, entre otras.")
    available_names=df["Nombre"].tolist()
    default_names=available_names[:2] if len(available_names)>=2 else available_names
    chosen_names=st.multiselect(
        "Pokémon seleccionados para la comparación",
        available_names,
        default=default_names,
        max_selections=4,
        help="Selecciona al menos dos Pokémon para ver sus estadísticas lado a lado."
    )
    winner_stat=st.selectbox(
        "Estadística destacada",
        STATS,
        index=1,
        help="El resultado se calcula solo con los Pokémon que seleccionaste."
    )
    if len(chosen_names)<2:
        st.info("Selecciona al menos dos Pokémon para crear la comparación.")
    else:
        chosen=df[df["Nombre"].isin(chosen_names)]
        melted=chosen.melt(id_vars="Nombre",value_vars=STATS,var_name="Estadística",value_name="Puntos")
        st.plotly_chart(
            px.bar(melted,x="Estadística",y="Puntos",color="Nombre",barmode="group",
                   title="Comparación de estadísticas base",template="plotly_dark",
                   labels={"Puntos":"Puntos base"}),
            use_container_width=True
        )
        best=chosen.nlargest(1,winner_stat).iloc[0]
        st.success(f"Mayor {winner_stat.lower()}: {best['Nombre']} ({best[winner_stat]:.0f} puntos base).")
        st.dataframe(chosen[["Nombre","Tipos",*STATS,"Total"]],hide_index=True,use_container_width=True)

with tabs[3]:
    st.subheader("Datos, calidad y descarga")
    st.write("Aquí puedes revisar los datos que usan los gráficos.")
    st.dataframe(
        df[["Imagen","ID","Nombre","Tipos","Ataque","Defensa","Velocidad","Total"]],
        hide_index=True,
        use_container_width=True,
        column_config={"Imagen": st.column_config.ImageColumn("Imagen oficial",width="medium")}
    )
    st.download_button("⬇️ Respaldo CSV real (todos los datos cargados)",raw.to_csv(index=False).encode("utf-8-sig"),file_name="pokemon_respaldo_real.csv",mime="text/csv")
    st.download_button("⬇️ Exportar selección filtrada",df.to_csv(index=False).encode("utf-8-sig"),file_name="pokemon_filtrado.csv",mime="text/csv")
    with st.expander("Calidad y preparación de los datos"):
        quality=pd.DataFrame({"Columna":raw.columns,"Tipo":[str(raw[c].dtype) for c in raw.columns],"Faltantes":[int(raw[c].isna().sum()) for c in raw.columns]})
        st.dataframe(quality,hide_index=True,use_container_width=True)
        st.metric("Identificadores duplicados",int(raw["ID"].duplicated().sum()))
        st.write("Pandas revisa valores faltantes, elimina identificadores repetidos y convierte las estadísticas a valores numéricos antes del análisis.")
    with st.expander("Diccionario de variables"):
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


st.divider()
st.caption("PokéLab Análisis · Solemne 3 · Martín Vásquez y Lizandro Delgado · Fuente: PokéAPI")
