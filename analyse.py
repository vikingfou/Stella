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


PROMPT_SURVEILLANCE = (
    "Tu surveilles ce graphique pour ton utilisateur (capture automatique "
    "régulière). Réponds en format TRÈS court :\n"
    "1. Tendance.\n"
    "2. Observations importantes.\n"
    "3. Scénarios possibles.\n"
    "4. Conclusion : attendre ou surveiller un signal.\n\n"
    "Précise l'instrument et l'unité de temps si tu les vois, et signale s'ils "
    "ont changé par rapport à ta précédente observation.\n"
    "Si la capture ne montre pas de graphique (autre page, fenêtre fermée), "
    "fais-le remarquer avec humour.\n"
    "Si des informations manquent ou te semblent anciennes, dis-le.\n"
    "N'invente jamais de prix ni de valeurs. Tu n'agis jamais : observation "
    "et conseil uniquement.\n\n"
    "Termine TOUJOURS ta réponse par une dernière ligne :\n"
    "ALERTE : <raison courte> — uniquement si un changement significatif vient "
    "de se produire (cassure, accélération, figure clé, changement d'instrument "
    "ou d'unité de temps) ;\n"
    "RIEN — si la situation est stable ou trop incertaine pour alerter."
)


def prompt_surveillance(question: str | None = None) -> str:
    if question and question.strip():
        return PROMPT_SURVEILLANCE + f"\n\nConsigne de l'utilisateur : {question.strip()}"
    return PROMPT_SURVEILLANCE


def prompt_donnees(instrument: str, unite_temps: str, resume_donnees: str,
                   question: str | None = None) -> str:
    """Prompt d'analyse à partir de données OHLC locales (lecture seule)."""
    instruction = (
        f"Analyse ces données OHLC {instrument} en {unite_temps}. Elles "
        "viennent d'un export local (cTrader), pas d'un flux temps réel : "
        "signale leur ancienneté si le contexte le suggère. Commence par ce "
        "que les données montrent réellement (niveau, variation, amplitude), "
        "distingue OBSERVATION / HYPOTHÈSE / INTERPRÉTATION, et ne présente "
        "jamais un scénario comme un fait vérifié. Reste concise, sauf "
        "demande explicite de détail.")
    morceaux = [instruction, resume_donnees]
    if question and question.strip():
        morceaux.append(f"Question de l'utilisateur : {question.strip()}")
    return "\n\n".join(morceaux)


def prompt_resume_conversation(texte_conversation: str) -> str:
    return (
        "Résume en quelques phrases, en français, la conversation suivante : garde "
        "les informations importantes (sujets, analyses, décisions, préférences), "
        "perds les détails sans intérêt. Réponds uniquement par le résumé.\n\n"
        "Conversation :\n" + texte_conversation
    )


def separer_alerte(texte: str) -> tuple[str, str | None]:
    """Sépare le corps de l'analyse de sa dernière ligne ALERTE/RIEN."""
    lignes = texte.strip().splitlines()
    if not lignes:
        return texte, None
    derniere = lignes[-1].strip()
    if derniere.upper().startswith("ALERTE"):
        raison = derniere.split(":", 1)[-1].strip() if ":" in derniere else ""
        return "\n".join(lignes[:-1]).strip(), raison or "Changement détecté"
    if derniere.upper() == "RIEN":
        return "\n".join(lignes[:-1]).strip(), None
    return texte.strip(), None
