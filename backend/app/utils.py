"""Fonctions utilitaires partagées."""


def format_patient_info(info: dict) -> str:
    """Met en forme la fiche patient en une ligne lisible.

    Robuste aux champs manquants (le graphe doit fonctionner même sans fiche).
    """
    if not info:
        return "Informations patient non renseignées."

    labels = [
        ("nom", "Nom"),
        ("prenom", "Prénom"),
        ("age", "Âge"),
        ("sexe", "Sexe"),
        ("poids", "Poids (kg)"),
        ("taille", "Taille (cm)"),
        ("antecedents", "Antécédents"),
    ]
    parts = []
    for key, label in labels:
        val = info.get(key)
        if val not in (None, "", 0):
            parts.append(f"{label} : {val}")
    return " | ".join(parts) if parts else "Informations patient non renseignées."


def patient_display_name(info: dict) -> str:
    """Retourne un nom affichable (Prénom NOM) ou un libellé par défaut."""
    if not info:
        return "Patient"
    prenom = (info.get("prenom") or "").strip()
    nom = (info.get("nom") or "").strip()
    full = f"{prenom} {nom}".strip()
    return full or "Patient"
