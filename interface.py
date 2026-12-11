"""Interface graphique de STELLA (tkinter) — v2 : onglets, personnalisation,
surveillance automatique.

Quatre onglets : Discussion, Graphiques, Alertes, Personnalisation.
STELLA n'a ici AUCUN moyen d'agir sur l'ordinateur : elle écrit du texte,
c'est tout.
"""

import queue
import threading
import tkinter as tk
from datetime import datetime
from tkinter import colorchooser, filedialog, font as tkfont, simpledialog, ttk

import analyse
import config
import coeur as module_coeur
import personnalite
import preferences as module_preferences
import surveillance as module_surveillance
import vision

try:
    from PIL import Image, ImageSequence, ImageTk
    PIL_DISPONIBLE = True
except ImportError:
    PIL_DISPONIBLE = False

COULEUR_CHAT = "#181825"
COULEUR_CHAMP = "#313244"
COULEUR_BOUTON = "#89b4fa"
COULEUR_INFO = "#9399b2"
COULEUR_ERREUR = "#f38ba8"
COULEUR_ALERTE = "#fab387"
COULEUR_TEXTE_BOUTON = "#1e1e2e"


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
            event.x, event.y, event.x, event.y, outline=COULEUR_BOUTON, width=2)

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
        self.preferences = module_preferences.Preferences()
        self.region = None
        self.occupe = False
        self.nb_alertes = 0
        self.surveillance = module_surveillance.Surveillance(
            self.coeur, self._resultat_surveillance,
            intervalle=self.preferences.get("intervalle_surveillance") or 120)
        self._photos = []
        self._frames_banniere = []
        self._job_banniere = None

        self.fen = tk.Tk()
        self.fen.title(f"{config.NOM_PROJET} — ton assistante d'analyse des marchés")
        self.fen.geometry("820x820")
        self.fen.minsize(640, 560)

        self._construire_banniere()
        self._construire_onglets()
        self._construire_discussion()
        self._construire_graphiques()
        self._construire_alertes()
        self._construire_personnalisation()
        self._construire_statut()
        self.appliquer_preferences()
        self._maj_badge()

        if config.fournisseur_requiert_cle() and not config.cle_configuree():
            self.fen.after(600, self.demander_cle)
        self.afficher_stella(
            f"Salut, c'est {config.NOM_PROJET} 💜 Je suis là pour observer eToro avec toi, "
            "comprendre tes graphiques et en discuter. Je ne touche à rien : tu gardes "
            "toujours le contrôle.\n\n"
            "📊 Dans l'onglet Graphiques : choisis ta zone, puis « 📸 Regarde mon écran » "
            "ou lance la surveillance automatique. Ou discute simplement avec moi ici !")
        self.fen.after(120, self._interroger_file)
        self.champ.focus()

    # ------------------------------------------------------------------
    def _construire_banniere(self):
        self.cadre_banniere = tk.Frame(self.fen, height=110)
        self.cadre_banniere.pack(fill=tk.X)
        self.label_banniere = tk.Label(self.cadre_banniere)
        self.label_banniere.pack(fill=tk.BOTH, expand=True)

    def _construire_onglets(self):
        self.style = ttk.Style(self.fen)
        self.onglets = ttk.Notebook(self.fen)
        self.onglets.pack(fill=tk.BOTH, expand=True, padx=10, pady=(6, 0))

        self.onglet_discussion = tk.Frame(self.onglets)
        self.onglet_graphiques = tk.Frame(self.onglets)
        self.onglet_alertes = tk.Frame(self.onglets)
        self.onglet_perso = tk.Frame(self.onglets)
        self.onglets.add(self.onglet_discussion, text="💬 Discussion")
        self.onglets.add(self.onglet_graphiques, text="📊 Graphiques")
        self.onglets.add(self.onglet_alertes, text="🔔 Alertes")
        self.onglets.add(self.onglet_perso, text="🎨 Personnalisation")

    def _construire_discussion(self):
        self.zone_chat = tk.Text(
            self.onglet_discussion, wrap=tk.WORD, state="disabled",
            bg=COULEUR_CHAT, fg="#cdd6f4", font=("Segoe UI", 11),
            padx=14, pady=12, relief="flat", spacing3=4)
        self.zone_chat.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 6))
        self.zone_chat.tag_config("stella", foreground="#f5c2e7")
        self.zone_chat.tag_config("user", foreground="#a6e3a1")
        self.zone_chat.tag_config("lignestella", lmargin1=20, lmargin2=20)
        self.zone_chat.tag_config("ligneuser", rmargin=20)
        self.zone_chat.tag_config("info", foreground=COULEUR_INFO,
                                  font=("Segoe UI", 9, "italic"))
        self.zone_chat.tag_config("erreur", foreground=COULEUR_ERREUR)

        bas = tk.Frame(self.onglet_discussion)
        bas.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.champ = tk.Entry(bas, bg=COULEUR_CHAMP, fg="#cdd6f4",
                              insertbackground="#cdd6f4",
                              font=("Segoe UI", 11), relief="flat")
        self.champ.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=9, padx=(0, 8))
        self.champ.bind("<Return>", self.envoyer_message)
        self.bouton_envoyer = tk.Button(
            bas, text="Envoyer ▸", command=self.envoyer_message, bg=COULEUR_BOUTON,
            fg=COULEUR_TEXTE_BOUTON, activebackground="#74c7ec",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=14, pady=6,
            cursor="hand2")
        self.bouton_envoyer.pack(side=tk.RIGHT)
        tk.Button(bas, text="⚙ Réglages", command=self.ouvrir_reglages,
                  bg="#585b70", fg=COULEUR_TEXTE_BOUTON, activebackground="#74c7ec",
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=12, pady=6,
                  cursor="hand2").pack(side=tk.RIGHT, padx=(0, 8))

    def _construire_graphiques(self):
        barre = tk.Frame(self.onglet_graphiques)
        barre.pack(fill=tk.X, padx=10, pady=(10, 4))

        def bouton(parent, texte, commande, couleur=COULEUR_BOUTON):
            b = tk.Button(parent, text=texte, command=commande, bg=couleur,
                          fg=COULEUR_TEXTE_BOUTON, activebackground="#74c7ec",
                          font=("Segoe UI", 10, "bold"), relief="flat",
                          padx=12, pady=6, cursor="hand2")
            b.pack(side=tk.LEFT, padx=(0, 8))
            return b

        bouton(barre, "🖼 Choisir la zone", self.choisir_zone)
        bouton(barre, "📸 Regarde mon écran", self.regarder_ecran)
        self.bouton_surveillance = bouton(
            barre, "▶ Lancer la surveillance", self.basculer_surveillance,
            couleur="#a6e3a1")

        ligne_intervalle = tk.Frame(self.onglet_graphiques)
        ligne_intervalle.pack(fill=tk.X, padx=10, pady=(0, 6))
        tk.Label(ligne_intervalle, text="Intervalle de surveillance (secondes) :",
                 fg="#cdd6f4", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.spin_intervalle = tk.Spinbox(
            ligne_intervalle, from_=30, to=600, increment=30, width=6,
            bg=COULEUR_CHAMP, fg="#cdd6f4", buttonbackground=COULEUR_CHAMP,
            insertbackground="#cdd6f4", relief="flat", justify="center")
        self.spin_intervalle.pack(side=tk.LEFT, padx=8)
        self.spin_intervalle.delete(0, tk.END)
        self.spin_intervalle.insert(0, str(self.surveillance.intervalle))

        self.zone_graphiques = tk.Text(
            self.onglet_graphiques, wrap=tk.WORD, state="disabled",
            bg=COULEUR_CHAT, fg="#cdd6f4", font=("Segoe UI", 10),
            padx=12, pady=10, relief="flat", spacing3=3)
        self.zone_graphiques.pack(fill=tk.BOTH, expand=True, padx=10,
                                  pady=(2, 10))
        self.zone_graphiques.tag_config("titre", foreground="#f5c2e7",
                                        font=("Segoe UI", 10, "bold"))
        self.zone_graphiques.tag_config("alerte", foreground=COULEUR_ALERTE,
                                        font=("Segoe UI", 10, "bold"))
        self.zone_graphiques.tag_config("info", foreground=COULEUR_INFO,
                                        font=("Segoe UI", 9, "italic"))

    def _construire_alertes(self):
        barre = tk.Frame(self.onglet_alertes)
        barre.pack(fill=tk.X, padx=10, pady=(10, 4))
        tk.Button(barre, text="🧹 Effacer", command=self.effacer_alertes,
                  bg="#585b70", fg=COULEUR_TEXTE_BOUTON,
                  activebackground="#74c7ec", font=("Segoe UI", 10, "bold"),
                  relief="flat", padx=12, pady=6, cursor="hand2").pack(side=tk.RIGHT)

        self.zone_alertes = tk.Text(
            self.onglet_alertes, wrap=tk.WORD, state="disabled",
            bg=COULEUR_CHAT, fg="#cdd6f4", font=("Segoe UI", 10),
            padx=12, pady=10, relief="flat", spacing3=3)
        self.zone_alertes.pack(fill=tk.BOTH, expand=True, padx=10, pady=(2, 10))
        self.zone_alertes.tag_config("heure", foreground=COULEUR_INFO,
                                     font=("Segoe UI", 9))
        self.zone_alertes.tag_config("alerte", foreground=COULEUR_ALERTE,
                                     font=("Segoe UI", 10, "bold"))
        self.zone_alertes.tag_config("info", foreground="#cdd6f4")

    def _construire_personnalisation(self):
        zone = tk.Frame(self.onglet_perso)
        zone.pack(fill=tk.BOTH, expand=True, padx=14, pady=12)

        cadre_fond = tk.LabelFrame(zone, text="Couleur de fond",
                                   fg="#cdd6f4", font=("Segoe UI", 10, "bold"))
        cadre_fond.pack(fill=tk.X, pady=(0, 8))
        self.cadre_swatches = tk.Frame(cadre_fond)
        self.cadre_swatches.pack(anchor=tk.W, padx=8, pady=6)
        self._construire_swatches()
        tk.Button(cadre_fond, text="🌈 Autre couleur…", command=self.choisir_couleur_fond,
                  bg=COULEUR_CHAMP, fg="#cdd6f4", font=("Segoe UI", 9),
                  relief="flat", cursor="hand2").pack(anchor=tk.W, padx=8, pady=(0, 8))

        cadre_police = tk.LabelFrame(zone, text="Police d'écriture",
                                     fg="#cdd6f4", font=("Segoe UI", 10, "bold"))
        cadre_police.pack(fill=tk.X, pady=(0, 8))
        ligne_police = tk.Frame(cadre_police)
        ligne_police.pack(anchor=tk.W, padx=8, pady=6)
        tk.Label(ligne_police, text="Police :", fg="#cdd6f4",
                 font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.combo_police = ttk.Combobox(ligne_police, state="readonly", width=24)
        self.combo_police.pack(side=tk.LEFT, padx=8)
        familles = set(tkfont.families(self.fen))
        presentes = [p for p in module_preferences.POLICES_PROPOSEES
                     if p in familles]
        self.combo_police["values"] = presentes or list(module_preferences.POLICES_PROPOSEES)
        tk.Label(ligne_police, text="Taille :", fg="#cdd6f4",
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(12, 0))
        self.spin_taille = tk.Spinbox(ligne_police, from_=8, to=22, width=4,
                                      bg=COULEUR_CHAMP, fg="#cdd6f4",
                                      buttonbackground=COULEUR_CHAMP,
                                      insertbackground="#cdd6f4",
                                      relief="flat", justify="center")
        self.spin_taille.pack(side=tk.LEFT, padx=8)

        ligne_couleurs_texte = tk.Frame(cadre_police)
        ligne_couleurs_texte.pack(anchor=tk.W, padx=8, pady=(0, 8))
        for etiquette, cle in (("Texte", "couleur_texte"),
                               ("Messages STELLA", "couleur_stella"),
                               ("Tes messages", "couleur_user")):
            tk.Label(ligne_couleurs_texte, text=etiquette, fg="#cdd6f4",
                     font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(0, 4))
            bouton_couleur = tk.Button(
                ligne_couleurs_texte, width=4, relief="flat", cursor="hand2",
                command=lambda c=cle: self.choisir_couleur_texte(c))
            bouton_couleur.pack(side=tk.LEFT, padx=(0, 14))
            setattr(self, f"bouton_{cle}", bouton_couleur)

        cadre_banniere = tk.LabelFrame(
            zone, text="Bannière (en-tête de la fenêtre, image ou GIF animé)",
            fg="#cdd6f4", font=("Segoe UI", 10, "bold"))
        cadre_banniere.pack(fill=tk.X, pady=(0, 8))
        ligne_banniere = tk.Frame(cadre_banniere)
        ligne_banniere.pack(anchor=tk.W, padx=8, pady=6)
        tk.Button(ligne_banniere, text="🖼 Importer une image / un GIF",
                  command=self.importer_banniere, bg=COULEUR_BOUTON,
                  fg=COULEUR_TEXTE_BOUTON, font=("Segoe UI", 9, "bold"),
                  relief="flat", cursor="hand2").pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(ligne_banniere, text="✖ Retirer", command=self.retirer_banniere,
                  bg="#585b70", fg=COULEUR_TEXTE_BOUTON, font=("Segoe UI", 9),
                  relief="flat", cursor="hand2").pack(side=tk.LEFT)
        self.cadre_apercu = tk.Frame(cadre_banniere, height=90,
                                     highlightthickness=1,
                                     highlightbackground="#585b70")
        self.cadre_apercu.pack(fill=tk.X, padx=8, pady=(0, 8))
        self.label_apercu = tk.Label(self.cadre_apercu,
                                     text="Aucune bannière importée")
        self.label_apercu.pack(expand=True)
        if not PIL_DISPONIBLE:
            tk.Label(cadre_banniere, fg=COULEUR_INFO,
                     text="Pour les images et GIF animés : pip install Pillow",
                     font=("Segoe UI", 8, "italic")).pack(anchor=tk.W, padx=8,
                                                          pady=(0, 8))

        boutons = tk.Frame(zone)
        boutons.pack(fill=tk.X, pady=(8, 0))
        tk.Button(boutons, text="✔ Appliquer et enregistrer",
                  command=self.appliquer_et_enregistrer, bg="#a6e3a1",
                  fg=COULEUR_TEXTE_BOUTON, font=("Segoe UI", 10, "bold"),
                  relief="flat", padx=12, pady=6, cursor="hand2"
                  ).pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(boutons, text="↺ Réinitialiser", command=self.reinitialiser_apparence,
                  bg="#585b70", fg=COULEUR_TEXTE_BOUTON,
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=12,
                  pady=6, cursor="hand2").pack(side=tk.LEFT)

    def _construire_statut(self):
        self.statut = tk.Label(self.fen, text="", anchor="w")
        self.statut.pack(fill=tk.X, padx=12, pady=(0, 6))

    # ------------------------------------------------------------------
    def _construire_swatches(self):
        for enfant in self.cadre_swatches.winfo_children():
            enfant.destroy()
        for nom, couleur in module_preferences.COULEURS_PROPOSEES.items():
            tk.Button(self.cadre_swatches, bg=couleur, width=3, relief="flat",
                      cursor="hand2", activebackground=couleur,
                      command=lambda c=couleur: self.apercu_couleur_fond(c)
                      ).pack(side=tk.LEFT, padx=3)

    def apercu_couleur_fond(self, couleur):
        self.preferences.definir("couleur_fond", couleur)
        self.appliquer_preferences()

    def choisir_couleur_fond(self):
        couleur = colorchooser.askcolor(
            color=self.preferences.get("couleur_fond"), parent=self.fen,
            title="Couleur de fond")
        if couleur and couleur[1]:
            self.preferences.definir("couleur_fond", couleur[1])
            self.appliquer_preferences()

    def choisir_couleur_texte(self, cle):
        couleur = colorchooser.askcolor(
            color=self.preferences.get(cle), parent=self.fen,
            title="Choisir une couleur")
        if couleur and couleur[1]:
            self.preferences.definir(cle, couleur[1])
            bouton = getattr(self, f"bouton_{cle}", None)
            if bouton:
                bouton.configure(bg=couleur[1])
            self.appliquer_preferences()

    def importer_banniere(self):
        chemin = filedialog.askopenfilename(
            parent=self.fen, title="Choisir une image ou un GIF",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                       ("Tous les fichiers", "*.*")])
        if not chemin:
            return
        if not PIL_DISPONIBLE:
            self.afficher_info(
                "Pour les bannières image/GIF, installe d'abord Pillow : "
                "pip install Pillow")
            return
        try:
            image = Image.open(chemin)
            image.verify()
        except OSError:
            self.afficher_info("Ce fichier n'est pas une image lisible 😅")
            return
        try:
            apercu = Image.open(chemin).convert("RGBA")
            apercu.thumbnail((760, 86))
            self.photo_apercu = ImageTk.PhotoImage(apercu)
            self.label_apercu.configure(image=self.photo_apercu, text="")
        except OSError:
            self.label_apercu.configure(text="Aperçu indisponible")
        self.preferences.definir("banniere", chemin)
        self.appliquer_banniere(chemin)

    def retirer_banniere(self):
        self.preferences.definir("banniere", "")
        self.photo_apercu = None
        self.label_apercu.configure(image="", text="Aucune bannière importée")
        self.retirer_affichage_banniere()

    def appliquer_et_enregistrer(self):
        police = self.combo_police.get() or "Segoe UI"
        try:
            taille = int(self.spin_taille.get())
        except ValueError:
            taille = 11
        self.preferences.definir("police", police)
        self.preferences.definir("taille_police", max(8, min(22, taille)))
        self.appliquer_preferences()
        self.afficher_stella("Apparence enregistrée ! Je la garderai même après "
                             "un redémarrage. ✨")

    def reinitialiser_apparence(self):
        self.preferences.reinitialiser()
        self.photo_apercu = None
        self.label_apercu.configure(image="", text="Aucune bannière importée")
        self.retirer_affichage_banniere()
        self.appliquer_preferences()
        self.afficher_stella("Apparence remise à zéro, comme au premier jour. 🌙")

    # ------------------------------------------------------------------
    def appliquer_preferences(self):
        fond = self.preferences.get("couleur_fond")
        texte = self.preferences.get("couleur_texte")
        stella = self.preferences.get("couleur_stella")
        user = self.preferences.get("couleur_user")
        police = self.preferences.get("police") or "Segoe UI"
        taille = int(self.preferences.get("taille_police") or 11)

        self.fen.configure(bg=fond)
        self.style.theme_use("clam")
        self.style.configure("TNotebook", background=fond, borderwidth=0)
        self.style.configure("TNotebook.Tab", background=COULEUR_CHAMP,
                             foreground=texte, padding=(14, 7),
                             font=(police, 10, "bold"))
        self.style.map("TNotebook.Tab",
                       background=[("selected", COULEUR_BOUTON)],
                       foreground=[("selected", COULEUR_TEXTE_BOUTON)])

        for cadre in (self.onglet_discussion, self.onglet_graphiques,
                      self.onglet_alertes, self.onglet_perso):
            cadre.configure(bg=fond)
        self.cadre_banniere.configure(bg=fond)
        self.statut.configure(bg=fond, fg=COULEUR_INFO, font=(police, 9))

        for widget in self._descendants(self.onglet_discussion) + \
                self._descendants(self.onglet_graphiques) + \
                self._descendants(self.onglet_alertes) + \
                self._descendants(self.onglet_perso):
            if isinstance(widget, (tk.Frame, tk.LabelFrame)):
                try:
                    widget.configure(bg=fond)
                except tk.TclError:
                    pass
            elif isinstance(widget, tk.Label):
                try:
                    widget.configure(bg=fond, fg=texte, font=(police, 9))
                except tk.TclError:
                    pass

        self.zone_chat.configure(bg=COULEUR_CHAT, fg=texte, font=(police, taille))
        self.zone_chat.tag_config("stella", foreground=stella,
                                  font=(police, taille, "bold"))
        self.zone_chat.tag_config("user", foreground=user,
                                  font=(police, taille, "bold"))
        self.zone_chat.tag_config("info", foreground=COULEUR_INFO,
                                  font=(police, 9, "italic"))
        self.champ.configure(bg=COULEUR_CHAMP, fg=texte,
                             insertbackground=texte, font=(police, taille))
        self.bouton_envoyer.configure(font=(police, 10, "bold"))
        self.zone_graphiques.configure(font=(police, 10))
        self.zone_alertes.configure(font=(police, 10))
        self.zone_graphiques.tag_config("titre", foreground=stella,
                                        font=(police, 10, "bold"))
        self.zone_graphiques.tag_config("alerte", foreground=COULEUR_ALERTE,
                                        font=(police, 10, "bold"))
        self.zone_alertes.tag_config("alerte", foreground=COULEUR_ALERTE,
                                     font=(police, 10, "bold"))
        self.zone_alertes.tag_config("heure", foreground=COULEUR_INFO,
                                     font=(police, 9))

        self.combo_police.set(police)
        self.spin_taille.delete(0, tk.END)
        self.spin_taille.insert(0, str(taille))
        self.statut_banniere()

    def _descendants(self, widget):
        resultat = []
        for enfant in widget.winfo_children():
            resultat.append(enfant)
            resultat.extend(self._descendants(enfant))
        return resultat

    def statut_banniere(self):
        chemin = self.preferences.get("banniere")
        if chemin:
            self.appliquer_banniere(chemin)
        else:
            self.retirer_affichage_banniere()

    def appliquer_banniere(self, chemin):
        if not PIL_DISPONIBLE:
            self.label_banniere.configure(
                text="Installe Pillow pour afficher ta bannière (pip install Pillow)",
                bg=COULEUR_CHAMP, fg="#cdd6f4")
            return
        self._annuler_anim_banniere()
        try:
            image = Image.open(chemin)
        except OSError:
            self.preferences.definir("banniere", "")
            self.retirer_affichage_banniere()
            return
        if getattr(image, "is_animated", False):
            self._frames_banniere = []
            for frame in ImageSequence.Iterator(image):
                copie = frame.copy().convert("RGBA")
                copie.thumbnail((780, 110))
                self._frames_banniere.append(ImageTk.PhotoImage(copie))
            self._index_banniere = 0
            self.label_banniere.configure(image=self._frames_banniere[0])
            self._animer_banniere()
        else:
            copie = image.convert("RGBA")
            copie.thumbnail((780, 110))
            self._frames_banniere = [ImageTk.PhotoImage(copie)]
            self.label_banniere.configure(image=self._frames_banniere[0])
        self.label_banniere.image = self._frames_banniere[0]

    def _animer_banniere(self):
        if not self._frames_banniere:
            return
        self._index_banniere = (self._index_banniere + 1) % len(self._frames_banniere)
        self.label_banniere.configure(
            image=self._frames_banniere[self._index_banniere])
        self._job_banniere = self.fen.after(100, self._animer_banniere)

    def _annuler_anim_banniere(self):
        if self._job_banniere is not None:
            self.fen.after_cancel(self._job_banniere)
            self._job_banniere = None

    def retirer_affichage_banniere(self):
        self._annuler_anim_banniere()
        self._frames_banniere = []
        self.label_banniere.configure(image="", text="",
                                      bg=self.preferences.get("couleur_fond"))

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

    def afficher_info(self, texte):
        self.zone_chat.configure(state="normal")
        self.zone_chat.insert(tk.END, texte + "\n", "info")
        self.zone_chat.configure(state="disabled")
        self.zone_chat.see(tk.END)

    def _photo_capture(self, chemin):
        try:
            photo = tk.PhotoImage(file=chemin)
            while photo.width() > 400 or photo.height() > 260:
                photo = photo.subsample(2, 2)
            self._photos.append(photo)
            return photo
        except tk.TclError:
            return None

    def ajouter_analyse_graphique(self, texte, chemin_capture=None, alerte=None):
        self.zone_graphiques.configure(state="normal")
        self.zone_graphiques.insert(
            tk.END, f"📊 Observation du {datetime.now().strftime('%H:%M:%S')}\n",
            "titre")
        self.zone_graphiques.insert(tk.END, texte + "\n")
        if alerte:
            self.zone_graphiques.insert(tk.END, f"⚠ ALERTE : {alerte}\n", "alerte")
        if chemin_capture:
            photo = self._photo_capture(chemin_capture)
            if photo:
                self.zone_graphiques.image_create(tk.END, image=photo)
        self.zone_graphiques.insert(tk.END, "\n\n")
        self.zone_graphiques.configure(state="disabled")
        self.zone_graphiques.see(tk.END)

    def ajouter_alerte(self, texte, alerte=False):
        heure = datetime.now().strftime("%H:%M:%S")
        self.zone_alertes.configure(state="normal")
        self.zone_alertes.insert(tk.END, f"[{heure}] ", "heure")
        self.zone_alertes.insert(tk.END, texte + "\n",
                                 "alerte" if alerte else "info")
        self.zone_alertes.configure(state="disabled")
        self.zone_alertes.see(tk.END)

    def effacer_alertes(self):
        self.zone_alertes.configure(state="normal")
        self.zone_alertes.delete("1.0", tk.END)
        self.zone_alertes.configure(state="disabled")
        self.nb_alertes = 0
        self._maj_badge()

    def _maj_badge(self):
        texte = f"🔔 Alertes ({self.nb_alertes})" if self.nb_alertes else "🔔 Alertes"
        index = self.onglets.index(self.onglet_alertes)
        self.onglets.tab(index, text=texte)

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

    # ------------------------------------------------------------------
    def choisir_zone(self):
        zone = SelectionZone(self.fen)
        self.fen.wait_window(zone)
        if zone.region:
            self.region = zone.region
            self.surveillance.configurer(region=zone.region)
            g, h, l, ha = zone.region
            self.afficher_info(f"Zone mémorisée : {l}×{ha} px.")
            self.ajouter_alerte(
                f"Zone eToro sélectionnée : {l}×{ha} px, prête à être observée.")

    def regarder_ecran(self):
        if not self._verifier_avant_envoi():
            return
        if not self.region:
            self.afficher_info(
                "Choisis d'abord ta zone eToro avec « 🖼 Choisir la zone ».")
            return
        self._lancer(
            lambda: self.coeur.observer(
                unite_temps=None, instrument="NASDAQ", region=self.region),
            "📸 STELLA regarde ton écran…", kind="graphique")

    def basculer_surveillance(self):
        if self.surveillance.actif:
            self.surveillance.arreter()
            self.bouton_surveillance.configure(text="▶ Lancer la surveillance",
                                               bg="#a6e3a1")
            self.ajouter_alerte("Surveillance arrêtée.")
            return
        if not self.region:
            self.afficher_info(
                "Choisis d'abord ta zone eToro avec « 🖼 Choisir la zone ».\n"
                "Et pense à afficher ton graphique : je regarde l'écran, "
                "je ne devine pas ce qu'il y a dessus 😄")
            return
        try:
            intervalle = int(self.spin_intervalle.get())
        except ValueError:
            intervalle = 120
        self.surveillance.configurer(region=self.region, intervalle=intervalle)
        try:
            demarree = self.surveillance.demarrer()
        except RuntimeError as e:
            self.afficher_info(str(e))
            return
        if demarree:
            self.bouton_surveillance.configure(text="⏸ Arrêter la surveillance",
                                               bg=COULEUR_ERREUR)
            self.ajouter_alerte(
                f"Surveillance lancée : j'observe ta zone toutes les "
                f"{self.surveillance.intervalle} secondes. 🔭")

    def _resultat_surveillance(self, etat, texte, chemin_capture):
        self.resultats.put((f"surveillance_{etat}", texte, chemin_capture))

    # ------------------------------------------------------------------
    def _verifier_avant_envoi(self) -> bool:
        if self.occupe:
            return False
        if config.fournisseur_requiert_cle() and not config.cle_configuree():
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
                     "💭 STELLA réfléchit…", kind="chat")

    def _lancer(self, travail, statut, kind="chat"):
        self.occupe = True
        self.statut.configure(text=statut)
        self.bouton_envoyer.configure(state="disabled")

        def fond():
            try:
                if kind == "graphique":
                    reponse, capture = travail()
                    self.resultats.put((kind, reponse, capture["chemin"]))
                else:
                    self.resultats.put((kind, travail(), None))
            except Exception as e:
                self.resultats.put(("erreur", str(e), None))

        threading.Thread(target=fond, daemon=True).start()

    def _interroger_file(self):
        try:
            kind, contenu, chemin_capture = self.resultats.get_nowait()
            if kind not in ("surveillance_ok", "surveillance_erreur"):
                self.occupe = False
                self.bouton_envoyer.configure(state="normal")
            self.statut.configure(text="")
            self._router_resultat(kind, contenu, chemin_capture)
        except queue.Empty:
            pass
        self.fen.after(120, self._interroger_file)

    def _router_resultat(self, kind, contenu, chemin_capture):
        if kind == "chat":
            self.afficher_stella(contenu)
        elif kind == "graphique":
            self.onglets.select(self.onglet_graphiques)
            self.ajouter_analyse_graphique(contenu, chemin_capture)
        elif kind == "surveillance_ok":
            corps, alerte = analyse.separer_alerte(contenu)
            self.ajouter_analyse_graphique(corps, chemin_capture, alerte)
            if alerte:
                self.nb_alertes += 1
                self._maj_badge()
                self.ajouter_alerte(f"ALERTE : {alerte}", alerte=True)
                self.onglets.select(self.onglet_alertes)
                self.fen.bell()
                self.statut.configure(text="🔔 Nouvelle alerte !")
        elif kind == "surveillance_erreur":
            self.nb_alertes += 1
            self._maj_badge()
            self.ajouter_alerte(f"Surveillance : un cycle a échoué — {contenu}",
                                alerte=True)
        elif kind == "erreur":
            message = f"Oups, un souci : {contenu}"
            if "401" in str(contenu):
                message += "\nVérifie ta clé API dans ⚙ Réglages."
            if "402" in str(contenu):
                message += ("\n👉 Ton compte Mistral n'a pas de budget API : "
                            "active le pay-as-you-go sur admin.mistral.ai → Billing.")
            self.afficher_stella(message, erreur=True)

    def _fermer(self):
        self.surveillance.arreter()
        self._annuler_anim_banniere()
        self.fen.destroy()

    def lancer(self):
        self.fen.mainloop()


def prompt_systeme():
    return personnalite.prompt_systeme()


if __name__ == "__main__":
    FenetreStella().lancer()
