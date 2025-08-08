import sys
import os
import io
import json
import base64
import pandas as pd
import numpy as np
import unicodedata
from scipy import stats
import matplotlib.pyplot as plt
from scipy.stats import zscore
from sklearn.preprocessing import MinMaxScaler
from statsmodels.tsa.seasonal import seasonal_decompose
import requests
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
sys.unraisablehook = lambda unraisable: None


# === DIRECTORIO Y LOGGER ===
SAVE_PLOTS_DIR = "plots"
os.makedirs(SAVE_PLOTS_DIR, exist_ok=True)
log_file = open('eda_output.txt', 'w', encoding='utf-8')

class Logger:
    def __init__(self, *files):
        self.files = files
    def write(self, msg):
        for f in self.files:
            f.write(msg)
            f.flush()
    def flush(self):
        for f in self.files:
            f.flush()

sys.stdout = Logger(sys.stdout, log_file)
sys.stderr = Logger(sys.stderr, log_file)

# Convierte una figura Matplotlib a Base64 sin pasar por disco
def fig_to_base64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight')
    buf.seek(0)
    data = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return f"data:image/png;base64,{data}"

# Muestra DataFrames en el log con un título
def display_df(title: str, df: pd.DataFrame):
    print(f"\n=== {title} ===\n")
    print(df.to_string(), "\n")

# Normaliza nombres de columna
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

# Histograma múltiple superpuesto retornando Base64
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
    fig, ax = plt.subplots()
    for c in num_cols:
        ax.hist(data[c].dropna(), bins=edges, density=True, alpha=alpha, label=c)
    ax.legend(loc='best', fontsize='small')
    ax.set_title('Superposición de histogramas' + (f' (transform: {transform})' if transform else ''))
    ax.set_xlabel('Valor')
    ax.set_ylabel('Densidad estimada')
    return fig_to_base64(fig)

# === BLOQUE EDA_GENERAL ===
def perform_eda(file_path: str):
    df = pd.read_csv(file_path, encoding='utf-8')
    df.columns = clean_columns(df.columns)
    images_b64 = {}

    # 1. Primer vistazo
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

    # 4. Estadísticas numéricas
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if num_cols:
        display_df("Descriptivas numéricas – count, mean, std, percentiles", df[num_cols].describe().T)

    # 5. Variables categóricas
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

    # 7. Outliers (IQR)
    if num_cols:
        iqr_list = []
        for c in num_cols:
            q1, q3 = df[c].quantile([0.25, 0.75])
            iqr = q3 - q1
            mask = (df[c] < q1 - 1.5*iqr) | (df[c] > q3 + 1.5*iqr)
            iqr_list.append({'Var': c, 'Outliers': int(mask.sum())})
        display_df("Outliers (IQR)", pd.DataFrame(iqr_list).set_index('Var'))

    # 8. Distribución y normalidad Shapiro-Wilk
    dist_list = []
    for c in num_cols:
        data = df[c].dropna()
        if len(data) < 3:
            continue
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

    # 9. Visualizaciones en Base64
    fig1, ax1 = plt.subplots()
    (df.isna().mean()*100).plot.bar(ax=ax1)
    ax1.set_title('% faltantes por columna')
    images_b64['missing_pct'] = fig_to_base64(fig1)

    if num_cols:
        for t in [None, 'log', 'zscore', 'minmax']:
            images_b64[f'hist_{t or "orig"}'] = plot_multi_hist(df, num_cols, transform=t)

    if num_cols:
        fig2, ax2 = plt.subplots()
        df[num_cols].boxplot(ax=ax2)
        ax2.set_title('Boxplot IQR=1.5')
        images_b64['boxplot_iqr'] = fig_to_base64(fig2)
        pos = [c for c in num_cols if (df[c] > 0).all()]
        if pos:
            fig3, ax3 = plt.subplots()
            df[pos].apply(np.log1p).boxplot(ax=ax3)
            ax3.set_title('Boxplot log1p')
            images_b64['boxplot_log1p'] = fig_to_base64(fig3)

    if len(num_cols) > 1:
        fig4, ax4 = plt.subplots()
        corr = df[num_cols].corr()
        ax4.imshow(corr, interpolation='nearest')
        ax4.set_xticks(range(len(num_cols))); ax4.set_yticks(range(len(num_cols)))
        ax4.set_xticklabels(num_cols, rotation=90); ax4.set_yticklabels(num_cols)
        ax4.set_title('Heatmap de correlaciones')
        images_b64['heatmap'] = fig_to_base64(fig4)

    if primary_date:
        ts = df.set_index(primary_date).resample('ME').size()
        fig5, ax5 = plt.subplots()
        ts.plot(ax=ax5)
        ax5.set_title('Serie mensual de registros')
        images_b64['serie_mensual'] = fig_to_base64(fig5)
        n = len(ts); period = 12 if n >= 24 else max(2, n//2)
        if n >= 2*period:
            dec = seasonal_decompose(ts, model='additive', period=period, extrapolate_trend='freq')
            trend, seasonal, resid = dec.trend.dropna(), dec.seasonal, dec.resid.dropna()
            var_resid = np.var(resid)
            var_trend_resid = np.var(trend + resid)
            var_seas_resid = np.var(seasonal + resid)
            strength_trend = round(max(0, 1 - var_resid/var_trend_resid),3)
            strength_seasonal = round(max(0, 1 - var_resid/var_seas_resid),3)
            display_df("Fuerza de tendencia y estacionalidad",
                       pd.DataFrame({'Métrica':['Tendencia','Estacionalidad'],
                                     'Valor':[strength_trend, strength_seasonal]}).set_index('Métrica'))
            fig6, ax6 = plt.subplots()
            ax6.plot(trend, label='Tendencia'); ax6.plot(seasonal, label='Estacionalidad')
            ax6.legend(); ax6.set_title('Componentes de serie')
            images_b64['componentes_temporales'] = fig_to_base64(fig6)

    return images_b64

# === BLOQUE RECOMENDACIONES ===
# Ahora acepta eda_text como argumento, sin leer archivo interno
def generate_recommendations(eda_text):
    # 1) Configuración de la API
    API_KEY = "97f638d139364de48b76b2806d14ae06"
    API_BASE_URL = "https://openai-teccognitive-pprd.openai.azure.com/"
    DEPLOYMENT_NAME = "o3-mini-tec-cognitive"
    API_VERSION = "2024-12-01-preview"
    ENDPOINT = f"{API_BASE_URL}openai/deployments/{DEPLOYMENT_NAME}/chat/completions?api-version={API_VERSION}"
    HEADERS = {"Content-Type":"application/json","api-key":API_KEY}

    # 2) Construir el payload con el eda_text proporcionado
    payload = {
        "messages": [
            {"role":"system","content":(
                "Eres un experto en análisis de datos que sabe comunicar resultados tanto "
                "a audiencias técnicas como a usuarios de negocio. Cada vez que presentes "
                "términos estadísticos (por ejemplo, curtosis, asimetría, IQR, logarítmica), "
                "incluye entre paréntesis una breve definición en lenguaje sencillo. "
                "También sintetiza al inicio un resumen ejecutivo de dos o tres líneas "
                "explicando de qué trata el dataset."
            )},
            {"role":"user","content":(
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
            )}
        ],
        "max_completion_tokens": 4000
    }
    resp = requests.post(ENDPOINT, headers=HEADERS, json=payload, timeout=30)
    return resp.json()["choices"][0]["message"]["content"]

"""
def generate_pdf_report(pdf_path="EDA_Report.pdf"):
    doc=SimpleDocTemplate(pdf_path,pagesize=letter)
    styles=getSampleStyleSheet()
    flow=[]
    with open('eda_output.txt','r',encoding='utf-8') as f:
        for ln in f:
            txt=ln.strip()
            flow.append(Spacer(1,6) if not txt else Paragraph(txt,styles['Normal']))
    for k,b64 in sorted(images_b64.items()):
        img_data=base64.b64decode(b64.split(',')[1])
        buf=io.BytesIO(img_data)
        flow.append(Spacer(1,12));flow.append(Image(buf,width=400,height=300))
    doc.build(flow)
    print(f"PDF creado: {pdf_path}")

"""
def images_to_base64(dir_path=SAVE_PLOTS_DIR):

    b64_dict = {}
    for fname in sorted(os.listdir(dir_path)):
        if fname.lower().endswith('.png'):
            img_path = os.path.join(dir_path, fname)
            with open(img_path, 'rb') as img_f:
                data = img_f.read()
            encoded = base64.b64encode(data).decode('utf-8')
            b64_dict[fname] = f"data:image/png;base64,{encoded}"
    return b64_dict

# === MAIN ===

def main():
    path=sys.argv[1] if len(sys.argv)>1 else "Data\subactividades.csv"
    images=perform_eda(path)
    eda_text=open('eda_output.txt','r',encoding='utf-8').read()
    recommendations=generate_recommendations(eda_text)
    # JSON de salida con 3 partes
    output={
        'eda_text': eda_text,
        'recommendations': recommendations,
        'images': images
    }
    print(json.dumps(output,indent=2,ensure_ascii=False))
    log_file.close()

if __name__ == "__main__":
    main()
