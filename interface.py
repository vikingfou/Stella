"""Interface graphique de STELLA (tkinter).

Chat à bulles, aperçu des captures analysées, sélection de la zone eToro à
observer, réglage de la clé API. STELLA n'a ici AUCUN moyen d'agir sur
l'ordinateur : elle écrit du texte, c'est tout.
"""

import queue
import threading
import tkinter as tk
from tkinter import simpledialog

import config
import coeur as module_coeur
import personnalite
import vision

COULEUR_FOND = "#1e1e2e"
COULEUR_CHAT = "#181825"
COULEUR_STELLA = "#f5c2e7"
COULEUR_USER = "#a6e3a1"
COULEUR_TEXTE = "#cdd6f4"
COULEUR_CHAMP = "#313244"
COULEUR_BOUTON = "#89b4fa"
COULEUR_INFO = "#9399b2"


class SelectionZone(tk.Toplevel):
    """Calque semi-transparent plein écran : l'utilisateur dessine le cadre
    autour de son graphique eToro. STELLA ne fait que mesurer, jamais cliquer."""

    def __init__(self, fenetre_principale):
        super().__init__(fenetre_principale)
        self.region = None
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.25)
        self.geometry(f"{fenetre_principale.winfo_screenwidth()}x"
                      f"{fenetre_principale.winfo_screenheight()}+0+0")
        self.configure(bg="black", cursor="crosshair")
        self.canvas = tk.Canvas(self, bg="black", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.create_text(
            self.winfo_screenwidth() // 2, 40, text="Encadre ton graphique eToro "
            "en glissant la souris, puis relâche. (Échap pour annuler)",
            fill="white", font=("Segoe UI", 13, "bold"))
        self.debut = None
        self.rect = None
        self.canvas.bind("<ButtonPress-1>", self._presser)
        self.canvas.bind("<B1-Motion>", self._glisser)
        self.canvas.bind("<ButtonRelease-1>", self._relacher)
        self.bind("<Escape>", lambda e: self.destroy())
        self.focus_force()

    def _presser(self, event):
        self.debut = (event.x, event.y)
        self.rect = self.canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline="#89b4fa", width=2)

    def _glisser(self, event):
        if self.debut and self.rect:
            self.canvas.coords(self.rect, self.debut[0], self.debut[1],
                               event.x, event.y)

    def _relacher(self, event):
        if not self.debut:
            return
        x1, y1 = self.debut
        x2, y2 = event.x, event.y
        gauche, haut = min(x1, x2), min(y1, y2)
        largeur, hauteur = abs(x2 - x1), abs(y2 - y1)
        if largeur > 40 and hauteur > 40:
            self.region = (gauche, haut, largeur, hauteur)
        self.destroy()


class FenetreStella:
    def __init__(self):
        self.coeur = module_coeur.Stella()
        self.resultats = queue.Queue()
        self.region = None
        self.occupe = False

        self.fen = tk.Tk()
        self.fen.title(f"{config.NOM_PROJET} — ton assistante d'analyse des marchés")
        self.fen.geometry("720x760")
        self.fen.configure(bg=COULEUR_FOND)

        self._construire_entete()
        self._construire_chat()
        self._construire_barre_outils()
        self._construire_saisie()

        if not config.cle_configuree():
            self.fen.after(600, self.demander_cle)
        self.afficher_stella(
            f"Salut, c'est {config.NOM_PROJET} 💜 Je suis là pour observer eToro avec toi, "
            "comprendre tes graphiques et en discuter. Je ne touche à rien : tu gardes "
            "toujours le contrôle.\n\n"
            "🖼 Choisis d'abord la zone de ton graphique avec « Choisir la zone », "
            "puis appuie sur « 📸 Regarde mon écran » quand tu veux mon avis. "
            "Ou discute simplement avec moi !")
        self.fen.after(100, self._interroger_file)
        self.champ.focus()

    # ------------------------------------------------------------------
    def _construire_entete(self):
        entete = tk.Frame(self.fen, bg=COULEUR_FOND)
        entete.pack(fill=tk.X, padx=14, pady=(12, 4))
        tk.Label(entete, text=f"✦ {config.NOM_PROJET}", bg=COULEUR_FOND,
                 fg=COULEUR_STELLA, font=("Segoe UI", 16, "bold")).pack(side=tk.LEFT)
        self.statut = tk.Label(entete, text="", bg=COULEUR_FOND, fg=COULEUR_INFO,
                               font=("Segoe UI", 9))
        self.statut.pack(side=tk.RIGHT)

    def _construire_chat(self):
        self.zone_chat = tk.Text(
            self.fen, wrap=tk.WORD, state="disabled", bg=COULEUR_CHAT,
            fg=COULEUR_TEXTE, font=("Segoe UI", 11), padx=14, pady=12,
            relief="flat", spacing3=4,
        )
        self.zone_chat.pack(fill=tk.BOTH, expand=True, padx=14, pady=6)
        self.zone_chat.tag_config("stella", foreground=COULEUR_STELLA,
                                  font=("Segoe UI", 11, "bold"))
        self.zone_chat.tag_config("user", foreground=COULEUR_USER,
                                  font=("Segoe UI", 11, "bold"))
        self.zone_chat.tag_config("lignestella", lmargin1=20, lmargin2=20)
        self.zone_chat.tag_config("ligneuser", rmargin=20)
        self.zone_chat.tag_config("info", foreground=COULEUR_INFO,
                                  font=("Segoe UI", 9, "italic"))
        self.zone_chat.tag_config("erreur", foreground="#f38ba8")

    def _construire_barre_outils(self):
        barre = tk.Frame(self.fen, bg=COULEUR_FOND)
        barre.pack(fill=tk.X, padx=14)

        def bouton(parent, texte, commande, couleur=COULEUR_BOUTON):
            b = tk.Button(parent, text=texte, command=commande, bg=couleur,
                          fg="#1e1e2e", activebackground="#74c7ec",
                          font=("Segoe UI", 10, "bold"), relief="flat",
                          padx=12, pady=6, cursor="hand2")
            b.pack(side=tk.LEFT, padx=(0, 8))
            return b

        bouton(barre, "🖼 Choisir la zone", self.choisir_zone)
        bouton(barre, "📸 Regarde mon écran", self.regarder_ecran)
        bouton(barre, "⚙ Réglages", self.ouvrir_reglages, couleur="#585b70")

    def _construire_saisie(self):
        bas = tk.Frame(self.fen, bg=COULEUR_FOND)
        bas.pack(fill=tk.X, padx=14, pady=(6, 12))
        self.champ = tk.Entry(bas, bg=COULEUR_CHAMP, fg=COULEUR_TEXTE,
                              insertbackground=COULEUR_TEXTE,
                              font=("Segoe UI", 11), relief="flat")
        self.champ.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=9, padx=(0, 8))
        self.champ.bind("<Return>", self.envoyer_message)
        self.bouton_envoyer = tk.Button(
            bas, text="Envoyer ▸", command=self.envoyer_message, bg=COULEUR_BOUTON,
            fg="#1e1e2e", activebackground="#74c7ec",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=14, pady=6,
            cursor="hand2")
        self.bouton_envoyer.pack(side=tk.RIGHT)

    # ------------------------------------------------------------------
    def afficher_stella(self, texte, erreur=False):
        self.zone_chat.configure(state="normal")
        self.zone_chat.insert(tk.END, f"{config.NOM_PROJET} : ", "stella")
        self.zone_chat.insert(tk.END, texte + "\n\n",
                              "erreur" if erreur else "lignestella")
        self.zone_chat.configure(state="disabled")
        self.zone_chat.see(tk.END)

    def afficher_utilisateur(self, texte):
        self.zone_chat.configure(state="normal")
        self.zone_chat.insert(tk.END, "Toi : ", "user")
        self.zone_chat.insert(tk.END, texte + "\n\n", "ligneuser")
        self.zone_chat.configure(state="disabled")
        self.zone_chat.see(tk.END)

    def afficher_capture(self, chemin):
        try:
            photo = tk.PhotoImage(file=chemin)
            while photo.width() > 400 or photo.height() > 260:
                photo = photo.subsample(2, 2)
            self.zone_chat.configure(state="normal")
            self.zone_chat.image_create(tk.END, image=photo)
            self.zone_chat.insert(tk.END, "\n\n", "info")
            self.zone_chat.configure(state="disabled")
            if not hasattr(self, "_photos"):
                self._photos = []
            self._photos.append(photo)
            self.zone_chat.see(tk.END)
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    def demander_cle(self):
        fournisseur = config.FOURNISSEUR
        if fournisseur == "gemini":
            texte = ("STELLA a besoin de ta clé API Gemini (palier gratuit) pour "
                     "réfléchir et voir tes graphiques.\n\n"
                     "Créer une clé gratuite : https://aistudio.google.com/apikey\n\n"
                     "(La clé est enregistrée localement dans cle_gemini.local,\n"
                     "jamais dans le dépôt ni affichée en clair.)")
        else:
            texte = ("STELLA a besoin de ta clé API Mistral pour réfléchir et voir "
                     "tes graphiques.\n\n"
                     "Créer une clé : https://console.mistral.ai/api-keys\n"
                     "L'API nécessite un budget actif sur ton compte Mistral\n"
                     "(admin.mistral.ai → Billing → pay-as-you-go).\n\n"
                     "(La clé est enregistrée localement dans cle_api.local,\n"
                     "jamais dans le dépôt ni affichée en clair.)")
        cle = simpledialog.askstring(
            f"Clé API {fournisseur.capitalize()}", texte,
            parent=self.fen, show="*")
        if cle and cle.strip():
            config.enregistrer_cle(cle)
            self.afficher_stella("Ma clé est enregistrée, c'est parti ! 💜")

    def ouvrir_reglages(self):
        cle = simpledialog.askstring(
            f"Réglages — clé API {config.FOURNISSEUR.capitalize()}",
            "Nouvelle clé API (laisse vide pour annuler) :",
            parent=self.fen, show="*")
        if cle and cle.strip():
            config.enregistrer_cle(cle)
            self.afficher_stella("Clé mise à jour ! ✨")

    def choisir_zone(self):
        self.afficher_info("Encadre ta zone eToro…")
        zone = SelectionZone(self.fen)
        self.fen.wait_window(zone)
        if zone.region:
            self.region = zone.region
            g, h, l, ha = zone.region
            self.afficher_info(f"Zone mémorisée : {l}×{ha} px — appuie sur "
                               "« 📸 Regarde mon écran » !")

    def afficher_info(self, texte):
        self.zone_chat.configure(state="normal")
        self.zone_chat.insert(tk.END, texte + "\n", "info")
        self.zone_chat.configure(state="disabled")
        self.zone_chat.see(tk.END)

    # ------------------------------------------------------------------
    def _verifier_avant_envoi(self) -> bool:
        if self.occupe:
            return False
        if not config.cle_configuree():
            self.demander_cle()
            return False
        return True

    def envoyer_message(self, event=None):
        message = self.champ.get().strip()
        if not message or not self._verifier_avant_envoi():
            return
        self.champ.delete(0, tk.END)
        self.afficher_utilisateur(message)
        self._lancer(lambda: self.coeur.discuter(message),
                     "💭 STELLA réfléchit…")

    def regarder_ecran(self):
        if not self._verifier_avant_envoi():
            return
        if not self.region:
            self.afficher_info("Choisis d'abord ta zone eToro avec « 🖼 Choisir la zone ».")
            return
        self._lancer(
            lambda: self.coeur.observer(
                unite_temps=None, instrument="NASDAQ", region=self.region),
            "📸 STELLA regarde ton écran…", avec_capture=True)

    def _lancer(self, travail, statut, avec_capture=False):
        self.occupe = True
        self.statut.configure(text=statut)
        self.bouton_envoyer.configure(state="disabled")

        def fond():
            try:
                if avec_capture:
                    reponse, capture = travail()
                    self.resultats.put(("ok", reponse, capture["chemin"]))
                else:
                    self.resultats.put(("ok", travail(), None))
            except Exception as e:
                self.resultats.put(("erreur", str(e), None))

        threading.Thread(target=fond, daemon=True).start()

    def _interroger_file(self):
        try:
            etat, contenu, chemin_capture = self.resultats.get_nowait()
            self.occupe = False
            self.statut.configure(text="")
            self.bouton_envoyer.configure(state="normal")
            if etat == "ok":
                if chemin_capture:
                    self.afficher_capture(chemin_capture)
                self.afficher_stella(contenu)
            else:
                message = f"Oups, un souci : {contenu}"
                if "401" in str(contenu):
                    message += "\nVérifie ta clé API dans ⚙ Réglages."
                if "402" in str(contenu):
                    message += ("\n👉 Ton compte Mistral n'a pas de budget API : "
                                "active le pay-as-you-go sur admin.mistral.ai → Billing.")
                self.afficher_stella(message, erreur=True)
        except queue.Empty:
            pass
        self.fen.after(120, self._interroger_file)

    def lancer(self):
        self.fen.mainloop()


def prompt_systeme():
    return personnalite.prompt_systeme()


if __name__ == "__main__":
    FenetreStella().lancer()
