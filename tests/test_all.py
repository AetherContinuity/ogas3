"""OGAS3 — yksikkötestit neljälle turvalukolle.

Aja: python3 -m pytest tests -q     (tai)     python3 tests/test_all.py
"""

import copy
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aggregator import aggregate, month_key, months_in_range, visibility_lag
from audit import explain_month, format_explain
from rri import (RRIError, compute_l, compute_rri_raw, monthly_l_ir_from_events,
                 scale_rri)
from scaler import ScalingError, scale_full, scale_pre
from schema import SchemaError
from validator import load_events, validate_event, validate_events

ROOT = Path(__file__).resolve().parents[1]


def base_event(**over):
    e = {
        "event_id": "E001",
        "occurred_at": "2026-03-05T09:00:00+03:00",
        "known_at": "2026-03-06T09:00:00+03:00",
        "retrieved_at": "2026-09-04T09:00:00+03:00",
        "source": "Hankeikkuna",
        "source_url": "https://api.hankeikkuna.fi/api/v2/kohteet/haku",
        "type": "D",
        "subtype": None,
        "parameters": {},
        "llm_classification": {"intensity": None, "targeting": 0.7,
                               "policy_proximity": 0.4, "uptake": 0.0},
        "irreversibility": 0.5,
        "impact_weight": 0.8,
        "evidence": [{"quote": "q", "location": "§ 1",
                      "source_url": "https://x", "retrieved_at": "2026-09-04T09:00:00+03:00"}],
    }
    e.update(over)
    return e


# ── Turvalukko 1: puuttuva kenttä ei muutu nollaksi ──────────────────
def test_missing_field_raises():
    for k in ("event_id", "occurred_at", "known_at", "retrieved_at", "type", "source"):
        d = base_event()
        del d[k]
        try:
            validate_event(d)
        except SchemaError as e:
            assert k in str(e), f"virheviesti ei nimeä kenttää {k}: {e}"
        else:
            raise AssertionError(f"{k} puuttui mutta validointi meni läpi")


def test_missing_classification_key_raises_not_zero():
    d = base_event()
    del d["llm_classification"]["uptake"]
    try:
        validate_event(d)
    except SchemaError as e:
        assert "uptake" in str(e) and "nolla" in str(e)
    else:
        raise AssertionError("puuttuva uptake ei nostanut virhettä")


def test_explicit_null_is_allowed_and_distinct_from_zero():
    # intensity on ROE v0.3:ssa vain L-tapahtumalla, joten testi käyttää L:ää
    a = validate_event(base_event(type="L", impact_weight=None))     # intensity None
    b = validate_event(base_event(type="L", impact_weight=None, llm_classification={
        "intensity": 0.0, "targeting": 0.7, "policy_proximity": 0.4, "uptake": 0.0}))
    assert a.llm_classification["intensity"] is None
    assert b.llm_classification["intensity"] == 0.0
    assert a.llm_classification["intensity"] != b.llm_classification["intensity"]


def test_out_of_range_raises():
    for bad in (-0.1, 1.4):
        try:
            validate_event(base_event(irreversibility=bad))
        except SchemaError:
            pass
        else:
            raise AssertionError(f"{bad} hyväksyttiin välillä 0–1")


def test_naive_timestamp_rejected():
    try:
        validate_event(base_event(occurred_at="2026-03-05T09:00:00"))
    except SchemaError as e:
        assert "aikavyöhyke" in str(e)
    else:
        raise AssertionError("naiivi aikaleima hyväksyttiin")


def test_causal_order_enforced():
    try:
        validate_event(base_event(known_at="2026-03-01T09:00:00+03:00"))
    except SchemaError as e:
        assert "known_at" in str(e)
    else:
        raise AssertionError("known_at ennen occurred_at hyväksyttiin")


def test_evidence_required():
    try:
        validate_event(base_event(evidence=[]))
    except SchemaError as e:
        assert "evidence" in str(e)
    else:
        raise AssertionError("tapahtuma ilman todistetta hyväksyttiin")


def test_duplicate_ids_rejected():
    try:
        validate_events([base_event(), base_event()])
    except SchemaError as e:
        assert "duplikaatti" in str(e)
    else:
        raise AssertionError("duplikaattitunnus hyväksyttiin")


# ── Turvalukko 2: no look-ahead ──────────────────────────────────────
def test_pre_uses_known_at_full_uses_occurred_at():
    e = validate_event(base_event(
        occurred_at="2026-03-05T09:00:00+03:00",
        known_at="2026-07-01T09:00:00+03:00"))
    pre = aggregate([e], "PRE", months_in_range("2026-03", "2026-07"))
    full = aggregate([e], "FULL", months_in_range("2026-03", "2026-07"))
    assert pre["2026-03"].counts["D"] == 0, "PRE näki tapahtuman ennen kuin se oli tiedossa"
    assert pre["2026-07"].counts["D"] == 1
    assert full["2026-03"].counts["D"] == 1
    assert full["2026-07"].counts["D"] == 0


def test_expanding_scaling_ignores_future_months():
    evs = validate_events([
        base_event(event_id="A", occurred_at="2026-01-05T09:00:00+03:00",
                   known_at="2026-01-05T09:00:00+03:00", impact_weight=0.2),
        base_event(event_id="B", occurred_at="2026-02-05T09:00:00+03:00",
                   known_at="2026-02-05T09:00:00+03:00", impact_weight=1.0),
    ])
    months = months_in_range("2026-01", "2026-02")
    sc = scale_pre(aggregate(evs, "PRE", months), "expanding")
    # tammikuussa nähdään vain tammikuu -> rajat 0.2..0.2 -> degeneroitunut -> 0
    assert sc["2026-01"].bounds["D"] == (0.2, 0.2)
    assert sc["2026-01"].scaled["D"] == 0.0
    assert sc["2026-01"].n_months_in_basis == 1
    # helmikuussa rajat laajenevat
    assert sc["2026-02"].bounds["D"] == (0.2, 1.0)
    assert sc["2026-02"].scaled["D"] == 100.0


def test_full_window_scaling_refused_for_pre():
    evs = validate_events([base_event()])
    try:
        scale_full(aggregate(evs, "PRE", ["2026-03"]))
    except ScalingError as e:
        assert "look-ahead" in str(e)
    else:
        raise AssertionError("koko ikkunan skaalaus sallittiin PRE-tilassa")


def test_baseline_requires_explicit_bounds():
    evs = validate_events([base_event()])
    try:
        scale_pre(aggregate(evs, "PRE", ["2026-03"]), "baseline")
    except ScalingError as e:
        assert "baseline" in str(e)
    else:
        raise AssertionError("baseline-tila hyväksyi puuttuvat rajat")


# ── Turvalukko 3: FULL ei ole ennuste, mutta se on eri sarja ─────────
def test_pre_and_full_differ_on_real_data():
    evs = load_events(ROOT / "synthetic_events.json")
    months = months_in_range("2026-01", "2026-12")
    pre = aggregate(evs, "PRE", months)
    full = aggregate(evs, "FULL", months)
    diffs = [m for m in months if pre[m].counts != full[m].counts]
    assert diffs, "PRE ja FULL identtiset — aikaleimasemantiikka ei vaikuta mihinkään"
    assert sum(sum(pre[m].counts.values()) for m in months) == \
           sum(sum(full[m].counts.values()) for m in months), "tapahtumia katosi"


# ── SP = D + O + S on ainoa lukittu kaava ────────────────────────────
def test_sp_is_sum_of_three():
    evs = load_events(ROOT / "synthetic_events.json")
    months = months_in_range("2026-01", "2026-12")
    sc = scale_full(aggregate(evs, "FULL", months))
    for m in months:
        s = sc[m]
        assert abs(s.structural_pressure - sum(s.scaled[t] for t in ("D", "O", "S"))) < 1e-9


def test_missing_weight_not_counted_as_zero():
    evs = validate_events([
        base_event(event_id="W1", impact_weight=0.5),
        base_event(event_id="W2", impact_weight=None),
    ])
    b = aggregate(evs, "FULL", ["2026-03"])["2026-03"]
    assert b.counts["D"] == 2, "tapahtuma katosi"
    assert abs(b.raw["D"] - 0.5) < 1e-9, "puuttuva paino laskettiin mukaan"
    assert b.unweighted["D"] == ("W2",), "puuttuvaa painoa ei kirjattu"


# ── Turvalukko 4: audit trail + tarkoituksellinen aukko ──────────────
# ── GATE 2-4: RRI:n laskenta (lukittu 5.9.2026) ─────────────────────
def test_compute_l_is_product_of_four():
    c = {"intensity": 0.5, "targeting": 0.8, "policy_proximity": 0.5, "uptake": 0.4}
    assert abs(compute_l(c) - 0.5*0.8*0.5*0.4) < 1e-9


def test_compute_l_none_when_component_missing():
    c = {"intensity": None, "targeting": 0.8, "policy_proximity": 0.5, "uptake": 0.4}
    assert compute_l(c) is None, "puuttuva komponentti tuotti luvun — None ei ole nolla"


def test_compute_l_rejects_out_of_range():
    for bad in (-0.1, 1.5):
        try:
            compute_l({"intensity": bad, "targeting": .5, "policy_proximity": .5, "uptake": .5})
        except RRIError:
            pass
        else:
            raise AssertionError(f"{bad} hyväksyttiin")


def test_l_and_ir_aggregate_as_max_not_mean():
    """Lukkiutuminen ei keskiarvoistu — yksi vahva ei laimennu heikoista."""
    strong = validate_event(base_event(event_id="L1", type="L", impact_weight=None, llm_classification={
        "intensity": 1.0, "targeting": 1.0, "policy_proximity": 1.0, "uptake": 1.0}))
    weak = validate_event(base_event(event_id="L2", type="L", impact_weight=None, llm_classification={
        "intensity": 0.2, "targeting": 0.2, "policy_proximity": 0.2, "uptake": 0.2}))
    ir_hi = validate_event(base_event(event_id="R1", type="IR", impact_weight=None, irreversibility=1.0))
    ir_lo = validate_event(base_event(event_id="R2", type="IR", impact_weight=None, irreversibility=0.2))
    m = monthly_l_ir_from_events("2026-03", [strong, weak, ir_hi, ir_lo])
    assert m.l == 1.0 and m.l_source_event == "L1"
    assert m.ir == 1.0 and m.ir_source_event == "R1"
    assert m.l_events_seen == 2 and m.ir_events_seen == 2


def test_incomplete_l_classification_not_counted_as_zero():
    part = validate_event(base_event(event_id="LX", type="L", impact_weight=None, llm_classification={
        "intensity": None, "targeting": .9, "policy_proximity": .9, "uptake": .9}))
    m = monthly_l_ir_from_events("2026-03", [part])
    assert m.l_events_incomplete == ("LX",), "keskeneräistä luokitusta ei kirjattu"
    assert m.l == 0.0 and m.l_source_event is None


def test_empty_month_is_zero_by_design():
    m = monthly_l_ir_from_events("2026-03", [])
    assert m.l == 0.0 and m.ir == 0.0
    assert "tarkoituksella" in m.basis
    assert compute_rri_raw(150.0, m.l, m.ir) == 0.0


def test_rri_formula():
    assert abs(compute_rri_raw(100.0, 0.5, 0.5) - 75.0) < 1e-9      # 100*0.5*1.5
    assert compute_rri_raw(300.0, 1.0, 1.0) == 600.0                # teoreettinen max
    for bad in ((-1, .5, .5), (301, .5, .5), (100, 1.1, .5), (100, .5, 1.1)):
        try:
            compute_rri_raw(*bad)
        except RRIError:
            pass
        else:
            raise AssertionError(f"{bad} hyväksyttiin")


def test_rri_scaling_expanding_has_no_look_ahead():
    raw = {"2026-01": 10.0, "2026-02": 40.0, "2026-03": 20.0}
    s = scale_rri(raw, "expanding")
    assert s["2026-01"] == 100.0, "ensimmäinen kuukausi on oma maksiminsa"
    assert s["2026-02"] == 100.0
    assert s["2026-03"] == 50.0, "maaliskuu skaalattu helmikuun maksimiin"
    f = scale_rri(raw, "full-window")
    assert f["2026-01"] == 25.0, "full-window käyttää koko ikkunan maksimia"


def test_rri_baseline_requires_explicit_max():
    try:
        scale_rri({"2026-01": 10.0}, "baseline")
    except RRIError as e:
        assert "baseline" in str(e)
    else:
        raise AssertionError("baseline hyväksyi puuttuvan rajan")


def test_rri_all_zero_scales_to_zero_not_hundred():
    s = scale_rri({"2026-01": 0.0, "2026-02": 0.0}, "expanding")
    assert all(v == 0.0 for v in s.values()), "degeneroitunut tapaus ei saa antaa 100"


def test_audit_trail_reaches_evidence():
    evs = load_events(ROOT / "synthetic_events.json")
    months = months_in_range("2026-01", "2026-12")
    buckets = aggregate(evs, "FULL", months)
    scaled = scale_full(buckets)
    m = next(m for m in months if sum(buckets[m].counts.values()) > 0)
    lir = monthly_l_ir_from_events(m, evs)
    x = explain_month(m, buckets[m], scaled[m], evs, lir=lir, rri_scaled=None)
    assert x["events"], "audit trail ei sisällä yhtään tapahtumaa"
    e0 = x["events"][0]
    assert e0["evidence"] and e0["evidence"][0]["retrieved_at"], "todisteesta puuttuu hakuhetki"
    assert x["RRI"]["formula"] == "SP x L x (1 + IR)"
    assert x["RRI"]["raw"] is not None
    assert isinstance(format_explain(x), str)


# ── fetch_statements: virhe ei saa kadota (korjattu 2026-09-05) ──────
def test_fetch_statements_does_not_swallow_errors():
    """Ainoa hakija joka aiemmin nielaisi poikkeuksen.

    Rikkinäinen proxy tuotti tyhjän listan ilman virhettä, ja tulos
    näytti siltä että lausuntoja ei ole.
    """
    import fetchers
    orig = fetchers._post
    fetchers._post = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("proxy alhaalla"))
    try:
        # A) ilman errors-listaa poikkeus nousee läpi
        try:
            fetchers.fetch_statements(["X:1/2026"])
        except RuntimeError as e:
            assert "proxy alhaalla" in str(e)
        else:
            raise AssertionError("poikkeus nieltiin — tyhjä tulos ilman virhettä")

        # B) errors-listan kanssa virhe kirjataan eikä katoa
        errs = []
        out = fetchers.fetch_statements(["X:1/2026", "Y:2/2026"], errors=errs)
        assert out == [], "rikkinäinen haku tuotti tapahtumia"
        assert len(errs) == 2, f"virheitä kirjattiin {len(errs)}, odotettiin 2"
        assert all("proxy alhaalla" in e["error"] for e in errs)
        assert all(e["tunnus"] for e in errs), "virheestä puuttuu tunnus"
    finally:
        fetchers._post = orig


def test_fetch_statements_distinguishes_missing_from_empty():
    """Hanketta ei löytynyt EI ole sama kuin nolla lausuntoa."""
    import fetchers
    orig = fetchers._post
    fetchers._post = lambda *a, **k: {"data": {"result": []}}
    try:
        errs = []
        out = fetchers.fetch_statements(["Z:9/2026"], errors=errs)
        assert out == []
        assert len(errs) == 1 and "ei löytynyt" in errs[0]["error"]
    finally:
        fetchers._post = orig


def test_basis_distinguishes_undetermined_from_observed_zero():
    """Kaikki luokitukset kesken EI ole sama kuin todettu nolla.

    Molemmissa l == 0.0. Ensimmäisessä nolla on tiedon puute,
    toisessa havainto. basis-teksti ja l_is_determined erottavat ne.
    """
    from rri import monthly_l_ir_from_events

    # A) kaikki kesken — uptake None (lausunto ei voi todistaa uptakea)
    kesken = validate_event(base_event(event_id="LK", type="L", impact_weight=None,
        llm_classification={"intensity": .4, "targeting": .7,
                            "policy_proximity": .4, "uptake": None}))
    a = monthly_l_ir_from_events("2026-03", [kesken])
    assert a.l == 0.0
    assert a.l_source_event is None
    assert a.l_events_incomplete == ("LK",)
    assert a.l_is_determined is False
    assert "MÄÄRITTÄMÄTÖN" in a.basis and "tiedon" in a.basis

    # B) täysi luokitus jossa aito nolla
    nolla = validate_event(base_event(event_id="LN", type="L", impact_weight=None,
        llm_classification={"intensity": .4, "targeting": .7,
                            "policy_proximity": .4, "uptake": 0.0}))
    b = monthly_l_ir_from_events("2026-03", [nolla])
    assert b.l == 0.0
    assert b.l_source_event == "LN"
    assert b.l_events_incomplete == ()
    assert b.l_is_determined is True
    assert "havaintona" in b.basis

    # C) ei lainkaan L-tapahtumia
    c = monthly_l_ir_from_events("2026-03", [])
    assert c.l_is_determined is True and "tarkoituksella" in c.basis

    # Kaikki kolme antavat l == 0.0 mutta ovat eri tiloja
    assert a.basis != b.basis != c.basis


# ── Laatijan talteenotto ja normalisointi ────────────────────────────
def test_actor_from_title_recovers_missing_actors():
    """29/2265 lausunnolta puuttui laatija-kenttä; nimi oli nimekkeessä."""
    from fetchers import actor_from_title
    cases = {
        "Erkki Hurtig; lausunto": "Erkki Hurtig",
        "Saamelaiskäräjät; lausunto": "Saamelaiskäräjät",
        "Korkein hallinto-oikeus; Ei lausuttavaa": "Korkein hallinto-oikeus",
        "Ålands Landskapsregering; Utlåtande": "Ålands Landskapsregering",
        "Matkailu- ja Ravintolapalvelut MaRa ry; täydentävä lausunto":
            "Matkailu- ja Ravintolapalvelut MaRa ry",
    }
    for src, want in cases.items():
        assert actor_from_title(src) == want, f"{src!r} -> {actor_from_title(src)!r}"


def test_actor_from_title_rejects_filenames_and_empty():
    """Väärä nimi on huonompi kuin merkitty puuttuva."""
    from fetchers import actor_from_title
    for bad in ("KL_Lausunto_vesilaki_merituulivoima_120826",
                "Syken_lausunto_HE_laiksi_vesilainmuuttamisesta",
                "LVV lausunto TEM VL_muutos merituulivoima",
                "(nimeke puuttuu)", "", None, "lausunto"):
        assert actor_from_title(bad) is None, f"{bad!r} hyväksyttiin"


def test_normalize_actor_strips_index_suffix_only():
    """(n) on rakenteellinen tunniste, EI aluejärjestön erotin.

    Todennettu 5.9.2026: yksikään kantanimi ei esiinny kahdessa eri
    numeroidussa muodossa, ja kantanimi ilman numeroa puuttuu 7/8
    tapauksessa kokonaan.
    """
    from fetchers import normalize_actor
    assert normalize_actor("Elinkeinoelämän keskusliitto EK (1)") == \
           "Elinkeinoelämän keskusliitto EK"
    assert normalize_actor("Varsinais-Suomen ELY-keskus (2)") == \
           "Varsinais-Suomen ELY-keskus"
    assert normalize_actor("Suomen Omakotiliitto ry ") == "Suomen Omakotiliitto ry"
    # oikeushenkilömuotoa EI poisteta — se erottaa aidosti eri toimijoita
    assert normalize_actor("Fingrid Oyj") == "Fingrid Oyj"
    assert normalize_actor(None) is None


# ── actor_role: säännöt, poikkeukset, aliakset, provenienssi ─────────
def test_actor_role_compound_suffix_anchor():
    """Ankkuri on X\\b — ei \\bX (yhdyssana) eikä X$ (perässä lyhenne)."""
    from actors import actor_role
    cases = {
        "Energiavirasto": "viranomainen",                       # yhdyssana
        "Turvallisuus- ja kemikaalivirasto TUKES": "viranomainen",  # perässä lyhenne
        "Työ- ja elinkeinoministeriö": "viranomainen",
        "Energiateollisuus ry": "etujarjesto",
        "Suomen Arkkitehtiliitto ry SAFA": "etujarjesto",       # ry keskellä
        "Elinkeinoelämän keskusliitto EK": "etujarjesto",       # keskusliitto != keskus
        "Fortum Oyj": "toimija",
        "Espoon kaupunki": "kunta",
        "Nurmijärven kunta": "kunta",
        "Aalto-yliopisto": "tutkija",
        "Suomen ilmastopaneeli": "tutkija",
    }
    for name, want in cases.items():
        role, src, conf, _ = actor_role(name)
        assert role == want, f"{name!r} -> {role!r}, odotettiin {want!r}"
        assert src == "saanto" and conf == 0.9


def test_actor_role_named_exceptions():
    """Peruste on intressi, ei oikeudellinen muoto."""
    from actors import actor_role
    for name, want in (("Suomen Kuntaliitto ry", "etujarjesto"),
                       ("Saamelaiskäräjät", "etujarjesto"),
                       ("Fingrid Oyj", "toimija")):
        role, src, conf, reason = actor_role(name)
        assert role == want and src == "poikkeus" and conf == 0.9
        assert reason and len(reason) > 40, "poikkeukselta puuttuu perustelu"


def test_actor_role_never_guesses():
    """Ratkaisematon palauttaa None, ei arvausta.

    Neljä avointa roolikysymystä: tuomioistuimet, maakuntaliitot,
    valtion tutkimuslaitokset, yksityishenkilöt.
    """
    from actors import actor_role
    for name in ("Korkein hallinto-oikeus", "Uudenmaan liitto - Nylands förbund",
                 "Erkki Hurtig", "WWF Suomi", "Keva"):
        role, src, conf, reason = actor_role(name)
        assert role is None and src is None and conf is None, f"{name!r} sai roolin {role!r}"
        assert reason and "arvata" in reason


def test_canonical_merges_measured_aliases_only():
    """Alias-taulukko on mitattu luettelo, ei kaava."""
    from actors import canonical, NOT_ALIASES
    # sama organisaatio
    assert canonical("Suomen ympäristökeskus SYKE") == "Suomen ympäristökeskus (Syke)"
    assert canonical("Elinkeinoelämän Keskusliitto EK") == "Elinkeinoelämän keskusliitto EK"
    # organisaatiohierarkia: yksikkö -> emo
    assert canonical("Suomen ympäristökeskuksen kv. YVA- ja SOVA -asiat") == \
           "Suomen ympäristökeskus (Syke)"
    # EI yhdistetä: piirijärjestö on eri toimija
    for name in NOT_ALIASES:
        assert canonical(name) == name, f"{name!r} yhdistettiin — sen ei pitäisi"


def test_canonical_strips_zero_width_characters():
    """U+200B nimen lopussa teki VTT:stä kaksi toimijaa. Ei näy silmällä."""
    from actors import canonical
    a = canonical("Teknologian tutkimuskeskus VTT Oy\u200b")
    b = canonical("Teknologian tutkimuskeskus VTT Oy")
    assert a == b == "Teknologian tutkimuskeskus VTT Oy"


def test_yksityishenkilo_role_exists_but_is_not_rule_derived():
    """430/752 laatijaa esiintyy kerran; osa on yksityishenkilöitä.

    Rooli on ROLES-listalla, mutta sääntö EI tuota sitä — henkilönimeä
    ei voi tunnistaa regexillä. role_source olisi "extractor".
    """
    from actors import ROLES, actor_role
    assert "yksityishenkilo" in ROLES
    role, src, conf, _ = actor_role("Erkki Hurtig")
    assert role is None and src is None and conf is None


def test_role_confidence_flags_ambiguous_suffixes():
    """`laitos` ja `keskus` osuvat sekä virastoihin että tutkimuslaitoksiin.

    role_source: "saanto" kertoo että pääte tunnistettiin, EI että se on
    luotettava. Ilman role_confidencea "Energiavirasto" ja "Suomen
    ympäristökeskus" saisivat identtisen merkinnän.
    """
    from actors import actor_role
    # yksikäsitteinen
    for name in ("Energiavirasto", "Verohallinto", "Työ- ja elinkeinoministeriö",
                 "Varsinais-Suomen ELY-keskus"):
        role, src, conf, _ = actor_role(name)
        assert (role, src, conf) == ("viranomainen", "saanto", 0.9), \
            f"{name!r} -> {(role, src, conf)}"
    # monitulkintainen: valtion tutkimuslaitos
    for name in ("Suomen ympäristökeskus (Syke)", "Luonnonvarakeskus (Luke)",
                 "Ilmatieteen laitos", "Valtion taloudellinen tutkimuskeskus VATT"):
        role, src, conf, reason = actor_role(name)
        assert role == "viranomainen" and src == "saanto", f"{name!r}"
        assert conf == 0.5, f"{name!r} sai luottamuksen {conf}, odotettiin 0.5"
        assert "MONITULKINTAINEN" in reason


def test_ely_rule_precedes_generic_keskus_rule():
    """Järjestysvirhe löytyi mittaamalla: viisi ELY-keskusta sai 0.5."""
    from actors import actor_role
    for name in ("Varsinais-Suomen ELY-keskus", "Etelä-Pohjanmaan ELY-keskus"):
        assert actor_role(name)[2] == 0.9, f"{name!r} merkittiin monitulkintaiseksi"


def test_named_state_agencies_resolve_to_09():
    """Yhdeksän virastoa nimetty poikkeuksina: tehtävä ei ole tutkimus.

    Sama käsittely kuin Fingrid sai — päätös funktion perusteella, ei
    rekisteristä. Valtiokonttorin kirjanpitoyksikköluettelo todistaa
    että nämä ovat valtion virastoja, mutta EI erottele tutkimus-
    laitosta hallintovirastosta.
    """
    from actors import actor_role
    for name in ("Tilastokeskus", "Maanmittauslaitos", "Säteilyturvakeskus",
                 "Huoltovarmuuskeskus", "Rajavartiolaitos",
                 "Innovaatiorahoituskeskus Business Finland",
                 "Oikeusrekisterikeskus", "Kansaneläkelaitos (Kela)",
                 "Onnettomuustutkintakeskus"):
        role, src, conf, reason = actor_role(name)
        assert (role, src, conf) == ("viranomainen", "poikkeus", 0.9), \
            f"{name!r} -> {(role, src, conf)}"
        assert reason and len(reason) > 25


def test_ely_written_out_and_2026_successor():
    """11 nimeä jäi 0.5:een: sääntö tunsi vain lyhenteen ELY-keskus."""
    from actors import actor_role
    for name in ("Uudenmaan elinkeino-, liikenne- ja ympäristökeskus",
                 "Etelä-Pohjanmaan elinkeino-, liikenne- ja ympäristökeskus",
                 "Lounais-Suomen elinvoimakeskus",      # 2026-uudistuksen nimi
                 "Sisä-Suomen elinvoimakeskus"):
        role, src, conf, _ = actor_role(name)
        assert (role, conf) == ("viranomainen", 0.9), f"{name!r} -> {(role, conf)}"


def test_university_department_is_not_state_agency():
    """`laitos` osui ennen `yliopisto`-sääntöä."""
    from actors import actor_role
    role, _, conf, _ = actor_role("Itä-Suomen yliopisto, oikeustieteiden laitos")
    assert (role, conf) == ("tutkija", 0.9)


def test_municipal_utility_is_kunta_not_state():
    """`Oulun Vesi -liikelaitos` luokittui valtion viranomaiseksi."""
    from actors import actor_role
    role, _, conf, _ = actor_role("Oulun Vesi -liikelaitos")
    assert (role, conf) == ("kunta", 0.9)


def test_genuinely_dual_institutes_stay_ambiguous():
    """Kuusi tutkimuslaitosta jää 0.5:een — päätös on auki, ei arvattu."""
    from actors import actor_role
    for name in ("Suomen ympäristökeskus (Syke)", "Luonnonvarakeskus (Luke)",
                 "Ilmatieteen laitos", "Geologian tutkimuskeskus",
                 "Terveyden ja hyvinvoinnin laitos THL",
                 "Valtion taloudellinen tutkimuskeskus VATT"):
        role, src, conf, reason = actor_role(name)
        assert conf == 0.5, f"{name!r} sai luottamuksen {conf} — päätöstä ei ole tehty"
        assert "MONITULKINTAINEN" in reason


def test_structural_limitation_is_documented():
    """actor_role kuvaa toimijaa, ei tekoa — rajoite on kirjattava.

    Testi ei testaa logiikkaa vaan sitä, että rajoite pysyy koodissa.
    Se paikannettiin 5.9.2026 kun intressiperuste romahti
    hyvinvointialueeseen: jokaisella julkisella toimijalla on
    rahoitusintressi, joten se ei erottele mitään.

    Seuraus: RRI ei erota asiantuntijalausuntoa edunvalvonnasta.
    Ne saavat saman L:n. Rajoite, ei bugi — mutta se on tiedettävä
    ennen kuin sarjasta sanotaan mitään vaikuttamisesta.
    """
    import inspect
    import actors
    src = inspect.getsource(actors)
    for marker in ("RAKENTEELLINEN RAJOITE",
                   "kuvaa TOIMIJAA, ei TEKOA",
                   "ei erota asiantuntija",
                   "KOLME ERI LAJIA AUKI",
                   # tarkennus: korjaus ei ole toimijakohtainen kenttä
                   "TOIMIJAN JA ASIAN VÄLINEN",
                   "TAPAHTUMAKOHTAINEN luokitus"):
        assert marker in src, f"rajoitteen kirjaus puuttuu: {marker!r}"


def test_open_cases_are_classified_by_kind():
    """Kolme eri lajia auki — ne eivät ratkea samalla korjauksella."""
    import inspect
    import actors
    src = inspect.getsource(actors)
    for kind in ("AMBIGUUS", "PUUTTUVA", "PÄÄTETTÄVÄ"):
        assert kind in src, f"luokitus puuttuu: {kind}"
    # tuomioistuin on PUUTTUVA (perustuslaillinen), ei ambiguus
    assert "vallan\n#                         kolmijako" in src or "kolmijako" in src


# ── Decision Trace (lisätty 2026-09-07) ─────────────────────────────
def _mk_trace(tmp, **over):
    import json, tempfile, os
    d = {
        "_schema": "aci/decision-trace/v0.1",
        "_locked_at": "2026-09-07",
        "_revision": 1,
        "subject": {"nimi": "Testihanke"},
        "observed": [{
            "node_id": "n1", "kind": "observed",
            "occurred_at": "2026-08-10T00:00:00+03:00",
            "known_at": "2026-08-10T12:00:00+03:00",
            "retrieved_at": "2026-09-07T10:00:00+00:00",
            "source": "testi",
            "evidence": [{"quote": "q", "location": "l",
                          "source_url": "https://x",
                          "retrieved_at": "2026-09-07T10:00:00+00:00"}],
        }],
        "expected": [{"step": "seuraava vaihe", "status": "ei tapahtunut"}],
    }
    d.update(over)
    p = os.path.join(tmp, "t.json")
    open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False))
    return p


def test_trace_refuses_expected_with_timestamp():
    """Odotettu vaihe EI saa olla aikaleimaa.

    expected-solmuilla on usein `estimate`-kentta ("vko 44/2026",
    "2030-2032"), ja se on houkutteleva lukea aikaleimana. Jos niin
    tehdaan, sarja tayttyy tapahtumista joita ei ole tapahtunut ja
    PRE/FULL-erottelu menettaa merkityksensa.
    """
    import tempfile
    from traces import load_trace, TraceError
    with tempfile.TemporaryDirectory() as tmp:
        p = _mk_trace(tmp, expected=[{"step": "x",
                                      "occurred_at": "2027-01-01T00:00:00+02:00"}])
        try:
            load_trace(p)
        except TraceError as e:
            assert "EI OLE TAPAHTUMA" in str(e)
        else:
            raise AssertionError("expected sai aikaleiman lapi")


def test_trace_expected_never_converted():
    import tempfile
    from traces import load_trace, to_raw_events
    with tempfile.TemporaryDirectory() as tmp:
        t = load_trace(_mk_trace(tmp))
        events, skipped = to_raw_events(t)
        assert len(events) == 1, "observed ei muuntunut"
        assert skipped == [], "turha ohitus"
        assert t.n_expected == 1
        # expected EI ole events-listalla eika skipped-listalla:
        # se ei ole ehdokas.
        assert not any("seuraava" in str(e) for e in events)


def test_trace_does_not_infer_type():
    """Luokitus on Extractorin tyo. Tyyppia ei pääpäätellä."""
    import tempfile
    from traces import load_trace, to_raw_events
    with tempfile.TemporaryDirectory() as tmp:
        t = load_trace(_mk_trace(tmp))
        events, _ = to_raw_events(t)
        assert events[0]["type"] is None
        assert all(v is None for v in events[0]["llm_classification"].values())


def test_trace_known_at_may_be_missing_but_is_flagged():
    """known_at None = 'julkiseksitulohetkea ei tiedeta', ei nolla viivetta."""
    import tempfile
    from traces import load_trace, to_raw_events, summarize
    with tempfile.TemporaryDirectory() as tmp:
        p = _mk_trace(tmp, observed=[{
            "node_id": "n1", "kind": "observed",
            "occurred_at": "2025-01-01T00:00:00+02:00",
            "known_at": None,
            "retrieved_at": "2026-09-07T10:00:00+00:00", "source": "s",
            "evidence": [{"quote": "q", "location": "l", "source_url": "https://x",
                          "retrieved_at": "2026-09-07T10:00:00+00:00"}]}])
        t = load_trace(p)
        events, _ = to_raw_events(t)
        assert events[0]["known_at"] is None
        assert events[0]["_known_at_missing"] is True
        assert summarize(t)["known_at_missing"] == 1


def test_trace_causal_order_skips_not_fixes():
    import tempfile
    from traces import load_trace, to_raw_events
    with tempfile.TemporaryDirectory() as tmp:
        p = _mk_trace(tmp, observed=[{
            "node_id": "bad", "kind": "observed",
            "occurred_at": "2026-08-10T00:00:00+03:00",
            "known_at": "2026-07-01T00:00:00+03:00",
            "retrieved_at": "2026-09-07T10:00:00+00:00", "source": "s",
            "evidence": [{"quote": "q", "location": "l", "source_url": "https://x",
                          "retrieved_at": "2026-09-07T10:00:00+00:00"}]}])
        t = load_trace(p)
        events, skipped = to_raw_events(t)
        assert events == [] and len(skipped) == 1
        assert "kausaalijärjestys" in skipped[0]["reason"]


def test_trace_requires_lock_date_and_known_domain():
    import tempfile
    from traces import load_trace, TraceError, DOMAINS, DECISION_BODIES
    assert "fiskaali" in DOMAINS and "energia" in DOMAINS
    assert "kunnanvaltuusto" in DECISION_BODIES
    with tempfile.TemporaryDirectory() as tmp:
        for over, marker in (({"_locked_at": None}, "LUKITTU"),
                             ({"domain": "avaruus"}, "tuntematon domain")):
            try:
                load_trace(_mk_trace(tmp, **over))
            except TraceError as e:
                assert marker in str(e), f"{over} -> {e}"
            else:
                raise AssertionError(f"{over} meni lapi")


def test_trace_revision_and_hash_detect_silent_overwrite():
    """Sama _locked_at eri sisallolla ei saa mennä lapi huomaamatta.

    VIKA JOKA TAMAN AIHEUTTI: lansirata-trace lahetettiin neljasti,
    jokaisessa _locked_at 2026-09-07, tiedosto kasvoi 4 372 -> 14 961
    tavuun. Vanhempi versio olisi korvannut uudemman jos vastaanottaja
    ei olisi diffannut SISALTOA — polun tarkistus ei riittanyt.
    """
    import json, tempfile, os
    from traces import load_trace, content_hash, TraceError
    with tempfile.TemporaryDirectory() as tmp:
        p = _mk_trace(tmp)
        d = json.load(open(p, encoding="utf-8"))
        d["_content_hash"] = content_hash(d)
        open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False))

        t = load_trace(p)
        assert t.revision == 1
        assert t.hash_matches is True

        # muokkaus tiivisteen laskemisen jalkeen -> hylataan
        d["subject"]["nimi"] = "muutettu"
        open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False))
        try:
            load_trace(p)
        except TraceError as e:
            assert "_content_hash ei täsmää" in str(e)
            assert "nosta _revision" in str(e)
        else:
            raise AssertionError("muokattu trace meni lapi")


def test_trace_hash_none_is_not_mismatch():
    """Tiivisteen puuttuminen != ristiriita. Vanhat tracet ovat ilman."""
    import tempfile
    from traces import load_trace
    with tempfile.TemporaryDirectory() as tmp:
        t = load_trace(_mk_trace(tmp))       # ei _content_hash-kenttaa
        assert t.content_hash_stored is None
        assert t.hash_matches is None, "puuttuva tiiviste luettiin ristiriidaksi"
        assert t.content_hash_actual, "laskettu tiiviste puuttuu"


def test_trace_rejects_bad_revision():
    import tempfile
    from traces import load_trace, TraceError
    with tempfile.TemporaryDirectory() as tmp:
        for bad in (0, -1, "1", 1.5):
            try:
                load_trace(_mk_trace(tmp, _revision=bad))
            except TraceError as e:
                assert "_revision" in str(e)
            else:
                raise AssertionError(f"_revision={bad!r} meni lapi")


def test_trace_hash_stable_under_key_order():
    """Tiiviste ei saa muuttua avainjarjestyksesta."""
    from traces import content_hash
    a = {"z": 1, "a": {"y": 2, "b": 3}, "_content_hash": "vanha"}
    b = {"a": {"b": 3, "y": 2}, "z": 1}
    assert content_hash(a) == content_hash(b)


# ── Extractor (lisätty 2026-09-09) ──────────────────────────────────
FI_FORM = """Lausunto
Lausunnonantajan taho
        Toimiala- tai etujärjestö
Kasvihuonekaasujen vähentäminen (strategian luku 2.2)
        -
Avoin vastaus kasvihuonekaasuja koskien
        Kannatamme tavoitetta mutta pidämme aikataulua liian tiukkana.
Ydinenergian käyttö (strategian luku 2.7)
        -
Avoin vastaus ydinenergiaa koskien
        -
Muuta kommentoitavaa
        Yleinen huomio lopuksi.
                                Lausuntopalvelu.fi        1/3
"""

SV_FORM = """Utlåtande
Utlåtandegivarens instans
        Annan instans
Minskning av växthusgasutsläpp (kapitel 2.2 i strategin)
        -
Fritt svar om minskning av växthusgasutsläpp
        Vi stöder målet men tidtabellen är för snäv.
Forskning och konkurrenskraft (kapitel 2. 9 i strategin)
        -
Fritt svar om forskning
        Mera resurser behövs.
"""


def test_extractor_parses_both_languages():
    """Lomake on kaksikielinen. Yksikielinen jäsennin luki
    ruotsinkielisen lausunnon TYHJÄKSI ja se raportoitiin havaintona."""
    from extractor import parse_form
    fi = parse_form(FI_FORM)
    sv = parse_form(SV_FORM)
    assert fi.sections_answered == ["2.2"], fi.sections_answered
    assert sv.sections_answered == ["2.2", "2.9"], sv.sections_answered
    # "kapitel 2. 9" — välilyönti numerossa
    assert not sv.is_empty


def test_extractor_free_text_pairs_with_preceding_section():
    """`Avoin vastaus` kuuluu EDELTÄVÄLLE luvulle, ei omakseen."""
    from extractor import parse_form
    f = parse_form(FI_FORM)
    secs = {a.section for a in f.answers}
    assert "2.2" in secs
    # 2.7:n vapaa kenttä oli "-", joten sitä EI kirjata
    assert "2.7" not in f.sections_answered
    # yleinen kenttä on None-avaimella
    assert None in secs


def test_extractor_empty_differs_from_unparsed():
    """is_empty ja parse_confidence: low ovat ERI ASIOITA.

    Tyhjä lausunto = lomake jäsentyi, sisältöä ei ole.
    Jäsentymätön    = lomaketta ei tunnistettu — voi olla mitä tahansa.
    """
    from extractor import parse_form
    empty = parse_form("Otsikko (strategian luku 2.2)\n        -\n"
                       "Avoin vastaus jotain\n        -\n")
    assert empty.is_empty
    assert empty.parse_confidence == "high", "jäsentyi kyllä"

    junk = parse_form("Satunnaista tekstia ilman lomaketta.")
    assert junk.parse_confidence == "low"
    assert junk.n_questions_seen == 0


def test_extractor_intensity_does_not_scale_with_coverage():
    """MÄÄRÄ EI OLE VOIMAKKUUS.

    Ilmastopaneeli vastasi 12/12 lukuun ja 17 494 merkkiin. Jos
    intensity skaalattaisiin kattavuudella, se saisi automaattisesti
    korkeimman arvon — mutta se on lakisaateinen asiantuntijaelin joka
    lausuu kokonaisuudesta. Eri rooli, ei vahvempi vaikuttaminen.
    """
    from extractor import parse_form, roe_from_form
    wide = parse_form(FI_FORM + "".join(
        f"Luku (strategian luku 2.{i})\n        -\nAvoin vastaus {i}\n"
        f"        Pitka vastaus {'x'*400}\n" for i in range(3, 12)))
    narrow = parse_form(FI_FORM)
    a = roe_from_form(wide, "tutkija")
    b = roe_from_form(narrow, "etujarjesto")
    assert a["intensity"] == b["intensity"] == 0.40, "kattavuus vaikutti intensityyn"
    assert a["form"]["total_chars"] > b["form"]["total_chars"] * 3


def test_extractor_empty_statement_has_no_intensity():
    """Tyhjä lausunto ei ole intensity 0.40 vaan ei kantaa lainkaan."""
    from extractor import parse_form, roe_from_form
    f = parse_form("Otsikko (strategian luku 2.2)\n        -\n"
                   "Avoin vastaus x\n        -\n")
    r = roe_from_form(f, "toimija")
    assert r["intensity"] is None
    assert "TYHJÄ" in r["_intensity_note"]
    assert r["targeting"] is None


def test_extractor_never_invents_targeting_number():
    """targeting luetaan lomakkeesta; numeroarvoa EI keksitä."""
    from extractor import parse_form, roe_from_form
    for txt, role in ((FI_FORM, "etujarjesto"), (SV_FORM, "toimija")):
        r = roe_from_form(parse_form(txt), role)
        assert r["targeting"] is None, "targeting-numero keksittiin"
        assert r["form"]["sections_answered"], "kohde puuttuu lomakkeesta"
        assert r["uptake"] is None
        assert r["stance"] is None
        assert r["policy_proximity"] == 0.40


# ── snapshot_trace (lisätty 2026-09-16) ─────────────────────────────
_KOHDE = {
    "tunnus": "XX001:00/2026", "asianumerot": ["VN/1/2026"],
    "nimi": {"fi": "Testihanke"}, "tila": "KAYNNISSA",
    "aloitusPaiva": "2026-08-10", "julkaisuaika": "2026-08-10T12:00:00",
}
_ETAPIT = [{"alku": "2026-09-03", "loppu": "2026-10-02",
            "valmisteluvaihe": "LAUSUNTOMENETTELY", "vaihe": "KAYNNISSA"}]
_ASIAK = [{"uuid": "aaaabbbb-cccc", "tyyppi": "LAUSUNTOPYYNTO",
           "laatimispaiva": "2026-09-03", "luotu": "2026-09-03T08:00:00Z",
           "nimi": {"fi": "Lausuntopyyntö"}, "laatija": {"fi": "TEM"}},
          {"uuid": "ddddeeee-ffff", "tyyppi": "KIRJE",
           "laatimispaiva": "2026-09-03", "luotu": "2026-09-03T08:00:00Z",
           "nimi": None, "laatija": {"fi": "TEM"}}]


def test_snapshot_ei_keksi_puuttuvaa_paivaa():
    """occurred_at ei saa syntya tyhjasta."""
    from snapshot_trace import nodes_from_kohde
    assert nodes_from_kohde({}, "2026-09-16T00:00:00+00:00") == []
    k = dict(_KOHDE); k.pop("aloitusPaiva")
    assert nodes_from_kohde(k, "2026-09-16T00:00:00+00:00") == []


def test_snapshot_merkitsee_asettamispaivan_puuttumisen():
    """asettamisPaiva ja aloitusPaiva ovat ERI KENTTIA eri semantiikalla."""
    from snapshot_trace import nodes_from_kohde
    n = nodes_from_kohde(_KOHDE, "2026-09-16T00:00:00+00:00")[0]
    assert n["occurred_at_source"] == "aloitusPaiva"
    assert n["_derived"]["asettamisPaiva_puuttuu"] is True
    k = dict(_KOHDE, asettamisPaiva="2026-08-01")
    n2 = nodes_from_kohde(k, "2026-09-16T00:00:00+00:00")[0]
    assert n2["occurred_at_source"] == "asettamisPaiva"
    assert n2["occurred_at"].startswith("2026-08-01")


def test_snapshot_ohittaa_nimettoman_asiakirjan():
    """Hankeikkuna palauttaa duplikaatteja joilla nimi on None."""
    from snapshot_trace import nodes_from_asiakirjat
    n = nodes_from_asiakirjat(_ASIAK, "2026-09-16T00:00:00+00:00")
    assert len(n) == 1, "nimeton duplikaatti paasi lapi"
    assert n[0]["doc_type"] == "LAUSUNTOPYYNTO"


def test_trace_sailyttaa_ruotsin_ja_englannin():
    """2026-12-23: vain fi luettiin, 9/211 lausuntoa putosi."""
    from snapshot_trace import derive_state, nodes_from_asiakirjat
    def a(u, **nimi):
        return {"uuid": u, "tyyppi": "LAUSUNTO", "laatimispaiva": "2026-10-09",
                "luotu": "2026-10-09T10:00:00", "nimi": {"fi": None, "sv": None, "en": None, **nimi},
                "laatija": {"fi": None, "sv": None, "en": None, **nimi}}
    xs = [a("aaaaaaaa", en="Microsoft "), a("bbbbbbbb", sv="Arcem AS"),
          a("cccccccc", fi="Suomeksi", sv="På svenska"), a("dddddddd")]
    n = nodes_from_asiakirjat(xs, "2026-12-23T00:00:00+00:00")
    assert [x["_derived"]["laatija"] for x in n] == ["Microsoft", "Arcem AS", "Suomeksi"]
    assert "nimen_kieli" not in n[2]["_derived"], "suomenkielinen solmu ei muutu"
    ohi = derive_state(_KOHDE, _ETAPIT, xs, "2026-12-23")["asiakirjat_ohitettu"]
    assert [o["uuid"] for o in ohi] == ["dddddddd"], "ohitettu kirjataan"


def test_statements_laatija_muulla_kielella():
    from fetchers import statements_from_kohde
    row = {"kohde": {"tunnus": "T:1/2026"}, "asiakirjat": [{
        "uuid": "u1", "tyyppi": "LAUSUNTO", "laatimispaiva": "2026-10-08", "luotu": "2026-10-09",
        "url": "https://x", "nimi": {"fi": None, "en": "Microsoft; statement"},
        "laatija": {"fi": None, "en": "Microsoft"}}]}
    e = statements_from_kohde(row, "2026-12-23T00:00:00+00:00")[0]
    assert e.parameters["actor"] == "Microsoft" and e.anomaly is None


def test_snapshot_laskettu_tila_ei_ole_proosaa():
    """Jokainen arvo on funktio hakutuloksesta, ei tulkintaa."""
    from snapshot_trace import derive_state
    s = derive_state(_KOHDE, _ETAPIT, _ASIAK, "2026-09-16")
    assert s["asiakirjat_yhteensa"] == 2
    assert s["asiakirjat_tyypeittain"] == {"LAUSUNTOPYYNTO": 1, "KIRJE": 1}
    assert s["lausuntoja_hankeikkunassa"] == 0
    assert s["lausuntokierros_auki_vrk"] == 13
    assert s["lausuntokierros_jaljella_vrk"] == 16
    # uptake EI saa olla 0
    assert s["uptake"] is None


def test_snapshot_uptake_ei_koskaan_nolla():
    from snapshot_trace import derive_state
    for et in ([], _ETAPIT):
        assert derive_state(_KOHDE, et, [], "2026-09-16")["uptake"] is None


def test_snapshot_tuottaa_validin_tracen():
    """Kirjoitettu tiedosto menee traces.py:n validoinnin lapi."""
    import tempfile, json as _j
    from pathlib import Path
    from traces import load_trace
    import snapshot_trace as st
    orig = st.fetch_hankeikkuna
    st.fetch_hankeikkuna = lambda t, tries=3: {
        "kohde": _KOHDE, "etapit": _ETAPIT, "asiakirjat": _ASIAK}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            p, s = st.make_snapshot("XX001:00/2026", tmp, today="2026-09-16")
            t = load_trace(p)
            assert t.hash_matches is True, "tiiviste ei tasmaa"
            assert t.n_observed == 3          # kohde + etappi + 1 asiakirja
            assert t.n_expected == 0
            assert s["_diff"]["uusia_solmuja"] == 3
    finally:
        st.fetch_hankeikkuna = orig


def test_snapshot_ei_muuta_edellista():
    """EDELLISTA EI KOSKETA. Uusi tiedosto, _supersedes viittaa."""
    import tempfile, json as _j
    from pathlib import Path
    import snapshot_trace as st
    orig = st.fetch_hankeikkuna
    st.fetch_hankeikkuna = lambda t, tries=3: {
        "kohde": _KOHDE, "etapit": _ETAPIT, "asiakirjat": _ASIAK}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            p1, s1 = st.make_snapshot("XX001:00/2026", tmp, today="2026-09-16")
            ennen = p1.read_bytes()
            p2, s2 = st.make_snapshot("XX001:00/2026", tmp, today="2026-09-20",
                                      prev_path=p1)
            assert p1.read_bytes() == ennen, "EDELLISTA MUUTETTIIN"
            assert p1 != p2
            assert s2["_supersedes"]["content_hash"] == s1["_content_hash"]
            assert s2["_diff"]["uusia_solmuja"] == 0   # mikaan ei muuttunut
    finally:
        st.fetch_hankeikkuna = orig


def test_snapshot_expected_kannetaan_eika_keksita():
    """Automaatti EI lisaa expected-rivejä. Se kantaa ne edellisesta."""
    import tempfile, json as _j
    from pathlib import Path
    import snapshot_trace as st
    orig = st.fetch_hankeikkuna
    st.fetch_hankeikkuna = lambda t, tries=3: {
        "kohde": _KOHDE, "etapit": _ETAPIT, "asiakirjat": _ASIAK}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            p1, _ = st.make_snapshot("XX001:00/2026", tmp, today="2026-09-16")
            d = _j.loads(p1.read_text(encoding="utf-8"))
            d["expected"] = [
                {"step": "aanestys", "status": "ei tapahtunut"},
                {"step": "asiakirja saapuu", "status": "ei tapahtunut",
                 "_fulfilled_by": "asiakirja-aaaabbbb"},
            ]
            p1.write_text(_j.dumps(d, ensure_ascii=False), encoding="utf-8")
            p2, s2 = st.make_snapshot("XX001:00/2026", tmp, today="2026-09-20",
                                      prev_path=p1)
            steps = [e["step"] for e in s2["expected"]]
            assert "aanestys" in steps, "kantamaton"
            assert "asiakirja saapuu" not in steps, "toteutunutta ei poistettu"
            assert not any("occurred_at" in e for e in s2["expected"])
    finally:
        st.fetch_hankeikkuna = orig


# ── collect.py + laajennettu traces.py (lisätty 2026-09-16) ─────────
def _node(nid="n1", **kw):
    d = {"node_id": nid, "kind": "observed",
         "occurred_at": "2026-09-09T00:00:00+03:00",
         "known_at": "2026-09-09T00:00:00+03:00",
         "retrieved_at": "2026-09-16T00:00:00+00:00", "source": "s",
         "evidence": [{"quote": "q", "location": "l", "source_url": None,
                       "retrieved_at": "2026-09-16T00:00:00+00:00"}]}
    d.update(kw); return d


def _trace(nodes, **kw):
    from traces import content_hash
    t = {"_schema": "aci/decision-trace/v0.1", "_locked_at": "2026-09-16",
         "_revision": 1, "subject": {"nimi": "t"}, "observed": nodes,
         "expected": []}
    t.update(kw); t["_content_hash"] = content_hash(t); return t


def _write(t, tmp, name="t.json"):
    import json, os
    p = os.path.join(tmp, name)
    open(p, "w", encoding="utf-8").write(json.dumps(t, ensure_ascii=False))
    return p


def test_decision_bodies_kattaa_yhtion_hallituksen():
    """Liian kapea enum pakotti Carunan ja PPA:n arvoon yhtiokokous.

    Carunan myynnista paatti Fortumin HALLITUS; PPA on kahden yhtion
    valinen SOPIMUS. Kumpikaan ei ole yhtiokokouspaatos.
    """
    from traces import DECISION_BODIES
    for b in ("yhtion_hallitus", "sopimusosapuolet", "ministerio"):
        assert b in DECISION_BODIES, f"{b} puuttuu"
    assert len(DECISION_BODIES) >= 9


def test_completed_at_ei_saa_edeltaa_paatosta():
    """occurred_at = PAATOS, completed_at = TOTEUMA.

    Carunassa occurred_at oli 2014-03-12 = kaupan toteuma; paatos
    tehtiin 2013. Jos OGAS3 jaljittaa paatoksia, se tarvitsee
    paatospaivan.
    """
    import tempfile
    from traces import load_trace, TraceError
    with tempfile.TemporaryDirectory() as tmp:
        ok = _write(_trace([_node(completed_at="2026-10-01T00:00:00+03:00")]), tmp)
        assert load_trace(ok).n_observed == 1
        bad = _write(_trace([_node(completed_at="2026-01-01T00:00:00+02:00")]),
                     tmp, "b.json")
        try:
            load_trace(bad)
        except TraceError as e:
            assert "completed_at" in str(e) and "ENNEN" in str(e)
        else:
            raise AssertionError("toteuma ennen paatosta meni lapi")


def test_negotiation_ei_saa_alkaa_paatoksen_jalkeen():
    import tempfile
    from traces import load_trace, TraceError
    with tempfile.TemporaryDirectory() as tmp:
        ok = _write(_trace([_node(negotiation_started_at="2024-04-01T00:00:00+03:00")]), tmp)
        assert load_trace(ok).n_observed == 1
        bad = _write(_trace([_node(negotiation_started_at="2027-01-01T00:00:00+02:00")]),
                     tmp, "b.json")
        try:
            load_trace(bad)
        except TraceError as e:
            assert "negotiation_started_at" in str(e) and "JALKEEN" in str(e)
        else:
            raise AssertionError("neuvottelu paatoksen jalkeen meni lapi")


def test_aikaleimat_paatyvat_raweventtiin():
    import tempfile
    from traces import load_trace, to_raw_events
    with tempfile.TemporaryDirectory() as tmp:
        p = _write(_trace([_node(completed_at="2026-10-01T00:00:00+03:00",
                                 negotiation_started_at="2024-04-01T00:00:00+03:00")]), tmp)
        ev, sk = to_raw_events(load_trace(p))
        assert sk == []
        assert ev[0]["parameters"]["completed_at"].startswith("2026-10-01")
        assert ev[0]["parameters"]["negotiation_started_at"].startswith("2024-04-01")


def test_collect_tyhja_ei_ole_havainto():
    """HAVAITTU 2026-09-16: ?ds=99999 ei anna virhetta.

    Fingrid palauttaa 200 OK ja {"data": [], "pagination": {"total": 0}}.
    Tuntematon datasetti ja aito tyhja ikkuna nayttavat TASMALLEEN
    samalta. Sama vikaluokka kuin DS 105:n vakionolla.
    """
    import collect
    f = collect.Fetch(proxy="fingrid", url="https://x/?ds=99999",
                      data={"data": []}, retrieved_at="2026-09-16T00:00:00+00:00")
    try:
        collect.assert_nonempty(f, [], mika="DS 99999")
    except collect.CollectError as e:
        assert "TYHJÄ TULOS" in str(e)
    else:
        raise AssertionError("tyhja meni lapi")
    # to_nodes tekee saman itse
    try:
        collect.to_nodes(f, rows=lambda d: d["data"], node_id=lambda r: "x",
                         occurred_at=lambda r: "2026-01-01T00:00:00+02:00",
                         quote=lambda r: "x", location="l", source="s")
    except collect.CollectError as e:
        assert "Tyhjä ei ole havainto" in str(e)
    else:
        raise AssertionError("to_nodes palautti tyhjan hiljaa")


def test_collect_source_url_on_toistettava():
    """evidence.source_url on se kutsu jolla data haettiin."""
    import collect
    f = collect.Fetch(proxy="pxweb", url="https://p/?p=StatFin/x.px",
                      data={"rows": [{"v": 1}]},
                      retrieved_at="2026-09-16T00:00:00+00:00")
    n = collect.to_nodes(f, rows=lambda d: d["rows"], node_id=lambda r: "a",
                         occurred_at=lambda r: "2026-01-01T00:00:00+02:00",
                         quote=lambda r: "q", location="l", source="s")
    assert n[0]["evidence"][0]["source_url"] == f.url


def test_collect_tuntematon_proxy_nostaa_virheen():
    import collect
    try:
        collect.fetch("olematon", {})
    except collect.CollectError as e:
        assert "tuntematon proxy" in str(e)
    else:
        raise AssertionError("tuntematon proxy meni lapi")


# ── extractor form_type (lisätty 2026-09-16) ────────────────────────
PYKALA_FORM = """MCon Partners Oy
Lausunto
Asia: VN/7272/2024
Lausunnonantajan lausunto
Kommenttinne 1 §:ään – Soveltamisala
        -
Kommenttinne 2–3 §:ään – Purkamisvelvollisuus
        Kannatamme ehdotusta.
Kommenttinne 4–6 §:ään – Vakuutta koskevat säännökset
        Vakuuden taso on liian matala.
"""

YKSI_KENTTA = """Paliskuntain yhdistys
Lausunto
Asia: VN/1872/2025
Lausunnonantajan lausunto
Lausuntonne
        Esitys on kannatettava mutta poronhoitoalue tulee huomioida.
"""

NIMEAMATON_KENTTA = """Helsingin kaupunki
Lausunto
Lausunnonantajan lausunto
Lausuntopalaute lyhytvuokrausta koskeviin säännöksiin
        Kaupunki pitää sääntelyä tarpeellisena.
"""

VAPAA_ASIAKIRJA = """                        MMM lausunto
                        5.6.2024        VN/19961/2023
Suomen yhdennetyn energia- ja ilmastosuunnitelman päivitys
Maa- ja metsätalousministeriö toteaa lausuntonaan seuraavaa.
"""


def test_extractor_tunnistaa_pykalakohtaisen_lomakkeen():
    """KOKONAAN ERI LOMAKETYYPPI, ei muunnelma.

    YM012:00/2024 kysyy pykalittain: "Kommenttinne 1 §:aan".
    Sulkeita ei ole ja numero on ENNEN §-merkkia, joten
    (luku X) -regex ei osu. Jai tunnistamatta kokonaan:
    0 kysymysta 16:n sijaan.
    """
    from extractor import parse_form
    f = parse_form(PYKALA_FORM)
    assert f.form_type == "pykalittain", f.form_type
    assert f.n_questions_seen == 3
    assert f.parse_confidence == "high"
    # kaksi vastattua, ensimmainen oli "-"
    assert len(f.sections_answered) == 2


def test_extractor_pykalavali_ei_kaada_lajittelua():
    """Pykala voi kattaa VALIN: "4–6 §". int("4–6") kaatuu."""
    from extractor import parse_form
    f = parse_form(PYKALA_FORM)
    s = f.sections_answered          # ei saa nostaa ValueErroria
    assert "4–6" in s or "4-6" in s, s


def test_extractor_parse_confidence_ei_saa_olla_vaara_positiivinen():
    """high vaati aiemmin vain YHDEN merkin, ei kysymysrakennetta.

    Ajo kuuden hankkeen lausunnoilla:
      MCon Partners            high · 0 kysymysta · 3 merkkia
      Varsinais-Suomen liitto  high · 0 kysymysta · 87 merkkia

    `high` antoi ymmartaa etta targeting on luettavissa. EI ollut.
    """
    from extractor import parse_form
    f = parse_form(YKSI_KENTTA)
    assert f.n_questions_seen == 0
    assert f.parse_confidence == "low", "vaara positiivinen"


def test_extractor_form_type_erottaa_odotetun_viasta():
    """KOLME ERI ASIAA oli yhdessa virhetilassa.

      yksi_kentta      lomakkeessa EI OLE jakoa    -> odotettu
      vapaa_asiakirja  ei ole lomake lainkaan      -> odotettu
      tunnistamaton    rakenne ei osunut mihinkaan -> VIKA

    Aiemmin kaikki kolme olivat parse_confidence: low.
    """
    from extractor import parse_form, FORM_TYPES
    assert set(FORM_TYPES) >= {"kysymyksittain", "pykalittain",
                               "yksi_kentta", "vapaa_asiakirja",
                               "tunnistamaton"}
    assert parse_form(YKSI_KENTTA).form_type == "yksi_kentta"
    assert parse_form(VAPAA_ASIAKIRJA).form_type == "vapaa_asiakirja"
    assert parse_form(FI_FORM).form_type == "kysymyksittain"


def test_extractor_yleinen_rakenne_loytaa_nimeamattoman_kentan():
    """Kenttien NIMILISTA ei skaalaudu.

    YM004 kayttaa otsikkoa "Lausuntonne", YM002
    "Lausuntopalaute lyhytvuokrausta koskeviin saannoksiin".
    Nimia on yhta monta kuin lausuntokierroksia.

    Rakenne on aina sama: LP_MARKERin jalkeen sisentamaton rivi
    jota seuraa sisennetty sisalto ON kentta.
    """
    from extractor import parse_form
    f = parse_form(NIMEAMATON_KENTTA)
    assert f.form_type == "yksi_kentta"
    assert f.total_chars > 0, "sisaltoa ei poimittu"


def test_extractor_vapaa_asiakirja_ei_ole_vika():
    """Ministerion kirje ei ole jasentimen epaonnistuminen."""
    from extractor import parse_form, roe_from_form
    f = parse_form(VAPAA_ASIAKIRJA)
    r = roe_from_form(f, "viranomainen")
    assert r["form"]["form_type"] == "vapaa_asiakirja"
    assert r["targeting"] is None
    assert "ODOTETTU TULOS" in r["_targeting_note"]
    assert "vika" not in r["_targeting_note"].lower().split("ei vika")[0][:40]


def test_extractor_tunnistamaton_on_kapea_tila():
    """RAJOITE: luokitin ei erota ministerion kirjetta roskasta.

    Kumpikin saa `vapaa_asiakirja`, koska ainoa kriteeri on
    LP_MARKERin puuttuminen. `tunnistamaton` vaatii etta LP_MARKER
    ON mutta yhtaan kenttaa ei loydy — se on kapea ja harvinainen.

    Tama testi KIRJAA rajoitteen, ei vaadi sen korjaamista.
    Korjaus vaatisi paatoksen siita mika erottaa asiakirjan
    roskasta, eika sellaista ole tehty.
    """
    from extractor import parse_form, roe_from_form
    # roska ja ministerion kirje saavat SAMAN tyypin
    assert parse_form("Satunnaista tekstia.").form_type == "vapaa_asiakirja"
    assert parse_form(VAPAA_ASIAKIRJA).form_type == "vapaa_asiakirja"
    # tunnistamaton on saavutettavissa: LP_MARKER ilman kenttia
    f = parse_form("Lausunnonantajan lausunto\n")
    assert f.form_type == "tunnistamaton", f.form_type
    r = roe_from_form(f, "toimija")
    assert "VIKA" in r["_targeting_note"]


# ── Luokituskerros ───────────────────────────────────────────────────
# Tapahtuma known_at 2026-03-06 -> PRE-raja 2026-04-01T00:00Z.
def _raw(**over):
    d = base_event(**over)
    for k in ("type", "impact_weight", "irreversibility"):
        d[k] = None
    d["llm_classification"] = {"intensity": None, "targeting": None,
                               "policy_proximity": None, "uptake": None}
    d["retrieved_at"] = "2026-03-10T09:00:00+00:00"
    d["evidence"][0]["retrieved_at"] = "2026-03-10T09:00:00+00:00"
    return d


def _rec(raw, classified_at="2026-04-01T06:00:00+00:00", kind="rule",
         knowledge_cutoff=None, prompt_hash=None, **vals):
    from classification import event_hash
    v = {"type": "D", "impact_weight": 0.6, "irreversibility": None,
         "llm_classification": {"intensity": None, "targeting": None,
                                "policy_proximity": None, "uptake": None}}
    v.update(vals)
    if kind == "llm" and prompt_hash is None:
        prompt_hash = "p-abc"
    return {"event_id": raw["event_id"], "event_hash": event_hash(raw),
            "classified_at": classified_at,
            "classifier": {"kind": kind, "id": f"{kind}-1", "version": "0.1",
                           "knowledge_cutoff": knowledge_cutoff,
                           "prompt_hash": prompt_hash},
            **v}


def _join(raws, recs, mode="PRE", lag_days=3):
    from datetime import timedelta
    from classification import apply_classifications, record_from_dict
    return apply_classifications(raws, [record_from_dict(r) for r in recs],
                                 mode, timedelta(days=lag_days))


def _raises(fn, needle):
    try:
        fn()
    except SchemaError as e:
        assert needle in str(e), f"väärä virhe: {e}"
    else:
        raise AssertionError(f"odotettiin virhettä: {needle}")


def test_cls_hash_ignores_class_fields_but_not_evidence():
    from classification import event_hash
    a = _raw()
    b = copy.deepcopy(a); b["type"] = "D"; b["impact_weight"] = 0.9
    assert event_hash(a) == event_hash(b)
    c = copy.deepcopy(a); c["evidence"][0]["quote"] = "muutettu"
    assert event_hash(a) != event_hash(c)


def test_cls_hash_mismatch_rejected():
    raw = _raw(); rec = _rec(raw)
    moved = copy.deepcopy(raw); moved["known_at"] = "2026-03-07T09:00:00+03:00"
    _raises(lambda: _join([moved], [rec]), "event_hash ei täsmää")


def test_cls_unknown_event_rejected():
    raw = _raw(); rec = _rec(raw); rec["event_id"] = "EI-OLE"
    _raises(lambda: _join([raw], [rec]), "jota ei ole")


def test_cls_self_declared_status_not_accepted():
    from classification import record_from_dict
    raw = _raw(); rec = _rec(raw); rec["contaminated"] = False
    _raises(lambda: record_from_dict(rec), "itse ilmoitettua")


def test_cls_classifier_provenance_rules():
    from classification import record_from_dict
    raw = _raw()
    r = _rec(raw, kind="llm", knowledge_cutoff="2026-01-01T00:00:00+00:00")
    r["classifier"]["prompt_hash"] = None
    _raises(lambda: record_from_dict(r), "prompt_hash")
    r = _rec(raw); del r["classifier"]["knowledge_cutoff"]
    _raises(lambda: record_from_dict(r), "knowledge_cutoff")
    r = _rec(raw, kind="human", knowledge_cutoff="2026-01-01T00:00:00+00:00")
    _raises(lambda: record_from_dict(r), "vain llm")


def test_cls_llm_unknown_cutoff_is_unverified_not_clean():
    raw = _raw(); rec = _rec(raw, kind="llm", knowledge_cutoff=None)
    evs, rep = _join([raw], [rec], "PRE")
    assert evs == [] and rep.unclassified == ("E001",)
    assert rep.rejected[0][1] == "UNVERIFIED"
    evs, rep = _join([raw], [rec], "FULL")
    assert len(evs) == 1 and rep.accepted["E001"] == "UNVERIFIED"


def test_cls_llm_trained_past_month_is_contaminated():
    raw = _raw()
    late = _rec(raw, kind="llm", knowledge_cutoff="2026-06-01T00:00:00+00:00")
    evs, rep = _join([raw], [late], "PRE")
    assert evs == [] and rep.rejected[0][1] == "CONTAMINATED"
    early = _rec(raw, kind="llm", knowledge_cutoff="2026-01-01T00:00:00+00:00",
                 classified_at="2026-09-29T00:00:00+00:00")
    evs, _ = _join([raw], [early], "PRE")
    assert len(evs) == 1, "vanha malli + jäädytetty todiste on puhdas myöhäisestäkin ajosta"


def test_cls_human_horizon_is_classified_at():
    raw = _raw()
    ok = _rec(raw, kind="human", classified_at="2026-04-03T00:00:00+00:00")
    assert len(_join([raw], [ok], "PRE", lag_days=3)[0]) == 1
    late = _rec(raw, kind="human", classified_at="2026-09-29T00:00:00+00:00")
    evs, rep = _join([raw], [late], "PRE", lag_days=3)
    assert evs == [] and rep.rejected[0][1] == "CONTAMINATED"


def test_cls_pre_earliest_clean_full_latest():
    raw = _raw()
    first = _rec(raw, classified_at="2026-04-01T06:00:00+00:00", impact_weight=0.2)
    later = _rec(raw, kind="human", classified_at="2026-09-29T00:00:00+00:00",
                 impact_weight=0.9)
    pre, _ = _join([raw], [later, first], "PRE")
    full, _ = _join([raw], [first, later], "FULL")
    assert pre[0].impact_weight == 0.2
    assert full[0].impact_weight == 0.9


def test_cls_unclassified_is_absent_not_zero():
    a = _raw(); b = _raw(event_id="E002")
    evs, rep = _join([a, b], [_rec(a)], "PRE")
    assert [e.event_id for e in evs] == ["E001"]
    assert rep.unclassified == ("E002",) and rep.coverage == 0.5
    bucket = aggregate(evs, "PRE")["2026-03"]
    assert bucket.counts["D"] == 1


def test_cls_cannot_classify_before_retrieval():
    raw = _raw(); rec = _rec(raw, classified_at="2026-03-09T00:00:00+00:00")
    _raises(lambda: _join([raw], [rec]), "ennen retrieved_at")


def test_cls_does_not_mutate_frozen_events():
    raw = _raw(); before = copy.deepcopy(raw)
    _join([raw], [_rec(raw)], "PRE")
    assert raw == before


def test_cls_validator_rules_still_apply():
    raw = _raw(); rec = _rec(raw, type="L", impact_weight=0.5)
    _raises(lambda: _join([raw], [rec]), "vain D/O/S saa painon")


def test_cls_max_lag_is_explicit():
    from datetime import timedelta
    from classification import apply_classifications
    _raises(lambda: apply_classifications([], [], "PRE", timedelta(days=-1)), "max_lag")
    _raises(lambda: apply_classifications([], [], "PRE", 3), "max_lag")


def test_cls_real_snapshot_hashes_and_stays_unclassified():
    from classification import event_hash
    snap = json.loads((ROOT / "snapshots" / "2026-09.json").read_text(encoding="utf-8"))
    hashes = {event_hash(e) for e in snap["events"]}
    assert len(hashes) == len(snap["events"]), "tiivistetörmäys tai duplikaatti"
    evs, rep = _join(snap["events"], [], "PRE")
    assert evs == []
    assert len(rep.anomalous) == snap["totals"]["anomalies"]
    assert len(rep.unclassified) + len(rep.anomalous) == len(snap["events"])


def test_cls_anomaly_reported_not_classified():
    raw = _raw(); raw["_anomaly"] = "known_at ennen occurred_at"
    evs, rep = _join([raw], [], "PRE")
    assert evs == [] and rep.anomalous == ("E001",) and rep.unclassified == ()
    _raises(lambda: _join([raw], [_rec(raw)]), "anomaliaksi")


# ── Päätösketju: Finlex + äänestykset ────────────────────────────────
def _akn(num, issued, published, title="Laki sähkömarkkinalain muuttamisesta",
         typ="act", esityot=("HE 51/2026", "TaVM 9/2026", "EV 77/2026"), body_he=None):
    refs = "".join(f"<p>{x}</p>" for x in esityot)
    body = f"<p>Katso {body_he}</p>" if body_he else ""
    return f'''<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
 xmlns:finlex="http://data.finlex.fi/schema/finlex"><act name="main"><meta>
 <identification source="#x"><FRBRWork>
  <FRBRuri value="/akn/fi/act/statute/2026/{num}"/>
  <FRBRalias name="eli" value="http://data.finlex.fi/eli/sd/2026/{num}/alkup"/>
  <FRBRdate date="{issued}" name="dateIssued"/><FRBRdate date="{published}" name="datePublished"/>
  <FRBRauthor as="#role_author" href="#organization_fi.parliament"/>
 </FRBRWork></identification>
 <proprietary source="#x"><finlex:typeStatute refersTo="#{typ}"/>
  <finlex:categoryStatute refersTo="#amending-statute"/></proprietary></meta>
 <preface><p><docNumber>{num}/2026</docNumber><docTitle>{title}</docTitle></p></preface>
 <body>{body}</body>
 <conclusions><hcontainer name="conclusions"><hcontainer name="preliminaryWork">
  <content>{refs}</content></hcontainer></hcontainer></conclusions></act></akomaNtoso>'''.encode()


def _fake_finlex(pubs):
    """pubs: {numero: (issued, published)}; muut numerot 404."""
    calls = []
    def get(url):
        import re as _re
        n = int(_re.search(r"statute%2F2026%2F(\d+)", url).group(1))
        calls.append(n)
        if n in pubs:
            return 200, _akn(n, *pubs[n])
        return 200, json.dumps({"error": f"Finlex akn/...: 404 Not Found"}).encode()
    return get, calls


def test_chain_statute_parses_dates_and_esityot():
    from decision_chain import parse_statute, statute_event
    m = parse_statute(_akn(500, "2026-06-09", "2026-06-11", body_he="HE 3/2020"))
    assert (m.number, m.date_issued, m.date_published) == (500, "2026-06-09", "2026-06-11")
    assert m.he == ("HE 51/2026",), "HE luetaan vain esitöistä, ei leipätekstistä"
    assert m.ev == ("EV 77/2026",) and m.mietinnot == ("TaVM 9/2026",)
    e = statute_event(m, "u", "2026-09-29T00:00:00+00:00").to_dict()
    assert e["occurred_at"].startswith("2026-06-09") and e["known_at"].startswith("2026-06-11")
    assert e["type"] is None, "säädös ei ole automaattisesti IR"
    validate_event({**e, "type": "D"})


def test_chain_statute_published_before_issued_is_anomaly():
    from decision_chain import parse_statute, statute_event
    e = statute_event(parse_statute(_akn(1, "2026-06-09", "2026-06-01")), "u",
                      "2026-09-29T00:00:00+00:00").to_dict()
    assert "_anomaly" in e


def test_chain_month_window_uses_published_date_and_margins():
    from datetime import date
    from decision_chain import statutes_published_between
    pubs = {n: ("2026-07-01", "2026-07-15") for n in range(1, 60)}
    pubs.update({n: ("2026-08-01", "2026-08-10") for n in range(60, 80)})
    pubs[58] = ("2026-07-30", "2026-08-02")      # numeroltaan ennen, julkaistu elokuussa
    pubs.update({n: ("2026-09-01", "2026-09-05") for n in range(80, 90)})
    get, calls = _fake_finlex(pubs)
    evs, log = statutes_published_between(date(2026, 8, 1), date(2026, 9, 1), get=get)
    ids = [int(e.event_id.split("/")[1]) for e in evs]
    assert ids == [58] + list(range(60, 80)), ids
    assert log["n"] == 21 and log["calls"] == len(set(calls))


def test_chain_max_calls_raises_not_truncates():
    from datetime import date
    from decision_chain import ChainError, statutes_published_between
    get, _ = _fake_finlex({n: ("2026-08-01", "2026-08-10") for n in range(1, 300)})
    _raises_any(lambda: statutes_published_between(date(2026, 8, 1), date(2026, 9, 1),
                                                   get=get, max_calls=20), ChainError)


def test_chain_busy_december_fits_default_cap():
    from datetime import date
    from decision_chain import statutes_published_between
    pubs = {n: ("2026-11-01", "2026-11-10") for n in range(1, 1083)}
    pubs.update({n: ("2026-12-20", "2026-12-30") for n in range(1083, 1600)})
    get, _ = _fake_finlex(pubs)
    evs, log = statutes_published_between(date(2026, 12, 1), date(2027, 1, 1), get=get)
    assert log["n"] == 517 and log["last_number_in_window"] == 1599 and log["calls"] > 400


def _raises_any(fn, exc):
    try:
        fn()
    except exc:
        return
    raise AssertionError(f"odotettiin {exc.__name__}")


def test_chain_votes_404_is_no_record_not_rejection():
    from decision_chain import fetch_votes
    get = lambda url: (200, json.dumps({"error": "Äänestykset HE 141/2026 vp: 404."}).encode())
    evs, log = fetch_votes("HE 141/2026", get=get)
    assert evs == [] and log["status"] == "ei tietuetta"


def test_chain_votes_other_error_raises():
    from decision_chain import ChainError, fetch_votes
    get = lambda url: (200, json.dumps({"error": "upstream 500"}).encode())
    _raises_any(lambda: fetch_votes("HE 1/2026", get=get), ChainError)


def test_chain_vote_event_is_public_and_drops_mp_rows():
    from decision_chain import fetch_votes
    resp = {"status": "1 aanestysta", "uptake_measurable": True, "data": [{
        "id": "2026-60-30", "istunnonTunniste": "2026-60", "aanestysnumero": "30",
        "aanestysalkuaika": "2026-06-03T14:23:44.366+03:00",
        "aanestysotsikko": {"fi": "Lakiehdotusten hyväksyminen JAA / hylkääminen EI"},
        "aanestystulos": {"jaa": 147, "ei": 22, "tyhjia": 0, "poissa": 30},
        "aanestystapahtumat": [{"nimi": "Edustaja", "kayttaytyminen": "Jaa"}],
        "eduskuntaryhmaJakaumat": [{"nimi": {"fi": "Ryhmä"}, "jaa": 39, "ei": 0, "tyhjia": 0, "poissa": 9}],
        "_vote_kind": "sisaltoaanestys-2k", "_uptake_usable": True, "_party_line": False}]}
    evs, _ = fetch_votes("HE 51/2026 vp", get=lambda u: (200, json.dumps(resp).encode()))
    d = evs[0].to_dict()
    assert d["occurred_at"] == d["known_at"]
    assert "aanestystapahtumat" not in json.dumps(d) and "Edustaja" not in json.dumps(d)
    assert d["parameters"]["eduskuntaryhmat"][0]["nimi"] == "Ryhmä"
    validate_event({**d, "type": "D"})


def test_chain_voided_vote_is_not_usable():
    """HE 145/2026 äänestys 4 (18.9.2026): mitätöity, 0–0, mutta vanha
    proxy merkitsi sen uptake-kelpoiseksi. OGAS3 ei luota lippuun."""
    from decision_chain import fetch_votes
    resp = {"status": "1 aanestysta", "data": [{
        "id": "2026-84-4", "istunnonTunniste": "2026-84", "aanestysnumero": "4",
        "aanestysalkuaika": "2026-09-18T13:05:00.000+03:00", "aanestysmitatoity": True,
        "aanestysotsikko": {"fi": "Valiokuntaan lähettäminen: puhemiesneuvoston ehdotus JAA / X EI"},
        "aanestystulos": {"jaa": 0, "ei": 0, "tyhjia": 0, "poissa": 199},
        "_vote_kind": "sisaltoaanestys", "_uptake_usable": True, "_party_line": True}]}
    evs, _ = fetch_votes("HE 145/2026 vp", get=lambda u: (200, json.dumps(resp).encode()))
    d = evs[0].to_dict()
    assert d["subtype"] == "mitatoity" and d["parameters"]["uptake_usable"] is False


def test_chain_join_outcomes():
    from decision_chain import chains
    raw = [
        {"source": "Hankeikkuna", "event_id": "HI:A", "parameters": {"tunnus": "TEM1", "heNumerot": ["HE 1/2026"]}},
        {"source": "Hankeikkuna", "event_id": "HI:B", "parameters": {"tunnus": "TEM2", "heNumerot": ["HE 2/2026"]}},
        {"source": "Hankeikkuna", "event_id": "HI:C", "parameters": {"tunnus": "TEM3", "heNumerot": ["HE 3/2026"]}},
        {"source": "Eduskunta äänestys", "event_id": "VOTE:1", "parameters": {"eduskuntatunnus": "HE 2/2026"}},
        {"source": "Finlex", "event_id": "FX:2026/9", "parameters": {"saados": "9/2026", "heNumerot": ["HE 1/2026"]}},
    ]
    raw += [
        {"source": "Hankeikkuna", "event_id": "HI:D", "parameters": {"tunnus": "TEM4", "heNumerot": ["HE 4/2026"]}},
        {"source": "Eduskunta", "event_id": "E1", "occurred_at": "2026-05-06T00:00:00+03:00",
         "parameters": {"eduskuntatunnus": "HE 4/2026", "vaihe": "Toinen käsittely"}},
        {"source": "Eduskunta", "event_id": "E2", "occurred_at": "2026-05-08T00:00:00+03:00",
         "parameters": {"eduskuntatunnus": "HE 4/2026", "vaihe": "Eduskunnan vastaus ja kirjelmä"}},
        {"source": "Eduskunta", "event_id": "E3", "occurred_at": "2026-05-01T00:00:00+03:00",
         "parameters": {"eduskuntatunnus": "HE 3/2026", "vaihe": "Lähetekeskustelu"}},
    ]
    c = chains(raw)
    assert c["HE 1/2026"]["outcome"] == "säädös vahvistettu"
    assert c["HE 2/2026"]["outcome"] == "äänestetty"
    assert c["HE 3/2026"]["outcome"] == "eduskunnassa"
    assert c["HE 4/2026"]["outcome"] == "eduskunta päättänyt"
    assert c["HE 4/2026"]["eduskunta_vastaus"] == "2026-05-08"
    assert chains(raw[:3])["HE 3/2026"]["outcome"] == "määrittämätön", \
        "ilman Eduskunnan havaintoa tila on määrittämätön, ei hylätty"


def test_chain_he_key_normalises_forms():
    from decision_chain import he_key
    assert he_key("HE 51/2026 vp") == he_key("HE  051 / 2026") == "HE 51/2026"
    assert he_key("VNT 1/2026 vp") is None


# ── Tiivistelmä käyttöliittymälle ────────────────────────────────────
def _snap_min():
    return {"month": "2026-10", "queries": [
        {"source": "Eduskunta äänestys", "tunnus": "HE 2/2026", "status": "ei tietuetta", "n": 0},
        {"source": "Finlex", "error": "Finlex 429"}],
        "events": [
        {"event_id": "HI:A", "source": "Hankeikkuna", "subtype": "EDUSKUNTAKASITTELY",
         "occurred_at": "2026-09-01T00:00:00+03:00", "known_at": "2026-09-03T00:00:00+03:00",
         "type": None, "parameters": {"tunnus": "TEM1", "heNumerot": ["HE 1/2026"]},
         "evidence": [{"quote": "Hankkeen nimi"}]},
        {"event_id": "FX:2026/9", "source": "Finlex", "subtype": "act", "type": None,
         "occurred_at": "2026-09-10T00:00:00+03:00", "known_at": "2026-09-12T00:00:00+03:00",
         "parameters": {"saados": "9/2026", "nimeke": "Laki X:n muuttamisesta", "heNumerot": ["HE 1/2026"]},
         "evidence": [{"quote": "9/2026 Laki"}]},
        {"event_id": "HI:B", "source": "Hankeikkuna", "type": None, "_anomaly": "known ennen occurred",
         "occurred_at": None, "known_at": None, "parameters": {"tunnus": "TEM2", "heNumerot": ["HE 2/2026"]},
         "evidence": [{"quote": "Toinen"}]}]}


def test_summary_derives_chains_with_same_function():
    from decision_chain import chains
    from summary import summarize_snapshot
    snap = _snap_min()
    s = summarize_snapshot(snap)
    assert s["chains_derived_here"] is True
    assert {r["he"]: r["outcome"] for r in s["chains"]} == \
           {k: v["outcome"] for k, v in chains(snap["events"]).items()}
    assert s["chains"][0]["outcome"] == "säädös vahvistettu", "järjestys: vahvistetut ensin"


def test_summary_title_prefers_statute_and_reports_quality():
    from summary import summarize_snapshot
    s = summarize_snapshot(_snap_min())
    row = next(r for r in s["chains"] if r["he"] == "HE 1/2026")
    assert row["nimeke"] == "Laki X:n muuttamisesta"
    assert s["totals"]["anomalies"] == 1 and s["anomalies"][0]["event_id"] == "HI:B"
    assert s["errors"] and s["errors"][0]["source"] == "Finlex"
    assert s["votes_lookup"] == {"ei tietuetta": 1}
    assert s["rri"] is None, "RRI:tä ei näytetä nollana ennen luokitusta"
    assert s["visibility_lag_days"]["Hankeikkuna"]["n"] == 1, "anomalia ei mene viivetilastoon"


def test_summary_binds_to_source_hash_and_index_marks_latest():
    import tempfile, summary as sm
    from traces import content_hash
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "snapshots").mkdir(); (tmp / "traces").mkdir()
        sp = tmp / "snapshots" / "2026-10.json"
        sp.write_text(json.dumps(_snap_min()), encoding="utf-8")
        old = _mk_trace(tmp / "traces", _locked_at="2026-09-07")
        oldp = Path(old); oldp.rename(tmp / "traces" / "a-old.json")
        new = json.loads((tmp / "traces" / "a-old.json").read_text(encoding="utf-8"))
        new["_locked_at"] = "2026-09-14"; new["_revision"] = 2
        new["_supersedes"] = {"file": "a-old.json"}
        new.pop("_content_hash", None); new["_content_hash"] = content_hash(new)
        (tmp / "traces" / "b-new.json").write_text(json.dumps(new), encoding="utf-8")
        o1, o2, o3 = sm.SNAPSHOT_DIR, sm.TRACE_DIR, sm.ROOT
        sm.SNAPSHOT_DIR, sm.TRACE_DIR, sm.ROOT = tmp / "snapshots", tmp / "traces", tmp
        try:
            sm.write_all()
            idx = json.loads((tmp / "snapshots" / "index.json").read_text(encoding="utf-8"))
            s = json.loads((tmp / "snapshots" / "2026-10.summary.json").read_text(encoding="utf-8"))
        finally:
            sm.SNAPSHOT_DIR, sm.TRACE_DIR, sm.ROOT = o1, o2, o3
        assert s["source_sha256"] == hashlib.sha256(sp.read_bytes()).hexdigest()
        assert idx["months"][0]["summary_matches_snapshot"] is True
        latest = {t["file"]: t["latest"] for t in idx["traces"]}
        assert latest == {"a-old.json": False, "b-new.json": True}, latest


def test_chain_resolve_hanke_filters_ranked_search():
    from decision_chain import resolve_hanke
    from fetchers import RawEvent
    def ev(tunnus, hes):
        return RawEvent(event_id=f"HI:{tunnus}", occurred_at=None, known_at=None, retrieved_at="x",
                        source="Hankeikkuna", source_url="u", subtype=None,
                        parameters={"tunnus": tunnus, "heNumerot": hes}, evidence=[])
    ranked = [ev("OM059:00/2021", ["HE 89/2025"]), ev("TEM032:00/2023", ["HE 24/2026"]),
              ev("SM053:00/2023", ["HE 16/2025"]), ev("X", ["HE 124/2026"])]
    hits, log = resolve_hanke("HE 24/2026 vp", search=lambda extra: ranked)
    assert [h.parameters["tunnus"] for h in hits] == ["TEM032:00/2023"]
    assert log == {"source": "Hankeikkuna HE-haku", "tunnus": "HE 24/2026", "candidates": 4, "n": 1}
    assert resolve_hanke("HE 1/2026", search=lambda e: ranked)[0] == []


# ── Nosto seurantaan ─────────────────────────────────────────────────
ISSUE_BODY = """### HE-numero

HE 24/2026 vp

### Hankkeen tunnus

_No response_

### Peruste

Ydinenergialaki: SMR-luvitus."""


def _promote_env(tmp):
    import promote as pr
    old = (pr.SEURANTA, pr.TRACES, pr.SNAPSHOTS)
    pr.SEURANTA, pr.TRACES, pr.SNAPSHOTS = tmp / "seuranta", tmp / "traces", tmp / "snapshots"
    pr.TRACES.mkdir(); pr.SNAPSHOTS.mkdir()
    (pr.SNAPSHOTS / "2026-10.summary.json").write_text(json.dumps({
        "month": "2026-10", "source_sha256": "abc",
        "chains": [{"he": "HE 24/2026", "hankkeet": [], "outcome": "säädös vahvistettu",
                    "eduskunta_vastaus": "2026-06-10", "saadokset": ["775/2026"]}]}), encoding="utf-8")
    return pr, old


def test_promote_parses_issue_form():
    from promote import parse_issue_body
    f = parse_issue_body(ISSUE_BODY)
    assert f == {"he": "HE 24/2026 vp", "tunnus": "", "peruste": "Ydinenergialaki: SMR-luvitus."}


def test_promote_records_state_and_resolves_tunnus():
    import tempfile
    from fetchers import RawEvent
    with tempfile.TemporaryDirectory() as tmp:
        pr, old = _promote_env(Path(tmp))
        made = []
        def fake_snapshot(tunnus, outdir, **kw):
            p = Path(outdir) / (tunnus.replace(":", "").replace("/", "-") + "-trace-2026-10-02.json")
            p.write_text("{}"); made.append(tunnus); return p, {}
        hit = RawEvent(event_id="HI:TEM032:00/2023", occurred_at=None, known_at=None, retrieved_at="x",
                       source="Hankeikkuna", source_url="u", subtype=None,
                       parameters={"tunnus": "TEM032:00/2023", "heNumerot": ["HE 24/2026"]}, evidence=[])
        try:
            kw = dict(he_in="HE 24/2026 vp", tunnus_in="", peruste="SMR", login="marko",
                      association="OWNER", created_at="2026-10-02T09:15:00Z", issue_number=7,
                      issue_url="u", resolve=lambda he: ([hit], {}), snapshot=fake_snapshot)
            r = pr.promote(**kw)
            rec = json.loads(r["record"].read_text(encoding="utf-8"))
            assert rec["tunnus"] == "TEM032:00/2023" and rec["tunnus_source"].startswith("HE-haku")
            assert rec["promoted_at"] == "2026-10-02T09:15:00+00:00"
            assert rec["state_at_promotion"]["outcome"] == "säädös vahvistettu", \
                "jälkikäteen tehty nosto on tunnistettavissa"
            # toinen nosto samasta ketjusta: uusi kirjaus, ei uutta tracea
            r2 = pr.promote(**{**kw, "login": "toinen", "created_at": "2026-10-03T10:00:00Z"})
            assert r2["record"] != r["record"] and made == ["TEM032:00/2023"]
            assert "jo olemassa" in r2["trace_note"]
        finally:
            pr.SEURANTA, pr.TRACES, pr.SNAPSHOTS = old


def test_promote_refuses_outsider_and_missing_reason():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        pr, old = _promote_env(Path(tmp))
        try:
            base = dict(he_in="HE 24/2026", tunnus_in="TEM032:00/2023", peruste="x", login="u",
                        association="NONE", created_at="2026-10-02T09:15:00Z", issue_number=1,
                        issue_url="u", snapshot=lambda *a, **k: (Path("x"), {}))
            _raises_any(lambda: pr.promote(**base), pr.PromoteError)
            _raises_any(lambda: pr.promote(**{**base, "association": "OWNER", "peruste": " "}), pr.PromoteError)
            _raises_any(lambda: pr.promote(**{**base, "association": "OWNER", "tunnus_in": "TEM32"}), pr.PromoteError)
            assert not (Path(tmp) / "seuranta").exists() or not list((Path(tmp) / "seuranta").iterdir())
        finally:
            pr.SEURANTA, pr.TRACES, pr.SNAPSHOTS = old


def test_promote_refresh_skips_same_day_trace():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        pr, old = _promote_env(Path(tmp))
        try:
            pr.SEURANTA.mkdir()
            (pr.SEURANTA / "a.json").write_text(json.dumps({"tunnus": "TEM032:00/2023"}))
            (pr.TRACES / "TEM03200-2023-trace-2026-11-01.json").write_text("{}")
            called = []
            res = pr.refresh(today="2026-11-01", snapshot=lambda *a, **k: called.append(a))
            assert res == [{"tunnus": "TEM032:00/2023", "status": "tänään jo tehty"}] and not called
        finally:
            pr.SEURANTA, pr.TRACES, pr.SNAPSHOTS = old


def test_trace_open_etappi_does_not_crash_and_duration_is_stable():
    from snapshot_trace import nodes_from_etapit
    et = [{"alku": "2026-09-18", "loppu": "2026-10-09", "valmisteluvaihe": "LAUSUNTOMENETTELY"},
          {"alku": "2026-09-20", "loppu": None, "valmisteluvaihe": "PERUSVALMISTELU"}]
    a = nodes_from_etapit(et, "2026-09-28T00:00:00+00:00", "2026-09-28")
    b = nodes_from_etapit(et, "2026-10-28T00:00:00+00:00", "2026-10-28")
    assert a[0]["_derived"]["kesto_vrk"] == 21 == b[0]["_derived"]["kesto_vrk"], "kesto ei riipu ajohetkestä"
    assert a[1]["_derived"]["kesto_vrk"] is None and a[1]["_derived"]["loppu"] is None
    assert "avoin" in a[1]["evidence"][0]["quote"]


def test_promote_failed_trace_writes_no_record():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        pr, old = _promote_env(Path(tmp))
        def boom(*a, **k): raise TypeError("haku kaatui")
        try:
            _raises_any(lambda: pr.promote(he_in="HE 46/2025", tunnus_in="TEM050:00/2024", peruste="x",
                                           login="m", association="OWNER", created_at="2026-09-29T15:42:00Z",
                                           issue_number=7, issue_url="u", snapshot=boom), TypeError)
            assert not pr.SEURANTA.exists() or not list(pr.SEURANTA.iterdir())
        finally:
            pr.SEURANTA, pr.TRACES, pr.SNAPSHOTS = old


def test_trace_state_closed_round_has_no_negative_remaining():
    from snapshot_trace import derive_state
    et = [{"alku": "2024-10-24", "loppu": "2024-12-04", "valmisteluvaihe": "LAUSUNTOMENETTELY"}]
    st = derive_state({"tila": "PAATTYNYT"}, et, [], "2026-09-29")
    assert st["lausuntokierros_tila"] == "päättynyt" and st["lausuntokierros_kesto_vrk"] == 41
    assert st["lausuntokierros_jaljella_vrk"] is None and st["lausuntokierros_auki_vrk"] is None
    et2 = et + [{"alku": "2026-09-18", "loppu": "2026-10-09", "valmisteluvaihe": "LAUSUNTOMENETTELY"}]
    st2 = derive_state({}, et2, [], "2026-09-28")
    assert (st2["lausuntokierros_tila"], st2["lausuntokierros_jaljella_vrk"], st2["lausuntokierroksia"]) == ("auki", 11, 2)


# ── Avoimuusrekisteri ────────────────────────────────────────────────
AV_TERM = {"id": 5, "status": "closed", "reportingStartDate": "2026-01-01T00:00:00.000Z",
           "reportingEndDate": "2026-06-30T00:00:00.000Z", "signUpStartDate": "2026-07-01T00:00:00.000Z"}


def _av_notif(date="2026-08-15", topics=None):
    return {"companyName": "Energiateollisuus ry", "companyId": "0215330-6", "mainIndustry": "Etujärjestö",
            "activityAmount": "many", "activityNotificationDate": date, "diaryNumber": "D-1",
            "isOverdue": False, "isEdited": False, "topics": topics if topics is not None else [
                {"id": 11, "contactTopicType": "project", "activityType": "direct",
                 "contactTopicProject": {"projectId": "TEM043:00/2026", "fi": "Sähkömarkkinalaki"},
                 "contactedTargets": [{"contactedTargetId": 1, "contactMethods": ["meeting"]},
                                      {"contactedTargetId": 2, "contactMethods": ["mail"]}]},
                {"id": 12, "contactTopicType": "other", "contactTopicOther": "yleinen", "contactedTargets": []}]}


AV_TARGETS = [{"id": 1, "fi": {"organization": "Työ- ja elinkeinoministeriö", "department": "Energiaosasto",
                               "name": "Virkamies Esimerkki"}},
              {"id": 2, "fi": {"organization": "Eduskunta", "department": "-", "name": "Kansanedustaja X"}}]


def test_avoimuus_project_topics_only_and_no_person_names():
    from avoimuus import topic_events
    evs, log = topic_events([_av_notif()], AV_TARGETS, AV_TERM, "2026-09-29T00:00:00+00:00")
    assert len(evs) == 1 and log["muita_aiheita"] == 1 and log["hankeaiheita"] == 1
    d = evs[0].to_dict()
    assert d["parameters"]["tunnus"] == "TEM043:00/2026"
    assert d["parameters"]["kohteet"] == ["Eduskunta", "Työ- ja elinkeinoministeriö / Energiaosasto"]
    assert "Virkamies" not in json.dumps(d, ensure_ascii=False), "henkilönimiä ei talleteta"
    assert d["occurred_at"].startswith("2026-06-30") and d["known_at"].startswith("2026-08-15")
    assert d["parameters"]["occurred_at_precision"] == "ilmoituskausi"
    validate_event({**d, "type": "L"})


def test_avoimuus_occurred_never_after_notification():
    from avoimuus import topic_events
    evs, _ = topic_events([_av_notif(date="2026-03-02")], AV_TARGETS, AV_TERM, "2026-09-29T00:00:00+00:00")
    d = evs[0].to_dict()
    assert d["occurred_at"].startswith("2026-03-02"), "kesken kauden ilmoitettu: yläraja on ilmoituspäivä"
    validate_event({**d, "type": "L"})


def test_avoimuus_term_selection_and_rate_limit_stops():
    from datetime import datetime, timezone
    from avoimuus import AvoimuusError, current_term, fetch_current
    terms = [AV_TERM, {**AV_TERM, "id": 6, "signUpStartDate": "2027-01-01T00:00:00.000Z"},
             {**AV_TERM, "id": 23, "status": "draft", "signUpStartDate": "2025-01-01T00:00:00.000Z"}]
    assert current_term(terms, datetime(2026, 9, 29, tzinfo=timezone.utc))["id"] == 5
    calls = []
    def get(params):
        calls.append(params)
        if params.get("r"):
            return {"data": terms}
        raise AvoimuusError("avoimuusrekisteri 429: volyymiraja")
    _raises_any(lambda: fetch_current(datetime(2026, 9, 29, tzinfo=timezone.utc), get=get), AvoimuusError)
    assert len(calls) == 2, "volyymirajan jälkeen ei tehdä enää kutsuja"


def test_chain_joins_lobbying_via_hanke():
    from avoimuus import topic_events
    from decision_chain import chains, unlinked_lobbying
    evs, _ = topic_events([_av_notif()], AV_TARGETS, AV_TERM, "2026-09-29T00:00:00+00:00")
    raw = [{"source": "Hankeikkuna", "event_id": "HI:TEM043", "parameters":
            {"tunnus": "TEM043:00/2026", "heNumerot": ["HE 150/2026"]}}] + [e.to_dict() for e in evs]
    c = chains(raw)["HE 150/2026"]
    assert c["vaikuttaminen"] == ["AV:11"] and c["vaikuttajat"] == ["Energiateollisuus ry"]
    assert c["outcome"] == "määrittämätön", "vaikuttaminen ei muuta lopputulosta"
    assert unlinked_lobbying(raw) == {}
    assert list(unlinked_lobbying([e.to_dict() for e in evs])) == ["TEM043:00/2026"]


# ── YVA ──────────────────────────────────────────────────────────────
YVA_PAGE = {"fetched": "2026-10-01T06:10:00Z", "url": "https://www.ymparisto.fi/x", "tila": "Vireillä",
            "aihealue": "Energiantuotanto", "alueet": "Pyhäjoki", "asianumero": "LVV-U/53982/2026",
            "n_documents": 18, "aikataulu": [
                {"text": "Arviointiohjelma nähtävillä 28.8.-26.9.2025", "vaihe": "ohjelma_nahtavilla",
                 "alku": "2025-08-28", "loppu": "2025-09-26"},
                {"text": "Yhteysviranomaisen perusteltu päätelmä 17.6.2026", "vaihe": "perusteltu_paatelma",
                 "alku": "2026-06-17", "loppu": None},
                {"text": "Tiedotustilaisuus 2.9.2025", "vaihe": None, "alku": "2025-09-02", "loppu": None}]}


def test_yva_events_only_recognised_phases():
    from yva import project_events
    evs = project_events(YVA_PAGE, "pyhajoen-datakeskus", "Pyhäjoen datakeskus")
    assert [e.parameters["vaihe"] for e in evs] == ["ohjelma_nahtavilla", "perusteltu_paatelma"]
    d = evs[0].to_dict()
    assert d["occurred_at"] == d["known_at"] and d["type"] is None
    validate_event({**d, "type": "D"})


def test_yva_capture_fetches_only_changing_pages():
    import tempfile
    from datetime import datetime, timezone
    from yva import capture
    # checked_at PARSER_SINCE:n jälkeen, jotta jäsenninmuutoksen
    # kertauudelleenhaku ei sekoita tätä testiä (ks. erillinen testi).
    now = datetime(2027, 5, 1, 6, tzinfo=timezone.utc)
    reg = {"vanha": {"tila": "Päättynyt / perusteltu päätelmä annettu", "checked_at": "2027-04-01T00:00:00+00:00"},
           "kesken": {"tila": "Vireillä", "checked_at": "2027-04-01T00:00:00+00:00"},
           "unohtunut": {"tila": "Päättynyt", "checked_at": "2026-10-02T00:00:00+00:00"}}
    calls = []
    def get(params):
        calls.append(params)
        if "index" in params:
            return {"data": [{"slug": s, "name": s} for s in ("vanha", "kesken", "unohtunut", "uusi")]}
        return YVA_PAGE
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "r.json"; p.write_text(json.dumps(reg))
        evs, log, new = capture(now, get=get, registry=p, max_pages=2)
    fetched = [c["project"] for c in calls if "project" in c]
    assert fetched == ["uusi", "kesken"] and log["lykatty_seuraavaan"] == 1, (fetched, log)
    assert new["unohtunut"]["checked_at"] == "2026-10-02T00:00:00+00:00", "lykätty ei saa näyttää tarkistetulta"
    assert new["vanha"]["checked_at"] == "2027-04-01T00:00:00+00:00"


def test_yva_index_fallback_oo_direct():
    """index=all kaatuu (O–Ö 406 proxyn kautta) -> A–N proxy + O–Ö suora.
    Reitti kirjataan lokiin; molempien osioiden hankkeet mukana."""
    from yva import YvaError, index
    an = [{"slug": f"a{i}", "name": f"A{i}"} for i in range(80)]
    html = "".join(f'<a href="/fi/osallistu-ja-vaikuta/ymparistovaikutusten-arviointi/o{i}" '
                   f'title="O&amp;{i}">ymparisto.fi/o{i}YVA</a>' for i in range(30))
    html += '<a href="/fi/osallistu-ja-vaikuta/ymparistovaikutusten-arviointi/o0" title="O&amp;0">x</a>'
    def get(params):
        if params == {"index": "all"}:
            raise YvaError("yva-proxy HTTP 502")
        assert params == {"index": "A-N"}, params
        return {"data": an}
    projects, route = index(get, lambda path: html)
    assert len(projects) == 110 and route["hakemisto_reitti"] == "proxy:A-N + suora:O-Ö", route
    assert route["n_O-Ö"] == 30 and projects[80]["name"] == "O&0", projects[80]


def test_yva_index_fallback_short_list_is_error():
    from yva import YvaError, index
    def get(params):
        if params == {"index": "all"}:
            raise YvaError("x")
        return {"data": [{"slug": "a", "name": "A"}]}
    try:
        index(get, lambda path: "<html>ei linkkejä</html>")
    except YvaError as e:
        assert "liian lyhyt" in str(e)
    else:
        raise AssertionError("lyhyt hakemisto ei saa kelvata")


def test_yva_parser_change_refetches_closed_once():
    """Ennen PARSER_SINCE:ä tarkistettu päättynyt hanke haetaan kerran
    uudelleen; sen jälkeen tarkistettu ei."""
    from datetime import datetime, timezone
    from yva import needs_fetch
    now = datetime(2026, 11, 1, 6, tzinfo=timezone.utc)
    closed = "Päättynyt / perusteltu päätelmä annettu"
    assert needs_fetch("a", {"a": {"tila": closed, "checked_at": "2026-10-01T12:35:24+00:00"}}, now)
    assert not needs_fetch("a", {"a": {"tila": closed, "checked_at": "2026-11-01T06:20:00+00:00"}}, now)


def test_yva_new_phases_and_known_non_phase():
    from yva import project_events
    page = {**YVA_PAGE, "aikataulu": [
        {"text": "Puutteellisen YVA-selostuksen täydennyspyyntö 5.6.2025", "vaihe": "taydennyspyynto",
         "alku": "2025-06-05", "loppu": None},
        {"text": "Yhteysviranomaisen lausunto 20.10.2016", "vaihe": "selostus_lausunto",
         "alku": "2016-10-20", "loppu": None, "vaihe_paatelty": "konteksti: edeltävä selostus_nahtavilla"},
        {"text": "Yleisötilaisuus järjestetään 6.5.2025", "vaihe": "yleisotilaisuus",
         "alku": "2025-05-06", "loppu": None}]}
    st = {}
    evs = project_events(page, "s", "n", st)
    assert [e.parameters["vaihe"] for e in evs] == ["taydennyspyynto", "selostus_lausunto"]
    assert st.get("tunnettuja_ohitettu") == 1 and "tunnistamattomat" not in st


def test_yva_future_phase_is_not_an_event():
    from yva import project_events
    page = {**YVA_PAGE, "fetched": "2026-09-29T17:00:00Z", "aikataulu": [
        {"text": "Arviointiohjelma nähtävillä 30.9.-30.10.2026", "vaihe": "ohjelma_nahtavilla",
         "alku": "2026-09-30", "loppu": "2026-10-30"}]}
    st = {}
    assert project_events(page, "s", "n", st) == [] and st["tulevia"] == 1
    # Tunnistamaton rivi kirjataan, ei pudoteta hiljaa
    st2 = {}
    project_events(YVA_PAGE, "s", "n", st2)
    assert st2["tunnistamattomat"] == ["Tiedotustilaisuus 2.9.2025"]


def test_promote_refresh_includes_open_unpromoted_traces():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        pr, old = _promote_env(Path(tmp))
        try:
            (pr.TRACES / "TEM04300-2026-trace-2026-09-28.json").write_text(json.dumps(
                {"_locked_at": "2026-09-28", "subject": {"tunnus": "TEM043:00/2026"}, "_state": {"tila": "KAYNNISSA"}}))
            (pr.TRACES / "TEM06100-2023-trace-2026-09-29.json").write_text(json.dumps(
                {"_locked_at": "2026-09-29", "subject": {"tunnus": "TEM061:00/2023"}, "_state": {"tila": "PAATTYNYT"}}))
            (pr.TRACES / "kronikka.json").write_text(json.dumps({"subject": {"tunnus": "KRONIKKA-2000-2026"}}))
            called = []
            def snap(t, *a, **k):
                called.append(t); return Path(f"{t}.json"), {}
            pr.refresh(today="2026-11-01", snapshot=snap)
            assert called == ["TEM043:00/2026"], called
            pr.SEURANTA.mkdir()
            (pr.SEURANTA / "a.json").write_text(json.dumps({"tunnus": "TEM061:00/2023"}))
            called.clear(); pr.refresh(today="2026-11-01", snapshot=snap)
            assert called == ["TEM043:00/2026", "TEM061:00/2023"], "nostettu päivittyy vaikka päättynyt"
        finally:
            pr.SEURANTA, pr.TRACES, pr.SNAPSHOTS = old


# ── Vahti ────────────────────────────────────────────────────────────
def _vahti_post(hits: dict, docs: dict, fail: set = frozenset()):
    def post(url, body):
        if "teksti" in body:
            t = body["teksti"]
            if t in fail:
                return {"error": "upstream 502"}
            rows = [{"kohde": {"tunnus": x, "nimi": {"fi": "n " + x}, "tila": "KAYNNISSA"}} for x in hits.get(t, [])]
            return {"totalHits": len(rows), "data": {"result": rows}}
        t = body["tunnus"][0]
        assert isinstance(body["tunnus"], list), "tunnus on lista — merkkijono palauttaa 400"
        if t not in docs:
            return {"totalHits": 0, "data": {"result": []}}
        return {"totalHits": 1, "data": {"result": [{"kohde": {"tunnus": t, "tila": "KAYNNISSA"},
                "asiakirjat": [{"uuid": u, "tyyppi": "KIRJE", "luotu": "2026-11-02T10:00:00", "nimi": {"fi": u}} for u in docs[t]]}]}}
    return post

_VW = [{"id": "w1", "kuvaus": "k", "hakusanat": ["raideleveys"], "hankkeet": ["LVM029:00/2023"]}]


def test_vahti_first_run_is_baseline_not_news():
    import tempfile, vahti
    with tempfile.TemporaryDirectory() as tmp:
        reg = Path(tmp) / "r.json"
        b, log, new = vahti.capture(post=_vahti_post({"raideleveys": ["A:1"]}, {"LVM029:00/2023": ["d1"]}),
                                    registry=reg, watches=_VW)
        w = b["watches"][0]
        assert w["ensimmainen_ajo"] is True
        assert w["haut"][0]["uudet"] is None and w["hankkeet"][0]["uudet_asiakirjat"] is None, \
            "lähtötilassa ei ole vertailukohtaa: null, ei tyhjä lista"
        assert log["uusia"] == 0 and not reg.exists(), "capture ei kirjoita rekisteriä"
        s = vahti.summarize(b)["watches"][0]
        assert s["lahtotila"] and s["uudet_hankkeet"] == [] and s["uudet_asiakirjat"] == []


def test_vahti_reports_new_hanke_and_new_document():
    import tempfile, vahti
    with tempfile.TemporaryDirectory() as tmp:
        reg = Path(tmp) / "r.json"
        _, _, r1 = vahti.capture(post=_vahti_post({"raideleveys": ["A:1"]}, {"LVM029:00/2023": ["d1"]}),
                                 registry=reg, watches=_VW)
        vahti.write_registry(r1, reg)
        b, log, r2 = vahti.capture(post=_vahti_post({"raideleveys": ["A:1", "B:2"]}, {"LVM029:00/2023": ["d1", "d2"]}),
                                   registry=reg, watches=_VW)
        w = b["watches"][0]
        assert [h["tunnus"] for h in w["haut"][0]["uudet"]] == ["B:2"]
        assert [d["uuid"] for d in w["hankkeet"][0]["uudet_asiakirjat"]] == ["d2"]
        assert log["uusia"] == 2
        s = vahti.summarize(b)["watches"][0]
        assert not s["lahtotila"] and s["uudet_asiakirjat"][0]["hanke"] == "LVM029:00/2023"
        vahti.write_registry(r2, reg)
        b3, log3, _ = vahti.capture(post=_vahti_post({"raideleveys": ["A:1", "B:2"]}, {"LVM029:00/2023": ["d1", "d2"]}),
                                    registry=reg, watches=_VW)
        assert b3["watches"][0]["haut"][0]["uudet"] == [] and log3["uusia"] == 0, "sama tila = ei uusia"


def test_vahti_failed_search_keeps_registry_state():
    """Epäonnistunut haku ei saa tyhjentää rekisteriä: muuten vanhat osumat
    näyttäisivät seuraavassa ajossa uusilta."""
    import tempfile, vahti
    with tempfile.TemporaryDirectory() as tmp:
        reg = Path(tmp) / "r.json"
        _, _, r1 = vahti.capture(post=_vahti_post({"raideleveys": ["A:1"]}, {"LVM029:00/2023": ["d1"]}),
                                 registry=reg, watches=_VW)
        vahti.write_registry(r1, reg)
        b, log, r2 = vahti.capture(post=_vahti_post({}, {}, fail={"raideleveys"}), registry=reg, watches=_VW)
        assert "error" in b["watches"][0]["haut"][0] and "error" in log
        assert "error" in b["watches"][0]["hankkeet"][0], "kadonnut hanke on virhe, ei tyhjä tulos"
        assert r2["w1"]["hakusanat"]["raideleveys"] == ["A:1"] and r2["w1"]["hankkeet"]["LVM029:00/2023"] == ["d1"]
        assert vahti.summarize(b)["watches"][0]["virheet"] == ["raideleveys", "LVM029:00/2023"]


def test_vahti_new_term_on_existing_watch_is_baseline():
    import tempfile, vahti
    with tempfile.TemporaryDirectory() as tmp:
        reg = Path(tmp) / "r.json"
        _, _, r1 = vahti.capture(post=_vahti_post({"raideleveys": ["A:1"]}, {"LVM029:00/2023": []}),
                                 registry=reg, watches=_VW)
        vahti.write_registry(r1, reg)
        w2 = [{**_VW[0], "hakusanat": ["raideleveys", "uusi sana"]}]
        b, _, _ = vahti.capture(post=_vahti_post({"raideleveys": ["A:1"], "uusi sana": ["C:3"]}, {"LVM029:00/2023": []}),
                                registry=reg, watches=w2)
        haut = {h["teksti"]: h for h in b["watches"][0]["haut"]}
        assert haut["raideleveys"]["uudet"] == [] and haut["uusi sana"]["uudet"] is None


def test_vahti_summary_absent_for_old_snapshots():
    from summary import summarize_snapshot
    s = summarize_snapshot({"month": "2026-09", "events": [], "queries": []})
    assert s["vahti"] is None, "ennen vahtia kaapattu kuukausi: None, ei tyhjä lohko"


def test_fetch_each_resumes_after_limit():
    from snapshot import fetch_each
    st = {"n": 0, "open": True}
    def get(x):
        st["n"] += 1
        if st["open"] and st["n"] > 4:
            raise RuntimeError("HTTP 502: Bad Gateway")
        return x
    waits = []
    def sleep(s):
        waits.append(s); st["open"] = False
    items = [f"HE {i}/2026" for i in range(1, 11)]
    r = fetch_each(items, get, [900, 2700], sleep)
    assert list(r) == items and all(e is None for _, e in r.values())
    assert waits == [900] and st["n"] == 4 + 3 + 6, "rajaa vasten ei haeta"


def test_fetch_each_records_everything_not_fetched():
    from snapshot import fetch_each
    calls = []
    def get(x):
        calls.append(x); raise RuntimeError(f"äänestykset {x}: HTTP 429")
    r = fetch_each(["HE 1/2026", "HE 2/2026", "HE 3/2026"], get, [1], lambda s: None)
    assert all(e for _, e in r.values()) and len(r) == 3
    assert len(calls) == 2, "429: yksi kutsu, yksi odotus, yksi kutsu"


def test_transient_ignores_he_number_and_not_found():
    from snapshot import is_transient
    assert not is_transient(RuntimeError("Valtiopäiväasia not found: HE 429/2026"))
    assert not is_transient(RuntimeError("HTTP 502: Valtiopäiväasia not found: HE 210/2017"))
    assert not is_transient(RuntimeError("äänestykset HE 502/2026: outo"))
    assert is_transient(RuntimeError("HTTP 502: Bad Gateway"))


def test_votes_he_404_is_not_http_404():
    from decision_chain import ChainError, fetch_votes
    get = lambda url: (502, json.dumps({"error": "Äänestykset HE 404/2026 vp: 500."}).encode())
    _raises_any(lambda: fetch_votes("HE 404/2026", get=get), ChainError)


def test_summary_separates_failed_fetch_from_undetermined():
    from summary import summarize_snapshot
    from decision_chain import chains
    evs = [{"event_id": f"HI:{n}", "source": "Hankeikkuna",
            "parameters": {"tunnus": f"T{n}", "heNumerot": [f"HE {n}/2026"]}} for n in (1, 2)]
    s = summarize_snapshot({"month": "2026-12", "events": evs, "chains": chains(evs),
        "queries": [{"source": "Eduskunta", "tunnus": "HE 1/2026", "error": "HTTP Error 502: Bad Gateway"}]})
    assert {r["he"]: r["outcome"] for r in s["chains"]} == {
        "HE 1/2026": "haku epäonnistui", "HE 2/2026": "määrittämätön"}


def _fx_taydennys():
    """Kaappaus, jonka Finlex epäonnistui, ja täydennys: HE 1 jo ketjussa, HE 2 vain täydennyksessä."""
    fx = lambda n, he: {"event_id": f"FX:2026/{n}", "source": "Finlex", "retrieved_at": "2027-01-01T16:20:00+00:00",
                        "parameters": {"saados": f"{n}/2026", "nimeke": f"Laki {n}", "heNumerot": [he]}}
    w = ["2026-12-01", "2027-01-01"]
    snap = {"month": "2027-01", "queries": [{"source": "Finlex", "window": w, "error": "max_calls"}],
            "events": [{"event_id": "EDK:1", "source": "Eduskunta", "occurred_at": "2026-12-01T00:00:00+02:00",
                        "parameters": {"eduskuntatunnus": "HE 1/2026", "vaihe": "Eduskunnan vastaus ja kirjelmä"}}]}
    return snap, {"query": {"window": w}, "events": [fx(1, "HE 1/2026"), fx(2, "HE 2/2026")]}


def test_finlex_taydennys_vain_ketjuihin():
    from summary import summarize_snapshot
    snap, t = _fx_taydennys()
    s = summarize_snapshot(snap, taydennys={"file": "x", "sha256": "y", **t})
    rows = {r["he"]: r for r in s["chains"]}
    assert {h: r["outcome"] for h, r in rows.items()} == {"HE 1/2026": "säädös vahvistettu", "HE 2/2026": "säädös vahvistettu"}
    assert all(r["saadokset_jalkikateen"] for r in rows.values())
    assert rows["HE 2/2026"]["nimeke"] == "Laki 2"
    assert s["totals"]["events"] == 1 and "Finlex" not in s["totals"]["by_source"] and len(s["errors"]) == 1
    assert (s["finlex_taydennys"]["n"], s["finlex_taydennys"]["ketjuja_vain_taydennyksessa"]) == (2, 1)
    s0 = summarize_snapshot(snap)
    assert s0["finlex_taydennys"] is None and "saadokset_jalkikateen" not in s0["chains"][0]


def test_finlex_taydennys_ei_korvaa_onnistunutta_hakua():
    import tempfile
    from summary import load_finlex_taydennys
    snap, t = _fx_taydennys()
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "2026-12.json").write_text(json.dumps(t), encoding="utf-8")
        assert load_finlex_taydennys(snap, Path(d))["events"] == t["events"]
        ok = {"queries": [{k: v for k, v in snap["queries"][0].items() if k != "error"}]}
        assert load_finlex_taydennys(ok, Path(d)) is None
        t["query"]["window"] = ["2026-11-01", "2026-12-01"]
        (Path(d) / "2026-12.json").write_text(json.dumps(t), encoding="utf-8")
        _raises_any(lambda: load_finlex_taydennys(snap, Path(d)), ValueError)
def test_summary_separates_entries_from_distinct_stages():
    from summary import summarize_snapshot
    evs = [{"event_id": f"EDK:{i}", "source": "Eduskunta", "occurred_at": "2026-11-10T00:00:00+02:00",
            "parameters": {"eduskuntatunnus": "HE 1/2026", "vaihe": v}}
           for i, v in enumerate(("Lähetekeskustelu", "Lähetekeskustelu", "Ensimmäinen käsittely", None))]
    r = summarize_snapshot({"month": "2026-12", "events": evs})["chains"][0]
    assert (r["eduskunta_vaiheet"], r["eduskunta_eri_vaiheita"]) == (4, 2)


def _ajoitus():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import vaikuttamisen_ajoitus
    return vaikuttamisen_ajoitus


def _ajoitus_snap(hes, merkinnat):
    """hes: {he: (esitys, päätös|None) | None}; merkinnat: [(he | None, julki)]"""
    evs = []
    for he, k in hes.items():
        evs.append({"event_id": "HI:" + he, "source": "Hankeikkuna",
                    "parameters": {"tunnus": "T-" + he, "heNumerot": [he]}})
        for vaihe, d in zip(("Eduskuntakäsittelyn vireilletulo", "Eduskunnan vastaus ja kirjelmä"), k or ()):
            if d:
                evs.append({"event_id": f"EDK:{he}:{vaihe}", "source": "Eduskunta", "occurred_at": d + "T00:00:00+02:00",
                            "parameters": {"eduskuntatunnus": he, "vaihe": vaihe}})
    for i, (he, julki) in enumerate(merkinnat):
        evs.append({"event_id": f"AV:{i}", "source": "Avoimuusrekisteri", "known_at": julki + "T00:00:00+03:00",
                    "parameters": {"tunnus": f"T-{he}", "ilmoittaja": f"I{i}", "diaarinumero": f"D{i}",
                                   "kausi": {"alku": "2026-01-01", "loppu": "2026-06-30"}}})
    return {"events": evs}


def test_ajoitus_luokat_ja_paivarajat():
    f = _ajoitus().luokka
    assert f("2026-08-31", "2026-02-01", "2026-08-31", "2026-01-01") == "paatoksen_jalkeen"
    assert f("2026-08-31", "2026-02-01", "2026-09-01", "2026-01-01") == "kasittelyn_aikana"
    assert f("2026-08-31", "2026-08-31", None, "2026-01-01") == "kasittelyn_aikana"
    assert f("2026-08-31", "2026-09-01", None, "2026-01-01") == "ennen_esitysta"
    assert f("2026-08-31", "2025-02-01", "2025-12-31", "2026-01-01") == "paatos_ennen_jaksoa"


def test_ajoitus_puuttuva_kasittely_ei_ole_ennen_esitysta():
    m = _ajoitus()
    s = _ajoitus_snap({"HE 1/2026": ("2026-02-01", "2026-06-11"), "HE 2/2026": None,
                       "HE 3/2025": ("2025-02-01", "2025-11-01")},
                      [("HE 1/2026", "2026-08-31"), ("HE 2/2026", "2026-08-31"),
                       ("HE 3/2025", "2026-08-31"), ("X", "2026-08-31")])
    r = m.laske(s)
    assert r["pois"] == {"kasittely_puuttuu": 1, "ei_esitysnumeroa": 1}
    assert (r["nimittaja"], r["paatos_ennen_jaksoa"], r["raja_pros"]) == (1, 1, [50.0, 100.0])
    assert r["viive_paatoksesta_vrk"]["mediaani"] == 81


def test_ajoitus_taydennys_vain_puuttuviin():
    m = _ajoitus()
    s = _ajoitus_snap({"HE 1/2026": ("2026-02-01", "2026-06-11"), "HE 2/2026": None},
                      [("HE 1/2026", "2026-08-31"), ("HE 2/2026", "2026-08-31")])
    t = _ajoitus_snap({"HE 1/2026": ("2026-10-01", None), "HE 2/2026": ("2026-03-01", None)}, [])
    r = m.laske(s, [t])
    assert r["taydennetty"] == 1 and r["pois"] == {}
    assert [r["luokat"][k]["n"] for k in m.NIMITTAJA] == [0, 1, 1]


def test_ajoitus_tallennettu_tulos_toistuu():
    m = _ajoitus()
    root = Path(__file__).resolve().parent.parent
    d = json.loads((root / "data/vaikuttamisen-ajoitus/2026-1.json").read_text(encoding="utf-8"))
    lue = lambda p: json.loads((root / p).read_text(encoding="utf-8"))
    got = m.laske(lue(d["lahteet"]["merkinnat"]["tiedosto"]),
                  [lue(x["tiedosto"]) for x in d["lahteet"]["taydennykset"]])
    assert json.loads(json.dumps(got)) == d["taydennetty"]


def test_talvimeri_pyytaa_ja_purkaa_gzipin():
    """Palvelin, joka vastaa 406 ilman gzip-lupaa, kuten Digitraffic."""
    import gzip
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import talvimeri

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if "gzip" not in self.headers.get("Accept-Encoding", ""):
                self.send_response(406)
                self.end_headers()
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"[1]" if self.path == "/pakkaamaton" else gzip.compress(b"[1]"))

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{srv.server_port}"
        assert talvimeri.hae(base, "pakattu", tries=1) == b"[1]"
        assert talvimeri.hae(base, "pakkaamaton", tries=1) == b"[1]"
    finally:
        srv.shutdown()


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    ok = 0
    for f in fns:
        try:
            f()
            ok += 1
            print(f"  PASS  {f.__name__}")
        except Exception as exc:
            print(f"  FAIL  {f.__name__}: {exc}")
    print(f"\n{ok}/{len(fns)} testiä läpi")
    sys.exit(0 if ok == len(fns) else 1)
