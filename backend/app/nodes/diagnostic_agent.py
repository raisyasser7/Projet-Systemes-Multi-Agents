"""Diagnostic Agent + outil ask_patient.

Le Diagnostic Agent (section 4.1) :
  1. génère 5 questions adaptées au cas patient (tool ask_patient en boucle) ;
  2. produit une synthèse clinique préliminaire ;
  3. propose une recommandation intermédiaire via l'outil MCP
     `recommend_interim_care` (tool recommend_interim_care).
"""

from typing import List

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from ..config import NB_QUESTIONS, get_llm
from ..state import MedicalState
from ..tools import mcp_client
from ..tools.patient_tools import ask_patient as _ask_patient
from ..utils import format_patient_info


class _Questions(BaseModel):
    """Sortie structurée : la liste des questions cliniques."""

    questions: List[str] = Field(
        description=f"Exactement {NB_QUESTIONS} questions cliniques, en français."
    )


_QGEN_SYSTEM = (
    "Tu es un agent d'orientation clinique préliminaire (PAS un médecin). "
    f"À partir du cas patient, génère exactement {NB_QUESTIONS} questions courtes, "
    "claires et pertinentes à poser au patient pour préciser la situation "
    "(ancienneté, intensité, symptômes associés, antécédents, facteurs aggravants). "
    "Une question par item. N'établis aucun diagnostic définitif."
)

_SYNTH_SYSTEM = (
    "Tu es un agent d'orientation clinique préliminaire (PAS un médecin). "
    "À partir du cas initial et des réponses du patient, rédige une SYNTHÈSE "
    "CLINIQUE PRÉLIMINAIRE prudente (5 à 8 lignes) : motif, symptômes principaux, "
    "éléments notables, hypothèses d'orientation (non définitives). "
    "N'emploie jamais de diagnostic certain ; utilise un vocabulaire prudent "
    "(« orientation préliminaire », « suggère », « à confirmer »)."
)


def _generate_questions(case: str, patient_info: dict) -> List[str]:
    """Demande au LLM 5 questions structurées ; normalise à NB_QUESTIONS."""
    llm = get_llm().with_structured_output(_Questions)
    prompt = (
        f"Fiche patient : {format_patient_info(patient_info)}\n"
        f"Cas / motif : {case}\n"
        "Adapte les questions à l'âge, au sexe et aux antécédents du patient."
    )
    result = llm.invoke(
        [SystemMessage(content=_QGEN_SYSTEM), HumanMessage(content=prompt)]
    )
    questions = [q.strip() for q in result.questions if q and q.strip()]
    # Garantir exactement NB_QUESTIONS questions.
    fallback = [
        "Depuis quand ressentez-vous ces symptômes ?",
        "Comment évalueriez-vous l'intensité de vos symptômes (légère/modérée/sévère) ?",
        "Avez-vous d'autres symptômes associés (fièvre, douleur, fatigue) ?",
        "Avez-vous des antécédents médicaux ou prenez-vous des traitements ?",
        "Y a-t-il des éléments qui aggravent ou soulagent vos symptômes ?",
    ]
    i = 0
    while len(questions) < NB_QUESTIONS:
        questions.append(fallback[i % len(fallback)])
        i += 1
    return questions[:NB_QUESTIONS]


def _transcript(state: MedicalState) -> str:
    """Reconstitue la transcription patient (Q/R) depuis les messages."""
    lines = [
        f"Fiche patient : {format_patient_info(state.get('patient_info', {}))}",
        f"Cas initial : {state.get('patient_case', '')}",
    ]
    msgs = state.get("messages", [])
    pending_q = None
    for m in msgs:
        if isinstance(m, AIMessage) and str(m.content).startswith("Q"):
            pending_q = m.content
        elif isinstance(m, HumanMessage) and pending_q is not None:
            lines.append(f"{pending_q} → {m.content}")
            pending_q = None
    return "\n".join(lines)


def diagnostic_agent(state: MedicalState) -> dict:
    """Noeud principal du Diagnostic Agent (planification + synthèse)."""
    # 1) Première entrée : générer le plan des 5 questions (persisté avant boucle).
    if not state.get("questions"):
        questions = _generate_questions(
            state.get("patient_case", ""), state.get("patient_info", {})
        )
        return {
            "questions": questions,
            "question_count": 0,
            "messages": [
                AIMessage(
                    content="Diagnostic Agent : début de l'évaluation, "
                    f"{NB_QUESTIONS} questions vont être posées."
                )
            ],
        }

    # 2) Questions restantes : on laisse l'arête router vers ask_patient.
    if state.get("question_count", 0) < NB_QUESTIONS:
        return {}

    # 3) Toutes les réponses sont collectées : synthèse + reco intermédiaire (MCP).
    transcript = _transcript(state)
    summary = (
        get_llm()
        .invoke([SystemMessage(content=_SYNTH_SYSTEM), HumanMessage(content=transcript)])
        .content
    )
    interim = mcp_client.recommend_interim_care(transcript)

    return {
        "diagnostic_summary": summary,
        "interim_care": interim,
        "messages": [
            AIMessage(content="Diagnostic Agent : synthèse clinique préliminaire générée."),
            AIMessage(content=f"Recommandation intermédiaire (MCP) : {interim}"),
        ],
    }


def ask_patient(state: MedicalState) -> dict:
    """Outil ask_patient : pose UNE question et capture la réponse (HITL)."""
    idx = state.get("question_count", 0)
    questions = state.get("questions", [])
    question = questions[idx]

    answer = _ask_patient(question=question, index=idx + 1, total=NB_QUESTIONS)

    return {
        "question_count": idx + 1,
        "messages": [
            AIMessage(content=f"Q{idx + 1}: {question}"),
            HumanMessage(content=answer or "(pas de réponse)"),
        ],
    }
