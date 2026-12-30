import os
import unittest
from datetime import date, timedelta
from unittest.mock import patch

import Nba_bot


class DryRunTests(unittest.TestCase):
    def test_dry_run_is_default_and_parses_false_explicitly(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertTrue(Nba_bot.dry_run_actif())
        self.assertTrue(Nba_bot.dry_run_actif("true"))
        self.assertTrue(Nba_bot.dry_run_actif("1"))
        self.assertFalse(Nba_bot.dry_run_actif("false"))
        self.assertFalse(Nba_bot.dry_run_actif("0"))

    def test_telegram_is_not_called_in_dry_run(self):
        with patch.dict(os.environ, {"TELEGRAM_TOKEN": "fake", "TELEGRAM_CHAT_ID": "123"}), \
                patch("Nba_bot.requests.post") as post, \
                patch("builtins.print"):
            Nba_bot.envoyer_telegram(["test"], dry_run=True)
        post.assert_not_called()

    def test_false_string_allows_live_sender_when_explicitly_enabled(self):
        response = type("Response", (), {"status_code": 200})()
        with patch.dict(os.environ, {
            "NBA_DRY_RUN": "false", "TELEGRAM_TOKEN": "fake", "TELEGRAM_CHAT_ID": "123"
        }), patch("Nba_bot.requests.post", return_value=response) as post, \
                patch("Nba_bot.time.sleep"):
            Nba_bot.envoyer_telegram(["test"])
        post.assert_called_once()

    def test_main_dry_run_does_not_save_cache_or_history(self):
        jour = date(2026, 12, 27)
        historique = {"picks": [], "tickets": []}
        with patch("Nba_bot.matchs_du_soir", return_value=([], jour)), \
                patch("Nba_bot.charger_cache", return_value={}), \
                patch("Nba_bot.maj_cache", return_value={"games": {}}), \
                patch("Nba_bot.sauver_cache") as save_cache, \
                patch("Nba_bot.construire_index", return_value={"ligue_pace": 100.0}), \
                patch("Nba_bot.charger_historique", return_value=historique), \
                patch("Nba_bot.regler"), \
                patch("Nba_bot.faire_bilan", return_value=None), \
                patch("Nba_bot.sauver_historique") as save_history, \
                patch("Nba_bot.envoyer_telegram") as send:
            Nba_bot.main(dry_run=True)

        save_cache.assert_not_called()
        save_history.assert_not_called()
        send.assert_called_once()
        self.assertTrue(send.call_args.kwargs["dry_run"])


class CacheRecoveryTests(unittest.TestCase):
    def test_failed_summary_keeps_day_unmarked_and_invalidates_old_markers(self):
        jour = date(2026, 12, 1)
        event = {
            "id": "game-1",
            "season": {"type": 2},
            "competitions": [{"status": {"type": {"completed": True}}}],
        }
        cache = {
            "saison": jour.isoformat(), "games": {}, "noms": {},
            "dates_ok": [jour.isoformat()],
        }
        with patch("Nba_bot.scoreboard", return_value={"events": [event]}) as board, \
                patch("Nba_bot.get_json", return_value=None) as get_json:
            updated = Nba_bot.maj_cache(cache, jour + timedelta(days=1), jour)

        board.assert_called_once()
        get_json.assert_called_once()
        self.assertNotIn(jour.isoformat(), updated["dates_ok"])
        self.assertEqual(updated["schema"], Nba_bot.CACHE_SCHEMA)


class RealOddsOnlyTests(unittest.TestCase):
    def test_match_without_real_props_produces_no_candidates(self):
        jour = date(2026, 12, 27)
        match = {
            "id": "event-1", "jour_et": jour, "spread": 0.0, "fav": None,
            "debut": None,
            "dom": {"id": "home", "abr": "HOM", "nom": "Home"},
            "ext": {"id": "away", "abr": "AWY", "nom": "Away"},
        }
        index = {"equipes": {}, "joueurs": {}, "cache": {"noms": {}}}

        with patch("builtins.print") as output:
            candidates = Nba_bot.candidats(index, [match], {"event-1": {}}, {}, {})

        self.assertEqual(candidates, [])
        self.assertTrue(any("Aucune cote réelle" in str(call) for call in output.call_args_list))
        self.assertFalse(hasattr(Nba_bot, "paliers_estimes"))


if __name__ == "__main__":
    unittest.main()
