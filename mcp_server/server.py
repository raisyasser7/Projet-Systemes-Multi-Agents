"""Serveur MCP exposant des outils métier de soins (sections 6 & 9).

Outils exposés via le Model Context Protocol :
  - recommend_interim_care(symptoms) : recommandation intermédiaire prudente.
  - check_red_flags(symptoms) : détection de signes d'alerte.

Lancement (stdio) : python mcp_server/server.py
Le client (backend/app/tools/mcp_client.py) s'y connecte automatiquement.

⚠️ Outil pédagogique : ne constitue pas un dispositif médical.
"""

import json
from pathlib import Path
from typing import List

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("medical-care-tools")

_DATA = Path(__file__).resolve().parent / "data" / "red_flags.json"


def _load_rules() -> dict:
    try:
        return json.loads(_DATA.read_text(encoding="utf-8"))
    except Exception:
        return {}


@mcp.tool()
def check_red_flags(symptoms: str) -> List[str]:
    """Détecte des signes d'alerte cliniques dans une description de symptômes."""
    rules = _load_rules()
    text = (symptoms or "").lower()
    return [msg for kw, msg in rules.items() if kw in text]


@mcp.tool()
def recommend_interim_care(symptoms: str) -> str:
    """Propose une recommandation intermédiaire prudente et générale."""
    text = (symptoms or "").lower()
    advice = [
        "Repos et hydratation suffisante.",
        "Surveiller l'évolution des symptômes.",
    ]
    if any(k in text for k in ("fièvre", "température")):
        advice.append("En cas de fièvre : surveiller la température, paracétamol si besoin.")
    if any(k in text for k in ("toux", "gorge", "respirat", "rhume")):
        advice.append("Symptômes respiratoires : aération, repos, surveillance de la respiration.")
    if any(k in text for k in ("douleur", "mal")):
        advice.append("Douleur : repos de la zone concernée, éviter les efforts.")

    if check_red_flags(symptoms):
        advice.append(
            "⚠️ Signes d'alerte détectés — consultation rapide ou urgences "
            "recommandée en cas d'aggravation."
        )
    else:
        advice.append("Consulter rapidement un médecin en cas d'aggravation.")
    return " ".join(advice)


if __name__ == "__main__":
    mcp.run()
