"""API FastAPI exposant le graphe multi-agents (section 10).

Endpoints obligatoires :
  POST /sessions/start
  POST /consultation/start
  POST /consultation/resume
  GET  /consultation/{thread_id}
  GET  /consultation/{thread_id}/report
"""

import uuid
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from pydantic import BaseModel

from .config import DISCLAIMER
from .graph import make_graph
from .pdf import build_report_pdf

app = FastAPI(
    title="Système multi-agents médical (LangGraph)",
    description="Orientation clinique préliminaire — " + DISCLAIMER,
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Graphe compilé avec un checkpointer en mémoire (persistance par thread_id).
CHECKPOINTER = MemorySaver()
GRAPH = make_graph(checkpointer=CHECKPOINTER)


# --------------------------------------------------------------------------- #
# Schémas de requête
# --------------------------------------------------------------------------- #
class PatientInfo(BaseModel):
    nom: str = ""
    prenom: str = ""
    age: Optional[int] = None
    sexe: str = ""
    poids: Optional[float] = None
    taille: Optional[float] = None
    antecedents: str = ""


class StartConsultationRequest(BaseModel):
    thread_id: Optional[str] = None
    patient_case: str
    patient_info: Optional[PatientInfo] = None


class ResumeRequest(BaseModel):
    thread_id: str
    value: str  # réponse patient ou conduite à tenir du médecin


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def _serialize_messages(messages) -> list:
    out = []
    for m in messages or []:
        out.append({"role": getattr(m, "type", "unknown"), "content": str(m.content)})
    return out


def _serialize_state(values: Dict[str, Any]) -> dict:
    return {
        "patient_info": values.get("patient_info"),
        "patient_case": values.get("patient_case"),
        "questions": values.get("questions"),
        "question_count": values.get("question_count", 0),
        "interim_care": values.get("interim_care"),
        "diagnostic_summary": values.get("diagnostic_summary"),
        "physician_treatment": values.get("physician_treatment"),
        "final_report": values.get("final_report"),
        "messages": _serialize_messages(values.get("messages")),
    }


def _status(thread_id: str) -> dict:
    """Construit la réponse de statut : interruption en attente ou terminé."""
    snapshot = GRAPH.get_state(_config(thread_id))
    if not snapshot.created_at:
        raise HTTPException(status_code=404, detail="Thread introuvable.")

    pending = None
    for task in snapshot.tasks:
        for itr in task.interrupts:
            pending = itr.value
            break
        if pending:
            break

    if pending is not None:
        status = "interrupted"
    elif snapshot.next:
        status = "running"
    else:
        status = "completed"

    return {
        "thread_id": thread_id,
        "status": status,
        "interrupt": pending,
        "state": _serialize_state(snapshot.values),
    }


# --------------------------------------------------------------------------- #
# Endpoints
# --------------------------------------------------------------------------- #
@app.get("/")
def root():
    return {"service": "medical-multi-agent", "disclaimer": DISCLAIMER}


@app.post("/sessions/start")
def start_session():
    """Crée une nouvelle session (thread_id)."""
    return {"thread_id": str(uuid.uuid4())}


@app.post("/consultation/start")
def start_consultation(req: StartConsultationRequest):
    """Démarre une consultation jusqu'à la première interruption (Q1 patient)."""
    thread_id = req.thread_id or str(uuid.uuid4())
    patient_info = req.patient_info.model_dump() if req.patient_info else {}
    GRAPH.invoke(
        {
            "patient_case": req.patient_case,
            "patient_info": patient_info,
            "question_count": 0,
        },
        config=_config(thread_id),
    )
    return _status(thread_id)


@app.post("/consultation/resume")
def resume_consultation(req: ResumeRequest):
    """Reprend la consultation en injectant la valeur fournie (HITL)."""
    snapshot = GRAPH.get_state(_config(req.thread_id))
    if not snapshot.created_at:
        raise HTTPException(status_code=404, detail="Thread introuvable.")
    GRAPH.invoke(Command(resume=req.value), config=_config(req.thread_id))
    return _status(req.thread_id)


@app.get("/consultation/{thread_id}")
def get_consultation(thread_id: str):
    """Retourne l'état courant de la consultation."""
    return _status(thread_id)


@app.get("/consultation/{thread_id}/report")
def get_report(thread_id: str):
    """Retourne le rapport final (404 si non encore généré)."""
    snapshot = GRAPH.get_state(_config(thread_id))
    if not snapshot.created_at:
        raise HTTPException(status_code=404, detail="Thread introuvable.")
    report = snapshot.values.get("final_report")
    if not report:
        raise HTTPException(status_code=404, detail="Rapport non encore disponible.")
    return {"thread_id": thread_id, "final_report": report, "disclaimer": DISCLAIMER}


@app.get("/consultation/{thread_id}/report/pdf")
def get_report_pdf(thread_id: str):
    """Retourne le rapport final au format PDF (téléchargement)."""
    snapshot = GRAPH.get_state(_config(thread_id))
    if not snapshot.created_at:
        raise HTTPException(status_code=404, detail="Thread introuvable.")
    report = snapshot.values.get("final_report")
    if not report:
        raise HTTPException(status_code=404, detail="Rapport non encore disponible.")

    pdf_bytes = build_report_pdf(report, snapshot.values.get("patient_info"))
    filename = f"rapport_{thread_id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
