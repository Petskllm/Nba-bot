import unittest
from unittest.mock import patch

import Nba_bot as bot


def candidat(eid, cote, marche="pts"):
    return {
        "eid": str(eid),
        "aid": f"joueur-{eid}",
        "m": marche,
        "k": 10,
        "cote": cote,
        "p": 0.70,
        "value": 0.10,
        "debut": "2026-12-31T00:00:00+00:00",
        "titulaire": True,
    }


class FunOddsTests(unittest.TestCase):
    def test_minimum_individuel_deux_et_huit_jambes_maximum(self):
        self.assertEqual(bot.FUN_COTE_LEG[0], 2.0)
        self.assertEqual(max(bot.FUN_LEGS), 8)
        self.assertEqual(bot.FUN_LEGS_REPLI, 3)

    def test_ticket_possible_sans_plancher_de_cote_totale(self):
        candidats = [candidat(i, 2.0) for i in range(4)]
        with patch.object(bot, "passe_filtre", return_value=True):
            jambes, trouve = bot.combine_fun(candidats)

        self.assertTrue(trouve)
        self.assertEqual(len(jambes), 4)
        self.assertAlmostEqual(bot.cote_totale(jambes), 16.0)
        self.assertLess(bot.cote_totale(jambes), 250.0)
        self.assertTrue(all(jambe["cote"] >= 2.0 for jambe in jambes))
        self.assertEqual(len({jambe["eid"] for jambe in jambes}), len(jambes))

    def test_jambe_sous_deux_est_exclue_et_repli_a_trois_est_possible(self):
        candidats = [candidat(0, 1.99)] + [candidat(i, 2.0) for i in range(1, 4)]
        with patch.object(bot, "passe_filtre", return_value=True):
            jambes, trouve = bot.combine_fun(candidats)

        self.assertTrue(trouve)
        self.assertEqual(len(jambes), 3)
        self.assertTrue(all(jambe["cote"] >= 2.0 for jambe in jambes))

    def test_aucun_ticket_sil_y_a_moins_de_trois_matchs_admissibles(self):
        candidats = [candidat(0, 2.1), candidat(1, 2.2)]
        candidats += [candidat(i, 1.8) for i in range(2, 8)]
        with patch.object(bot, "passe_filtre", return_value=True):
            jambes, trouve = bot.combine_fun(candidats)

        self.assertEqual(jambes, [])
        self.assertFalse(trouve)

    def test_plafond_de_huit_jambes_et_une_jambe_par_match(self):
        candidats = [candidat(i, 2.0) for i in range(10)]
        with patch.object(bot, "passe_filtre", return_value=True):
            jambes, trouve = bot.combine_fun(candidats)

        self.assertTrue(trouve)
        self.assertEqual(len(jambes), 8)
        self.assertEqual(len({jambe["eid"] for jambe in jambes}), 8)

    def test_pra_reste_admissible_dans_le_fun(self):
        marches = ("pts", "reb", "ast", "pra")
        candidats = [candidat(i, 2.0, marches[i]) for i in range(4)]
        with patch.object(bot, "passe_filtre", return_value=True):
            jambes, trouve = bot.combine_fun(candidats)

        self.assertTrue(trouve)
        self.assertIn("pra", {jambe["m"] for jambe in jambes})


if __name__ == "__main__":
    unittest.main()
