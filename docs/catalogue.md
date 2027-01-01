# Catalogue Linux Community — V0.5

## Périmètre

14 fiches initiales, vérifiées le 26 décembre 2026 à partir de pages officielles. Il s'agit d'une sélection non exhaustive de distributions et éditions. Une entrée peut proposer plusieurs environnements de bureau. Un filtre trouve des offres déclarées, pas des installations validées sur la machine. Les architectures signalées sont celles des images de bureau ou de l'installateur, selon la fiche. Elles ne couvrent pas forcément les mêmes pilotes et bureaux. Les entrées ne garantissent pas la compatibilité du matériel ARM, des processeurs x86 anciens ou des GPU.

## Maintenance des données

Source unique : `tuxadvisor/data/distributions.json` (UTF-8). Le schéma 1 comporte une version indépendante de l'application (`catalog_version`) et une date de vérification (`checked_on`). Chaque fiche a un identifiant stable, une famille, une version ou un canal continu, un cycle, des bureaux, les architectures, leur périmètre, une URL officielle, les sources, des descriptions et réserves FR/EN, le support publié et des exigences matérielles documentées.

- Ne pas réutiliser la durée de support d'Ubuntu pour ses variantes. La fiche de la variante doit être sourcée séparément.
- Ne pas confondre architectures et appareils compatibles, ni capacité totale du disque et espace libre.
- Une date YYYY-MM est interprétée jusqu'à la fin du mois ; une phase prolongée est distincte et doit être vérifiée pour le périmètre de matériel et de paquets. Une échéance dépassée est affichée comme telle.
- Si une date officielle n'est pas confirmée, utiliser null. Un système à mises à jour continues ne promet pas une échéance fixe de support.
- Conserver les unités et le niveau (minimum/recommandé/usage confortable) indiqués par la source. Une liste d'exigences vide signifie données non documentées dans cette base, pas absence de contraintes. Les notes matérielles non structurées ne doivent pas être converties automatiquement en règles d'exclusion.
- Revoir le catalogue à chaque nouvelle version du logiciel, et idéalement tous les 90 jours. Incrémenter sa version, vérifier toutes les URL et la cohérence des dates avant livraison. L'application n'effectue aucune mise à jour réseau automatique.
- Ne jamais télécharger ou démarrer une ISO depuis le catalogue ; l'ouverture du navigateur ne se fait qu'à la demande. Les futures fonctions ISO devront vérifier l'authenticité et l'intégrité.
- Les noms des distributions sont conservés à titre d'identification. Aucun logo, ISO ni contenu graphique de tiers n'est livré. Vérifier les conditions de distribution des composants futurs avant commercialisation.

## V0.6

Le moteur de recommandation consommera ce schéma sans dépendre de Tk. Il faudra compléter les exigences documentées, distinguer critères bloquants et préférences, et expliciter l'incertitude lorsque la collecte ou les données font défaut. L'architecture seule ne doit jamais garantir la compatibilité d'un ordinateur.
