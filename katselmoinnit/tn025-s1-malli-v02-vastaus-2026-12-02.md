# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/tn025-s1-malli-v02-pyynto.txt",
 "pyynto_sha256": "1c89fb63dc1840cb221ea55eb577fc8fdfc8a2a723549d38835b23d38783b4e3",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-02T17:27:10+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 6869,
  "completion_tokens": 27556,
  "total_tokens": 34425,
  "completion_tokens_details": {
   "reasoning_tokens": 20223
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 6656
  }
 },
 "hinta_usd": 0.2893
}
```

### Uudet oletukset [A]

- Kaukolämmön kesäkuorma `q0 = 35 MW`. Vuosienergia kalibroi vain kulman `k`; 300 MW on kapasiteettiraja, ei pakotettu huippu.
- LNG-säiliöauto sisältää johdettuna `490 MW / 2 = 245 MWh`. Normaali täydennys on enintään `2 × 245 = 490 MWh/h`; saarroissa täydennys on nolla.
- Datakeskuksen lämpöpumppujen `COP = 3,0`, ja sähkökuorma lasketaan kaukolämpöön kytketystä `dc_lampo_mw`-tehosta.
- Kuopion perussähkökuormasta 30 % on lämpötilariippuvaista. Sekä perustaso että lämpötilariippuvuus kalibroidaan vuosisiirtoon 606,7 GWh; sama 17 °C:n tasapainolämpötila säilyy.

```python
# s1_tase.py
import argparse, csv, json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

LAHTEET = ("pitkalahti", "pienydinvoimala", "volaghy", "datakeskus",
           "sahkokattila", "chp", "varakattilat")

@dataclass
class Parametrit:
    """Kentät [luokka]:
    vuosi_gwh [O], huippu_mw [O kapasiteetti], q0_mw [A], tasapaino_c [A]
    vuositunnit [A], pitkalahti_mw [O], smr_mw [S/A], volaghy_gwh_v [S]
    dc_lampo_mw [A], dc_cop [A], sahkokattila_mw [O]
    sahkokattila_kynnys [A], chp_mw [A], chp_sahko_osuus [A]
    varakattilat_mw [O nimellinen; A käytettävyys], jarjestys [A]
    dc_sahko_mw [S], volaghy_kaytossa [S], volaghy_sahko_mw [S]
    volaghy_kynnys [A], ve2_kaytossa [S/A], ve2_sahko_mw [S/A]
    ve2_kynnys [A], lng_mwh [S/A varaston kapasiteetti ja alkutäyttö]
    lng_polttoaineteho_mw [S/A], lng_rekka_mwh [A johdettu]
    lng_rekat_h [A], kuopio_vuosi_gwh [O], kuopio_lampotila_osuus [A]
    jakelu_huippu_mw [O]
    """
    vuosi_gwh: float = 1015.6
    huippu_mw: float = 300.0
    q0_mw: float = 35.0
    tasapaino_c: float = 17.0
    vuositunnit: float = 8760.0
    pitkalahti_mw: float = 3.5
    smr_mw: float = 0.0
    volaghy_gwh_v: float = 640.0
    dc_lampo_mw: float = 0.0
    dc_cop: float = 3.0
    sahkokattila_mw: float = 60.0
    sahkokattila_kynnys: float = 20.0
    chp_mw: float = 250.0
    chp_sahko_osuus: float = 0.199
    varakattilat_mw: float = 362.1
    jarjestys: tuple[str, ...] = LAHTEET
    dc_sahko_mw: float = 0.0
    volaghy_kaytossa: bool = False
    volaghy_sahko_mw: float = 250.0
    volaghy_kynnys: float = 100.0
    ve2_kaytossa: bool = False
    ve2_sahko_mw: float = 200.0
    ve2_kynnys: float = 100.0
    lng_mwh: float = 25020.0
    lng_polttoaineteho_mw: float = 490.0
    lng_rekka_mwh: float = 245.0
    lng_rekat_h: float = 2.0
    kuopio_vuosi_gwh: float = 606.7
    kuopio_lampotila_osuus: float = 0.30
    jakelu_huippu_mw: float = 121.17

def _aika(arvo):
    if isinstance(arvo, str):
        arvo = datetime.fromisoformat(arvo.replace("Z", "+00:00"))
    if arvo.tzinfo is None:
        arvo = arvo.replace(tzinfo=timezone.utc)
    return arvo.astimezone(timezone.utc)

def tunneiksi(sarja):
    ryhmat = {}
    for r in sarja:
        a = _aika(r["aika_utc"]).replace(minute=0, second=0, microsecond=0)
        ryhmat.setdefault(a, []).append(r)
    if not ryhmat:
        raise ValueError("Tyhjä aikasarja")
    tulos = [{
        "aika_utc": a,
        "lampotila_c": sum(float(r["lampotila_c"]) for r in rs) / len(rs),
        "hinta_eur_mwh": sum(float(r["hinta_eur_mwh"]) for r in rs) / len(rs),
    } for a, rs in sorted(ryhmat.items())]
    if any(b["aika_utc"] - a["aika_utc"] != timedelta(hours=1)
           for a, b in zip(tulos, tulos[1:])):
        raise ValueError("Sarjan on oltava jatkuva tuntisarja")
    return tulos

def lue_csv(polku):
    with open(polku, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def _asteet(tunnit, p):
    return [max(0.0, p.tasapaino_c - r["lampotila_c"]) for r in tunnit]

def kalibroi(tunnit, p):
    n = len(tunnit)
    energia = p.vuosi_gwh * 1000.0
    if p.q0_mw * n >= energia:
        raise ValueError("q0 * tunnit on vähintään yhtä suuri kuin vuosienergia")
    astesumma = sum(_asteet(tunnit, p))
    if astesumma < 1e-12:
        raise ValueError("Kalibrointi on singulaarinen: lämpötilavaihtelua ei ole")
    return p.q0_mw, (energia - p.q0_mw * n) / astesumma

def kalibroi_peruskuorma(tunnit, p):
    n = len(tunnit)
    astesumma = sum(_asteet(tunnit, p))
    if astesumma < 1e-12:
        raise ValueError("Peruskuorman lämpötilaosuutta ei voida kalibroida")
    energia = p.kuopio_vuosi_gwh * 1000.0
    osuus = p.kuopio_lampotila_osuus
    return (1.0 - osuus) * energia / n, osuus * energia / astesumma

def aja_tunti(p, q0, k, tila, rivi):
    """Tila sisältää lng, loppui, kayntitunnit, perus_a ja perus_b."""
    aika = _aika(rivi["aika_utc"])
    lampotila = float(rivi["lampotila_c"])
    hinta = float(rivi["hinta_eur_mwh"])
    x = max(0.0, p.tasapaino_c - lampotila)
    q = q0 + k * x
    volaghy_on = p.volaghy_kaytossa and hinta <= p.volaghy_kynnys
    lampo = dict.fromkeys(LAHTEET, 0.0)

    for nimi in p.jarjestys:
        if nimi not in LAHTEET:
            raise ValueError(f"Tuntematon lämmönlähde: {nimi}")
        jaljella = max(0.0, q - sum(lampo.values()))
        if nimi == "pitkalahti":
            lampo[nimi] = p.pitkalahti_mw
        elif nimi == "pienydinvoimala":
            lampo[nimi] = min(p.smr_mw, q)
        elif nimi == "volaghy":
            lampo[nimi] = (p.volaghy_gwh_v * 1000.0 / p.vuositunnit
                           if volaghy_on else 0.0)
        elif nimi == "datakeskus":
            lampo[nimi] = p.dc_lampo_mw
        elif nimi == "sahkokattila":
            if hinta <= p.sahkokattila_kynnys:
                lampo[nimi] = min(p.sahkokattila_mw, jaljella)
        elif nimi == "chp":
            lampo[nimi] = min(p.chp_mw, jaljella)
        elif nimi == "varakattilat":
            lampo[nimi] = min(p.varakattilat_mw, jaljella)

    tuotanto = sum(lampo.values())
    hylatty = max(0.0, tuotanto - q)
    vaje = max(0.0, q - tuotanto)

    tila["lng"] = min(
        p.lng_mwh, tila["lng"] + p.lng_rekat_h * p.lng_rekka_mwh)
    kaynti_h, ve2_s = 0.0, 0.0
    if p.ve2_kaytossa and hinta >= p.ve2_kynnys and tila["lng"] > 0.0:
        kaynti_h = min(1.0, tila["lng"] / p.lng_polttoaineteho_mw)
        ve2_s = p.ve2_sahko_mw * kaynti_h
        tila["lng"] = max(
            0.0, tila["lng"] - p.lng_polttoaineteho_mw * kaynti_h)
        tila["kayntitunnit"] += kaynti_h
        if tila["lng"] == 0.0 and tila["loppui"] is None:
            tila["loppui"] = (aika + timedelta(hours=kaynti_h)).isoformat()

    if p.dc_lampo_mw and p.dc_cop <= 0.0:
        raise ValueError("dc_cop täytyy olla positiivinen")
    dc_lp = p.dc_lampo_mw / p.dc_cop if p.dc_lampo_mw else 0.0
    chp_s = lampo["chp"] * p.chp_sahko_osuus
    mk = p.dc_sahko_mw
    vk = p.volaghy_sahko_mw if volaghy_on else 0.0
    sk = lampo["sahkokattila"]
    perus = tila["perus_a"] + tila["perus_b"] * x
    netto_uudet = chp_s + ve2_s - mk - vk - sk - dc_lp
    return {
        "aika_utc": aika.isoformat(),
        "lampotila_c": lampotila, "hinta_eur_mwh": hinta,
        "kysynta_mw": q, "tuotanto_mw": tuotanto,
        "hylatty_mw": hylatty, "vaje_mw": vaje, "lampo_mw": lampo,
        "chp_sahko_mwh": chp_s, "ve2_sahko_mwh": ve2_s,
        "mustakorpi_kuorma_mwh": mk, "volaghy_kuorma_mwh": vk,
        "sahkokattila_kuorma_mwh": sk,
        "dc_lampopumput_kuorma_mwh": dc_lp, "peruskuorma_mwh": perus,
        "nettosahko_uudet_mwh": netto_uudet,
        "nettosahko_mwh": netto_uudet - perus,
        "ve2_kaynti_h": kaynti_h, "lng_mwh": tila["lng"],
    }

def _pahin_168(t):
    if len(t) < 168:
        return None
    net = [r["nettosahko_mwh"] for r in t]
    summa = sum(net[:168])
    paras_i, paras_s = 0, summa
    for i in range(1, len(t) - 167):
        summa += net[i + 167] - net[i - 1]
        if summa < paras_s:
            paras_i, paras_s = i, summa
    return {
        "alku_utc": t[paras_i]["aika_utc"],
        "viimeinen_tunti_utc": t[paras_i + 167]["aika_utc"],
        "nettosahko_gwh": paras_s / 1000.0,
        "keskiteho_mw": paras_s / 168.0,
    }

def aja(p: Parametrit, sarja) -> tuple[list[dict], dict]:
    tunnit = tunneiksi(sarja)
    if len(tunnit) not in (8760, 8784):
        raise ValueError("Kalibrointi vaatii 8760 tai 8784 tuntia")
    q0, k = kalibroi(tunnit, p)
    perus_a, perus_b = kalibroi_peruskuorma(tunnit, p)
    tila = {"lng": p.lng_mwh, "loppui": None, "kayntitunnit": 0.0,
            "perus_a": perus_a, "perus_b": perus_b}
    tulokset = []
    lampo_summat = dict.fromkeys(LAHTEET, 0.0)
    for rivi in tunnit:
        tulos = aja_tunti(p, q0, k, tila, rivi)
        tulokset.append(tulos)
        for nimi in LAHTEET:
            lampo_summat[nimi] += tulos["lampo_mw"][nimi]

    kuormat = {
        "mustakorpi": sum(r["mustakorpi_kuorma_mwh"] for r in tulokset) / 1000.0,
        "volaghy": sum(r["volaghy_kuorma_mwh"] for r in tulokset) / 1000.0,
        "sahkokattila": sum(r["sahkokattila_kuorma_mwh"] for r in tulokset) / 1000.0,
        "dc_lampopumput": sum(
            r["dc_lampopumput_kuorma_mwh"] for r in tulokset) / 1000.0,
    }
    kuormat["yhteensa"] = sum(kuormat.values())
    perus_gwh = sum(r["peruskuorma_mwh"] for r in tulokset) / 1000.0
    perus_huippu = max(r["peruskuorma_mwh"] for r in tulokset)
    lampo_huippu = max(r["kysynta_mw"] for r in tulokset)
    yhteenveto = {
        "kalibrointi": {"q0_mw": q0, "k_mw_per_c": k},
        "lampo_huippu_mw": lampo_huippu,
        "huippu_ylittaa_kapasiteetin": lampo_huippu > p.huippu_mw,
        "lampo_gwh": {n: v / 1000.0 for n, v in lampo_summat.items()},
        "hylatty_lampo_gwh": sum(r["hylatty_mw"] for r in tulokset) / 1000.0,
        "vajetunnit": sum(r["vaje_mw"] > 1e-9 for r in tulokset),
        "vaje_gwh": sum(r["vaje_mw"] for r in tulokset) / 1000.0,
        "chp_sahko_gwh": sum(r["chp_sahko_mwh"] for r in tulokset) / 1000.0,
        "kuormat_gwh": kuormat,
        "kuopion_peruskuorma": {
            "vuosi_gwh": perus_gwh, "a_mw": perus_a,
            "b_mw_per_c": perus_b,
            "lampotilasta_riippuva_osuus": p.kuopio_lampotila_osuus,
            "huippu_mw": perus_huippu,
            "raportoitu_huippu_mw": p.jakelu_huippu_mw,
            "huippuero_mw": perus_huippu - p.jakelu_huippu_mw,
        },
        "nettosahko_uudet_gwh": sum(
            r["nettosahko_uudet_mwh"] for r in tulokset) / 1000.0,
        "nettosahko_gwh": sum(r["nettosahko_mwh"] for r in tulokset) / 1000.0,
        "nettosahko_tunneittain": [
            {"aika_utc": r["aika_utc"], "nettosahko_mwh": r["nettosahko_mwh"]}
            for r in tulokset
        ],
        "pahin_168h": _pahin_168(tulokset),
        "kaasumoottori": {
            "kayntitunnit": tila["kayntitunnit"],
            "sahko_gwh": sum(r["ve2_sahko_mwh"] for r in tulokset) / 1000.0,
            "lng_loppumishetki_utc": tila["loppui"],
            "lng_jaljella_mwh": tulokset[-1]["lng_mwh"],
        },
        "jakeluverkon_huippu_mw": p.jakelu_huippu_mw,
    }
    return tulokset, yhteenveto

def tee_skenaario(nimi):
    if nimi not in ("S0", "S1a", "S1b", "S1c"):
        raise ValueError(f"Tuntematon skenaario: {nimi}")
    p = Parametrit()
    if nimi != "S0":
        p.dc_sahko_mw, p.ve2_kaytossa = 500.0, True
    if nimi in ("S1b", "S1c"):
        p.volaghy_kaytossa = True
    if nimi == "S1c":
        p.smr_mw, p.dc_lampo_mw = 150.0, 100.0
    return p

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sarja_csv")
    ap.add_argument("--skenaario", required=True,
                    choices=("S0", "S1a", "S1b", "S1c"))
    ap.add_argument("--saarto", action="store_true")
    args = ap.parse_args()
    p = tee_skenaario(args.skenaario)
    if args.saarto:
        p.lng_rekat_h = 0.0
    _, yhteenveto = aja(p, lue_csv(args.sarja_csv))
    print(json.dumps(yhteenveto, ensure_ascii=False, indent=2, allow_nan=False))

if __name__ == "__main__":
    main()
```

```python
# test_s1_tase.py
import unittest
from datetime import datetime, timedelta, timezone
from s1_tase import Parametrit, aja, aja_tunti, tee_skenaario, tunneiksi

ALOITUS = datetime(2025, 1, 1, tzinfo=timezone.utc)

def tee_sarja(kylmia=2190):
    return [{
        "aika_utc": (ALOITUS + timedelta(hours=i)).isoformat(),
        "lampotila_c": -3.0 if i < kylmia else 20.0,
        "hinta_eur_mwh": 50.0,
    } for i in range(8760)]

def tee_tila(lng=25020.0):
    return {"lng": lng, "loppui": None, "kayntitunnit": 0.0,
            "perus_a": 0.0, "perus_b": 0.0}

def tee_tunti(lampotila, hinta, siirtyma=0):
    return {"aika_utc": ALOITUS + timedelta(hours=siirtyma),
            "lampotila_c": lampotila, "hinta_eur_mwh": hinta}

class TaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sarja = tee_sarja()
        cls.s0, cls.y0 = aja(Parametrit(), cls.sarja)

    def test_kalibrointi(self):
        energia = sum(r["kysynta_mw"] for r in self.s0) / 1000.0
        huippu = max(r["kysynta_mw"] for r in self.s0)
        self.assertAlmostEqual(energia, 1015.6, delta=1015.6 * 0.001)
        self.assertEqual(self.y0["kalibrointi"]["q0_mw"], 35.0)
        self.assertAlmostEqual(self.y0["lampo_huippu_mw"], huippu)
        self.assertGreater(huippu, 300.0)
        self.assertTrue(self.y0["huippu_ylittaa_kapasiteetin"])
        perus = self.y0["kuopion_peruskuorma"]
        self.assertAlmostEqual(perus["vuosi_gwh"], 606.7, delta=1e-6)
        self.assertAlmostEqual(
            self.y0["nettosahko_gwh"],
            self.y0["nettosahko_uudet_gwh"] - 606.7, delta=1e-6)

    def test_lampotase_joka_tunti(self):
        for r in self.s0:
            self.assertAlmostEqual(
                r["kysynta_mw"],
                r["tuotanto_mw"] - r["hylatty_mw"] + r["vaje_mw"],
                delta=1e-6)

    def test_s0_ei_vajetta(self):
        self.assertEqual(self.y0["vajetunnit"], 0)
        self.assertAlmostEqual(self.y0["vaje_gwh"], 0.0, delta=1e-9)

    def test_s1c_hylkaa_lampoa_kesalla(self):
        tul, y = aja(tee_skenaario("S1c"), self.sarja)
        self.assertGreater(y["hylatty_lampo_gwh"], 0.0)
        self.assertTrue(any(
            datetime.fromisoformat(r["aika_utc"]).month == 7
            and r["hylatty_mw"] > 0.0 for r in tul))

    def test_lng_ei_negatiivinen_ja_moottori_pysahtyy(self):
        p = tee_skenaario("S1a")
        p.ve2_kynnys = 0.0
        p.lng_rekat_h = 0.0  # Säilytetään alkuperäinen varaston tyhjennystesti.
        tul, y = aja(p, self.sarja)
        self.assertTrue(all(r["lng_mwh"] >= 0.0 for r in tul))
        self.assertIsNotNone(y["kaasumoottori"]["lng_loppumishetki_utc"])
        loppu = next(i for i, r in enumerate(tul) if r["lng_mwh"] == 0.0)
        self.assertTrue(all(r["ve2_sahko_mwh"] == 0.0
                            for r in tul[loppu + 1:]))
        self.assertAlmostEqual(y["kaasumoottori"]["kayntitunnit"],
                               25020.0 / 490.0, delta=1e-9)

    def test_leuto_vuosi_toimii_ja_q0_energiaraja_nostaa_virheen(self):
        _, y = aja(Parametrit(), tee_sarja(kylmia=4380))
        self.assertEqual(y["kalibrointi"]["q0_mw"], 35.0)
        self.assertFalse(y["huippu_ylittaa_kapasiteetin"])
        with self.assertRaises(ValueError):
            aja(Parametrit(q0_mw=200.0), self.sarja)

    def test_vartit_aggregoidaan_keskiarvona(self):
        rivit = [{
            "aika_utc": (ALOITUS + timedelta(minutes=15 * i)).isoformat(),
            "lampotila_c": float(i), "hinta_eur_mwh": float(10 * i),
        } for i in range(4)]
        tunnit = tunneiksi(rivit)
        self.assertEqual(len(tunnit), 1)
        self.assertEqual(tunnit[0]["lampotila_c"], 1.5)
        self.assertEqual(tunnit[0]["hinta_eur_mwh"], 15.0)

class KasinLasketutTunnit(unittest.TestCase):
    def test_s0_miinus_20_ja_hinta_50(self):
        # Käsin: x=17-(-20)=37 °C, q=35+2*37=109 MW.
        # Pitkalahti=3,5 MW; sähkökattila ei käy, koska 50>20;
        # CHP=min(250,109-3,5)=105,5 MW ja varakattilat=0.
        # CHP-sähkö=105,5*0,199=20,9945 MWh.
        r = aja_tunti(tee_skenaario("S0"), 35.0, 2.0, tee_tila(),
                      tee_tunti(-20.0, 50.0))
        self.assertEqual(r["lampo_mw"], {
            "pitkalahti": 3.5, "pienydinvoimala": 0.0, "volaghy": 0.0,
            "datakeskus": 0.0, "sahkokattila": 0.0, "chp": 105.5,
            "varakattilat": 0.0})
        self.assertAlmostEqual(r["chp_sahko_mwh"], 20.9945)

    def test_s1c_plus_15_ja_hinta_10(self):
        # Käsin: q=35 MW ja Volaghy=640000/8760=73,05936073 MW.
        # Ennen sähkökattilaa: 3,5+35+73,05936073+100=211,55936073 MW.
        # Hylätty=211,55936073-35=176,55936073 MW. Kattilalle ei jää
        # lämpötarvetta, joten sen teho ja sähkökuorma ovat 0.
        r = aja_tunti(tee_skenaario("S1c"), 35.0, 0.0, tee_tila(),
                      tee_tunti(15.0, 10.0))
        odotettu = 3.5 + 35.0 + 640000.0 / 8760.0 + 100.0 - 35.0
        self.assertAlmostEqual(r["hylatty_mw"], odotettu)
        self.assertEqual(r["lampo_mw"]["sahkokattila"], 0.0)
        self.assertEqual(r["sahkokattila_kuorma_mwh"], 0.0)
        # Lämpöpumput: 100 MW / 3,0 = 33,333... MWh tunnissa.
        self.assertAlmostEqual(r["dc_lampopumput_kuorma_mwh"], 100.0 / 3.0)

    def test_lng_300_mwh_ilman_rekkoja_kaksi_tuntia(self):
        # Käsin: 200>=100 €/MWh, joten moottori yrittää käynnistyä.
        # Täydennys=0. Ensimmäinen käyntiaika=min(1,300/490)=300/490 h;
        # kulutus=490*(300/490)=300 MWh, joten varasto on nolla.
        # Toisella tunnilla polttoainetta ei ole: käynti ja sähkö ovat 0.
        p = tee_skenaario("S1a")
        p.lng_rekat_h = 0.0
        tila = tee_tila(300.0)
        eka = aja_tunti(p, 35.0, 0.0, tila, tee_tunti(20.0, 200.0))
        toka = aja_tunti(p, 35.0, 0.0, tila, tee_tunti(20.0, 200.0, 1))
        self.assertAlmostEqual(eka["ve2_kaynti_h"], 300.0 / 490.0)
        self.assertAlmostEqual(eka["ve2_sahko_mwh"], 200.0 * 300.0 / 490.0)
        self.assertEqual(eka["lng_mwh"], 0.0)
        self.assertEqual(toka["ve2_kaynti_h"], 0.0)
        self.assertEqual(toka["ve2_sahko_mwh"], 0.0)

if __name__ == "__main__":
    unittest.main()
```

### Muutosloki v0.1 → v0.2

- Korvattu huippupakotettu lämpökalibrointi kiinteällä `q0`:lla ja vuosienergiasta ratkaistulla `k`:lla; lisätty huipun ja kapasiteetin ylityksen raportointi.
- Lisätty LNG:n rekka- ja täydennysparametrit, varastokatto sekä `--saarto`.
- Lisätty datakeskuksen lämpöpumppujen sähkökuorma.
- Lisätty Kuopion 606,7 GWh:n perussähkökuorma, sen huippuvertailu sekä erilliset netot `nettosahko_uudet` ja perustason sisältävä netto. Myös pahin 168 h jakso käyttää nyt perustason sisältävää nettoa.
- Tunnin ajo siirretty `aja_tunti`-funktioon ja testejä täydennetty kolmella käsin lasketulla tapauksella.
