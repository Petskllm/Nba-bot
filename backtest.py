#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Backtest des sélections individuelles de l'historique du bot NBA.

Les pronostics solides sont lus dans ``picks`` et les jambes safe/fun dans
``tickets[].legs``. Une sélection identique compte une fois dans le global,
mais reste attribuée à chacun des tickets où elle apparaît. Les résultats
mesurent des jambes individuelles, pas les combinés ni leur ROI.

Usage :
  python backtest.py [--fichier historique_nba.json] [--min 20] [--json]
"""
import argparse
import json
import math
import sys
from collections import defaultdict

TICKETS = ("solide", "safe", "fun")
CHAMPS_IDENTITE = ("date", "eid", "aid", "m", "k")
CHAMPS_CONFLIT = ("res", "cote", "p", "proba_modele")


def picks_tranches(picks):
    return [p for p in picks if p.get("res") in ("gagne", "perdu")]


def cle_selection(p):
    """Identité du pari, indépendante du ticket qui le contient."""
    if any(p.get(k) in (None, "") for k in CHAMPS_IDENTITE):
        return None
    return tuple(p.get(k) for k in CHAMPS_IDENTITE)


def _tickets_selection(p):
    sources = p.get("_tickets")
    if sources is None:
        ticket = p.get("ticket")
        return {ticket} if ticket else set()
    return {ticket for ticket in sources if ticket}


def selections_historique(historique):
    """Retourne les paris distincts et conserve leurs appartenances aux tickets."""
    selections = []
    par_cle = {}

    def ajouter(entree, ticket_source=None):
        selection = dict(entree)
        ticket = selection.get("ticket") or ticket_source
        if ticket and not selection.get("ticket"):
            selection["ticket"] = ticket
        sources = _tickets_selection(selection)
        if ticket:
            sources.add(ticket)
        if selection.get("ticket"):
            sources.add(selection["ticket"])

        cle = cle_selection(selection)
        if cle is None:
            selection["_tickets"] = sorted(sources)
            selection["_conflits"] = []
            selections.append(selection)
            return

        existante = par_cle.get(cle)
        if existante is None:
            selection["_tickets"] = sorted(sources)
            selection["_conflits"] = []
            par_cle[cle] = selection
            selections.append(selection)
            return

        existante["_tickets"] = sorted(_tickets_selection(existante) | sources)
        conflits = set(existante.get("_conflits", []))
        for champ in CHAMPS_CONFLIT:
            if champ in existante and champ in selection and existante[champ] != selection[champ]:
                conflits.add(champ)
        existante["_conflits"] = sorted(conflits)

    for pick in historique.get("picks", []):
        ajouter(pick)

    for ticket in historique.get("tickets", []):
        type_ticket = ticket.get("type")
        for leg in ticket.get("legs", []):
            ajouter(leg, type_ticket)
    return selections


def calcul_groupes(selections):
    groupes = {"global": selections}
    for ticket in TICKETS:
        groupes["ticket:" + ticket] = [p for p in selections if ticket in _tickets_selection(p)]

    par_marche = defaultdict(list)
    par_ticket_marche = defaultdict(list)
    for selection in selections:
        par_marche[selection.get("m", "?")].append(selection)
        for ticket in _tickets_selection(selection):
            par_ticket_marche[(ticket, selection.get("m"))].append(selection)

    for marche, picks in par_marche.items():
        groupes["marche:" + str(marche)] = picks
    for (ticket, marche), picks in sorted(par_ticket_marche.items()):
        groupes["%s/%s" % (ticket, marche)] = picks
    return groupes


def _nombre(x, minimum=None, maximum=None):
    try:
        valeur = float(x)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(valeur):
        return None
    if minimum is not None and valeur < minimum:
        return None
    if maximum is not None and valeur > maximum:
        return None
    return valeur


def intervalle_wilson(hits, n, z=1.96):
    """Intervalle de Wilson à 95 % du hit-rate, plus adapté aux petits échantillons."""
    if n <= 0:
        return None
    p = hits / n
    z2 = z * z
    denom = 1 + z2 / n
    centre = (p + z2 / (2 * n)) / denom
    rayon = z * math.sqrt((p * (1 - p) + z2 / (4 * n)) / n) / denom
    return [max(0.0, centre - rayon), min(1.0, centre + rayon)]


def _mesures(picks, champ_proba):
    valides = []
    for pick in picks:
        if pick.get("res") not in ("gagne", "perdu"):
            continue
        proba = _nombre(pick.get(champ_proba), 0.0, 1.0)
        cote = _nombre(pick.get("cote"), 1.0000001)
        if proba is None or cote is None:
            continue
        valides.append((pick, proba, cote))

    n = len(valides)
    if not n:
        return None
    hits = sum(1 for pick, _, _ in valides if pick["res"] == "gagne")
    profit = sum((cote - 1) if pick["res"] == "gagne" else -1
                 for pick, _, cote in valides)
    brier = sum((proba - (1 if pick["res"] == "gagne" else 0)) ** 2
                for pick, proba, _ in valides) / n
    return {
        "n": n,
        "hits": hits,
        "hit_rate": hits / n,
        "hit_rate_ci95": intervalle_wilson(hits, n),
        "proba_annoncee": sum(proba for _, proba, _ in valides) / n,
        "brier": brier,
        "roi": profit / n,
        "profit": profit,
    }


def bilan(picks):
    affichee = _mesures(picks, "p")
    if not affichee:
        return None
    nombre_tranches = sum(1 for p in picks if p.get("res") in ("gagne", "perdu"))
    affichee["non_utilisees"] = nombre_tranches - affichee["n"]

    modele = _mesures(picks, "proba_modele")
    if modele:
        affichee["modele"] = {
            "n": modele["n"],
            "hit_rate": modele["hit_rate"],
            "hit_rate_ci95": modele["hit_rate_ci95"],
            "proba_annoncee": modele["proba_annoncee"],
            "derive": modele["proba_annoncee"] - modele["hit_rate"],
            "brier": modele["brier"],
        }
    marche = _mesures(picks, "proba_marche_approx")
    if marche:
        affichee["marche_approx"] = {
            "n": marche["n"],
            "hit_rate": marche["hit_rate"],
            "hit_rate_ci95": marche["hit_rate_ci95"],
            "proba_annoncee": marche["proba_annoncee"],
            "derive": marche["proba_annoncee"] - marche["hit_rate"],
            "brier": marche["brier"],
        }
    return affichee


def affiche(titre, result):
    derive = result["proba_annoncee"] - result["hit_rate"]
    bas, haut = result["hit_rate_ci95"]
    ligne = ("%-22s n=%4d  hit=%5.1f%%  IC95=[%4.1f;%4.1f]%%  annonce=%5.1f%%  "
             "derive=%+5.1f pts  Brier=%.3f  ROI=%+6.1f%%  P/L=%+.2f u" %
             (titre, result["n"], result["hit_rate"] * 100, bas * 100, haut * 100,
              result["proba_annoncee"] * 100, derive * 100, result["brier"],
              result["roi"] * 100, result["profit"]))
    if result.get("modele"):
        modele = result["modele"]
        ligne += ("  | modèle n=%d annonce=%4.1f%% derive=%+4.1f pts Brier=%.3f" %
                  (modele["n"], modele["proba_annoncee"] * 100,
                   modele["derive"] * 100, modele["brier"]))
    if result.get("marche_approx"):
        marche = result["marche_approx"]
        ligne += ("  | marché≈ n=%d annonce=%4.1f%% derive=%+4.1f pts Brier=%.3f" %
                  (marche["n"], marche["proba_annoncee"] * 100,
                   marche["derive"] * 100, marche["brier"]))
    if result.get("non_utilisees"):
        ligne += "  ({} sélection(s) ignorée(s): cote/probabilité invalide)".format(result["non_utilisees"])
    print(ligne)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fichier", default="historique_nba.json")
    parser.add_argument("--min", type=int, default=20, help="sélections valides min pour afficher un groupe")
    parser.add_argument("--json", action="store_true", help="sortie JSON (inclut IC95 et métriques modèle)")
    args = parser.parse_args()

    try:
        with open(args.fichier, encoding="utf-8") as f:
            historique = json.load(f)
        sources = len(historique.get("picks", [])) + sum(
            len(ticket.get("legs", [])) for ticket in historique.get("tickets", []))
        selections = selections_historique(historique)
    except Exception as e:
        sys.exit("Impossible de lire %s : %s" % (args.fichier, e))

    tranchees = picks_tranches(selections)
    conflits = sum(bool(p.get("_conflits")) for p in tranchees)
    groupes = calcul_groupes(tranchees)
    resultats = {cle: bilan(picks) for cle, picks in groupes.items()}
    resultats = {cle: result for cle, result in resultats.items()
                 if result and result["n"] >= args.min}

    if args.json:
        print(json.dumps(resultats, indent=1, ensure_ascii=False))
        return

    print("")
    print("%d sélections tranchées distinctes (sources=%d, doublons neutralisés=%d ; fichier %s, minimum %d par groupe)" %
          (len(tranchees), sources, max(0, sources - len(selections)), args.fichier, args.min))
    if conflits:
        print("ATTENTION : %d doublon(s) avec des valeurs contradictoires (la première occurrence est conservée)." % conflits)
    print("")
    for cle in sorted(resultats, key=lambda k: -resultats[k]["n"]):
        affiche(cle, resultats[cle])
    print("")
    print("'derive' = probabilité annoncée - fréquence observée : positif = surconfiance.")
    print("IC95 = intervalle de Wilson; 'modèle' et 'marché≈' sont comparés à la probabilité affichée.")
    print("ROI/P-L : mises unitaires sur sélections individuelles, pas sur combinés; l'échantillon n'est pas indépendant.")
    print("")


if __name__ == "__main__":
    main()
