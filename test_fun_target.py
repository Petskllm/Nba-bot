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


class FunTargetTests(unittest.TestCase):
    def test_configuration_250_strict_et_huit_jambes_maximum(self):
        self.assertEqual(bot.FUN_COTE_CIBLE, 250.0)
        self.assertEqual(max(bot.FUN_LEGS), 8)

    def test_ticket_a_250_est_possible_avec_huit_jambes(self):
        candidats = [candidat(i, 2.0, ("pts", "reb", "ast", "pra", "tpm")[i % 5]) for i in range(8)]
        with patch.object(bot, "passe_filtre", return_value=True):
            legs, atteint = bot.combine_fun(candidats)

        self.assertTrue(atteint)
        self.assertEqual(len(legs), 8)
        self.assertGreaterEqual(bot.cote_totale(legs), 250.0)
        self.assertIn("pra", {leg["m"] for leg in legs})
        self.assertEqual(len({leg["eid"] for leg in legs}), len(legs))

    def test_aucun_ticket_sous_250_meme_en_mode_repli(self):
        candidats = [candidat(i, 1.8) for i in range(8)]
        with patch.object(bot, "passe_filtre", return_value=True):
            legs, atteint = bot.combine_fun(candidats)

        self.assertEqual(legs, [])
        self.assertFalse(atteint)

    def test_pra_est_admissible_dans_le_fun(self):
        candidats = [candidat(i, 2.0) for i in range(7)]
        candidats.append(candidat(7, 8.0, "pra"))
        with patch.object(bot, "passe_filtre", return_value=True):
            legs, atteint = bot.combine_fun(candidats)

        self.assertTrue(atteint)
        self.assertGreaterEqual(bot.cote_totale(legs), 250.0)
        self.assertIn("pra", {leg["m"] for leg in legs})


if __name__ == "__main__":
    unittest.main()
