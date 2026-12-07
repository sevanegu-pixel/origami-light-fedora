# Origami Light pour Fedora

Origami Light est un logiciel pour piloter la lumière d'un spectacle (DMX).
Ce dépôt contient sa version pour Linux (Fedora) et sert à la mettre à jour par internet.

## Installer la première fois

1. Télécharge **[origami-light-fedora.tar.gz](https://github.com/sevanegu-pixel/origami-light-fedora/raw/main/origami-light-fedora.tar.gz)** : c'est toujours la dernière version. (Le fichier apparaît ici dès qu'une première version est publiée.)
2. Dans Fichiers, fais un clic droit sur le fichier téléchargé, puis « Extraire ». Range le dossier obtenu où tu veux, par exemple dans ton dossier personnel.
3. Ouvre le fichier `LISEZMOI.txt` de ce dossier et suis-le.

## Mettre à jour

Dans l'appli, le bouton « Mettre à jour » regarde ici s'il existe une version plus récente. Si oui, il dit ce qui change, puis, quand on clique, il la télécharge, la vérifie et la met à la place de l'ancienne. Rien n'est installé sans clic.

- Les projets et les réglages ne sont jamais touchés.
- La version remplacée est gardée dans le dossier de l'appli (sous-dossier `.version-precedente`).
- Si le téléchargement est abîmé ou si le paquet n'est pas valable, rien ne change.

La même chose sans l'appli, dans un terminal ouvert dans le dossier de l'appli :

    python3 coque/mise_a_jour.py              cherche, demande, installe
    python3 coque/mise_a_jour.py --chercher   dit seulement s'il y a une nouvelle version
    python3 coque/mise_a_jour.py --revenir    remet la version d'avant

## Le boîtier USB → DMX

Le pilote du boîtier est le fichier `coque/pilote_efk.py` de l'appli. La première fois, Linux doit donner à l'appli le droit d'utiliser le boîtier (le mot de passe de la session est demandé une seule fois). Dans un terminal ouvert dans le dossier de l'appli :

    python3 coque/pilote_efk.py --autoriser   donne ce droit
    python3 coque/pilote_efk.py --rapport     écrit tout ce que Linux voit du boîtier, sans rien allumer
    python3 coque/pilote_efk.py --essai       essai sans l'appli : tout à fond 5 secondes, puis les canaux 1 à 16

## Ce qu'il y a dans ce dépôt

    version.json                   la fiche de la dernière version : numéro, fichier, empreinte, ce qui change
    origami-light-fedora.tar.gz    la dernière version (pour une première installation)
    paquets/                       toutes les versions publiées
    outils/publier.py              l'outil qui publie une nouvelle version

Ce dépôt est public. Il ne contient que l'appli : aucun fichier de SweetLight ou d'un autre fabricant, aucun projet de spectacle, aucun réglage personnel.

## Publier une nouvelle version

1. Dans le dossier d'Origami Light (sur le Mac) : monter le numéro du fichier `VERSION`, puis `bash outils/construire-fedora.sh`, **sans** l'option `--avec-banque`.
2. Ici : `python3 outils/publier.py "/chemin/Origami Light Fedora 0.46.tar.gz" "Ce qui change, en une phrase."`
3. `git add -A && git commit -m "Origami Light Fedora 0.46" && git push origin main`

Les applis installées voient la nouvelle version quelques minutes plus tard.

Les règles, que `publier.py` vérifie avant d'écrire quoi que ce soit :

- Le paquet ne contient que l'appli. Il est refusé s'il contient des fichiers de SweetLight (banque de projecteurs, bibliothèques), un projet, des réglages, une adresse mail ou un chemin de dossier personnel.
- Le paquet contient `coque/mise_a_jour.py`, sinon la version publiée ne pourrait plus se mettre à jour.
- Le numéro de version monte à chaque fois. Les numéros se comparent comme des nombres : 0.5 est plus récent que 0.45.
- Une version publiée ne se remplace pas : pour corriger, on publie le numéro suivant.
- L'appli fait confiance à ce dépôt : elle vérifie que le paquet téléchargé est complet et intact, pas qui l'a écrit. Qui peut écrire ici peut donc faire tourner du code sur les ordinateurs qui se mettent à jour. Le compte GitHub doit rester bien protégé.
