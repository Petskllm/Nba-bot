# NBA bot

Bot de pronostics NBA : analyses envoyées sur Telegram en mode réel, avec texte X à copier.

## Exécution sûre

Le mode simulation est activé par défaut. Il calcule les analyses et imprime les messages, sans envoyer de Telegram ni écrire le cache ou l’historique. Dans GitHub Actions, l’entrée `dry_run` est cochée par défaut. Pour une exécution réelle, décoche-la explicitement; cette exécution peut envoyer Telegram et mettre à jour le dépôt.

Le bot ne fabrique pas de cote lorsque DraftKings/ESPN ne fournit pas de ligne réelle : le marché ou le match concerné est ignoré. Le texte distingue la probabilité affichée (mélange modèle/marché) de la probabilité propre au modèle.

## Ticket Fun NBA

Le Fun n'a pas de cote totale minimale : la cote combinée est affichée à titre informatif. Chaque jambe doit toutefois avoir une cote réelle comprise entre 2.00 et 8.00, avec une sélection par match et un maximum de 8 jambes. Un ticket de 3 jambes est possible si seulement 3 matchs sont admissibles; en dessous, aucun ticket n'est forcé. Les autres filtres d'analyse restent actifs.

## Mesurer les performances

```bash
python backtest.py                     # bilan global + par ticket + par marché
python backtest.py --min 30            # minimum de sélections tranchées par groupe
python backtest.py --json              # sortie JSON (pour un suivi automatisé)
```

Le backtest lit les pronostics solides dans `historique_nba.json['picks']` et les jambes safe/fun depuis `historique_nba.json['tickets'][].legs`. Un même pari n'est compté qu'une fois dans le global, tout en restant attribué à chacun des tickets où il apparaît. Les résultats incluent un intervalle de Wilson à 95 %, les métriques de la probabilité affichée, de `proba_modele` et de la probabilité marché approximative quand elles existent. Cette dernière utilise une marge forfaitaire, faute de prix over/under appariés; ce n'est pas un vrai retrait de marge bookmaker. Les groupes et ROI portent sur des **sélections individuelles**, pas sur des combinés.

Le résultat d'un combiné et son ROI ne sont pas calculés. Un backtest fiable de combinés doit exploiter les résultats observés du ticket et les cotes réellement jouées, et ne peut pas être déduit du simple bilan de ses jambes. Si ces données ne sont pas disponibles ou suffisantes, aucun ROI de combinaison n'est rapporté.

## Roadmap

- Validation chronologique hors échantillon pour calibrer les probabilités sans surajustement
- Meilleure mesure de la qualité des cotes et de la marge bookmaker à partir de prix over/under appariés
- Rotation de l'historique (90 jours glissants) pour éviter l'inflation du dépôt
- Déclenchement hebdomadaire du backtest Actions (`nba-backtest.yml`), actuellement manuel; artefact conservé 30 jours

## Avertissement

Outil d'aide à la décision à but statistique et personnel. Les paris comportent des risques :
