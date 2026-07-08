"""
===============================================================================
 GUICHET ADMINISTRATIF INTERACTIF - Prototype (version finale)
===============================================================================
Prototype de démonstration pour un kiosque numérique universitaire.
Toutes les données (étudiant, demandes, RFID) sont SIMULEES en mémoire :
aucune base de données ni matériel réel n'est utilisé. Le code QR affiché
sur le ticket est lui aussi simulé (motif généré localement) car ce
prototype ne dépend d'aucune librairie externe de génération de QR code :
il illustre l'interface mais n'est pas destiné à être scanné.

Deux fenêtres :
  1) "Kiosque étudiant" -> parcours complet de la demande (écran principal)
  2) "Administration"   -> tableau de bord, gestion des statuts des demandes
     (accessible via le lien discret "Mode Administration" sur l'accueil)

Dépendances :  pip install customtkinter pillow
Lancement    :  python guichet_administratif.py
===============================================================================
"""

import random
import itertools
from datetime import datetime

import customtkinter as ctk
from PIL import Image, ImageDraw

# ==============================================================================
# 1. CONFIGURATION GENERALE / PALETTE
# ==============================================================================
ctk.set_appearance_mode("light")

BG          = "#F2F5FA"   # fond général
CARD_BG     = "#FFFFFF"   # fond des cartes
NAVY        = "#0B2A5B"   # bleu marine (headers/footers de marque)
NAVY_SOFT   = "#123B82"
BLUE        = "#2F6FED"   # bleu principal (actions)
BLUE_HOVER  = "#1E52C4"
BLUE_SOFT   = "#E9F0FF"   # fond des icônes / badges bleu clair
GREEN       = "#22C55E"
GREEN_HOVER = "#17A34A"
GREEN_SOFT  = "#E7FBEF"
TEXT_DARK   = "#101B33"
TEXT_MUTED  = "#67728C"
TEXT_LIGHT  = "#C7D3F0"   # texte clair sur fond navy
BORDER      = "#E4E8F2"
ORANGE      = "#F59E0B"
ORANGE_SOFT = "#FFF6E5"

FONT_FAMILY = "Segoe UI"


def F(size, weight="normal"):
    """Raccourci pour créer une police cohérente dans toute l'application."""
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


# ==============================================================================
# 2. DONNEES SIMULEES (en mémoire uniquement)
# ==============================================================================
ETUDIANT = {
    "nom": "NADA RED",
    "cne": "P2104521",
    "filiere": "Master ISE",
    "niveau": "1ère année",
    "email": "nada.red@etu.ac.ma",
    "telephone": "06 12 34 56 78",
    "initiales": "NR",
}

# "code" remplace l'ancienne icône emoji par un court monogramme texte
DOCUMENTS = [
    {"nom": "Relevé de notes",              "desc": "Demande de relevé de notes",           "code": "REL"},
    {"nom": "Attestation de scolarité",     "desc": "Demande d'attestation de scolarité",   "code": "SCO"},
    {"nom": "Attestation de réussite",      "desc": "Demande d'attestation de réussite",    "code": "REU"},
    {"nom": "Autre document administratif", "desc": "Autre type de document",               "code": "AUT"},
]

# Les 5 étapes du traitement d'une demande, utilisées à la fois pour la
# frise de suivi étudiant et pour le tableau de bord administrateur.
ETAPES_SUIVI = [
    "Enregistrée",
    "En cours de traitement",
    "Document prêt",
    "Document signé",
    "Disponible pour retrait",
]

# Message contextuel affiché dans le bandeau "statut actuel" selon l'étape
STATUT_DETAIL = {
    0: "Votre demande a bien été enregistrée par nos services.",
    1: "Votre dossier est actuellement en cours de traitement.",
    2: "Document prêt, en attente de signature.",
    3: "Document signé, préparation en vue du retrait.",
    4: "Votre document est disponible au retrait.",
}

# Délai estimé affiché selon l'étape en cours
STATUT_ESTIMATION = {
    0: "Traitement sous 1 à 2 jours ouvrables",
    1: "Traitement en cours",
    2: "Disponible sous 24 heures",
    3: "Disponible sous quelques heures",
    4: "Prêt pour le retrait immédiat",
}

STATUT_COULEUR = {
    0: (BLUE, BLUE_SOFT),
    1: (ORANGE, ORANGE_SOFT),
    2: (BLUE, BLUE_SOFT),
    3: (BLUE, BLUE_SOFT),
    4: (GREEN, GREEN_SOFT),
}

# Registre central des demandes -> partagé entre le kiosque et l'admin
DEMANDES = {}
_id_counter = itertools.count(4521)  # démarre à 004521 pour coller à la démo


def creer_demande(document_nom):
    """Crée une nouvelle demande simulée et retourne son numéro de suivi."""
    now = datetime.now()
    numero = f"DEM-{now.year}-{next(_id_counter):06d}"
    DEMANDES[numero] = {
        "etudiant": ETUDIANT["nom"],
        "document": document_nom,
        "date": now.strftime("%d/%m/%Y"),
        "heure": now.strftime("%H:%M"),
        "statut_index": 0,
    }
    return numero


def horodatage():
    now = datetime.now()
    return now.strftime("%d/%m/%Y"), now.strftime("%H:%M")


# ==============================================================================
# 3. GENERATION D'UN VISUEL DE CODE QR (SIMULATION)
# ==============================================================================
def generer_image_qr_simulee(contenu, taille=180, modules=25):
    """
    Construit une image ayant l'apparence d'un QR code, à but purement
    illustratif : ce prototype n'utilise aucune librairie de génération de
    QR code réelle. Le motif est calculé à partir de 'contenu' (le numéro
    de suivi), ce qui garantit qu'un même numéro produit toujours le même
    visuel, mais le résultat n'est PAS scannable par un lecteur de QR code.
    """
    case = taille // modules
    cote = case * modules
    image = Image.new("RGB", (cote, cote), "white")
    dessin = ImageDraw.Draw(image)

    # Générateur pseudo-aléatoire mais reproductible (même texte -> même motif)
    generateur = random.Random(contenu)
    for ligne in range(modules):
        for colonne in range(modules):
            if generateur.random() > 0.5:
                x0, y0 = colonne * case, ligne * case
                dessin.rectangle([x0, y0, x0 + case, y0 + case], fill="black")

    # Les QR codes réels comportent 3 grands repères carrés dans les coins :
    # on les redessine par-dessus la grille aléatoire pour l'aspect visuel.
    def repere(x, y):
        dessin.rectangle([x, y, x + 7 * case, y + 7 * case], fill="black")
        dessin.rectangle([x + case, y + case, x + 6 * case, y + 6 * case], fill="white")
        dessin.rectangle([x + 2 * case, y + 2 * case, x + 5 * case, y + 5 * case], fill="black")

    repere(0, 0)
    repere(cote - 7 * case, 0)
    repere(0, cote - 7 * case)

    return image


# ==============================================================================
# 4. COMPOSANTS REUTILISABLES
# ==============================================================================
class IconeCarte(ctk.CTkFrame):
    """Petit pictogramme de carte étudiante, dessiné avec des widgets simples
    (aucune image ni emoji), utilisé sur l'accueil et l'écran de lecture RFID."""

    def __init__(self, master, taille=64):
        super().__init__(master, width=int(taille * 1.5), height=taille,
                          corner_radius=10, fg_color="white", border_width=2,
                          border_color=BLUE)
        self.pack_propagate(False)
        bandeau = ctk.CTkFrame(self, height=int(taille * 0.28), corner_radius=0, fg_color=BLUE)
        bandeau.pack(fill="x", side="top")
        lignes = ctk.CTkFrame(self, fg_color="transparent")
        lignes.pack(fill="x", padx=10, pady=(8, 0))
        for largeur in (0.6, 0.4):
            barre = ctk.CTkFrame(lignes, height=6, corner_radius=3, fg_color=BLUE_SOFT)
            barre.pack(fill="x", pady=3)
            barre.configure(width=int(taille * 1.5 * largeur))


class BarreMarque(ctk.CTkFrame):
    """En-tête navy complet (logo + titre + sous-titre + statuts), utilisé sur
    l'écran d'accueil et l'écran identification/choix."""

    def __init__(self, master, titre, sous_titre, on_logout=None):
        super().__init__(master, fg_color=NAVY, height=72, corner_radius=0)
        self.pack_propagate(False)

        gauche = ctk.CTkFrame(self, fg_color="transparent")
        gauche.pack(side="left", padx=22, pady=10)
        logo = ctk.CTkFrame(gauche, width=46, height=46, corner_radius=12, fg_color="white")
        logo.pack(side="left")
        logo.pack_propagate(False)
        ctk.CTkLabel(logo, text="GA", font=F(15, "bold"), text_color=NAVY).place(relx=0.5, rely=0.5, anchor="center")

        textes = ctk.CTkFrame(gauche, fg_color="transparent")
        textes.pack(side="left", padx=12)
        ctk.CTkLabel(textes, text=titre, font=F(17, "bold"), text_color="white").pack(anchor="w")
        ctk.CTkLabel(textes, text=sous_titre, font=F(11), text_color=TEXT_LIGHT).pack(anchor="w")

        droite = ctk.CTkFrame(self, fg_color="transparent")
        droite.pack(side="right", padx=22)

        if on_logout is not None:
            ctk.CTkButton(droite, text="Se déconnecter", font=F(11, "bold"),
                          fg_color="transparent", border_width=1, border_color=TEXT_LIGHT,
                          text_color="white", hover_color=NAVY_SOFT, corner_radius=8,
                          width=130, height=28, command=on_logout).pack(side="left", padx=(0, 20))

        statut_box = ctk.CTkFrame(droite, fg_color="transparent")
        statut_box.pack(side="left", padx=(0, 20))
        # point vert réalisé avec un vrai widget coloré (fiable sur toutes les polices)
        point = ctk.CTkFrame(statut_box, width=9, height=9, corner_radius=5, fg_color=GREEN)
        point.pack(side="left", pady=1)
        ctk.CTkLabel(statut_box, text="En ligne", font=F(11, "bold"), text_color=GREEN).pack(
            side="left", padx=(6, 0))

        self.lbl_date = ctk.CTkLabel(droite, text="", font=F(11), text_color=TEXT_LIGHT)
        self.lbl_date.pack(side="left", padx=(0, 14))
        self.lbl_heure = ctk.CTkLabel(droite, text="", font=F(11, "bold"), text_color="white")
        self.lbl_heure.pack(side="left")
        self._tick()

    def _tick(self):
        d, h = horodatage()
        self.lbl_date.configure(text=d)
        self.lbl_heure.configure(text=h)
        self.after(1000, self._tick)


class BarrePage(ctk.CTkFrame):
    """En-tête clair et compact (retour + titre) pour les écrans secondaires
    (lecture RFID, confirmation, suivi)."""

    def __init__(self, master, titre, on_back, on_logout=None):
        super().__init__(master, fg_color=CARD_BG, height=54, corner_radius=0, border_width=0)
        self.pack_propagate(False)
        ligne = ctk.CTkFrame(self, fg_color="transparent")
        ligne.pack(fill="both", expand=True, padx=20)

        gauche = ctk.CTkFrame(ligne, fg_color="transparent")
        gauche.pack(side="left", pady=10)
        ctk.CTkButton(gauche, text="< Retour", font=F(12, "bold"), fg_color="transparent",
                      hover_color=BORDER, text_color=TEXT_MUTED, width=80, height=28,
                      command=on_back).pack(side="left")
        ctk.CTkLabel(gauche, text=titre, font=F(14, "bold"), text_color=NAVY).pack(side="left", padx=(14, 0))

        droite = ctk.CTkFrame(ligne, fg_color="transparent")
        droite.pack(side="right")
        if on_logout is not None:
            ctk.CTkButton(droite, text="Se déconnecter", font=F(11, "bold"),
                          fg_color="transparent", border_width=1, border_color=BORDER,
                          text_color=TEXT_MUTED, hover_color=BORDER, corner_radius=8,
                          width=130, height=28, command=on_logout).pack(side="left", padx=(0, 16))
        self.lbl_date = ctk.CTkLabel(droite, text="", font=F(11), text_color=TEXT_MUTED)
        self.lbl_date.pack(side="left", padx=(0, 12))
        self.lbl_heure = ctk.CTkLabel(droite, text="", font=F(11, "bold"), text_color=TEXT_DARK)
        self.lbl_heure.pack(side="left")
        self._tick()

        sep = ctk.CTkFrame(self, height=1, fg_color=BORDER, corner_radius=0)
        sep.pack(fill="x", side="bottom")

    def _tick(self):
        d, h = horodatage()
        self.lbl_date.configure(text=d)
        self.lbl_heure.configure(text=h)
        self.after(1000, self._tick)


class PiedNavy(ctk.CTkFrame):
    """Pied de page navy (écran d'accueil)."""

    def __init__(self, master, gauche_txt, droite_txt):
        super().__init__(master, fg_color=NAVY, height=38, corner_radius=0)
        self.pack_propagate(False)
        ctk.CTkLabel(self, text=gauche_txt, font=F(10), text_color=TEXT_LIGHT).pack(side="left", padx=20)
        ctk.CTkLabel(self, text=droite_txt, font=F(10), text_color=TEXT_LIGHT).pack(side="right", padx=20)


class BarreNav(ctk.CTkFrame):
    """Barre de navigation inférieure (style app), purement décorative pour la démo."""

    def __init__(self, master, app, actif="accueil"):
        super().__init__(master, fg_color=NAVY, height=46, corner_radius=0)
        self.pack_propagate(False)
        items = [
            ("accueil", "Accueil"),
            ("suivi", "Suivi de ma demande"),
            ("demandes", "Mes demandes"),
            ("aide", "Besoin d'aide"),
        ]
        conteneur = ctk.CTkFrame(self, fg_color="transparent")
        conteneur.place(relx=0.5, rely=0.5, anchor="center")
        for cle, label in items:
            couleur = "white" if cle == actif else TEXT_LIGHT
            btn = ctk.CTkButton(conteneur, text=label, font=F(11, "bold" if cle == actif else "normal"),
                                fg_color="transparent", hover_color=NAVY_SOFT, text_color=couleur,
                                height=32, corner_radius=8,
                                command=lambda c=cle: self._naviguer(app, c))
            btn.pack(side="left", padx=10)

    def _naviguer(self, app, cle):
        # Important : cette barre ne doit jamais déconnecter l'étudiant.
        # "Accueil" ici renvoie à l'écran d'identification/choix du document
        # (l'espace de travail de l'étudiant), pas à l'écran public d'entrée
        # du kiosque. Seul le bouton "Se déconnecter" termine la session.
        if cle == "accueil":
            app.afficher("IdentificationChoix")
        elif cle == "suivi" and app.demande_active:
            app.afficher("Suivi")
        # "demandes" et "aide" sont décoratifs dans ce prototype


class BreadCrumb(ctk.CTkFrame):
    """Fil d'Ariane à 4 étapes du parcours étudiant."""

    ETAPES = ["Identification", "Choix du document", "Confirmation", "Suivi"]

    def __init__(self, master, etape_active=1):
        super().__init__(master, fg_color=CARD_BG, height=48, corner_radius=0)
        self.pack_propagate(False)
        conteneur = ctk.CTkFrame(self, fg_color="transparent")
        conteneur.place(relx=0.5, rely=0.5, anchor="center")

        for i, nom in enumerate(self.ETAPES, start=1):
            actif = i == etape_active
            fait = i < etape_active
            couleur = GREEN if fait else (BLUE if actif else BORDER)
            texte_c = TEXT_DARK if (actif or fait) else TEXT_MUTED
            pastille = ctk.CTkFrame(conteneur, width=24, height=24, corner_radius=12, fg_color=couleur)
            pastille.pack(side="left")
            pastille.pack_propagate(False)
            symb = "V" if fait else str(i)
            ctk.CTkLabel(pastille, text=symb, font=F(11, "bold"), text_color="white").place(
                relx=0.5, rely=0.5, anchor="center")
            ctk.CTkLabel(conteneur, text=nom, font=F(12, "bold" if actif else "normal"),
                         text_color=texte_c).pack(side="left", padx=(6, 0))
            if i < len(self.ETAPES):
                ctk.CTkFrame(conteneur, width=40, height=2, fg_color=BORDER).pack(side="left", padx=10)
        sep = ctk.CTkFrame(self, height=1, fg_color=BORDER, corner_radius=0)
        sep.pack(fill="x", side="bottom")


class CarteDocument(ctk.CTkFrame):
    """Carte cliquable représentant un type de document (icône = monogramme texte)."""

    def __init__(self, master, doc, on_select):
        super().__init__(master, corner_radius=14, fg_color=CARD_BG,
                          border_width=1, border_color=BORDER, height=64)
        self.doc = doc
        self.on_select = on_select
        self.selected = False
        self.pack_propagate(False)

        contenu = ctk.CTkFrame(self, fg_color="transparent")
        contenu.pack(fill="both", expand=True, padx=14, pady=8)

        self.icone_box = ctk.CTkFrame(contenu, width=42, height=42, corner_radius=10, fg_color=BLUE_SOFT)
        self.icone_box.pack(side="left")
        self.icone_box.pack_propagate(False)
        self.icone_lbl = ctk.CTkLabel(self.icone_box, text=doc["code"], font=F(11, "bold"), text_color=BLUE)
        self.icone_lbl.place(relx=0.5, rely=0.5, anchor="center")

        textes = ctk.CTkFrame(contenu, fg_color="transparent")
        textes.pack(side="left", padx=12, fill="both", expand=True)
        ctk.CTkLabel(textes, text=doc["nom"], font=F(13, "bold"), text_color=TEXT_DARK,
                     anchor="w").pack(anchor="w")
        ctk.CTkLabel(textes, text=doc["desc"], font=F(11), text_color=TEXT_MUTED,
                     anchor="w").pack(anchor="w")

        self.chevron = ctk.CTkLabel(contenu, text=">", font=F(16, "bold"), text_color=TEXT_MUTED)
        self.chevron.pack(side="right")

        for widget in (self, contenu, self.icone_box, textes, self.chevron):
            widget.bind("<Button-1>", lambda e: self.on_select(self))
        for w in textes.winfo_children():
            w.bind("<Button-1>", lambda e: self.on_select(self))

    def set_selected(self, state):
        self.selected = state
        if state:
            self.configure(border_color=BLUE, border_width=2, fg_color=BLUE_SOFT)
            self.chevron.configure(text="V", text_color=BLUE)
        else:
            self.configure(border_color=BORDER, border_width=1, fg_color=CARD_BG)
            self.chevron.configure(text=">", text_color=TEXT_MUTED)


class StepperHorizontal(ctk.CTkFrame):
    """
    Frise horizontale des étapes de traitement, utilisée dans l'écran de
    suivi. Les widgets sont créés une seule fois puis simplement reconfigurés
    lorsqu'une étape change, afin d'éviter tout clignotement à l'écran.
    """

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.noeuds = []  # liste de (pastille, label_titre) dans l'ordre des étapes

        for i, etape in enumerate(ETAPES_SUIVI):
            bloc = ctk.CTkFrame(self, fg_color="transparent")
            bloc.pack(side="left", expand=True, fill="x")

            pastille = ctk.CTkFrame(bloc, width=34, height=34, corner_radius=17, fg_color=BORDER)
            pastille.pack()
            pastille.pack_propagate(False)
            symb = ctk.CTkLabel(pastille, text=str(i + 1), font=F(13, "bold"), text_color=TEXT_MUTED)
            symb.place(relx=0.5, rely=0.5, anchor="center")

            titre = ctk.CTkLabel(bloc, text=etape, font=F(10, "bold"), text_color=TEXT_MUTED,
                                  wraplength=110, justify="center")
            titre.pack(pady=(6, 0))

            self.noeuds.append((pastille, symb, titre))

            if i < len(ETAPES_SUIVI) - 1:
                ctk.CTkFrame(self, height=2, fg_color=BORDER).pack(side="left", fill="x", expand=True,
                                                                    pady=(17, 0))

    def mettre_a_jour(self, index_courant):
        """Colore les pastilles déjà franchies, l'étape en cours et les étapes à venir."""
        for i, (pastille, symb, titre) in enumerate(self.noeuds):
            if i < index_courant:
                pastille.configure(fg_color=GREEN)
                symb.configure(text="V", text_color="white")
                titre.configure(text_color=TEXT_DARK)
            elif i == index_courant:
                couleur, _ = STATUT_COULEUR[i]
                pastille.configure(fg_color=couleur)
                symb.configure(text=str(i + 1), text_color="white")
                titre.configure(text_color=couleur)
            else:
                pastille.configure(fg_color=BORDER)
                symb.configure(text=str(i + 1), text_color=TEXT_MUTED)
                titre.configure(text_color=TEXT_MUTED)


# ==============================================================================
# 5. FENETRE PRINCIPALE : KIOSQUE ETUDIANT
# ==============================================================================
class Kiosque(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Guichet Administratif Interactif")
        self.geometry("1180x760")
        self.minsize(1024, 680)
        self.configure(fg_color=BG)

        # La fenêtre s'ouvre agrandie pour occuper l'écran disponible : sur un
        # écran plus petit que 1180x760, une taille fixe couperait le bas de
        # l'interface (boutons inaccessibles). "zoomed" adapte la fenêtre à
        # la résolution réelle de l'utilisateur. Certains systèmes (macOS,
        # certains gestionnaires de fenêtres Linux) ne supportent pas cet
        # état : on l'ignore alors silencieusement.
        try:
            self.state("zoomed")
        except Exception:
            pass

        self.demande_active = None
        self.doc_selectionne = None
        self.fenetre_admin = None

        self.container = ctk.CTkFrame(self, fg_color=BG)
        self.container.pack(fill="both", expand=True)

        self.frames = {}
        for F_class in (Accueil, LectureRFID, IdentificationChoix, Confirmation, Suivi):
            frame = F_class(self.container, self)
            self.frames[F_class.__name__] = frame
            frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.afficher("Accueil")

    def afficher(self, nom_frame):
        frame = self.frames[nom_frame]
        frame.tkraise()
        if hasattr(frame, "on_show"):
            frame.on_show()

    def ouvrir_admin(self):
        if self.fenetre_admin is None or not self.fenetre_admin.winfo_exists():
            self.fenetre_admin = AdminWindow(self)
        else:
            self.fenetre_admin.focus()

    def deconnexion(self):
        """Termine la session de l'étudiant et revient à l'écran d'accueil."""
        self.demande_active = None
        self.doc_selectionne = None
        self.afficher("Accueil")


# ==============================================================================
# 6. ECRAN 1 : ACCUEIL
# ==============================================================================
class Accueil(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color=BG)
        self.app = app

        BarreMarque(self, "GUICHET ADMINISTRATIF INTERACTIF", "Votre demande, notre priorité").pack(fill="x")

        centre = ctk.CTkFrame(self, fg_color="transparent")
        centre.place(relx=0.5, rely=0.46, anchor="center")

        anneau = ctk.CTkFrame(centre, width=200, height=200, corner_radius=100,
                              fg_color=BLUE_SOFT, border_width=2, border_color="#D7E4FF")
        anneau.pack(pady=(0, 26))
        anneau.pack_propagate(False)
        IconeCarte(anneau, taille=64).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(centre, text="Veuillez présenter votre carte étudiante", font=F(22, "bold"),
                     text_color=TEXT_DARK).pack()
        ctk.CTkLabel(centre, text="sur le lecteur RFID ci-dessous", font=F(13),
                     text_color=TEXT_MUTED).pack(pady=(2, 18))

        points = ctk.CTkFrame(centre, fg_color="transparent")
        points.pack(pady=(0, 26))
        for i in range(3):
            couleur = BLUE if i == 0 else BORDER
            ctk.CTkFrame(points, width=8, height=8, corner_radius=4, fg_color=couleur).pack(side="left", padx=4)

        # bouton d'action principal (démarre la simulation RFID)
        ctk.CTkButton(centre, text="Présenter la carte (simulation)", font=F(13, "bold"),
                      fg_color=BLUE, hover_color=BLUE_HOVER, corner_radius=10, width=320, height=42,
                      command=lambda: app.afficher("LectureRFID")).pack()

        # accès à l'administration, juste sous le bouton principal
        ctk.CTkButton(centre, text="Mode Administration", font=F(11, "bold"),
                      fg_color="transparent", border_width=1, border_color=BORDER,
                      text_color=TEXT_MUTED, hover_color=BORDER, corner_radius=10,
                      width=320, height=36, command=app.ouvrir_admin).pack(pady=(10, 0))

        PiedNavy(self, "Faculté des Sciences - Borne 01", "Sécurisé par l'Université").pack(
            fill="x", side="bottom")


# ==============================================================================
# 7. ECRAN 2 : SIMULATION RFID
# ==============================================================================
class LectureRFID(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color=BG)
        self.app = app

        self.barre = BarrePage(self, "LECTURE DE LA CARTE", lambda: app.afficher("Accueil"))
        self.barre.pack(fill="x")

        centre = ctk.CTkFrame(self, fg_color="transparent")
        centre.place(relx=0.5, rely=0.46, anchor="center")

        self.anneau = ctk.CTkFrame(centre, width=170, height=170, corner_radius=85, fg_color=BLUE_SOFT)
        self.anneau.pack(pady=(0, 22))
        self.anneau.pack_propagate(False)
        self.icone_carte = IconeCarte(self.anneau, taille=54)
        self.icone_carte.place(relx=0.5, rely=0.5, anchor="center")

        self.statut = ctk.CTkLabel(centre, text="Lecture de la carte en cours...", font=F(19, "bold"),
                                    text_color=TEXT_DARK)
        self.statut.pack()
        ctk.CTkLabel(centre, text="Veuillez patienter", font=F(12), text_color=TEXT_MUTED).pack(pady=(2, 18))

        self.progress = ctk.CTkProgressBar(centre, width=340, height=10, corner_radius=6,
                                           fg_color=BORDER, progress_color=BLUE)
        self.progress.pack()
        self.lbl_pct = ctk.CTkLabel(centre, text="0%", font=F(11, "bold"), text_color=TEXT_MUTED)
        self.lbl_pct.pack(pady=(6, 20))

        info = ctk.CTkFrame(centre, fg_color=BLUE_SOFT, corner_radius=12)
        info.pack(fill="x")
        ligne = ctk.CTkFrame(info, fg_color="transparent")
        ligne.pack(padx=16, pady=10)
        ctk.CTkLabel(ligne, text="Ne retirez pas votre carte jusqu'à la fin de la lecture.",
                     font=F(11), text_color=TEXT_DARK).pack()

    def on_show(self):
        self.statut.configure(text="Lecture de la carte en cours...", text_color=TEXT_DARK)
        self.icone_carte.configure(border_color=BLUE)
        self.progress.set(0)
        self.lbl_pct.configure(text="0%")
        self._avancer(0)

    def _avancer(self, pct):
        # animation de progression (2 secondes au total)
        if pct >= 100:
            self._carte_reconnue()
            return
        self.progress.set(pct / 100)
        self.lbl_pct.configure(text=f"{pct}%")
        self._job = self.after(50, lambda: self._avancer(pct + 5))

    def _carte_reconnue(self):
        self.progress.set(1)
        self.lbl_pct.configure(text="100%")
        self.icone_carte.configure(border_color=GREEN)
        self.statut.configure(text="Carte reconnue !", text_color=GREEN)
        self.after(700, lambda: self.app.afficher("IdentificationChoix"))


# ==============================================================================
# 8. ECRAN 3 : IDENTIFICATION + CHOIX DU DOCUMENT (écran combiné)
# ==============================================================================
class IdentificationChoix(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color=BG)
        self.app = app
        self.cartes = []

        BarreMarque(self, "GUICHET ADMINISTRATIF INTERACTIF", "Votre demande, notre priorité",
                    on_logout=app.deconnexion).pack(fill="x")
        BreadCrumb(self, etape_active=2).pack(fill="x")

        corps = ctk.CTkFrame(self, fg_color="transparent")
        corps.pack(fill="both", expand=True, padx=24, pady=20)
        corps.grid_columnconfigure(0, weight=4)
        corps.grid_columnconfigure(1, weight=6)
        corps.grid_rowconfigure(0, weight=1)

        # ---- panneau gauche : identité de l'étudiant ----
        panneau_id = ctk.CTkFrame(corps, fg_color=CARD_BG, corner_radius=18, border_width=1, border_color=BORDER)
        panneau_id.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        badge = ctk.CTkFrame(panneau_id, fg_color="transparent")
        badge.pack(anchor="w", padx=20, pady=(20, 10))
        ctk.CTkLabel(badge, text="Identité vérifiée", font=F(12, "bold"), text_color=GREEN).pack()

        avatar = ctk.CTkFrame(panneau_id, width=96, height=96, corner_radius=48, fg_color=BLUE)
        avatar.pack(pady=(0, 12))
        avatar.pack_propagate(False)
        ctk.CTkLabel(avatar, text=ETUDIANT["initiales"], font=F(28, "bold"), text_color="white").place(
            relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(panneau_id, text=ETUDIANT["nom"], font=F(18, "bold"), text_color=TEXT_DARK).pack(pady=(0, 14))

        infos = ctk.CTkFrame(panneau_id, fg_color="transparent")
        infos.pack(fill="x", padx=22)
        champs = [
            ("CNE", ETUDIANT["cne"]),
            ("Filière", ETUDIANT["filiere"]),
            ("Niveau", ETUDIANT["niveau"]),
            ("Email", ETUDIANT["email"]),
            ("Téléphone", ETUDIANT["telephone"]),
        ]
        for label, val in champs:
            ligne = ctk.CTkFrame(infos, fg_color="transparent")
            ligne.pack(fill="x", pady=6)
            ctk.CTkLabel(ligne, text=label, font=F(11, "bold"), text_color=TEXT_MUTED,
                         width=78, anchor="w").pack(side="left")
            ctk.CTkLabel(ligne, text=f": {val}", font=F(11, "bold"), text_color=BLUE,
                         anchor="w", wraplength=170, justify="left").pack(side="left")

        ctk.CTkFrame(panneau_id, height=10, fg_color="transparent").pack()

        # ---- panneau droit : choix du document ----
        panneau_doc = ctk.CTkFrame(corps, fg_color=CARD_BG, corner_radius=18, border_width=1, border_color=BORDER)
        panneau_doc.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        entete = ctk.CTkFrame(panneau_doc, fg_color="transparent")
        entete.pack(fill="x", padx=24, pady=(24, 6))
        ctk.CTkLabel(entete, text="CHOISISSEZ LE DOCUMENT SOUHAITE", font=F(15, "bold"),
                     text_color=TEXT_DARK, anchor="w").pack(anchor="w")
        ctk.CTkLabel(entete, text="Sélectionnez le type de document que vous souhaitez demander",
                     font=F(11), text_color=TEXT_MUTED, anchor="w").pack(anchor="w")

        liste = ctk.CTkFrame(panneau_doc, fg_color="transparent")
        liste.pack(fill="both", expand=True, padx=24, pady=14)
        for doc in DOCUMENTS:
            c = CarteDocument(liste, doc, self._selectionner)
            c.pack(fill="x", pady=6)
            self.cartes.append(c)

        self.bouton_valider = ctk.CTkButton(
            panneau_doc, text="VALIDER MA DEMANDE", font=F(13, "bold"),
            fg_color=BORDER, text_color=TEXT_MUTED, hover_color=BORDER,
            corner_radius=10, height=46, state="disabled", command=self._valider)
        self.bouton_valider.pack(fill="x", padx=24, pady=(4, 24))

        BarreNav(self, app, actif="accueil").pack(fill="x", side="bottom")

    def _selectionner(self, carte):
        for c in self.cartes:
            c.set_selected(c is carte)
        self.app.doc_selectionne = carte.doc
        self.bouton_valider.configure(state="normal", fg_color=BLUE, text_color="white",
                                       hover_color=BLUE_HOVER)

    def _valider(self):
        doc = self.app.doc_selectionne
        numero = creer_demande(doc["nom"])
        self.app.demande_active = numero
        self.app.afficher("Confirmation")

    def on_show(self):
        for c in self.cartes:
            c.set_selected(False)
        self.app.doc_selectionne = None
        self.bouton_valider.configure(state="disabled", fg_color=BORDER, text_color=TEXT_MUTED,
                                       hover_color=BORDER)


# ==============================================================================
# 9. ECRAN 4 : CONFIRMATION (avec ticket + code QR)
# ==============================================================================
class Confirmation(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color=BG)
        self.app = app
        self.image_qr_ctk = None   # référence gardée pour éviter le garbage collection

        self.barre = BarrePage(self, "CONFIRMATION DE LA DEMANDE",
                               lambda: app.afficher("IdentificationChoix"),
                               on_logout=app.deconnexion)
        self.barre.pack(fill="x")
        BreadCrumb(self, etape_active=3).pack(fill="x")

        # Conteneur défilant : si le contenu est plus grand que la fenêtre
        # (petit écran, fenêtre redimensionnée), une barre de défilement
        # apparaît automatiquement au lieu de couper les boutons du bas.
        zone = ctk.CTkScrollableFrame(self, fg_color=BG)
        zone.pack(fill="both", expand=True)

        carte = ctk.CTkFrame(zone, fg_color=CARD_BG, corner_radius=20, width=480,
                             border_width=1, border_color=BORDER)
        carte.pack(pady=24)

        contenu = ctk.CTkFrame(carte, fg_color="transparent")
        contenu.pack(padx=36, pady=24)

        rond = ctk.CTkFrame(contenu, width=72, height=72, corner_radius=36, fg_color=GREEN)
        rond.pack(pady=(0, 12))
        rond.pack_propagate(False)
        ctk.CTkLabel(rond, text="V", font=F(30, "bold"), text_color="white").place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(contenu, text="Demande enregistrée avec succès", font=F(16, "bold"),
                     text_color=GREEN).pack()
        ctk.CTkLabel(contenu, text="Un e-mail de confirmation vous a été envoyé", font=F(11),
                     text_color=TEXT_MUTED).pack(pady=(2, 18))

        # ---- ticket : numéro de suivi + document ----
        ticket = ctk.CTkFrame(contenu, fg_color="#F7F9FD", corner_radius=14)
        ticket.pack(fill="x")

        bloc_num = ctk.CTkFrame(ticket, fg_color="transparent")
        bloc_num.pack(fill="x", padx=20, pady=(16, 4))
        ctk.CTkLabel(bloc_num, text="NUMERO DE SUIVI", font=F(10, "bold"), text_color=TEXT_MUTED,
                     anchor="w").pack(anchor="w")
        self.lbl_numero = ctk.CTkLabel(bloc_num, text="", font=F(18, "bold"), text_color=NAVY, anchor="w")
        self.lbl_numero.pack(anchor="w")

        bloc_doc = ctk.CTkFrame(ticket, fg_color="transparent")
        bloc_doc.pack(fill="x", padx=20, pady=(4, 16))
        ctk.CTkLabel(bloc_doc, text="DOCUMENT", font=F(10, "bold"), text_color=TEXT_MUTED,
                     anchor="w").pack(anchor="w")
        self.lbl_document = ctk.CTkLabel(bloc_doc, text="", font=F(13, "bold"), text_color=TEXT_DARK, anchor="w")
        self.lbl_document.pack(anchor="w")

        # ---- code QR (simulation) ----
        self.zone_qr = ctk.CTkLabel(contenu, text="")
        self.zone_qr.pack(pady=12)

        ctk.CTkLabel(contenu, text="Conservez ce numéro ou ce code pour suivre votre demande depuis l'accueil",
                     font=F(10), text_color=TEXT_MUTED, wraplength=380, justify="center").pack()
        ctk.CTkLabel(contenu, text="(code fourni à titre d'illustration pour cette démonstration)",
                     font=F(9), text_color=TEXT_MUTED, wraplength=380, justify="center").pack(pady=(2, 18))

        # ---- boutons d'action ----
        boutons = ctk.CTkFrame(contenu, fg_color="transparent")
        boutons.pack()
        self.bouton_imprimer = ctk.CTkButton(
            boutons, text="Imprimer le ticket", font=F(12, "bold"),
            fg_color="transparent", border_width=2, border_color=NAVY, text_color=NAVY,
            hover_color=BLUE_SOFT, corner_radius=10, width=210, height=42,
            command=self._imprimer_ticket)
        self.bouton_imprimer.grid(row=0, column=0, padx=6)
        ctk.CTkButton(boutons, text="Retour à l'accueil", font=F(12, "bold"), fg_color=GREEN,
                      hover_color=GREEN_HOVER, corner_radius=10, width=210, height=42,
                      command=lambda: app.afficher("IdentificationChoix")).grid(row=0, column=1, padx=6)

    def on_show(self):
        numero = self.app.demande_active
        d = DEMANDES[numero]
        self.lbl_numero.configure(text=numero)
        self.lbl_document.configure(text=d["document"])

        # génère (ou régénère) le visuel du code QR pour ce numéro de suivi
        image_pil = generer_image_qr_simulee(numero, taille=150)
        self.image_qr_ctk = ctk.CTkImage(light_image=image_pil, size=(150, 150))
        self.zone_qr.configure(image=self.image_qr_ctk)

        # réinitialise le bouton d'impression au cas où l'utilisateur revient sur l'écran
        self.bouton_imprimer.configure(text="Imprimer le ticket", state="normal")

    def _imprimer_ticket(self):
        """Simule l'envoi du ticket vers une imprimante (aucun matériel réel)."""
        self.bouton_imprimer.configure(text="Ticket envoyé à l'imprimante", state="disabled")
        self.after(1800, lambda: self.bouton_imprimer.configure(text="Imprimer le ticket", state="normal"))


# ==============================================================================
# 10. ECRAN 5 : SUIVI (frise horizontale des étapes)
# ==============================================================================
class Suivi(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color=BG)
        self.app = app
        self._last_index = -1

        self.barre = BarrePage(self, "SUIVI DE VOTRE DEMANDE",
                               lambda: app.afficher("IdentificationChoix"),
                               on_logout=app.deconnexion)
        self.barre.pack(fill="x")
        BreadCrumb(self, etape_active=4).pack(fill="x")

        # Conteneur défilant : garantit que les actions du bas restent
        # accessibles même si le contenu dépasse la hauteur de la fenêtre.
        corps = ctk.CTkScrollableFrame(self, fg_color=BG)
        corps.pack(fill="both", expand=True, padx=24, pady=18)

        # ---- ligne de titre + bouton actualiser ----
        entete = ctk.CTkFrame(corps, fg_color="transparent")
        entete.pack(fill="x", pady=(0, 14))
        bloc_titre = ctk.CTkFrame(entete, fg_color="transparent")
        bloc_titre.pack(side="left")
        ctk.CTkLabel(bloc_titre, text="Suivi de votre demande", font=F(16, "bold"),
                     text_color=TEXT_DARK, anchor="w").pack(anchor="w")
        self.lbl_sous_titre = ctk.CTkLabel(bloc_titre, text="", font=F(11), text_color=TEXT_MUTED, anchor="w")
        self.lbl_sous_titre.pack(anchor="w")

        self.bouton_rafraichir = ctk.CTkButton(
            entete, text="Rafraîchir", font=F(11, "bold"), fg_color=BLUE, hover_color=BLUE_HOVER,
            corner_radius=8, width=110, height=32, command=self._rafraichir_manuel)
        self.bouton_rafraichir.pack(side="right")

        # ---- frise horizontale des étapes ----
        panneau_frise = ctk.CTkFrame(corps, fg_color=CARD_BG, corner_radius=16,
                                     border_width=1, border_color=BORDER)
        panneau_frise.pack(fill="x", pady=(0, 14))
        self.frise = StepperHorizontal(panneau_frise)
        self.frise.pack(fill="x", padx=30, pady=24)

        # ---- bandeau "statut actuel" ----
        self.panneau_statut = ctk.CTkFrame(corps, corner_radius=14)
        self.panneau_statut.pack(fill="x", pady=(0, 14))
        contenu_statut = ctk.CTkFrame(self.panneau_statut, fg_color="transparent")
        contenu_statut.pack(fill="x", padx=20, pady=14)
        ctk.CTkLabel(contenu_statut, text="STATUT ACTUEL", font=F(10, "bold"),
                     text_color=TEXT_MUTED, anchor="w").pack(anchor="w")
        self.lbl_statut_titre = ctk.CTkLabel(contenu_statut, text="", font=F(14, "bold"), anchor="w")
        self.lbl_statut_titre.pack(anchor="w")
        self.lbl_statut_detail = ctk.CTkLabel(contenu_statut, text="", font=F(11), text_color=TEXT_MUTED, anchor="w")
        self.lbl_statut_detail.pack(anchor="w", pady=(2, 0))
        self.lbl_estimation = ctk.CTkLabel(contenu_statut, text="", font=F(10, "bold"), anchor="w")
        self.lbl_estimation.pack(anchor="w", pady=(6, 0))

        # ---- zone basse : informations + actions ----
        bas = ctk.CTkFrame(corps, fg_color="transparent")
        bas.pack(fill="both", expand=True)
        bas.grid_columnconfigure(0, weight=6)
        bas.grid_columnconfigure(1, weight=4)
        bas.grid_rowconfigure(0, weight=1)

        panneau_info = ctk.CTkFrame(bas, fg_color=CARD_BG, corner_radius=16,
                                    border_width=1, border_color=BORDER)
        panneau_info.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        ctk.CTkLabel(panneau_info, text="Informations", font=F(14, "bold"), text_color=TEXT_DARK,
                     anchor="w").pack(fill="x", padx=20, pady=(20, 10))
        self.champs_info = {}
        for cle in ["Document demandé", "Étudiant", "CNE", "Filière"]:
            l = ctk.CTkFrame(panneau_info, fg_color="transparent")
            l.pack(fill="x", padx=20, pady=4)
            ctk.CTkLabel(l, text=cle, font=F(11), text_color=TEXT_MUTED, anchor="w").pack(anchor="w")
            v = ctk.CTkLabel(l, text="", font=F(12, "bold"), text_color=TEXT_DARK, anchor="w")
            v.pack(anchor="w")
            self.champs_info[cle] = v

        panneau_actions = ctk.CTkFrame(bas, fg_color=CARD_BG, corner_radius=16,
                                       border_width=1, border_color=BORDER)
        panneau_actions.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        ctk.CTkLabel(panneau_actions, text="Actions", font=F(14, "bold"), text_color=TEXT_DARK,
                     anchor="w").pack(fill="x", padx=20, pady=(20, 10))

        self.bouton_imprimer = ctk.CTkButton(
            panneau_actions, text="Imprimer le ticket", font=F(11, "bold"),
            fg_color="transparent", border_width=2, border_color=NAVY, text_color=NAVY,
            hover_color=BLUE_SOFT, corner_radius=10, height=38, command=self._imprimer_ticket)
        self.bouton_imprimer.pack(fill="x", padx=20, pady=(0, 8))

        # Bouton de démonstration : permet de faire avancer manuellement le
        # statut de la demande sans attendre l'administration réelle.
        self.bouton_suivant = ctk.CTkButton(
            panneau_actions, text="Simuler l'étape suivante", font=F(11, "bold"),
            fg_color=BLUE, hover_color=BLUE_HOVER, corner_radius=10, height=38,
            command=self._etape_suivante)
        self.bouton_suivant.pack(fill="x", padx=20, pady=(0, 14))

        aide = ctk.CTkFrame(panneau_actions, fg_color=BLUE_SOFT, corner_radius=12)
        aide.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkLabel(aide, text="Besoin d'aide ? Contactez le service Scolarité.",
                     font=F(10), text_color=TEXT_DARK, wraplength=220, justify="left").pack(padx=12, pady=10)

        BarreNav(self, app, actif="suivi").pack(fill="x", side="bottom")

    def on_show(self):
        self._last_index = -1
        self._rafraichir()
        self._poll()

    def _poll(self):
        # rafraîchissement automatique tant que cet écran est affiché
        if self.app.frames["Suivi"] is self and self.winfo_ismapped():
            self._rafraichir()
        self.after(800, self._poll)

    def _rafraichir_manuel(self):
        """Réaction visuelle du bouton 'Rafraîchir' cliqué par l'utilisateur."""
        self.bouton_rafraichir.configure(text="Actualisation...", state="disabled")
        self._rafraichir()
        self.after(500, lambda: self.bouton_rafraichir.configure(text="Rafraîchir", state="normal"))

    def _rafraichir(self):
        numero = self.app.demande_active
        if numero is None or numero not in DEMANDES:
            return
        d = DEMANDES[numero]
        idx = d["statut_index"]

        self.lbl_sous_titre.configure(text=f"N° {numero}  -  {ETUDIANT['nom']}")
        self.champs_info["Document demandé"].configure(text=d["document"])
        self.champs_info["Étudiant"].configure(text=ETUDIANT["nom"])
        self.champs_info["CNE"].configure(text=ETUDIANT["cne"])
        self.champs_info["Filière"].configure(text=ETUDIANT["filiere"])

        if idx == self._last_index:
            return
        self._last_index = idx

        self.frise.mettre_a_jour(idx)

        couleur, fond = STATUT_COULEUR[idx]
        self.panneau_statut.configure(fg_color=fond)
        self.lbl_statut_titre.configure(text=ETAPES_SUIVI[idx], text_color=couleur)
        self.lbl_statut_detail.configure(text=STATUT_DETAIL[idx])
        self.lbl_estimation.configure(text=f"Estimation : {STATUT_ESTIMATION[idx]}", text_color=couleur)

        if idx >= len(ETAPES_SUIVI) - 1:
            self.bouton_suivant.configure(state="disabled", text="Processus terminé",
                                           fg_color=BORDER, text_color=TEXT_MUTED)
        else:
            self.bouton_suivant.configure(state="normal", text="Simuler l'étape suivante",
                                           fg_color=BLUE, text_color="white")

    def _etape_suivante(self):
        numero = self.app.demande_active
        if numero and DEMANDES[numero]["statut_index"] < len(ETAPES_SUIVI) - 1:
            DEMANDES[numero]["statut_index"] += 1
            self._last_index = -1
            self._rafraichir()

    def _imprimer_ticket(self):
        """Simule l'envoi du ticket vers une imprimante (aucun matériel réel)."""
        self.bouton_imprimer.configure(text="Ticket envoyé à l'imprimante", state="disabled")
        self.after(1800, lambda: self.bouton_imprimer.configure(text="Imprimer le ticket", state="normal"))


# ==============================================================================
# 11. FENETRE ADMINISTRATION (tableau de bord)
# ==============================================================================
class AdminWindow(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Administration - Guichet Universitaire")
        self.geometry("980x640")
        self.configure(fg_color=BG)

        entete = ctk.CTkFrame(self, fg_color=NAVY, height=64, corner_radius=0)
        entete.pack(fill="x")
        entete.pack_propagate(False)
        ctk.CTkLabel(entete, text="TABLEAU DE BORD ADMINISTRATION", font=F(15, "bold"),
                     text_color="white").pack(side="left", padx=24)

        # ---- cartes statistiques (créées UNE SEULE FOIS, puis juste mises à jour) ----
        self.zone_stats = ctk.CTkFrame(self, fg_color="transparent")
        self.zone_stats.pack(fill="x", padx=20, pady=(18, 8))
        self.lbl_attente = self._stat_card(self.zone_stats, "Demandes en attente", BLUE, BLUE_SOFT)
        self.lbl_traitement = self._stat_card(self.zone_stats, "En traitement", ORANGE, ORANGE_SOFT)
        self.lbl_pretes = self._stat_card(self.zone_stats, "Documents prêts", GREEN, GREEN_SOFT)

        # ---- tableau des demandes ----
        ctk.CTkLabel(self, text="Dernières demandes", font=F(13, "bold"), text_color=TEXT_DARK,
                     anchor="w").pack(fill="x", padx=24, pady=(10, 4))
        self.zone = ctk.CTkScrollableFrame(self, fg_color=BG)
        self.zone.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        self.lbl_vide = ctk.CTkLabel(self.zone, text="Aucune demande pour le moment.",
                                     font=F(12), text_color=TEXT_MUTED)

        self._lignes = {}        # num -> dict de widgets de la ligne
        self._ordre_connu = []   # dernier ordre des clés affichées
        self._refresh()

    def _stat_card(self, parent, label, couleur, fond):
        """Crée une carte statistique une seule fois et retourne le label de valeur à mettre à jour."""
        carte = ctk.CTkFrame(parent, fg_color=fond, corner_radius=14, width=210, height=70)
        carte.pack(side="left", padx=8)
        carte.pack_propagate(False)
        lbl_valeur = ctk.CTkLabel(carte, text="0", font=F(20, "bold"), text_color=couleur)
        lbl_valeur.place(x=16, y=12)
        ctk.CTkLabel(carte, text=label, font=F(10), text_color=TEXT_MUTED).place(x=16, y=42)
        return lbl_valeur

    def _refresh(self):
        # 1) mise à jour des compteurs (juste le texte, pas de recréation)
        n_attente = sum(1 for d in DEMANDES.values() if d["statut_index"] == 0)
        n_traitement = sum(1 for d in DEMANDES.values() if 0 < d["statut_index"] < 4)
        n_pretes = sum(1 for d in DEMANDES.values() if d["statut_index"] >= 2)
        self.lbl_attente.configure(text=str(n_attente))
        self.lbl_traitement.configure(text=str(n_traitement))
        self.lbl_pretes.configure(text=str(n_pretes))

        # 2) liste des demandes, plus récentes en premier
        ordre_actuel = list(reversed(list(DEMANDES.keys())))

        if not ordre_actuel:
            self.lbl_vide.pack(pady=30)
        else:
            self.lbl_vide.pack_forget()

        if ordre_actuel != self._ordre_connu:
            # une nouvelle demande est apparue (ou l'ordre a changé) -> on reconstruit la liste
            for w in self._lignes.values():
                w["carte"].destroy()
            self._lignes = {}
            for num in ordre_actuel:
                self._lignes[num] = self._creer_ligne(num, DEMANDES[num])
            self._ordre_connu = ordre_actuel
        else:
            # rien de nouveau -> on met juste à jour le contenu de chaque ligne (pas de clignotement)
            for num in ordre_actuel:
                self._mettre_a_jour_ligne(num, DEMANDES[num])

        self.after(1000, self._refresh)

    def _creer_ligne(self, num, d):
        carte = ctk.CTkFrame(self.zone, fg_color=CARD_BG, corner_radius=14, border_width=1,
                              border_color=BORDER)
        carte.pack(fill="x", pady=5, padx=4)

        gauche = ctk.CTkFrame(carte, fg_color="transparent")
        gauche.pack(side="left", padx=16, pady=12, fill="x", expand=True)
        ctk.CTkLabel(gauche, text=f"{num}   -   {d['etudiant']}", font=F(13, "bold"),
                     text_color=TEXT_DARK, anchor="w").pack(anchor="w")
        ctk.CTkLabel(gauche, text=f"{d['document']}   ({d['date']} {d['heure']})",
                     font=F(11), text_color=TEXT_MUTED, anchor="w").pack(anchor="w")

        couleur, fond = STATUT_COULEUR[d["statut_index"]]
        badge = ctk.CTkLabel(gauche, text=ETAPES_SUIVI[d["statut_index"]], font=F(10, "bold"),
                             text_color=couleur, fg_color=fond, corner_radius=8)
        badge.pack(anchor="w", pady=(6, 0), ipadx=8, ipady=3)

        droite = ctk.CTkFrame(carte, fg_color="transparent")
        droite.pack(side="right", padx=16, pady=12)

        combo = ctk.CTkOptionMenu(droite, values=ETAPES_SUIVI, width=210,
                                   fg_color=BLUE, button_color=BLUE_HOVER,
                                   button_hover_color=NAVY)
        combo.set(ETAPES_SUIVI[d["statut_index"]])
        combo.pack(pady=4)

        def appliquer(numero=num, menu=combo):
            DEMANDES[numero]["statut_index"] = ETAPES_SUIVI.index(menu.get())

        ctk.CTkButton(droite, text="Appliquer", font=F(11, "bold"), width=210, height=28,
                      fg_color=GREEN, hover_color=GREEN_HOVER, command=appliquer).pack(pady=2)

        return {"carte": carte, "badge": badge, "combo": combo, "statut_affiche": d["statut_index"]}

    def _mettre_a_jour_ligne(self, num, d):
        """Met à jour uniquement le badge / menu si le statut a changé, sans rien détruire."""
        w = self._lignes[num]
        if w["statut_affiche"] == d["statut_index"]:
            return  # rien n'a changé pour cette ligne -> on ne touche à rien (zéro clignotement)
        couleur, fond = STATUT_COULEUR[d["statut_index"]]
        w["badge"].configure(text=ETAPES_SUIVI[d["statut_index"]], text_color=couleur, fg_color=fond)
        w["combo"].set(ETAPES_SUIVI[d["statut_index"]])
        w["statut_affiche"] = d["statut_index"]


# ==============================================================================
# 12. POINT D'ENTREE
# ==============================================================================
if __name__ == "__main__":
    app = Kiosque()
    app.mainloop()
