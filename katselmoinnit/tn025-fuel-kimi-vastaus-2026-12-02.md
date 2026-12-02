# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/tn025-fuel-kimi-pyynto.txt",
 "pyynto_sha256": "34f1755dd13c839cd1802410e00d0b06df13a19a101766aad6d720d2c15d9022",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-02T18:44:11+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 5143,
  "completion_tokens": 16132,
  "total_tokens": 21275,
  "completion_tokens_details": {
   "reasoning_tokens": 12784
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 5120
  }
 },
 "hinta_usd": 0.1716
}
```

## 1. Omat oletukset [A]

1. `provenance` on pakollinen metatieto. Sen avaimia tai arvoja ei validoida, koska sopimuksen §3 ei määritä niille virhekäyttäytymistä; moduuli ei myöskään muuta sitä.
2. `delivery_rate`-funktion argumentit tulkitaan §3:n numerosyötteiksi: ne tarkistetaan äärellisiksi ja ei-negatiivisiksi.
3. Pelkistä välilyönneistä koostuva `fuel_name` katsotaan tyhjäksi. F-08 tulkitaan niin, että se käsittää F-01:n, F-02:n, F-04:n, F-05:n sekä kaikki F-03:n 53 aikaväliä.

```python
# fuel/__init__.py
"""TN-025:n polttoainevarastomoduuli."""
```

```python
# fuel/storage.py
"""Yhden polttoainevaraston täydennys ja kulutus aikavälillä."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Mapping, Optional

from core.types import FuelState, Provenance


def _require_finite(name: str, value: float) -> None:
    if not isfinite(value):
        raise ValueError(f"{name} must be finite")


@dataclass(frozen=True)
class StorageConfig:
    fuel_name: str
    capacity_mwh_lhv: float
    delivery_rate_mwh_per_h: float
    provenance: Mapping[str, Provenance]

    def __post_init__(self) -> None:
        if not isinstance(self.fuel_name, str) or not self.fuel_name.strip():
            raise ValueError("fuel_name must not be empty")
        _require_finite("capacity_mwh_lhv", self.capacity_mwh_lhv)
        _require_finite(
            "delivery_rate_mwh_per_h", self.delivery_rate_mwh_per_h
        )
        if self.capacity_mwh_lhv < 0.0:
            raise ValueError("capacity_mwh_lhv cannot be negative")
        if self.delivery_rate_mwh_per_h < 0.0:
            raise ValueError("delivery_rate_mwh_per_h cannot be negative")


def delivery_rate(trucks_per_h: float, truck_mwh_lhv: float) -> float:
    _require_finite("trucks_per_h", trucks_per_h)
    _require_finite("truck_mwh_lhv", truck_mwh_lhv)
    if trucks_per_h < 0.0 or truck_mwh_lhv < 0.0:
        raise ValueError("delivery rate inputs cannot be negative")
    return float(trucks_per_h * truck_mwh_lhv)


def step_storage(
    opening_mwh_lhv: float,
    requested_mw_lhv: float,
    config: StorageConfig,
    duration_h: float = 1.0,
) -> StorageStep:
    _require_finite("opening_mwh_lhv", opening_mwh_lhv)
    _require_finite("requested_mw_lhv", requested_mw_lhv)
    _require_finite("duration_h", duration_h)

    if opening_mwh_lhv < 0.0:
        raise ValueError("opening_mwh_lhv cannot be negative")
    if requested_mw_lhv < 0.0:
        raise ValueError("requested_mw_lhv cannot be negative")
    if duration_h <= 0.0:
        raise ValueError("duration_h must be positive")
    if opening_mwh_lhv > config.capacity_mwh_lhv:
        raise ValueError("opening_mwh_lhv cannot exceed capacity")

    deliveries = min(
        config.delivery_rate_mwh_per_h * duration_h,
        config.capacity_mwh_lhv - opening_mwh_lhv,
    )
    available = opening_mwh_lhv + deliveries
    requested = requested_mw_lhv * duration_h
    consumption = min(requested, available)
    closing = (
        0.0 if consumption == available else available - consumption
    )
    served_fraction = (
        0.0 if requested == 0.0 else consumption / requested
    )

    if consumption > 0.0 and closing == 0.0:
        depleted_offset_h: Optional[float] = (
            consumption / requested_mw_lhv
        )
    else:
        depleted_offset_h = None

    state = FuelState(
        fuel_name=config.fuel_name,
        opening_mwh_lhv=opening_mwh_lhv,
        deliveries_mwh_lhv=deliveries,
        consumption_mwh_lhv=consumption,
        closing_mwh_lhv=closing,
    )
    return StorageStep(
        state=state,
        requested_mwh_lhv=requested,
        served_fraction=served_fraction,
        depleted_offset_h=depleted_offset_h,
    )


@dataclass(frozen=True)
class StorageStep:
    state: FuelState
    requested_mwh_lhv: float
    served_fraction: float
    depleted_offset_h: Optional[float]
```

```python
# fuel/test_storage.py
"""Rajapintasopimuksen testit F-01–F-09."""
import unittest

from core.types import Provenance
from fuel.storage import (
    StorageConfig,
    delivery_rate,
    step_storage,
)

TOL = 1e-9


class StorageTests(unittest.TestCase):
    def make_config(self, capacity=25020.0, rate=490.0, name="LNG"):
        provenance = Provenance("A", "Testisyöte")
        return StorageConfig(
            fuel_name=name,
            capacity_mwh_lhv=capacity,
            delivery_rate_mwh_per_h=rate,
            provenance={
                "capacity_mwh_lhv": provenance,
                "delivery_rate_mwh_per_h": provenance,
            },
        )

    def check_step(
        self, result, deliveries, requested, consumption, closing,
        served, offset=None,
    ):
        pairs = (
            (result.state.deliveries_mwh_lhv, deliveries),
            (result.requested_mwh_lhv, requested),
            (result.state.consumption_mwh_lhv, consumption),
            (result.state.closing_mwh_lhv, closing),
            (result.served_fraction, served),
        )
        for actual, expected in pairs:
            self.assertAlmostEqual(actual, expected, delta=TOL)
        if offset is None:
            self.assertIsNone(result.depleted_offset_h)
        else:
            self.assertAlmostEqual(
                result.depleted_offset_h, offset, delta=TOL
            )

    def test_f01_full_storage(self):
        # Käsin: min(490, 0)=0; kulutus 490; 25020-490=24530.
        result = step_storage(25020.0, 490.0, self.make_config())
        self.check_step(result, 0.0, 490.0, 490.0, 24530.0, 1.0)
        self.assertEqual(result.state.fuel_name, "LNG")

    def test_f02_balance(self):
        # Käsin: täydennys min(490, 490)=490; saldo 24530+490-490=24530.
        result = step_storage(24530.0, 490.0, self.make_config())
        self.check_step(result, 490.0, 490.0, 490.0, 24530.0, 1.0)

    def test_f03_blockade(self):
        # Käsin: 51*490=24990 ja 25020-24990=30. Väli 52: 30/490
        # = 0,061224489795918366; väli 53: kulutus ja served ovat 0.
        config = self.make_config(rate=0.0)
        opening = 25020.0
        for interval in range(1, 54):
            result = step_storage(opening, 490.0, config)
            if interval <= 51:
                closing = 25020.0 - interval * 490.0
                self.check_step(
                    result, 0.0, 490.0, 490.0, closing, 1.0
                )
            elif interval == 52:
                expected = 0.061224489795918366
                self.check_step(
                    result, 0.0, 490.0, 30.0, 0.0, expected, expected
                )
                self.assertEqual(result.state.closing_mwh_lhv, 0.0)
            else:
                self.check_step(
                    result, 0.0, 490.0, 0.0, 0.0, 0.0
                )
            opening = result.state.closing_mwh_lhv

    def test_f04_quarter_hour(self):
        # Käsin: 490*0,25=122,5; saldo 1000+122,5-122,5=1000.
        result = step_storage(
            1000.0, 490.0, self.make_config(), duration_h=0.25
        )
        self.check_step(
            result, 122.5, 122.5, 122.5, 1000.0, 1.0
        )

    def test_f05_capacity_limit(self):
        # Käsin: min(490, 25020-24800)=220; pyyntö 0; loppu 25020.
        result = step_storage(24800.0, 0.0, self.make_config())
        self.check_step(result, 220.0, 0.0, 0.0, 25020.0, 0.0)

    def test_f06_delivery_rate_helper(self):
        # Käsin: 2*245=490,0 ja 0*245=0,0.
        self.assertAlmostEqual(delivery_rate(2, 245), 490.0, delta=TOL)
        self.assertAlmostEqual(delivery_rate(0, 245), 0.0, delta=TOL)

    def test_f07_errors(self):
        # Käsin määrätty odotus: jokainen virhesyöte antaa ValueErrorin.
        valid = self.make_config()
        cases = (
            ("capacity_nan", lambda: self.make_config(capacity=float("nan"))),
            ("rate_inf", lambda: self.make_config(rate=float("inf"))),
            ("negative_capacity", lambda: self.make_config(capacity=-1.0)),
            ("negative_rate", lambda: self.make_config(rate=-1.0)),
            ("empty_name", lambda: self.make_config(name="")),
            ("blank_name", lambda: self.make_config(name="   ")),
            ("opening_nan", lambda: step_storage(float("nan"), 0.0, valid)),
            ("negative_opening", lambda: step_storage(-1.0, 0.0, valid)),
            ("opening_over_capacity", lambda: step_storage(25021.0, 0.0, valid)),
            ("request_inf", lambda: step_storage(0.0, float("inf"), valid)),
            ("negative_request", lambda: step_storage(0.0, -1.0, valid)),
            ("zero_duration", lambda: step_storage(0.0, 0.0, valid, 0.0)),
            ("negative_duration", lambda: step_storage(0.0, 0.0, valid, -1.0)),
            ("nan_duration", lambda: step_storage(0.0, 0.0, valid, float("nan"))),
            ("inf_duration", lambda: step_storage(0.0, 0.0, valid, float("inf"))),
            ("trucks_nan", lambda: delivery_rate(float("nan"), 245.0)),
            ("negative_truck_energy", lambda: delivery_rate(2.0, -245.0)),
        )
        for name, action in cases:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    action()

    def test_f08_balance(self):
        # Käsin: opening+deliveries-consumption-closing=0 jokaisella
        # välillä; core/types.py:137-140 laskee saman residualin.
        config = self.make_config()
        results = [
            step_storage(25020.0, 490.0, config),
            step_storage(24530.0, 490.0, config),
            step_storage(1000.0, 490.0, config, 0.25),
            step_storage(24800.0, 0.0, config),
        ]
        blockade = self.make_config(rate=0.0)
        opening = 25020.0
        for _ in range(53):
            result = step_storage(opening, 490.0, blockade)
            results.append(result)
            opening = result.state.closing_mwh_lhv
        for index, result in enumerate(results):
            with self.subTest(step=index):
                self.assertAlmostEqual(
                    result.state.residual_mwh, 0.0, delta=TOL
                )
                self.assertGreaterEqual(result.state.closing_mwh_lhv, 0.0)

    def test_f09_determinism(self):
        # Käsin: molemmissa 122,5 täydennystä ja kulutusta sekä
        # closing 24800; samat dataclass-kentät ovat tasan yhtä suuret.
        config = self.make_config()
        first = step_storage(24800.0, 490.0, config, 0.25)
        second = step_storage(24800.0, 490.0, config, 0.25)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
```

## 5. Rajaukset ja havainnot sopimuksesta

- Testejä ei ole ajettu, koska ajoympäristöä ei ole käytettävissä. Odotusarvot on laskettu käsin sopimuksen taulukoista.
- Lähdevertailu `s1_tase.py:140–147` lisää toimituksen yhden tunnin määränä ja rajaa kulutuksen VE2:n käyttö- ja hintaehdoilla. Sopimus sen sijaan yleistää toimituksen `duration_h`:lla ja siirtää kulutuslaitteen päätöksen koordinaattorille. Toteutin sopimusta; yhden tunnin aikavälillä varastolaskenta vastaa lähteen kaavoja.
- Sopimuksen `closing = 0.0` -sääntö on toteutettu ehdolla `consumption == available`, ilman lisäpyöristystä tai negatiivisen saldon hiljaista nollaamista. Tase tarkistetaan `core/types.py:137–140`:n mukaisella `residual_mwh`-ominaisuudella.
- `core/types.py` riitti toteutukseen, eikä siihen tarvittu muutoksia.
