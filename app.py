import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st

# Configuración de la página
st.set_page_config(page_title="Reportes de Calidad - Materia Seca", layout="wide")
st.title("📊 Panel de Control: Evolución de Materia Seca")

# ==========================================
# FUNCIONES CACHEADAS (Optimización)
# ==========================================
@st.cache_data
def cargar_datos(archivo, hoja):
    df_temp = pd.read_excel(archivo, sheet_name=hoja)
    df_temp['Variedad'] = hoja
    
    columnas_requeridas = ['Fecha Evaluación', 'Materia Seca (%)', 'Lote', 'Fundo']
    
    if all(col in df_temp.columns for col in columnas_requeridas):
        # Mantenemos la fecha como datetime real para poder extraer semana, mes, año
        df_temp['Fecha Evaluación'] = pd.to_datetime(df_temp['Fecha Evaluación'], errors='coerce')
        df_temp['Materia Seca (%)'] = pd.to_numeric(df_temp['Materia Seca (%)'], errors='coerce')

        if df_temp['Materia Seca (%)'].mean() <= 2.0:
            df_temp['Materia Seca (%)'] = df_temp['Materia Seca (%)'] * 100
            
        return df_temp.dropna(subset=['Fundo', 'Lote', 'Materia Seca (%)', 'Fecha Evaluación']).copy()
    else:
        return None

def procesar_y_graficar(ax, df_filtrado, titulo_sub, x_col):
    df_filtrado = df_filtrado.sort_values(x_col)
    categorias_unicas = df_filtrado[x_col].unique()

    umbral_inferior = None
    umbral_superior = None

    if 'Variedad' in df_filtrado.columns:
        variedades_presentes = [str(v).lower() for v in df_filtrado['Variedad'].unique()]
        if any('hass' in v for v in variedades_presentes):
            umbral_inferior, umbral_superior = 22, 25
        elif any('zutano' in v for v in variedades_presentes):
            umbral_inferior, umbral_superior = 18, 21

    sns.boxplot(
        data=df_filtrado, x=x_col, y='Materia Seca (%)',
        order=categorias_unicas, color='#D3D3D3',
        boxprops=dict(alpha=0.4), linewidth=1.2, width=0.4,
        fliersize=0, ax=ax, zorder=1
    )

    sns.swarmplot(
        data=df_filtrado, x=x_col, y='Materia Seca (%)',
        order=categorias_unicas, color='#00509E',
        size=5, alpha=0.85, zorder=2, ax=ax
    )

    nuevas_etiquetas_x = []

    for i, cat in enumerate(categorias_unicas):
        datos = df_filtrado[df_filtrado[x_col] == cat]['Materia Seca (%)'].dropna()
        n_count = len(datos)
        nuevas_etiquetas_x.append(f"{cat}\n(n={n_count})")

        if len(datos) == 0: continue

        q1, q3 = datos.quantile(0.25), datos.quantile(0.75)
        iqr = q3 - q1
        med = datos.median()
        lim_inf = datos[datos >= (q1 - 1.5 * iqr)].min()
        lim_sup = datos[datos <= (q3 + 1.5 * iqr)].max()

        if not pd.isna(lim_sup):
            ax.annotate(f'{lim_sup:.1f}%', xy=(i, lim_sup), xytext=(i, lim_sup), textcoords='data',
                        ha='right', va='center', fontsize=8, fontweight='bold', color='#4F4F4F',
                        bbox=dict(boxstyle="round,pad=0.15", fc='#F8F9FA', ec="#ccc", lw=0.5, alpha=0.9))
        if not pd.isna(lim_inf) and lim_inf != lim_sup:
            ax.annotate(f'{lim_inf:.1f}%', xy=(i, lim_inf), xytext=(i, lim_inf), textcoords='data',
                        ha='right', va='center', fontsize=8, fontweight='bold', color='#4F4F4F',
                        bbox=dict(boxstyle="round,pad=0.15", fc='#F8F9FA', ec="#ccc", lw=0.5, alpha=0.9))
        if not pd.isna(med):
            ax.annotate(f'{med:.1f}%', xy=(i, med), xytext=(i + 0.1, med), textcoords='data',
                        ha='left', va='center', fontsize=8, fontweight='bold', color='#1A365D',
                        bbox=dict(boxstyle="round,pad=0.2", fc='white', ec="#ccc", lw=0.5, alpha=0.9))

    if umbral_inferior is not None and umbral_superior is not None:
        ax.axhline(y=umbral_inferior, color='#B22222', linestyle='--', linewidth=2, alpha=0.8, zorder=0)
        ax.annotate(f'MS {umbral_inferior}%', xy=(0.02, umbral_inferior), xycoords=('axes fraction', 'data'),
                    va='bottom', ha='left', color='#B22222', fontsize=10, fontweight='bold', alpha=0.9)
        
        ax.axhline(y=umbral_superior, color='#B22222', linestyle='--', linewidth=2, alpha=0.8, zorder=0)
        ax.annotate(f'MS {umbral_superior}%', xy=(0.02, umbral_superior), xycoords=('axes fraction', 'data'),
                    va='bottom', ha='left', color='#B22222', fontsize=10, fontweight='bold', alpha=0.9)

        y_min_actual, y_max_actual = ax.get_ylim()
        lim_bottom = y_min_actual if y_min_actual < (umbral_inferior - 2) else (umbral_inferior - 3)
        lim_top = y_max_actual if y_max_actual > (umbral_superior + 2) else (umbral_superior + 3)

        ax.axhspan(lim_bottom, umbral_inferior, color='#FFC0CB', alpha=0.15, zorder=0)
        ax.axhspan(umbral_inferior, umbral_superior, color='#FFFACD', alpha=0.25, zorder=0)
        ax.axhspan(umbral_superior, lim_top, color='#90EE90', alpha=0.15, zorder=0)

        if y_min_actual > lim_bottom: ax.set_ylim(bottom=lim_bottom)
        if y_max_actual < lim_top: ax.set_ylim(top=lim_top)

    ax.set_title(titulo_sub, fontsize=15, fontweight='bold', pad=20, color='#2C3E50')
    ax.set_xlabel('Agrupación y Volumen de Muestras (n)', fontsize=11, fontweight='bold', labelpad=10)
    ax.set_ylabel('Materia Seca (%)', fontsize=11, fontweight='bold', labelpad=10)
    ax.set_xticks(range(len(nuevas_etiquetas_x)))
    ax.set_xticklabels(nuevas_etiquetas_x)

    # Ahora verificamos si es Periodo para rotar las etiquetas
    if x_col == 'Periodo':
        ax.set_xticklabels(ax.get_xticklabels(), rotation=45, ha='right')

    ax.yaxis.grid(True, linestyle='-', alpha=0.3, color='gray')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)

# ==========================================
# INTERFAZ DE USUARIO (Sidebar)
# ==========================================
st.sidebar.header("1. Carga de Datos")
uploaded_file = st.sidebar.file_uploader("Sube tu archivo Excel", type=["xlsx", "xls"])

if uploaded_file is not None:
    xls = pd.ExcelFile(uploaded_file)
    hojas = xls.sheet_names
    
    hoja_seleccionada = st.sidebar.selectbox("Selecciona la Hoja (Variedad):", hojas)
    df = cargar_datos(uploaded_file, hoja_seleccionada)
    
    if df is not None:
        st.sidebar.success(f"Datos listos: {len(df)} registros")
        
        st.sidebar.header("2. Filtros de Reporte")
        
        # Filtro 1: Selección de Fundos
        fundos_disponibles = sorted(df['Fundo'].unique().tolist())
        fundos_seleccionados = st.sidebar.multiselect("Selecciona los Fundos:", fundos_disponibles)
        
        if fundos_seleccionados:
            df_filtrado_fundo = df[df['Fundo'].isin(fundos_seleccionados)]
        else:
            df_filtrado_fundo = df.copy()
            
        # Filtro 2: Selección de Lotes
        lotes_disponibles = sorted(df_filtrado_fundo['Lote'].unique().tolist())
        lotes_seleccionados = st.sidebar.multiselect("Selecciona los Lotes (Opcional):", lotes_disponibles, default=lotes_disponibles)
        
        st.sidebar.header("3. Configuración del Gráfico")
        
        # NUEVO: Nivel de Agrupación (Fundo general vs Detalle Lote)
        nivel_agrupacion = st.sidebar.radio(
            "Nivel de Análisis:",
            ["Resumen General por Fundo", "Detalle Específico por Lote"]
        )
        
        # NUEVO: Agrupación Temporal
        temporalidad = st.sidebar.selectbox(
            "Agrupación Temporal (Para evolución):",
            ["Día", "Semana", "Mes", "Año"]
        )
        
        tipo_reporte = st.sidebar.radio(
            "Tipo de Reporte:",
            ['Reporte General (Evolución temporal)', 'Desglose por Calibres (Última Evaluación)']
        )
        
        generar = st.sidebar.button("Generar Reportes", type="primary")
        
        # ==========================================
        # RENDERIZADO DE GRÁFICOS
        # ==========================================
        if generar:
            if not fundos_seleccionados:
                st.warning("⚠️ Selecciona al menos un Fundo de la lista lateral.")
            elif not lotes_seleccionados:
                st.warning("⚠️ Selecciona al menos un Lote de la lista lateral.")
            else:
                sns.set_theme(style="white", rc={"axes.edgecolor": ".8", "axes.linewidth": 1})
                
                # 1. Filtramos la data maestra según selección
                df_reporte = df_filtrado_fundo[df_filtrado_fundo['Lote'].isin(lotes_seleccionados)].copy()
                
                # 2. Creamos la columna 'Periodo' según la temporalidad elegida
                if temporalidad == "Día":
                    df_reporte['Periodo'] = df_reporte['Fecha Evaluación'].dt.strftime('%Y-%m-%d')
                elif temporalidad == "Semana":
                    # Formato: Año-Semana (Ej: 2024-W01)
                    df_reporte['Periodo'] = df_reporte['Fecha Evaluación'].dt.strftime('%Y-S%V')
                elif temporalidad == "Mes":
                    df_reporte['Periodo'] = df_reporte['Fecha Evaluación'].dt.strftime('%Y-%m')
                elif temporalidad == "Año":
                    df_reporte['Periodo'] = df_reporte['Fecha Evaluación'].dt.strftime('%Y')

                # 3. Lógica de renderizado según Nivel de Agrupación
                if nivel_agrupacion == "Resumen General por Fundo":
                    # Agrupamos solo por Fundo
                    for fundo in fundos_seleccionados:
                        df_grupo = df_reporte[df_reporte['Fundo'] == fundo].copy()
                        if df_grupo.empty: continue
                        
                        if 'General' in tipo_reporte:
                            fig, ax = plt.subplots(figsize=(13, 8))
                            titulo = f'EVOLUCIÓN DE MS POR {temporalidad.upper()}\nRESUMEN FUNDO: {fundo} ({hoja_seleccionada})'
                            procesar_y_graficar(ax, df_grupo, titulo, x_col='Periodo')
                            plt.tight_layout()
                            st.pyplot(fig)
                        else:
                            # Buscar la fecha real máxima en el grupo filtrado
                            ultima_fecha = df_grupo['Fecha Evaluación'].max()
                            df_ultima = df_grupo[df_grupo['Fecha Evaluación'] == ultima_fecha].copy()
                            
                            if df_ultima.empty or 'Calibre' not in df_ultima.columns:
                                st.warning(f"No hay datos de calibre para el Fundo {fundo} en la fecha {ultima_fecha.strftime('%Y-%m-%d')}.")
                                continue
                                
                            fig, ax = plt.subplots(figsize=(13, 8))
                            titulo = f'EVALUACIÓN DE CALIDAD POR CALIBRES (Fecha: {ultima_fecha.strftime("%Y-%m-%d")})\nRESUMEN FUNDO: {fundo} ({hoja_seleccionada})'
                            procesar_y_graficar(ax, df_ultima, titulo, x_col='Calibre')
                            plt.tight_layout()
                            st.pyplot(fig)
                            
                else: # Detalle Específico por Lote
                    grupos = df_reporte.groupby(['Fundo', 'Lote'])
                    for (fundo, lote), df_grupo in grupos:
                        if df_grupo.empty: continue
                        
                        if 'General' in tipo_reporte:
                            fig, ax = plt.subplots(figsize=(13, 8))
                            titulo = f'EVOLUCIÓN DE MS POR {temporalidad.upper()}\nFUNDO: {fundo} | LOTE: {lote} ({hoja_seleccionada})'
                            procesar_y_graficar(ax, df_grupo, titulo, x_col='Periodo')
                            plt.tight_layout()
                            st.pyplot(fig)
                        else:
                            ultima_fecha = df_grupo['Fecha Evaluación'].max()
                            df_ultima = df_grupo[df_grupo['Fecha Evaluación'] == ultima_fecha].copy()
                            
                            if df_ultima.empty or 'Calibre' not in df_ultima.columns:
                                st.warning(f"No hay datos de calibre para el Fundo {fundo} - Lote {lote} en la fecha {ultima_fecha.strftime('%Y-%m-%d')}.")
                                continue
                                
                            fig, ax = plt.subplots(figsize=(13, 8))
                            titulo = f'EVALUACIÓN DE CALIDAD POR CALIBRES (Fecha: {ultima_fecha.strftime("%Y-%m-%d")})\nFUNDO: {fundo} | LOTE: {lote} ({hoja_seleccionada})'
                            procesar_y_graficar(ax, df_ultima, titulo, x_col='Calibre')
                            plt.tight_layout()
                            st.pyplot(fig)
    else:
        st.error("❌ ERROR: Faltan las columnas requeridas ('Fundo', 'Lote', 'Fecha Evaluación', 'Materia Seca (%)').")
else:
    st.info("Por favor, sube un archivo Excel en el panel izquierdo para comenzar.")
