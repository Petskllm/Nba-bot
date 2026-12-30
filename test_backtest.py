import unittest

from backtest import bilan, calcul_groupes, selections_historique


class BilanTests(unittest.TestCase):
    def test_empty_sample_has_no_report(self):
        self.assertIsNone(bilan([]))

    def test_winning_pick_earns_odds_minus_stake(self):
        result = bilan([{"res": "gagne", "cote": 2.5, "p": 0.6}])

        self.assertEqual(result["profit"], 1.5)
        self.assertEqual(result["roi"], 1.5)

    def test_losing_pick_loses_one_unit(self):
        result = bilan([{"res": "perdu", "cote": 2.5, "p": 0.4}])

        self.assertEqual(result["profit"], -1.0)
        self.assertEqual(result["roi"], -1.0)

    def test_mixed_sample_subtracts_stake_only_for_losses(self):
        picks = [
            {"res": "gagne", "cote": 2.5, "p": 0.6},
            {"res": "perdu", "cote": 1.8, "p": 0.5},
        ]

        result = bilan(picks)

        self.assertEqual(result["profit"], 0.5)
        self.assertEqual(result["roi"], 0.25)

    def test_model_probability_and_wilson_interval_are_reported_separately(self):
        result = bilan([
            {"res": "gagne", "cote": 2.0, "p": 0.6, "proba_modele": 0.7,
             "proba_marche_approx": 0.55},
            {"res": "perdu", "cote": 2.0, "p": 0.4, "proba_modele": 0.3,
             "proba_marche_approx": 0.45},
        ])

        self.assertEqual(result["n"], 2)
        self.assertEqual(result["proba_annoncee"], 0.5)
        self.assertAlmostEqual(result["brier"], 0.16)
        self.assertEqual(result["modele"]["n"], 2)
        self.assertEqual(result["modele"]["proba_annoncee"], 0.5)
        self.assertAlmostEqual(result["modele"]["brier"], 0.09)
        self.assertEqual(result["marche_approx"]["n"], 2)
        self.assertEqual(result["marche_approx"]["proba_annoncee"], 0.5)
        low, high = result["hit_rate_ci95"]
        self.assertLessEqual(low, result["hit_rate"])
        self.assertGreaterEqual(high, result["hit_rate"])

    def test_invalid_probability_or_odds_are_excluded(self):
        self.assertIsNone(bilan([{"res": "gagne", "cote": 1.0, "p": 1.2}]))


class HistorySelectionTests(unittest.TestCase):
    def test_safe_and_fun_legs_are_included_with_solids(self):
        solide = {"date": "2026-11-20", "ticket": "solide", "eid": "1",
                  "aid": "a", "m": "pts", "k": 10, "res": "gagne",
                  "cote": 1.5, "p": 0.7}
        safe = {"date": "2026-11-20", "eid": "2", "aid": "b", "m": "reb",
                "k": 5, "res": "perdu", "cote": 1.8, "p": 0.5}
        fun = {"date": "2026-11-20", "eid": "3", "aid": "c", "m": "tpm",
               "k": 2, "res": "gagne", "cote": 2.0, "p": 0.55}
        selections = selections_historique({
            "picks": [solide],
            "tickets": [
                {"type": "safe", "legs": [safe]},
                {"type": "fun", "legs": [fun]},
            ],
        })

        self.assertEqual([p["ticket"] for p in selections], ["solide", "safe", "fun"])
        self.assertEqual(bilan(selections)["n"], 3)
        groupes = calcul_groupes(selections)
        self.assertEqual(len(groupes["ticket:safe"]), 1)
        self.assertEqual(len(groupes["ticket:fun"]), 1)

    def test_same_wager_in_solid_and_fun_counts_once_globally_but_in_both_groups(self):
        solide = {"date": "2026-11-20", "ticket": "solide", "eid": "1",
                  "aid": "a", "m": "pts", "k": 10, "res": "gagne",
                  "cote": 1.5, "p": 0.7}
        fun_leg = dict(solide, ticket="fun")
        selections = selections_historique({
            "picks": [solide],
            "tickets": [{"type": "fun", "legs": [fun_leg]}],
        })

        self.assertEqual(len(selections), 1)
        groupes = calcul_groupes(selections)
        self.assertEqual(len(groupes["global"]), 1)
        self.assertEqual(len(groupes["ticket:solide"]), 1)
        self.assertEqual(len(groupes["ticket:fun"]), 1)
        self.assertEqual(bilan(groupes["global"])["n"], 1)

    def test_conflicting_duplicate_is_reported(self):
        pick = {"date": "2026-11-20", "ticket": "solide", "eid": "1",
                "aid": "a", "m": "pts", "k": 10, "res": "gagne",
                "cote": 1.5, "p": 0.7}
        leg = dict(pick, ticket="fun", cote=1.7, p=0.65)
        selections = selections_historique({
            "picks": [pick], "tickets": [{"type": "fun", "legs": [leg]}]
        })

        self.assertEqual(len(selections), 1)
        self.assertEqual(selections[0]["_conflits"], ["cote", "p"])

    def test_duplicate_within_same_ticket_is_counted_once(self):
        solide = {"date": "2026-11-20", "ticket": "solide", "eid": "1",
                  "aid": "a", "m": "pts", "k": 10, "res": "gagne",
                  "cote": 1.5, "p": 0.7}
        duplicate = dict(solide)
        selections = selections_historique({
            "picks": [solide],
            "tickets": [{"type": "solide", "legs": [duplicate]}],
        })

        self.assertEqual(len(selections), 1)
        self.assertEqual(bilan(selections)["n"], 1)

    def test_legs_without_a_ticket_type_are_ignored_from_other_groups(self):
        leg = {"date": "2026-11-20", "eid": "4", "aid": "d", "m": "pts",
               "k": 8, "res": "gagne", "cote": 2.0, "p": 0.5}
        selections = selections_historique({"picks": [], "tickets": [{"legs": [leg]}]})

        self.assertEqual(len(selections), 1)
        self.assertIsNone(selections[0].get("ticket"))


if __name__ == "__main__":
    unittest.main()
