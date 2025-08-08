#!/usr/bin/env python3
# -*- coding: utf-8 -*-


import sys
import os
import pandas as pd
import numpy as np
import unicodedata
from scipy import stats
import matplotlib.pyplot as plt
from scipy.stats import zscore
from sklearn.preprocessing import MinMaxScaler
from statsmodels.tsa.seasonal import seasonal_decompose
import requests
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet

# === BLOQUE EDA_GENERAL.PY ===

SAVE_PLOTS_DIR = "plots"
os.makedirs(SAVE_PLOTS_DIR, exist_ok=True)
log_file = open('eda_output.txt', 'w', encoding='utf-8')

class Logger:
    def __init__(self, *files):
        self.files = files
    def write(self, msg):
        for f in self.files:
            f.write(msg); f.flush()
    def flush(self):
        for f in self.files:
            f.flush()

sys.stdout = Logger(sys.stdout, log_file)
sys.stderr = Logger(sys.stderr, log_file)

def display_df(title: str, df: pd.DataFrame):
    print(f"\n=== {title} ===\n")
    print(df.to_string(), "\n")

def clean_columns(cols):
    def clean(col):
        nfkd = unicodedata.normalize('NFKD', col)
        ascii_col = ''.join(c for c in nfkd if not unicodedata.combining(c))
        return (ascii_col.strip().lower()
                      .replace(' ', '_')
                      .replace('-', '_')
                      .replace('(', '')
                      .replace(')', ''))
    return [clean(c) for c in cols]

def save_fig(name: str):
    path = os.path.join(SAVE_PLOTS_DIR, f"{name}.png")
    plt.tight_layout()
    plt.savefig(path)
    plt.close()

def plot_multi_hist(df, num_cols, bins=30, alpha=0.5, transform=None):
    data = df[num_cols].dropna()
    if transform == 'log':
        data = np.log1p(data.where(data > 0))
    elif transform == 'zscore':
        data = data.apply(zscore)
    elif transform == 'minmax':
        scaler = MinMaxScaler()
        data = pd.DataFrame(scaler.fit_transform(data), columns=num_cols)

    vmin, vmax = np.nanmin(data.values), np.nanmax(data.values)
    edges = np.linspace(vmin, vmax, bins + 1)

    plt.figure()
    for c in num_cols:
        plt.hist(data[c].dropna(), bins=edges, density=True, alpha=alpha, label=c)
    plt.legend(loc='best', fontsize='small')
    title = 'Superposición de histogramas para comparar distribuciones'
    if transform:
        title += f' (transformación: {transform})'
    plt.title(title)
    plt.xlabel('Valor')
    plt.ylabel('Densidad estimada')
    save_fig(f"hist_superpuesto_{transform or 'orig'}")

def perform_eda(file_path: str):
    df = pd.read_csv(file_path, encoding='utf-8')
    df.columns = clean_columns(df.columns)

    # 1. Overview
    display_df("Primeras 10 filas – vista inicial del dataset", df.head(10))

    # 2. Parseo de fecha
    date_cols = [c for c in df.columns if 'fecha' in c or 'date' in c]
    if date_cols:
        primary_date = date_cols[0]
        for c in date_cols:
            df[c] = pd.to_datetime(df[c], errors='coerce')
        print(f"\n>>> Columnas de fecha: {date_cols}. Índice temporal: '{primary_date}'.\n")
    else:
        primary_date = None
        print("\n>>> No hay columna de fecha; omitiendo análisis temporal.\n")

    # 3. Calidad de datos
    display_df("Tipos y completitud de datos", 
               pd.DataFrame({
                   'Tipo': df.dtypes.astype(str),
                   'Nulos': df.isna().sum(),
                   '% nulos': (df.isna().mean()*100).round(2)
               }))

    # 4. Descriptivas numéricas
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if num_cols:
        display_df("Descriptivas numéricas – count, mean, std, percentiles", df[num_cols].describe().T)

    # 5. Categóricas
    cat_cols = [c for c in df.select_dtypes(include=['object','category']).columns if c not in date_cols]
    if cat_cols:
        cat_summary = []
        for c in cat_cols:
            vc = df[c].value_counts()
            cat_summary.append({
                'Var': c,
                'Únicos': df[c].nunique(),
                'Frecuente': vc.index[0] if not vc.empty else None,
                'Cuenta': vc.iloc[0] if not vc.empty else 0
            })
        display_df("Variables categóricas – diversidad y frecuencia", pd.DataFrame(cat_summary).set_index('Var'))

    # 6. Correlación
    if len(num_cols) > 1:
        display_df("Correlación Pearson entre numéricas", df[num_cols].corr())

    # 7. Outliers IQR
    if num_cols:
        iqr_list = []
        for c in num_cols:
            q1, q3 = df[c].quantile([0.25, 0.75])
            iqr = q3 - q1
            mask = (df[c] < q1 - 1.5*iqr) | (df[c] > q3 + 1.5*iqr)
            iqr_list.append({'Var': c, 'Outliers': int(mask.sum())})
        display_df("Outliers (IQR)", pd.DataFrame(iqr_list).set_index('Var'))

    # 8. Normalidad
    dist_list = []
    for c in num_cols:
        data = df[c].dropna()
        if len(data) < 3: continue
        d = {
            'Min': data.min(), 'Q1': data.quantile(0.25), 'Med': data.median(),
            'Mean': data.mean(), 'Q3': data.quantile(0.75), 'Max': data.max(),
            'Skew': data.skew(), 'Kurt': data.kurtosis(), 'Cnt': len(data)
        }
        if len(data) <= 5000:
            stat, p = stats.shapiro(data.sample(len(data), random_state=0))
            d.update({'SW_stat': stat, 'p_valor': p, 'Normal': p > 0.05})
        dist_list.append({'Var': c, **d})
    if dist_list:
        display_df("Distribución y normalidad Shapiro-Wilk", pd.DataFrame(dist_list).set_index('Var'))

    # 9. Visualizaciones
    pct = df.isna().mean() * 100
    plt.figure(); pct.plot.bar(); plt.title('% faltantes por columna'); save_fig("pct_faltantes")

    if num_cols:
        for t in [None, 'log', 'zscore', 'minmax']:
            plot_multi_hist(df, num_cols, transform=t)

    if num_cols:
        plt.figure(); df[num_cols].boxplot(); plt.title('Boxplot IQR=1.5'); save_fig("boxplot_iqr")
        pos = [c for c in num_cols if (df[c] > 0).all()]
        if pos:
            plt.figure(); df[pos].apply(np.log1p).boxplot(); plt.title('Boxplot log1p'); save_fig("boxplot_log1p")

    if len(num_cols) > 1:
        corr = df[num_cols].corr()
        plt.figure(); plt.imshow(corr, interpolation='nearest'); plt.colorbar(); plt.title('Heatmap de correlaciones'); save_fig("heatmap_correlaciones")

    if primary_date:
        ts = df.set_index(primary_date).resample('ME').size()
        plt.figure(); ts.plot(); plt.title('Serie mensual de registros'); save_fig("serie_mensual")
        n = len(ts); period = 12 if n >= 24 else max(2, n//2)
        if n >= 2*period:
            dec = seasonal_decompose(ts, model='additive', period=period, extrapolate_trend='freq')
            trend, seasonal, resid = dec.trend.dropna(), dec.seasonal, dec.resid.dropna()
            var_resid, var_trend_resid, var_seasonal_resid = np.var(resid), np.var(trend+resid), np.var(seasonal+resid)
            strength_trend = round(max(0, 1 - var_resid/var_trend_resid),3)
            strength_seasonal = round(max(0, 1 - var_resid/var_seasonal_resid),3)
            display_df("Fuerza de tendencia y estacionalidad", pd.DataFrame({
                'Métrica':['Tendencia','Estacionalidad'],
                'Valor':[strength_trend, strength_seasonal]
            }).set_index('Métrica'))
            plt.figure(); plt.plot(trend, label='Tendencia'); plt.plot(seasonal, label='Estacionalidad'); plt.legend(); plt.title('Componentes de serie'); save_fig("componentes_temporales")

# === BLOQUE EDA_RECOM.PY ===

def generate_recommendations():
    # 1) Configuración de la API 
    API_KEY = "97f638d139364de48b76b2806d14ae06"
    API_BASE_URL = "https://openai-teccognitive-pprd.openai.azure.com/"
    DEPLOYMENT_NAME = "o3-mini-tec-cognitive"
    API_VERSION = "2024-12-01-preview"

    ENDPOINT = (
        f"{API_BASE_URL}"
        f"openai/deployments/{DEPLOYMENT_NAME}"
        f"/chat/completions?api-version={API_VERSION}"
    )

    HEADERS = {
        "Content-Type": "application/json",
        "api-key": API_KEY
    }

    # 2) Leer archivo log / EDA
    with open("eda_output.txt", "r", encoding="utf-8") as f:
        eda_text = f.read()

    # 3) Construir el payload
    payload = {
        "messages": [
            {
                "role": "system",
                "content": (
                "Eres un experto en análisis de datos que sabe comunicar resultados tanto "
                "a audiencias técnicas como a usuarios de negocio. Cada vez que presentes "
                "términos estadísticos (por ejemplo, curtosis, asimetría, IQR, logarítmica), "
                "incluye entre paréntesis una breve definición en lenguaje sencillo. "
                "También sintetiza al inicio un resumen ejecutivo de dos o tres líneas "
                "explicando de qué trata el dataset."
                )
            },
            {
                "role": "user",
                "content": (
                    f"{eda_text}\n\n"
                    "Instrucciones:\n"
                "1) **Resumen ejecutivo**: describe en 2–3 líneas qué tipo de proceso o negocio "
                "refleja este archivo (basándote en las primeras 10 filas y en el analisis del EDA).\n"
                "2) **Análisis**: profundiza en los hallazgos clave (por ejemplo: niveles de carga por persona, cuellos de botella temporales, analisis temporales, importancia de las variables o como se relacionana entre ellas, etc), "
                "definiendo términos técnicos  de manera simple Y dando una vision del comportamiento de los datos.\n"
                "3) **Recomendaciones de proceso**: sugiere 3–5 acciones concretas dirigidas a mejorar "
                "el flujo operativo (por ejemplo, redistribuir carga, automatizar validaciones de fecha, "
                "establecer SLAs de recepción de documentos), basadas en los desequilibrios o patrones "
                "detectados.\n"
                "No des recomendaciones de modelado o limpieza de datos avanzadas; enfócate en optimizar "
                "procesos reales según la información del dataset que se te proporciono si consideras que no hay procesos que optimizar  etonces si puedes sugerir algo mas tecnico pero solo si no hay procesos a optimizar."
                )
            }
        ],
        "max_completion_tokens": 4000
    }

    # 4) Hacer la petición
    resp = requests.post(ENDPOINT, headers=HEADERS, json=payload, timeout=30)
    if resp.status_code == 200:
        print("\n=== Interpretaciones y Recomendaciones ===\n")
        print(resp.json()["choices"][0]["message"]["content"])
    else:
        print(f"Error {resp.status_code}: {resp.text}")

def generate_pdf_report(pdf_path="EDA_Report.pdf"):
    doc = SimpleDocTemplate(pdf_path, pagesize=letter)
    styles = getSampleStyleSheet()
    flowables = []

    # 1) Texto del log
    with open("eda_output.txt", "r", encoding="utf-8") as f:
        for line in f:
            text = line.strip()
            if not text:
                flowables.append(Spacer(1, 6))
            else:
                flowables.append(Paragraph(text, styles["Normal"]))

    # 2) Imágenes de plots
    for img_name in sorted(os.listdir(SAVE_PLOTS_DIR)):
        if img_name.lower().endswith(".png"):
            img_path = os.path.join(SAVE_PLOTS_DIR, img_name)
            flowables.append(Spacer(1, 12))
            flowables.append(Image(img_path, width=400, height=300))

    doc.build(flowables)
    print(f"Reporte PDF generado en {pdf_path}")

# === MAIN ===

def main():
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "Google_stock_data.csv"
    perform_eda(csv_path)
    print("EDA finalizado.")
    generate_recommendations()
    generate_pdf_report()  
    log_file.close()

if __name__ == "__main__":
    main()
