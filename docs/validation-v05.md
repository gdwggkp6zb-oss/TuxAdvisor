# V0.5 — Plan de qualification

## Première vérification physique

Sur le PC Kubuntu/KDE Plasma et un portable Ubuntu/GNOME :
1. Extraire l'archive dans un dossier neuf, lancer `sh Lancer-Interface.sh`.
2. Onglet Matériel : analyser, vérifier le texte non rogné, changer Français/English. Exporter JSON dans un nouveau fichier si nécessaire ; le schéma inventaire 1 est conservé.
3. Onglet Distributions Linux : 14 fiches sans scan obligatoire. Faire défiler verticalement/horizontalement ; les listes longues abrégées par +N sont complètes en ouvrant la fiche.
4. Filtre architecture x86 : antiX Full et openSUSE Tumbleweed, pas Debian 13. ARM64 : notamment Fedora Workstation/KDE, Debian, Ubuntu et Tumbleweed. Ces filtres ne garantissent pas l'installation sur un modèle précis.
5. Filtre bureau KDE Plasma + canal LTS : Kubuntu 26.04 ; filtrer Cinnamon : Debian et Linux Mint selon canal choisi. Réinitialiser les filtres.
6. Rechercher Bazzite, ouvrir la fiche et vérifier le profil gaming, les exigences sourcées et le lien officiel. Vérifier qu'aucun navigateur ne s'ouvre avant une action explicite.
7. Changer la langue : onglets, filtres, fiches et boutons se traduisent ; les noms des distributions restent les mêmes. L'inventaire précédent reste accessible.
8. Réduire la fenêtre, agrandir la police du bureau et tester thèmes clair/sombre, Wayland et X11 lorsque disponibles. Texte lisible en utilisant le défilement si nécessaire.

## Matrice de qualification

| Système hôte | Priorité | V0.5 |
|---|---|---|
| Ubuntu / GNOME | Haute | À tester physiquement |
| Kubuntu / KDE Plasma | Haute | À tester physiquement |
| Windows x64 | Haute | À tester physiquement |
| Windows ARM64 | Haute | À tester physiquement |
| Debian LXQt, Xfce, Cinnamon, MATE | Progressive | À tester |
| Linux 32 bits / ARM64 | Progressive | À tester |
| macOS | Future | Non pris en charge |

Les tests unitaires valident le schéma, les sources obligatoires, les filtres, la distinction des architectures et les dates. Le test GUI avec police agrandie vérifie la hauteur mesurée et la navigation. S'il n'y a pas de serveur graphique, le test GUI est ignoré ; ne pas le compter comme réussi. Une session Xvfb ne remplace pas un test GNOME/KDE réel.
