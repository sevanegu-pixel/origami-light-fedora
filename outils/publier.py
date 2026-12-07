#!/usr/bin/env python3
"""Publie une nouvelle version d'Origami Light pour Fedora dans ce dépôt.

    python3 outils/publier.py "/chemin/Origami Light Fedora 0.46.tar.gz" "Ce qui change, en une phrase."

Le paquet est celui que fabrique « bash outils/construire-fedora.sh » dans le dossier d'Origami Light (sur le Mac),
SANS l'option --avec-banque. Ce script le vérifie, le copie dans paquets/ (et, à l'identique, sous le nom fixe
origami-light-fedora.tar.gz : le lien de téléchargement du LISEZMOI) et écrit version.json. Il reste ensuite :

    git add -A && git commit -m "Origami Light Fedora 0.46" && git push origin main

Les applis installées voient la nouvelle version quelques minutes plus tard (bouton « Mettre à jour »).

CE DÉPÔT EST PUBLIC. Le script refuse un paquet qui contient autre chose que l'appli : fichiers de SweetLight
(banque de projecteurs, bibliothèques), projets, réglages, adresses mail, chemins de dossiers personnels.

Options :  --forcer             accepte une version qui n'est pas plus récente, ou de remplacer un paquet déjà publié
           --taille-max=20      taille maximale du paquet, en Mo (20 par défaut)
           --verifier           vérifie seulement le paquet, sans rien écrire
"""
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
import tarfile
from decimal import Decimal, InvalidOperation

DEPOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DERNIER = "origami-light-fedora.tar.gz"          # toujours la dernière version publiée (pour une première installation)
OBLIGATOIRES = ("VERSION", "coque/origami_light.py", "coque/mise_a_jour.py", "ui/index.html", "lancer.sh")
DOSSIERS_INTERDITS = {"banque-sweetlight", "editor_fixtures_bank", "thelightingcontroller", "lightshows", "projets",
                      ".git", ".ssh", "__pycache__", ".version-precedente"}
SUFFIXES_INTERDITS = (".dylib", ".dll", ".so", ".exe", ".olight", ".jks", ".pem", ".key", ".p12", ".env", ".pyc")
NOMS_INTERDITS = {"reglages.json", "journal.txt", "rapport-essai.txt", ".ds_store"}
PERSONNEL = re.compile(rb"/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+/|[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")
PERSONNEL_ADMIS = (b"noreply@", b"@example.", b"/home/user/", b"/Users/toi", b"/home/toi/")


def cle(version):
    morceaux = str(version).strip().split(".")
    try:
        if not all(m.isdigit() for m in morceaux):
            return None
        return (Decimal(".".join(morceaux[:2])), tuple(int(m) for m in morceaux[2:]))
    except (InvalidOperation, ValueError):
        return None


def examiner(archive, taille_max):
    """Vérifie le paquet. Renvoie (version, liste des problèmes)."""
    problemes = []
    taille = os.path.getsize(archive)
    if taille > taille_max:
        problemes.append("le paquet pèse %.1f Mo (maximum %.0f Mo) : n'y a-t-il pas la banque de SweetLight dedans ?"
                         % (taille / 1e6, taille_max / 1e6))
    version = None
    try:
        with tarfile.open(archive, "r:gz") as t:
            membres = [m for m in t.getmembers()
                       if not os.path.basename(m.name.rstrip("/")).startswith("._")]
            racines = {m.name.split("/")[0] for m in membres}
            if len(racines) != 1:
                return None, ["le paquet doit contenir un seul dossier (trouvé : %s)" % ", ".join(sorted(racines)[:5])]
            racine = racines.pop()
            noms = set()
            for m in membres:
                relatif = m.name[len(racine):].lstrip("/")
                morceaux = [x.lower() for x in relatif.split("/") if x]
                if m.name.startswith("/") or ".." in m.name.split("/") or "\\" in m.name:
                    problemes.append("chemin refusé : %s" % m.name)
                    continue
                if not (m.isfile() or m.isdir()):
                    problemes.append("ni fichier ni dossier (lien ?) : %s" % relatif)
                    continue
                if any(x in DOSSIERS_INTERDITS for x in morceaux):
                    problemes.append("dossier qui n'a rien à faire dans un dépôt public : %s" % relatif)
                    continue
                if not m.isfile():
                    continue
                noms.add(relatif)
                if morceaux[-1] in NOMS_INTERDITS or morceaux[-1].endswith(SUFFIXES_INTERDITS):
                    problemes.append("fichier qui n'a rien à faire dans un dépôt public : %s" % relatif)
                    continue
                contenu = t.extractfile(m).read()
                if relatif == "VERSION":
                    version = contenu.decode("utf-8", "replace").strip()
                for trouve in sorted(set(PERSONNEL.findall(contenu))):
                    if not any(a in trouve for a in PERSONNEL_ADMIS):
                        problemes.append("mention personnelle dans %s : %s" % (relatif, trouve.decode("utf-8", "replace")))
                if relatif.endswith(".py"):
                    try:
                        compile(contenu, relatif, "exec")
                    except (SyntaxError, ValueError) as e:
                        problemes.append("%s ne se lit pas : %s" % (relatif, e))
            for nom in OBLIGATOIRES:
                if nom not in noms:
                    problemes.append("il manque %s" % nom)
    except (tarfile.TarError, OSError, EOFError) as e:
        return None, ["archive illisible : %r" % e]
    if version is not None and cle(version) is None:
        problemes.append("version illisible : %r (attendu : des nombres séparés par des points, comme 0.46)" % version)
    return version, problemes


def main(args):
    options = [a for a in args if a.startswith("--")]
    reste = [a for a in args if not a.startswith("--")]
    if "--aide" in options or "--help" in options or not reste:
        print(__doc__)
        return 0 if options else 2
    archive = reste[0]
    nouveautes = " ".join(reste[1:]).strip()
    taille_max = 20e6
    for o in options:
        if o.startswith("--taille-max="):
            taille_max = float(o.split("=", 1)[1]) * 1e6
    if not os.path.isfile(archive):
        print("Fichier introuvable : %s" % archive)
        return 1
    version, problemes = examiner(archive, taille_max)
    if problemes:
        print("Paquet REFUSÉ :")
        for p in problemes[:40]:
            print("  - " + p)
        if len(problemes) > 40:
            print("  … et %d autres" % (len(problemes) - 40))
        return 1
    print("Paquet vérifié : Origami Light Fedora %s." % version)
    if "--verifier" in options:
        return 0
    if not nouveautes:
        print("Il manque la phrase « ce qui change » (elle est montrée dans l'appli avant d'installer).")
        return 1
    forcer = "--forcer" in options
    fiche_actuelle = os.path.join(DEPOT, "version.json")
    if os.path.isfile(fiche_actuelle) and not forcer:
        with open(fiche_actuelle, encoding="utf-8") as f:
            publiee = json.load(f).get("version", "")
        if cle(publiee) is not None and not cle(version) > cle(publiee):
            print("REFUSÉ : la version publiée est déjà la %s. Monte le numéro dans le fichier VERSION d'Origami Light, "
                  "reconstruis le paquet, puis recommence (ou --forcer)." % publiee)
            return 1
    with open(archive, "rb") as f:
        contenu = f.read()
    relatif = "paquets/origami-light-fedora-%s.tar.gz" % version
    cible = os.path.join(DEPOT, relatif)
    if os.path.isfile(cible) and not forcer:
        with open(cible, "rb") as f:
            if f.read() != contenu:
                print("REFUSÉ : %s existe déjà avec un autre contenu. Une version publiée ne se remplace pas : "
                      "monte le numéro de version (ou --forcer)." % relatif)
                return 1
    os.makedirs(os.path.dirname(cible), exist_ok=True)
    shutil.copyfile(archive, cible)
    shutil.copyfile(archive, os.path.join(DEPOT, DERNIER))       # même contenu : git ne le garde qu'une fois
    fiche = {"version": version, "date": datetime.date.today().isoformat(), "fichier": relatif,
             "taille": len(contenu), "sha256": hashlib.sha256(contenu).hexdigest(), "nouveautes": nouveautes}
    with open(fiche_actuelle, "w", encoding="utf-8") as f:
        json.dump(fiche, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Écrit : %s, %s et version.json" % (relatif, DERNIER))
    print("Il reste à envoyer :  git add -A && git commit -m \"Origami Light Fedora %s\" && git push origin main" % version)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
