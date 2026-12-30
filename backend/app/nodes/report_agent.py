"""Report Agent : génère le rapport final structuré (section 4.1).

Combine l'ensemble de l'état (cas, synthèse, reco intermédiaire, décision du
médecin) en un rapport clair. Vérifie les signes d'alerte via l'outil MCP
`check_red_flags` et inclut systématiquement la mention éthique obligatoire.
"""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from ..config import DISCLAIMER, get_llm
from ..state import MedicalState
from ..tools import mcp_client
from ..utils import format_patient_info

_REPORT_SYSTEM = (
    "Tu es un agent de rédaction de rapport d'orientation clinique (PAS un "
    "médecin). Rédige un RAPPORT FINAL STRUCTURÉ en français à partir des "
    "informations fournies, avec les sections suivantes :\n"
    "1. Identité du patient\n"
    "2. Motif de consultation\n"
    "3. Informations recueillies (questions/réponses)\n"
    "4. Synthèse clinique préliminaire\n"
    "5. Recommandation intermédiaire\n"
    "6. Conduite à tenir proposée par le médecin traitant\n"
    "7. Signes d'alerte éventuels\n"
    "Reste prudent, ne pose aucun diagnostic définitif."
)


def report_agent(state: MedicalState) -> dict:
    """Produit le rapport final structuré."""
    red_flags = mcp_client.check_red_flags(
        f"{state.get('patient_case', '')} {state.get('diagnostic_summary', '')}"
    )
    red_flags_txt = "\n".join(f"- {f}" for f in red_flags) or "- Aucun signe d'alerte majeur détecté."

    context = (
        f"Identité du patient : {format_patient_info(state.get('patient_info', {}))}\n\n"
        f"Cas patient : {state.get('patient_case', '')}\n\n"
        f"Synthèse clinique préliminaire : {state.get('diagnostic_summary', '')}\n\n"
        f"Recommandation intermédiaire : {state.get('interim_care', '')}\n\n"
        f"Conduite à tenir (médecin traitant) : {state.get('physician_treatment', '')}\n\n"
        f"Signes d'alerte détectés :\n{red_flags_txt}"
    )

    body = (
        get_llm()
        .invoke([SystemMessage(content=_REPORT_SYSTEM), HumanMessage(content=context)])
        .content
    )

    final_report = f"{body}\n\n---\n⚠️ {DISCLAIMER}"

    return {
        "final_report": final_report,
        "messages": [AIMessage(content="Report Agent : rapport final généré.")],
    }
