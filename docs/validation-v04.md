# Validation manuelle V0.4

## Test prioritaire : PC sous Kubuntu
1. Ouvrir un terminal dans le dossier extrait. Lancer `sh Lancer-Interface.sh`.
2. Cliquer sur Analyser le matériel. L'interface doit rester réactive, affichant une activité.
3. Vérifier les 6 catégories, CPU, cœurs/threads, GPU, disques, mode de démarrage et Secure Boot par rapport aux informations système.
4. Base Ubuntu, bureau KDE Plasma ; variante Kubuntu si le méta-paquet est installé. Session Wayland ou X11 selon la session ouverte.
5. RAM utilisable : comparer au gestionnaire système ; disponible variable ; installée d’après les modules si la lecture DMI est disponible, sinon inconnue. Ne pas relancer avec sudo uniquement pour ce test.
6. Basculer Français → English → Français sans nouvelle collecte.
7. Exporter JSON puis TXT dans de nouveaux fichiers ; ne pas écraser un fichier existant. Transmettre uniquement le rapport si souhaité.
8. Relancer l'analyse, fermer la fenêtre, vérifier que le mode CLI fonctionne toujours.

## Suite de qualification

- Windows x64 : mêmes étapes, vérifier RAM installée/usable/disponible avec le gestionnaire des tâches et le rapport CIM.
- Windows ARM64 : identifier l'architecture native même sous Python x64 émulé ; tester Tk avec l'interpréteur installé.
- Linux ancien x86 32 bits et ARM64 : Python 3.10+, lancement, outils optionnels manquants, ergonomie sur petite résolution.
- macOS : hors périmètre de la V0.4.

Les tests automatisés avec matériel simulé ne remplacent pas la validation sur les machines réelles. En l'absence de session graphique, le test Tk est ignoré ; ne pas le comptabiliser comme réussi.

## Vérification du correctif 0.4.1

Sur Ubuntu ou Kubuntu, lancer l'analyse, puis vérifier que les lignes restent lisibles avec les polices du bureau normales et agrandies. Vérifier les accents, les lettres descendantes, les catégories en gras, les noms GPU longs, le défilement horizontal et vertical, le redimensionnement de la fenêtre et le changement de langue. Le test graphique automatisé augmente volontairement la police et vérifie la hauteur réelle des lignes.
