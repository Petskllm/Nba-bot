# NBA bot

Bot de pronostics NBA : analyses et sélections publiées sur Telegram/X.

## Mesurer les performances

```bash
python backtest.py                     # bilan global + par ticket + par marché
python backtest.py --min 30            # minimum de sélections tranchées par groupe
python backtest.py --json              # sortie JSON (pour un suivi automatisé)
```

Le backtest lit les pronostics solides dans `historique_nba.json['picks']` et ajoute séparément les jambes des tickets safe/fun depuis `historique_nba.json['tickets'][].legs`. Les groupes global, par ticket et par marché portent sur ces **sélections individuelles**; chaque sélection n'est comptée qu'une fois, même si elle apparaît dans les deux sources. Le hit-rate, la calibration, le Brier score et le ROI à mise fixe sont donc des métriques de jambes/sélections, pas de combinés.

Le résultat d'un combiné et son ROI ne sont pas calculés. Un backtest fiable de combinés doit exploiter les résultats observés du ticket et les cotes réellement jouées, et ne peut pas être déduit du simple bilan de ses jambes. Si ces données ne sont pas disponibles ou suffisantes, aucun ROI de combinaison n'est rapporté.

## Roadmap

- Modèle de **minutes projetées** (titulaire, retours de coéquipiers) au lieu des minutes moyennes L5
- Défense adverse par poste précis plutôt que par groupe G/F/C
- Rotation de l'historique (90 jours glissants) pour éviter l'inflation du dépôt
- Backtest hebdomadaire automatique en Actions (`nba-backtest.yml`), disponible comme artefact pendant 30 jours

## Avertissement

Outil d'aide à la décision à but statistique et personnel. Les paris comportent des risques :
