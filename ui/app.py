"""Interface Streamlit : envoie un avis à l'API et affiche le sentiment."""
import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")
AVIS_PAR_DEFAUT = "Excellent produit, je le recommande vivement"

st.set_page_config(page_title="Analyse de sentiment")
st.title("Analyse de sentiment des avis")
st.caption(f"API : {API_URL}")

texte = st.text_area("Avis client", AVIS_PAR_DEFAUT, height=120)

if st.button("Analyser"):
    try:
        r = requests.post(f"{API_URL}/predict", json={"text": texte}, timeout=10)
    except requests.RequestException:
        st.error(f"API injoignable à l'adresse {API_URL}")
    else:
        if r.status_code == 200:
            d = r.json()
            st.success(f"{d['label']} (confiance {d['confidence']:.0%})")
        else:
            st.warning(f"Requête refusée par l'API (code {r.status_code})")
