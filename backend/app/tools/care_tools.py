"""Logique métier locale pour les soins intermédiaires et les red flags.

Sert de repli (fallback) lorsque le serveur MCP n'est pas disponible, et de
source de vérité unique pour la logique métier. Le serveur MCP réimplémente la
même logique côté serveur (voir mcp_server/server.py).

⚠️ Outil pédagogique : ne constitue pas un dispositif médical.
"""

from typing import List

# Mots-clés déclenchant des "red flags" (signes d'alerte).
RED_FLAG_RULES = {
    "douleur thoracique": "Douleur thoracique : suspicion cardiaque, urgence possible.",
    "essoufflement": "Difficulté respiratoire sévère : surveiller la saturation.",
    "dyspnée": "Dyspnée : détresse respiratoire potentielle.",
    "perte de connaissance": "Syncope / perte de connaissance : avis urgent requis.",
    "confusion": "Confusion / troubles neurologiques : signe d'alerte.",
    "raideur de nuque": "Raideur de nuque + fièvre : suspicion méningée.",
    "saignement": "Saignement abondant : évaluation urgente.",
    "paralysie": "Déficit moteur : suspicion d'AVC, urgence absolue.",
    "fièvre élevée": "Fièvre élevée persistante : surveillance rapprochée.",
    "douleur abdominale intense": "Douleur abdominale intense : abdomen chirurgical possible.",
}


def check_red_flags(symptoms: str) -> List[str]:
    """Retourne la liste des signes d'alerte détectés dans le texte."""
    text = (symptoms or "").lower()
    found = [msg for kw, msg in RED_FLAG_RULES.items() if kw in text]
    return found


def recommend_interim_care(symptoms: str) -> str:
    """Produit une recommandation intermédiaire prudente.

    Reste générale et ne remplace jamais l'avis du médecin (section 4.4).
    """
    text = (symptoms or "").lower()
    advice: List[str] = [
        "Repos et hydratation suffisante.",
        "Surveiller l'évolution des symptômes.",
    ]

    if any(k in text for k in ("fièvre", "température")):
        advice.append("En cas de fièvre : surveiller la température, paracétamol si besoin.")
    if any(k in text for k in ("toux", "gorge", "respirat", "rhume")):
        advice.append("Symptômes respiratoires : aération, repos vocal, surveillance de la respiration.")
    if any(k in text for k in ("douleur", "mal")):
        advice.append("Douleur : repos de la zone concernée, éviter les efforts.")

    red_flags = check_red_flags(symptoms)
    if red_flags:
        advice.append(
            "⚠️ Signes d'alerte détectés — consultation rapide ou urgences recommandée "
            "en cas d'aggravation."
        )
    else:
        advice.append("Consulter rapidement un médecin en cas d'aggravation.")

    return " ".join(advice)
