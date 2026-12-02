# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/tn025-heat-kimi-pyynto.txt",
 "pyynto_sha256": "d3ae3026964183fb9fbe78b6b376f43c50982366f1f3810b25c803ba4547f422",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-02T18:02:31+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 5631,
  "completion_tokens": 13869,
  "total_tokens": 19500,
  "completion_tokens_details": {
   "reasoning_tokens": 10416
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 5631
  }
 },
 "hinta_usd": 0.15
}
```

### Omat oletukset [A]

- **[A1]** `priority` on lueteltava jokainen tarjottu lähde täsmälleen kerran. Puuttuva, ylimääräinen tai toistuva tunniste aiheuttaa `ValueError`-virheen.
- **[A2]** `chp_coupled` vaatii positiivisen `available_mwth`:n ja toimituksen välillä `[0, available_mwth]`. Dispatch hylkää myös nollatarjouksen, jossa on nollasta poikkeava CHP-sähkö- tai polttoainearvo.
- Negatiivisen tarjonnan ja sähkösuhteen virhe tulee jo valmiista `HeatOffer`-validoinnista (`core/types.py`:83–88); dispatch tarkistaa ne myös puolustuksen vuoksi.

```python
# heat/dispatch.py
"""Prioriteettijärjestykseen perustuva lämmön dispatch; suureet ovat tehoja."""
from core.types import HeatDispatch, HeatOffer


def chp_coupled(
    offer: HeatOffer, delivered_mwth: float
) -> tuple[float, float]:
    """Johda CHP-sähkö ja polttoaine lineaarisesti toimitetusta lämmöstä."""
    available = offer.available_mwth
    if available <= 0:
        raise ValueError("CHP available_mwth must be positive")
    if delivered_mwth < 0 or delivered_mwth > available:
        raise ValueError("delivered_mwth must be within the offered heat")
    share = delivered_mwth / available
    return (
        offer.coupled_electricity_mw * share,
        offer.fuel_mw_lhv * share,
    )


def dispatch_heat(
    heat_demand_mwth: float,
    offers: list[HeatOffer],
    priority: list[str],
    duration_h: float = 1.0,
) -> HeatDispatch:
    if heat_demand_mwth < 0:
        raise ValueError("heat_demand_mwth cannot be negative")
    if duration_h <= 0:
        raise ValueError("duration_h must be positive")

    by_source: dict[str, HeatOffer] = {}
    for offer in offers:
        if offer.source in by_source:
            raise ValueError(f"duplicate heat source: {offer.source}")
        if min(
            offer.available_mwth,
            offer.electricity_mw_per_mwth,
            offer.coupled_electricity_mw,
            offer.fuel_mw_lhv,
        ) < 0:
            raise ValueError("offer values cannot be negative")
        if offer.available_mwth == 0 and (
            offer.coupled_electricity_mw > 0 or offer.fuel_mw_lhv > 0
        ):
            raise ValueError("zero-sized CHP offer cannot have coupled output")
        by_source[offer.source] = offer

    if (
        len(priority) != len(set(priority))
        or set(priority) != set(by_source)
    ):
        raise ValueError(
            "priority must contain every offered source exactly once and no others"
        )

    delivered = {source: 0.0 for source in by_source}
    remaining = heat_demand_mwth

    # Ainoa dispatch-järjestys on eksplisiittinen priority.
    for source in priority:
        offer = by_source[source]
        take = min(offer.available_mwth, remaining)
        delivered[source] = take
        remaining -= take

    rejected = {
        source: by_source[source].available_mwth - delivered[source]
        for source in by_source
    }
    heat_pump_electricity = sum(
        delivered[offer.source] * offer.electricity_mw_per_mwth
        for offer in by_source.values()
        if offer.electricity_mw_per_mwth > 0
    )

    # duration_h validoidaan, mutta tehoja ei muuteta HeatDispatchiin energioiksi.
    return HeatDispatch(
        delivered_by_source_mwth=delivered,
        rejected_by_source_mwth=rejected,
        unmet_heat_mwth=remaining,
        heat_pump_electricity_mw=heat_pump_electricity,
    )
```

```python
# heat/test_dispatch.py
import unittest

from core.types import HeatOffer, Provenance
from heat.dispatch import chp_coupled, dispatch_heat

TOL = 1e-9


def _offer(source, available, ratio=0.0, coupled=0.0, fuel=0.0):
    return HeatOffer(
        source=source,
        available_mwth=available,
        provenance=Provenance("S", "synthetic heat dispatch test"),
        electricity_mw_per_mwth=ratio,
        coupled_electricity_mw=coupled,
        fuel_mw_lhv=fuel,
    )


class TestHeatDispatch(unittest.TestCase):
    def _assert_balances(self, result, demand, offers):
        delivered = result.delivered_by_source_mwth
        rejected = result.rejected_by_source_mwth
        sources = {offer.source for offer in offers}
        self.assertEqual(set(delivered), sources)
        self.assertEqual(set(rejected), sources)

        total_delivered = sum(delivered.values())
        self.assertAlmostEqual(
            demand,
            total_delivered + result.unmet_heat_mwth,
            delta=TOL,
        )
        self.assertAlmostEqual(
            sum(offer.available_mwth for offer in offers),
            total_delivered + sum(rejected.values()),
            delta=TOL,
        )
        self.assertLessEqual(total_delivered, demand + TOL)

        expected_hp_electricity = 0.0
        for offer in offers:
            source_delivered = delivered[offer.source]
            self.assertLessEqual(
                source_delivered, offer.available_mwth + TOL
            )
            self.assertAlmostEqual(
                offer.available_mwth,
                source_delivered + rejected[offer.source],
                delta=TOL,
            )
            if offer.electricity_mw_per_mwth > 0:
                expected_hp_electricity += (
                    source_delivered * offer.electricity_mw_per_mwth
                )
        self.assertAlmostEqual(
            result.heat_pump_electricity_mw,
            expected_hp_electricity,
            delta=TOL,
        )

    def test_h01_excess_waste_heat(self):
        # Käsin, priority=["dc_hp"]: toimitus=min(40,60)=40, hylky=20,
        # vaje=0 ja sähkö=40*(1/3)=40/3 MW; hylätystä ei tule sähköä.
        hp = _offer("dc_hp", 60.0, ratio=1.0 / 3.0)
        result = dispatch_heat(40.0, [hp], ["dc_hp"])
        self.assertAlmostEqual(
            result.delivered_by_source_mwth["dc_hp"], 40.0, delta=TOL
        )
        self.assertAlmostEqual(
            result.rejected_by_source_mwth["dc_hp"], 20.0, delta=TOL
        )
        self.assertAlmostEqual(result.unmet_heat_mwth, 0.0, delta=TOL)
        self.assertAlmostEqual(
            result.heat_pump_electricity_mw, 40.0 / 3.0, delta=TOL
        )
        self._assert_balances(result, 40.0, [hp])

    def test_h02_chp_then_heat_pump(self):
        # Käsin, priority=["chp","hp"]: CHP=50, HP=min(60,50)=50,
        # HP-hylky=10, HP-sähkö=50/3, vaje=0; CHP osuus 50/50=1.
        chp = _offer("chp", 50.0, coupled=10.0, fuel=100.0)
        hp = _offer("hp", 60.0, ratio=1.0 / 3.0)
        result = dispatch_heat(100.0, [chp, hp], ["chp", "hp"])
        self.assertAlmostEqual(
            result.delivered_by_source_mwth["chp"], 50.0, delta=TOL
        )
        self.assertAlmostEqual(
            result.delivered_by_source_mwth["hp"], 50.0, delta=TOL
        )
        self.assertAlmostEqual(
            result.rejected_by_source_mwth["hp"], 10.0, delta=TOL
        )
        self.assertAlmostEqual(result.unmet_heat_mwth, 0.0, delta=TOL)
        self.assertAlmostEqual(
            result.heat_pump_electricity_mw, 50.0 / 3.0, delta=TOL
        )
        electricity, fuel = chp_coupled(
            chp, result.delivered_by_source_mwth["chp"]
        )
        self.assertAlmostEqual(electricity, 10.0, delta=TOL)
        self.assertAlmostEqual(fuel, 100.0, delta=TOL)
        self._assert_balances(result, 100.0, [chp, hp])

    def test_h03_zero_heat_demand(self):
        # Käsin, priority=["hp"]: toimitus=0, hylky=60, vaje=0,
        # sähkö=0*(1/3)=0 MW.
        hp = _offer("hp", 60.0, ratio=1.0 / 3.0)
        result = dispatch_heat(0.0, [hp], ["hp"])
        self.assertAlmostEqual(
            result.delivered_by_source_mwth["hp"], 0.0, delta=TOL
        )
        self.assertAlmostEqual(
            result.rejected_by_source_mwth["hp"], 60.0, delta=TOL
        )
        self.assertAlmostEqual(result.heat_pump_electricity_mw, 0.0, delta=TOL)
        self._assert_balances(result, 0.0, [hp])

    def test_h04_insufficient_supply(self):
        # Käsin, priority=["chp","hp"]: toimitus=40+30=70, vaje=30,
        # hylky=0 ja HP-sähkö=30*(1/3)=10 MW.
        chp = _offer("chp", 40.0)
        hp = _offer("hp", 30.0, ratio=1.0 / 3.0)
        result = dispatch_heat(100.0, [chp, hp], ["chp", "hp"])
        self.assertAlmostEqual(
            sum(result.delivered_by_source_mwth.values()), 70.0, delta=TOL
        )
        self.assertAlmostEqual(result.unmet_heat_mwth, 30.0, delta=TOL)
        self.assertAlmostEqual(
            sum(result.rejected_by_source_mwth.values()), 0.0, delta=TOL
        )
        self.assertAlmostEqual(
            result.heat_pump_electricity_mw, 10.0, delta=TOL
        )
        self._assert_balances(result, 100.0, [chp, hp])

    def test_h05_priority_controls_delivery(self):
        # Käsin, priority=["A","B"]: A=40, B=10, B-hylky=30.
        # Käänteisellä priority=["B","A"]: B=40, A=10; yhteensä aina 50.
        offers = [_offer("A", 40.0), _offer("B", 40.0)]
        forward = dispatch_heat(50.0, offers, ["A", "B"])
        self.assertAlmostEqual(
            forward.delivered_by_source_mwth["A"], 40.0, delta=TOL
        )
        self.assertAlmostEqual(
            forward.delivered_by_source_mwth["B"], 10.0, delta=TOL
        )
        self.assertAlmostEqual(
            forward.rejected_by_source_mwth["B"], 30.0, delta=TOL
        )
        self._assert_balances(forward, 50.0, offers)

        reverse = dispatch_heat(50.0, offers, ["B", "A"])
        self.assertAlmostEqual(
            reverse.delivered_by_source_mwth["B"], 40.0, delta=TOL
        )
        self.assertAlmostEqual(
            reverse.delivered_by_source_mwth["A"], 10.0, delta=TOL
        )
        self.assertAlmostEqual(
            sum(reverse.delivered_by_source_mwth.values()), 50.0, delta=TOL
        )
        self._assert_balances(reverse, 50.0, offers)

    def test_h06_invalid_inputs(self):
        # Käsin: kaikki virhesyötteet -> ValueError eikä dispatch-tulosta.
        # Priorityt: ["hp"], duplikaateilla ["x","x"] ja puuttuvalla [].
        hp = _offer("hp", 60.0, ratio=1.0 / 3.0)
        with self.assertRaises(ValueError):
            dispatch_heat(-1.0, [hp], ["hp"])
        with self.assertRaises(ValueError):
            _offer("negative_available", -1.0)
        with self.assertRaises(ValueError):
            dispatch_heat(
                1.0, [_offer("x", 1.0), _offer("x", 1.0)], ["x", "x"]
            )
        with self.assertRaises(ValueError):
            dispatch_heat(1.0, [hp], [])
        with self.assertRaises(ValueError):
            _offer("negative_ratio", 1.0, ratio=-1.0 / 3.0)

        zero_chp = _offer("zero_chp", 0.0, coupled=10.0, fuel=100.0)
        with self.assertRaises(ValueError):
            dispatch_heat(0.0, [zero_chp], ["zero_chp"])
        with self.assertRaises(ValueError):
            chp_coupled(zero_chp, 0.0)

        # Virheille ei ole tulostasetta; tyhjä kelvollinen dispatch antaa 0=0+0.
        empty = dispatch_heat(0.0, [], [])
        self._assert_balances(empty, 0.0, [])


if __name__ == "__main__":
    unittest.main()
```

### Rajaukset

- Moduuli ei laske kysyntäprofiilia tai COP:ia, muuta raakaa hukkalämpöä toimituskelpoiseksi, optimoi hintoja tai hydrauliikkaa, mallinna epälineaarista CHP:itä, sähkötaseita tai polttoainelogistiikkaa.
- `HeatDispatch` ei sisällä CHP-sähkön tai polttoaineen kenttiä (`core/types.py`:91–103). Ne palautetaan vain erillisestä `chp_coupled`-kutsusta, eikä niitä lisätä lämpöpumpun sähkötehoon.
- `duration_h` vain validoidaan; MW-arvoja ei muuteta MWh-arvoiksi.
- `heat/__init__.py` luodaan tyhjänä, 0-tavuisena tiedostona. Ajoympäristöä ei ole, joten testejä ei ole tässä suoritettu.
