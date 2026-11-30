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

    def test_solid_leg_duplicated_in_ticket_is_counted_once(self):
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
