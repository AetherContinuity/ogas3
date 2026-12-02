# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/tn025-s1-malli-pyynto.txt",
 "pyynto_sha256": "0c50adf8c2c6ba93048c815b8a0c79c864670007976690e4e8a0ead1ddd680f1",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-02T17:08:43+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 2245,
  "completion_tokens": 38541,
  "total_tokens": 40786,
  "completion_tokens_details": {
   "reasoning_tokens": 33433
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 2048
  }
 },
 "hinta_usd": 0.3899
}
```

### 1. Omat oletukset

- **[A]** Syötesarjan on oltava jatkuva koko vuosi: 8 760 tai 8 784 tuntia. Aikaleimat tulkitaan UTC:ksi, jos aikavyöhyke puuttuu. Vartin arvot aggregoidaan tunnille keskiarvoina. VolagHyn vuositehon laskennassa käytetään oletuksena 8 760 h/v.
- **[A]** Oletushintakynnykset ovat sähkökattilalle 20 €/MWh, VolagHylle 100 €/MWh ja VE2:lle 100 €/MWh. Sähkökattila, CHP ja varakattilat voivat toimia osateholla täyttäen vain jäljellä olevan kysynnän. Sähkökattilan sähkökuorma vastaa sen lämpötehoa.
- **[A]** Varakattiloiden koko 362,1 MW nimellisteho oletetaan käytettäväksi. Pienydinvoimalan teho on `min(smr_mw, kysyntä)`. VolagHyn lämpötehoa ei skaalata uudelleen hintapysähdysten vuoksi.
- **[A]** Nettosähkö on `CHP + VE2 − Mustakorpi − VolagHy − sähkökattila`; nykyinen 121,17 MW jätetään vain vertailutiedoksi. Pahin 168 tunnin jakso on pienin liukuva nettosähkön summa. VE2 voi käydä viimeisen tunnin osittain suhteessa jäljellä olevaan polttoaineeseen. Täydennys lisätään tunnin alussa ja varasto rajataan alkukapasiteettiin.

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
    vuosi_gwh [O], huippu_mw [O], tasapaino_c [A], vuositunnit [A]
    pitkalahti_mw [O], smr_mw [S/A], volaghy_gwh_v [S], dc_lampo_mw [A]
    sahkokattila_mw [O], sahkokattila_kynnys [A], chp_mw [A]
    chp_sahko_osuus [A], varakattilat_mw [O nimellinen; A käytettävyys]
    jarjestys [A], dc_sahko_mw [S], volaghy_kaytossa [S]
    volaghy_sahko_mw [S], volaghy_kynnys [A], ve2_kaytossa [S/A]
    ve2_sahko_mw [S/A], ve2_kynnys [A], lng_mwh [S/A]
    lng_polttoaineteho_mw [S/A], lng_taydennys_mwh_h [A]
    jakelu_huippu_mw [O]
    """
    vuosi_gwh: float = 1015.6
    huippu_mw: float = 300.0
    tasapaino_c: float = 17.0
    vuositunnit: float = 8760.0
    pitkalahti_mw: float = 3.5
    smr_mw: float = 0.0
    volaghy_gwh_v: float = 640.0
    dc_lampo_mw: float = 0.0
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
    lng_taydennys_mwh_h: float = 0.0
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

def kalibroi(tunnit, p):
    n = len(tunnit)
    x = [max(0.0, p.tasapaino_c - r["lampotila_c"]) for r in tunnit]
    xm = max(x)
    nimittaja = sum(x) - n * xm
    if abs(nimittaja) < 1e-12:
        raise ValueError("Kalibrointi on singulaarinen: lämpötilavaihtelua ei ole")
    k = (p.vuosi_gwh * 1000.0 - p.huippu_mw * n) / nimittaja
    q0 = p.huippu_mw - k * xm
    if q0 < 0:
        raise ValueError(f"Kalibrointi antoi q0 < 0: {q0}")
    return q0, k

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
    tulokset = []
    lampo_summat = dict.fromkeys(LAHTEET, 0.0)
    lng, loppui, kayntitunnit = p.lng_mwh, None, 0.0

    for r in tunnit:
        aika, hinta = r["aika_utc"], r["hinta_eur_mwh"]
        q = q0 + k * max(0.0, p.tasapaino_c - r["lampotila_c"])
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

        for nimi in LAHTEET:
            lampo_summat[nimi] += lampo[nimi]
        tuotanto = sum(lampo.values())
        hylatty, vaje = max(0.0, tuotanto - q), max(0.0, q - tuotanto)

        lng = min(p.lng_mwh, lng + p.lng_taydennys_mwh_h)
        kaynti_h, ve2_s = 0.0, 0.0
        if p.ve2_kaytossa and hinta >= p.ve2_kynnys and lng > 0.0:
            kaynti_h = min(1.0, lng / p.lng_polttoaineteho_mw)
            ve2_s = p.ve2_sahko_mw * kaynti_h
            lng = max(0.0, lng - p.lng_polttoaineteho_mw * kaynti_h)
            kayntitunnit += kaynti_h
            if lng == 0.0 and loppui is None:
                loppui = (aika + timedelta(hours=kaynti_h)).isoformat()

        chp_s = lampo["chp"] * p.chp_sahko_osuus
        mk = p.dc_sahko_mw
        vk = p.volaghy_sahko_mw if volaghy_on else 0.0
        sk = lampo["sahkokattila"]
        netto = chp_s + ve2_s - mk - vk - sk
        tulokset.append({
            "aika_utc": aika.isoformat(),
            "lampotila_c": r["lampotila_c"], "hinta_eur_mwh": hinta,
            "kysynta_mw": q, "tuotanto_mw": tuotanto,
            "hylatty_mw": hylatty, "vaje_mw": vaje, "lampo_mw": lampo,
            "chp_sahko_mwh": chp_s, "ve2_sahko_mwh": ve2_s,
            "mustakorpi_kuorma_mwh": mk, "volaghy_kuorma_mwh": vk,
            "sahkokattila_kuorma_mwh": sk, "nettosahko_mwh": netto,
            "ve2_kaynti_h": kaynti_h, "lng_mwh": lng,
        })

    kuormat = {
        "mustakorpi": sum(r["mustakorpi_kuorma_mwh"] for r in tulokset) / 1000.0,
        "volaghy": sum(r["volaghy_kuorma_mwh"] for r in tulokset) / 1000.0,
        "sahkokattila": sum(r["sahkokattila_kuorma_mwh"] for r in tulokset) / 1000.0,
    }
    kuormat["yhteensa"] = sum(kuormat.values())
    yhteenveto = {
        "kalibrointi": {"q0_mw": q0, "k_mw_per_c": k},
        "lampo_gwh": {n: v / 1000.0 for n, v in lampo_summat.items()},
        "hylatty_lampo_gwh": sum(r["hylatty_mw"] for r in tulokset) / 1000.0,
        "vajetunnit": sum(r["vaje_mw"] > 1e-9 for r in tulokset),
        "vaje_gwh": sum(r["vaje_mw"] for r in tulokset) / 1000.0,
        "chp_sahko_gwh": sum(r["chp_sahko_mwh"] for r in tulokset) / 1000.0,
        "kuormat_gwh": kuormat,
        "nettosahko_gwh": sum(r["nettosahko_mwh"] for r in tulokset) / 1000.0,
        "nettosahko_tunneittain": [
            {"aika_utc": r["aika_utc"], "nettosahko_mwh": r["nettosahko_mwh"]}
            for r in tulokset
        ],
        "pahin_168h": _pahin_168(tulokset),
        "kaasumoottori": {
            "kayntitunnit": kayntitunnit,
            "sahko_gwh": sum(r["ve2_sahko_mwh"] for r in tulokset) / 1000.0,
            "lng_loppumishetki_utc": loppui,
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
    args = ap.parse_args()
    _, yhteenveto = aja(tee_skenaario(args.skenaario), lue_csv(args.sarja_csv))
    print(json.dumps(yhteenveto, ensure_ascii=False, indent=2, allow_nan=False))

if __name__ == "__main__":
    main()
```

```python
# test_s1_tase.py
import unittest
from datetime import datetime, timedelta, timezone
from s1_tase import Parametrit, aja, tee_skenaario, tunneiksi

ALOITUS = datetime(2025, 1, 1, tzinfo=timezone.utc)

def tee_sarja(kylmia=2190):
    return [{
        "aika_utc": (ALOITUS + timedelta(hours=i)).isoformat(),
        "lampotila_c": -3.0 if i < kylmia else 20.0,
        "hinta_eur_mwh": 50.0,
    } for i in range(8760)]

class TaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sarja = tee_sarja()
        cls.s0, cls.y0 = aja(Parametrit(), cls.sarja)

    def test_kalibrointi(self):
        energia = sum(r["kysynta_mw"] for r in self.s0) / 1000.0
        huippu = max(r["kysynta_mw"] for r in self.s0)
        self.assertAlmostEqual(energia, 1015.6, delta=1015.6 * 0.001)
        self.assertAlmostEqual(huippu, 300.0, delta=300.0 * 0.001)

    def test_lampotase_joka_tunti(self):
        for r in self.s0:
            self.assertAlmostEqual(
                r["kysynta_mw"],
                r["tuotanto_mw"] - r["hylatty_mw"] + r["vaje_mw"],
                delta=1e-6,
            )

    def test_s0_ei_vajetta(self):
        self.assertEqual(self.y0["vajetunnit"], 0)
        self.assertAlmostEqual(self.y0["vaje_gwh"], 0.0, delta=1e-9)

    def test_s1c_hylkaa_lampoa_kesalla(self):
        tul, y = aja(tee_skenaario("S1c"), self.sarja)
        self.assertGreater(y["hylatty_lampo_gwh"], 0.0)
        self.assertTrue(any(
            datetime.fromisoformat(r["aika_utc"]).month == 7
            and r["hylatty_mw"] > 0.0 for r in tul
        ))

    def test_lng_ei_negatiivinen_ja_moottori_pysahtyy(self):
        p = tee_skenaario("S1a")
        p.ve2_kynnys = 0.0
        tul, y = aja(p, self.sarja)
        self.assertTrue(all(r["lng_mwh"] >= 0.0 for r in tul))
        self.assertIsNotNone(y["kaasumoottori"]["lng_loppumishetki_utc"])
        loppu = next(i for i, r in enumerate(tul) if r["lng_mwh"] == 0.0)
        self.assertTrue(all(r["ve2_sahko_mwh"] == 0.0
                            for r in tul[loppu + 1:]))
        self.assertAlmostEqual(y["kaasumoottori"]["kayntitunnit"],
                               25020.0 / 490.0, delta=1e-9)

    def test_negatiivinen_q0_nostaa_virheen(self):
        with self.assertRaises(ValueError):
            aja(Parametrit(), tee_sarja(kylmia=4380))

    def test_vartit_aggregoidaan_keskiarvona(self):
        rivit = [{
            "aika_utc": (ALOITUS + timedelta(minutes=15 * i)).isoformat(),
            "lampotila_c": float(i),
            "hinta_eur_mwh": float(10 * i),
        } for i in range(4)]
        tunnit = tunneiksi(rivit)
        self.assertEqual(len(tunnit), 1)
        self.assertEqual(tunnit[0]["lampotila_c"], 1.5)
        self.assertEqual(tunnit[0]["hinta_eur_mwh"], 15.0)

if __name__ == "__main__":
    unittest.main()
```

### 4. Rajaukset

- Malli ei arvioi hankkeiden toteutumistodennäköisyyttä, investointikannattavuutta, sähkön hinnan muodostumista, päästöjä tai polttoaineiden saatavuutta.
- Siinä ei ole lämpövarastoa, kaukolämpöverkon häviöitä tai dynamiikkaa, käyttökatkoja, käynnistyskustannuksia eikä osakuormasta riippuvia hyötysuhteita.
- Nettosähkö ei ole koko Kuopion sähkötase eikä jakeluverkon kuormitusmalli. Siirtorajoja, verkonhäviöitä ja nykyistä 121,17 MW kuormaa ei lasketa mukaan.
- Lämpökysyntä on yhden vuoteen kalibroitu staattinen lämpötilafunktio. Malli ei erottele käyttövettä ja tilalämmitystä eikä ennusta tulevien vuosien kysyntää.
