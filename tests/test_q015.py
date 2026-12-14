"""Q-015: poiminta tunnetuista tiedotelauseista (data/q015/suppilo-ehdokkaat.json, 14.12.2026)."""
import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import q015

JUURI = os.path.join(os.path.dirname(__file__), "..")


def lauseet(osa):
    d = json.load(open(os.path.join(JUURI, "data/q015/suppilo-ehdokkaat.json"), encoding="utf-8"))
    return " ".join(x["lause"] for x in d["diag_lauseet"] if osa in x["url"])


class T(unittest.TestCase):
    def test_puolivuosi_2026_sopimus_3(self):
        p = q015.poimi(lauseet("puolivuosikatsaus-1.1.30.62.2026"))
        self.assertEqual(p["sopimus_gw"], 3); self.assertEqual(p["sopimus_kaava"], "kiintea")

    def test_ruuhka_lokakuu_sopimus_5(self):
        self.assertEqual(q015.poimi(lauseet("ruuhkautunut"))["sopimus_gw"], 5)

    def test_tilinpaatos_2025_kysely_100(self):
        p = q015.poimi(lauseet("tilinpaatostiedote-tammijoulukuu-2025"))
        self.assertEqual(p["kysely_gw"], 100); self.assertEqual(p["kysely_kaava"], "kiintea")

    def test_puuttuva_on_none(self):
        p = q015.poimi("Fingrid solmi noin 50 uutta liittymissopimusta.")
        self.assertIsNone(p["sopimus_gw"]); self.assertIsNone(p["kysely_gw"])
        self.assertIsNone(q015.suhde(None, 100))

    def test_megawatit_ja_vara(self):
        p = q015.poimi("Sähkön kulutuksen liityntäkyselyt ovat yhteensä 120 000 megawattia.")
        self.assertEqual(p["kysely_gw"], 120); self.assertEqual(p["kysely_kaava"], "laajennettu")

    def test_katsaus_pdf_145(self):
        lause = "kulutuksen kapasiteettia lisäävien liityntäkyselyiden kumulatiivinen määrä on yli 145 gigawattia."
        p = q015.poimi(lause)
        self.assertEqual(p["kysely_gw"], 145); self.assertEqual(p["kysely_kaava"], "kiintea")

    def test_suhde(self):
        self.assertAlmostEqual(q015.suhde(5, 100), 0.05)


if __name__ == "__main__":
    unittest.main()
