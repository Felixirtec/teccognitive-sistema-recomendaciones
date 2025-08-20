import pandas as pd
from Controllers.clasificacion_preguntas_controller import clasificar_pregunta_V2

csv_path = "questions/preguntas_finales.csv"
def evaluar_modelo_clasificacion():
    df = pd.read_csv(csv_path)

    # Inicialización de contadores de métricas de evaluación
    tp_tema, fp_tema, fn_tema = 0, 0, 0
    tp_subtema, fp_subtema, fn_subtema = 0, 0, 0
    aciertos, errores = 0, 0
    no_clasificados = 0  # Contador de preguntas no clasificadas

    for index, row in df.iterrows():
        text_pregunta = f"Pregunta:\n{row['Pregunta']}\nRespuesta:\n{row['Respuesta']}"
        resultado = clasificar_pregunta_V2(text_pregunta, "t-gabbarrientos@itesm.mx")
        
        # Convertir la respuesta de 'resultado' a JSON
        resultado_json = resultado.get_json()

        # Verificar si la respuesta indica que no se pudo clasificar
        if resultado_json == {"message": "No se pudo clasificar"}:
            print(f"🔺 No se pudo clasificar {index}")
            no_clasificados += 1
            continue  # Saltar al siguiente registro

        # Asegurarse de que 'result' esté presente y sea un diccionario
        if "result" in resultado_json and isinstance(resultado_json["result"], dict):
            print(f"✅ Correcto {index}")
            result_data = resultado_json["result"]
            tema_predicho = result_data.get("tema", "")
            subtema_predicho = result_data.get("subtema", "")
            conf_tema = result_data.get("confidence_tema", 0)
            conf_subtema = result_data.get("confidence_subtema", 0)

            # Comparación con etiquetas reales
            tema_real = row["Tema"]
            subtema_real = row["Subtema"]

            # Evaluación para tema
            if tema_predicho == tema_real:
                tp_tema += 1
            else:
                fp_tema += 1

            # Evaluación para subtema
            if subtema_predicho == subtema_real:
                tp_subtema += 1
            else:
                fp_subtema += 1

            # Contador de aciertos y errores
            if tema_predicho == tema_real and subtema_predicho == subtema_real:
                aciertos += 1
            else:
                errores += 1
        else:
            print(f"⚠️ Advertencia: No se pudo procesar la fila {index}, datos de clasificación incorrectos o vacíos.")
            continue

    # Cálculo de métricas
    precision_tema = tp_tema / (tp_tema + fp_tema) if (tp_tema + fp_tema) > 0 else 0
    recall_tema = tp_tema / (tp_tema + fn_tema) if (tp_tema + fn_tema) > 0 else 0
    f1_tema = (
        2 * (precision_tema * recall_tema) / (precision_tema + recall_tema)
        if (precision_tema + recall_tema) > 0
        else 0
    )

    precision_subtema = (
        tp_subtema / (tp_subtema + fp_subtema) if (tp_subtema + fp_subtema) > 0 else 0
    )
    recall_subtema = (
        tp_subtema / (tp_subtema + fn_subtema) if (tp_subtema + fn_subtema) > 0 else 0
    )
    f1_subtema = (
        2 * (precision_subtema * recall_subtema) / (precision_subtema + recall_subtema)
        if (precision_subtema + recall_subtema) > 0
        else 0
    )

    # Retornar métricas como diccionario
    return {
        "aciertos": aciertos,
        "errores": errores,
        "no_clasificados": no_clasificados,
        "precision_tema": precision_tema,
        "recall_tema": recall_tema,
        "f1_tema": f1_tema,
        "precision_subtema": precision_subtema,
        "recall_subtema": recall_subtema,
        "f1_subtema": f1_subtema,
    }