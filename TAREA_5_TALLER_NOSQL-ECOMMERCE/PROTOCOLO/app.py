import os
import joblib
import pandas as pd
import streamlit as st

# El modelo vive en ../DATOS; si no existe esa carpeta, se busca junto a app.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "..", "DATOS")
if not os.path.isdir(DATA_DIR):
    DATA_DIR = BASE_DIR

st.set_page_config(page_title="Estado de órdenes", page_icon="📦")


@st.cache_resource
def cargar_artefacto():
    return joblib.load(os.path.join(DATA_DIR, "modelo_taller.joblib"))


art = cargar_artefacto()
pipe = art["pipeline"]
le = art["label_encoder"]
stats = art["numeric_stats"]
categorias = art["categories"]

st.title("📦 Predicción del estado de una orden")
st.caption(f"Modelo: {art['model_name']} · Accuracy en prueba: {art['metrics']['accuracy']:.2%} "
           f"· F1 ponderado: {art['metrics']['f1_weighted']:.2%}")
st.write("Completa los datos de la orden y pulsa **Predecir**. "
         "Los rangos numéricos corresponden a lo observado en los datos de entrenamiento.")

valores = {}
with st.form("formulario"):
    izq, der = st.columns(2)
    for i, col in enumerate(art["feature_columns"]):
        destino = izq if i % 2 == 0 else der
        with destino:
            if col in art["categorical_features"]:
                valores[col] = st.selectbox(col, categorias.get(col) or ["Desconocido"])
            else:
                s = stats[col]
                if s["is_binary"]:
                    valores[col] = st.selectbox(col, [0, 1], index=int(s["median"] >= 0.5))
                elif s["is_int"]:
                    lo, hi = int(s["min"]), max(int(s["max"]), int(s["min"]) + 1)
                    valores[col] = st.number_input(col, min_value=lo, max_value=hi,
                                                   value=min(max(int(s["median"]), lo), hi), step=1)
                else:
                    lo, hi = float(s["min"]), max(float(s["max"]), float(s["min"]) + 1.0)
                    valores[col] = st.number_input(col, min_value=lo, max_value=hi,
                                                   value=min(max(float(s["median"]), lo), hi))
    enviar = st.form_submit_button("Predecir")

if enviar:
    try:
        entrada = pd.DataFrame([valores])
        proba = pipe.predict_proba(entrada)[0]
        clases = le.inverse_transform(pipe.classes_)
        mejor = proba.argmax()
        st.success(f"Estado predicho: **{clases[mejor]}** (confianza {proba[mejor]:.1%})")
        st.subheader("Probabilidad por estado")
        st.bar_chart(pd.DataFrame({"probabilidad": proba}, index=clases))
    except Exception as e:
        st.error(f"Error al predecir: {e}")
