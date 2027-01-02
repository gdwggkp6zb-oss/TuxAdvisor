# Architecture — Community 0.8

## Frontières techniques

- detection/ : adaptateurs de collecte par plateforme, en lecture seule.
- inventory.py : façade commune, renvoie des données et ne dépend pas du bureau.
- presentation.py : conversion des données en sections et texte bilingues, sans Tk.
- export.py : schéma JSON 1, champs autorisés, comparaison et export sans écrasement.
- gui.py : interface Tk/ttk optionnelle, collecte dans un thread, mise à jour des widgets sur le thread principal.
- catalog.py : validation de la base versionnée, filtres explicites, affichage de la maintenance et des sources, sans collecte ni réseau.
- data/distributions.json : catalogue embarqué indépendant du code.
- catalog_gui.py : onglet, détails scrollables et ouverture manuelle du navigateur.
- gui_layout.py : dimensionnement des lignes selon les métriques de la police, partagé entre inventaire et catalogue.
- recommend.py / recommend_gui.py : classement heuristique des distributions et explication des critères.
- upgrades.py / upgrades_gui.py : moteur pur de pistes d’amélioration et présentation bilingue, sans interrogation matérielle supplémentaire.
- iso.py / iso_gui.py : sources HTTPS intégrées, manifeste SHA256SUMS, transfert cancellable en arrière-plan, vérification sur disque et publication sans écrasement.
- __main__.py : CLI, conservée pour les machines sans interface graphique.

Les plateformes Windows x64/ARM64 et Linux x64 constituent la priorité. Linux 32 bits et ARM64 restent à qualifier sur de vraies machines ; les anciennes distributions doivent disposer de Python 3.10+ et, pour l'interface, de Tk. macOS Intel et Apple Silicon : adaptés ultérieurement, avec tests physiques. Les noms d'architectures reconnus ne sont pas une certification de compatibilité.

## Open Core

La partie Community reste sous la licence MIT déjà présente. Aucune fonctionnalité propriétaire ni mécanisme de licence facturable n'est livré dans cette version. Les futures fonctionnalités Pro devront être développées dans un dépôt privé distinct, avec un contrat d'interface explicite, et ne pas être intégrées au dépôt public par inadvertance. Le modèle tarifaire, la licence commerciale définitive, les noms de marques et les conditions de distribution restent à valider avant commercialisation.

La GUI a été choisie en Tkinter/ttk pour limiter les dépendances à installer et conserver le mode CLI. Ce choix ne dispense pas de contrôler les licences de Python, Tcl/Tk et des autres composants redistribués lorsque des installateurs autonomes seront produits. Le ZIP actuel contient les sources et les lanceurs, pas les binaires Python/Tk ou les outils système.
