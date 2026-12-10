"""Prompts d'analyse de STELLA : observation des captures eToro et résumés."""

INSTRUCTIONS_ANALYSE = (
    "Analyse cette capture d'écran d'eToro. Commence par décrire ce que tu vois "
    "réellement (instrument, unité de temps si elle est visible, bougies, tendance, "
    "mèches, indicateurs affichés). Distingue bien OBSERVATION / HYPOTHÈSE / "
    "INTERPRÉTATION. Compare avec tes observations précédentes si tu en as. "
    "Si une information visuelle manque ou est illisible, dis-le et demande à "
    "l'utilisateur d'ajuster. Si rien n'est clair, dis simplement que la situation "
    "ne mérite pas d'action. N'invente jamais de prix ni de valeurs."
)


def prompt_analyse(question: str | None, unite_temps: str | None = None,
                   instrument: str | None = None) -> str:
    morceaux = [INSTRUCTIONS_ANALYSE]
    if instrument:
        morceaux.append(f"Instrument étudié : {instrument}.")
    if unite_temps:
        morceaux.append(f"Unité de temps sélectionnée par l'utilisateur : {unite_temps}.")
    if question and question.strip():
        morceaux.append(f"Question de l'utilisateur : {question.strip()}")
    return "\n".join(morceaux)


def prompt_resume_conversation(texte_conversation: str) -> str:
    return (
        "Résume en quelques phrases, en français, la conversation suivante : garde "
        "les informations importantes (sujets, analyses, décisions, préférences), "
        "perds les détails sans intérêt. Réponds uniquement par le résumé.\n\n"
        "Conversation :\n" + texte_conversation
    )
