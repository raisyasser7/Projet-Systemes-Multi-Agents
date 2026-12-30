"""Frontend Streamlit (section 11) : 4 écrans.

  Écran 1 : saisie du cas initial patient.
  Écran 2 : questions / réponses patient (Human-in-the-Loop).
  Écran 3 : revue du médecin traitant (Human-in-the-Loop).
  Écran 4 : rapport final.

Communique avec l'API FastAPI. Lancer l'API d'abord :
    uvicorn backend.app.api:app --reload
Puis :
    streamlit run frontend/streamlit_app.py
"""

import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Orientation clinique — Multi-agents", page_icon="🩺")

# --------------------------------------------------------------------------- #
# Helpers API
# --------------------------------------------------------------------------- #
def api_start(patient_case: str, patient_info: dict) -> dict:
    r = requests.post(
        f"{API_URL}/consultation/start",
        json={"patient_case": patient_case, "patient_info": patient_info},
    )
    r.raise_for_status()
    return r.json()


def api_resume(thread_id: str, value: str) -> dict:
    r = requests.post(
        f"{API_URL}/consultation/resume", json={"thread_id": thread_id, "value": value}
    )
    r.raise_for_status()
    return r.json()


# --------------------------------------------------------------------------- #
# État de session
# --------------------------------------------------------------------------- #
if "data" not in st.session_state:
    st.session_state.data = None  # dernière réponse de l'API

st.title("🩺 Orientation clinique préliminaire")
st.caption("Système multi-agents (LangGraph) — exercice académique.")
st.warning("Ce système ne remplace pas une consultation médicale.")

data = st.session_state.data


def reset():
    st.session_state.data = None


# --------------------------------------------------------------------------- #
# Écran 1 — Saisie du cas initial
# --------------------------------------------------------------------------- #
if data is None:
    st.header("Écran 1 — Informations du patient")

    st.subheader("Fiche patient")
    c1, c2 = st.columns(2)
    with c1:
        nom = st.text_input("Nom")
        age = st.number_input("Âge", min_value=0, max_value=120, value=30, step=1)
        poids = st.number_input("Poids (kg)", min_value=0.0, max_value=400.0, value=70.0, step=0.5)
    with c2:
        prenom = st.text_input("Prénom")
        sexe = st.selectbox("Sexe", ["", "Femme", "Homme", "Autre"])
        taille = st.number_input("Taille (cm)", min_value=0.0, max_value=250.0, value=170.0, step=1.0)
    antecedents = st.text_area(
        "Antécédents médicaux / traitements en cours (optionnel)",
        height=70,
        placeholder="Ex : hypertension, asthme, traitement anticoagulant...",
    )

    st.subheader("Motif de consultation")
    case = st.text_area(
        "Décrivez les symptômes",
        height=120,
        placeholder="Ex : Toux sèche depuis 3 jours, fatigue et légère fièvre.",
    )

    if st.button("Démarrer la consultation", type="primary", disabled=not case.strip()):
        patient_info = {
            "nom": nom.strip(),
            "prenom": prenom.strip(),
            "age": int(age) if age else None,
            "sexe": sexe,
            "poids": float(poids) if poids else None,
            "taille": float(taille) if taille else None,
            "antecedents": antecedents.strip(),
        }
        with st.spinner("Le Diagnostic Agent prépare ses questions..."):
            try:
                st.session_state.data = api_start(case.strip(), patient_info)
                st.rerun()
            except Exception as exc:
                st.error(f"Erreur API : {exc}")
    st.stop()

status = data.get("status")
interrupt = data.get("interrupt") or {}
state = data.get("state") or {}

# Bandeau patient (rappel d'identité sur tous les écrans suivants).
_info = state.get("patient_info") or {}
if _info:
    _nom = f"{_info.get('prenom', '')} {_info.get('nom', '')}".strip() or "Patient"
    _details = ", ".join(
        str(v)
        for v in (
            f"{_info.get('age')} ans" if _info.get("age") else None,
            _info.get("sexe") or None,
            f"{_info.get('poids')} kg" if _info.get("poids") else None,
        )
        if v
    )
    st.caption(f"👤 **{_nom}**" + (f" — {_details}" if _details else ""))

# --------------------------------------------------------------------------- #
# Écran 2 — Questions / réponses patient
# --------------------------------------------------------------------------- #
if status == "interrupted" and interrupt.get("type") == "patient_question":
    st.header("Écran 2 — Questions au patient")
    st.progress(interrupt["index"] / interrupt["total"])
    st.subheader(f"Question {interrupt['index']} / {interrupt['total']}")
    st.info(interrupt["question"])
    answer = st.text_input("Réponse du patient", key=f"ans_{interrupt['index']}")
    if st.button("Envoyer la réponse", type="primary", disabled=not answer.strip()):
        with st.spinner("Enregistrement..."):
            st.session_state.data = api_resume(data["thread_id"], answer.strip())
            st.rerun()
    st.stop()

# --------------------------------------------------------------------------- #
# Écran 3 — Revue du médecin traitant
# --------------------------------------------------------------------------- #
if status == "interrupted" and interrupt.get("type") == "physician_review":
    st.header("Écran 3 — Revue du médecin traitant")
    st.subheader("Synthèse clinique préliminaire")
    st.write(interrupt.get("diagnostic_summary", ""))
    st.subheader("Recommandation intermédiaire")
    st.write(interrupt.get("interim_care", ""))
    treatment = st.text_area(
        "Traitement / conduite à tenir proposé(e) par le médecin",
        height=120,
        placeholder="Ex : Repos, hydratation, paracétamol si fièvre, réévaluation à 48h.",
    )
    if st.button("Valider et générer le rapport", type="primary", disabled=not treatment.strip()):
        with st.spinner("Le Report Agent génère le rapport final..."):
            st.session_state.data = api_resume(data["thread_id"], treatment.strip())
            st.rerun()
    st.stop()

# --------------------------------------------------------------------------- #
# Écran 4 — Rapport final
# --------------------------------------------------------------------------- #
if status == "completed" or state.get("final_report"):
    st.header("Écran 4 — Rapport final")
    st.markdown(state.get("final_report", "Rapport indisponible."))

    # Téléchargement du rapport en PDF.
    try:
        pdf_resp = requests.get(
            f"{API_URL}/consultation/{data['thread_id']}/report/pdf", timeout=30
        )
        if pdf_resp.ok:
            st.download_button(
                "⬇️ Télécharger le rapport (PDF)",
                data=pdf_resp.content,
                file_name=f"rapport_{data['thread_id'][:8]}.pdf",
                mime="application/pdf",
                type="primary",
            )
        else:
            st.warning("PDF indisponible (rapport non généré).")
    except Exception as exc:
        st.warning(f"Génération PDF indisponible : {exc}")
    with st.expander("Voir le déroulé (messages des agents)"):
        for m in state.get("messages", []):
            st.markdown(f"**{m['role']}** : {m['content']}")
    st.button("🔄 Nouvelle consultation", on_click=reset)
    st.stop()

# Cas de repli
st.header("État de la consultation")
st.json(data)
st.button("🔄 Recommencer", on_click=reset)
