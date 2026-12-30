"""État partagé du graphe multi-agents (LangGraph).

Cet état circule entre tous les noeuds du graphe. Chaque agent lit et/ou
enrichit cet état. Voir section 8 du cahier des charges.
"""

from typing import Annotated, List, Literal

from typing_extensions import TypedDict

from langgraph.graph.message import add_messages


class MedicalState(TypedDict, total=False):
    """Structure de l'état clinique partagé.

    Champs
    ------
    messages : historique conversationnel (questions/réponses, notes des agents).
    patient_info : identité et données du patient (nom, prénom, âge, sexe, poids...).
    patient_case : description initiale du cas saisie par l'utilisateur.
    questions : les 5 questions générées par le Diagnostic Agent.
    question_count : nombre de questions déjà posées au patient (0 → 5).
    interim_care : recommandation intermédiaire prudente (repos, hydratation...).
    diagnostic_summary : synthèse clinique préliminaire.
    physician_treatment : conduite à tenir proposée par le médecin traitant (HITL).
    final_report : rapport final structuré produit par le Report Agent.
    next : prochaine étape décidée par le Supervisor.
    """

    messages: Annotated[list, add_messages]
    patient_info: dict
    patient_case: str
    questions: List[str]
    question_count: int
    interim_care: str
    diagnostic_summary: str
    physician_treatment: str
    final_report: str
    next: Literal[
        "diagnostic_agent",
        "physician_review",
        "report_agent",
        "FINISH",
    ]
