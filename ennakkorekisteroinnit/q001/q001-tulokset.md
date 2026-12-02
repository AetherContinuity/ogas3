# Q-001 — tulokset

## Mittaus 2.12.2026

**Commit:** `17237742f4151ec8a9eea4169b5865863d324b51` (main, PR #118:n yhdistäminen).
Lukitut `q001.md` ja `q001.py` muuttumattomat lukituscommitista `82b3bde` (`git diff 82b3bde HEAD` tyhjä).
**Kaappaus:** `snapshots/2026-12.json`, ajo 46800693299 (git_sha `7d5871f`), commit `63e70e7`.

**Tracet:**

| Tiedosto | `_locked_at` | `_revision` | LAUSUNTO-solmuja | sha256 |
|---|---|---|---|---|
| `traces/TEM04000-2026-trace-2026-12-02.json` | 2026-12-02 | 1 | 54 | `253fd905…34176631` |
| `traces/TEM04300-2026-trace-2026-12-02.json` | 2026-12-02 | 1 | 202 | `2c6c951d…63314ce85` |

Molemmat ≥ 2026-11-08. Lausuntomäärät samat kuin 1.11.2026 tracessa (54 ja 202): kierrokset ovat vakiintuneet.

### Yhteenveto

| | Ennuste | Mitattu | Tulos |
|---|---|---|---|
| **H1** (ensisijainen) | DT-toimijoita TEM043:ssa ≥ 3 | 5 | **TUETTU** |
| **H1b** (toissijainen) | DT ∪ PTX TEM043:ssa ≥ 5 | 8 (5 DT + 3 PTX) | **TUETTU** |
| **H2** | TEM040 ∩ TEM043, ei-viranomaiset ≤ 3 | 20 (min = max, ei tuntemattomia rooleja) | **KUMOTTU** |

Herkkyys (poikkeama 2 A, `canonical()`-yhdistys): H1 5 → TUETTU, H1b 8 → TUETTU. Ei eroa ensisijaiseen.
Laatijattomat (poikkeama 2 B): TEM043 0/202; TEM040 1/54 ("RVL vastaus, …" — Rajavartiolaitos, viranomainen, ei vaikuta H2:n ei-viranomaislukuun).

### Huomiot

- **H2 kumoutuu selvästi.** Yhteisiä ei-viranomaisia 20, kynnys 3. Kunnan (Kristiinankaupunki, rooli `kunta`) poisto ei muuttaisi tulosta. Rekisterilaki ja liittymälaki eivät keränneet eri lausujia; etujärjestöt (15) lausuivat molempiin.
- **DT-luettelon ulkopuolisia datakeskusyrityksiä** lausui TEM043:een (mm. atNorth Oy, Equinix (HE-A) Oy, Nscale DC Holdings Finland Oy, Compute Nordic Finland Oy, FCDC Corp Oy). Lukitun määritelmän mukaan niitä ei lasketa; ne raportoidaan `muut_yritykset`-listassa. H1 on TUETTU ilman niitä.
- **Mittauskoodissa ei havaittu vikaa**, joka vaikuttaisi H1/H1b/H2:een. `q001_korjaus_1.py`:tä ei tehty.
- **YVA puuttuu myös joulukuun snapshotista** (`yva-proxy HTTP 502`, kuten marraskuussa). Poikkeama 2 C oletti joulukuun ajon palauttavan YVA-tapahtumat. Ei koske H1–H2:ta, mutta H4 (snapshotit 11/2026–4/2027) on nyt ilman YVA-dataa kahdelta kuukaudelta. Ajo 46800693299 merkittiin punaiseksi (failure), kuten poikkeama 2 edellyttää. Lisäksi Eduskunta-lähteessä 77 × HTTP 502 ja äänestyksissä 429.

### `q001.py H1`

```json
{
 "hypoteesi": "H1",
 "trace_locked_at": "2026-12-02",
 "lausunnonantajia": 202,
 "dt": [
  "Polarnode Oy",
  "Verne",
  "Verda Cloud Oy",
  "Google Finland Oy",
  "Finnish Data Center Association"
 ],
 "n_dt": 5,
 "ennuste": ">= 3",
 "tulos": "TUETTU",
 "muut_yritykset": [
  "Neurotics Oy",
  "Arctic Sisu Kotka Oy",
  "Raecom Oy",
  "Kontionloikka Oy",
  "Voltcore Oy",
  "Valio Oy",
  "Compute Nordic Finland Oy",
  "ecogrid.energy Oy ltd",
  "Eolus Finland Oy",
  "Suur-Savon Sähkö Oy",
  "Solarigo Systems Oy",
  "Vatajankoski Oy",
  "atNorth Oy",
  "OX2 Finland Oy",
  "Elenia Oy",
  "Cursor Oy, Kotkan-Haminan seudun kehittämisyhtiö",
  "SSAB AB",
  "Kemijoki Oy",
  "Taaleri Energia Oy",
  "YIT Oyj",
  "Regant Oy",
  "Inergia Oy",
  "Nscale DC Holdings Finland Oy",
  "Cactos Oy",
  "Savon Voima Verkko Oy",
  "Leppäkosken Sähkö Oy",
  "Vantaan Energia Sähköverkot Oy",
  "Järvi-Suomen Energia Oy",
  "Blastr Green Steel Oy",
  "Plugit Finland Oy",
  "Outokumpu Oyj",
  "Green Fennica Oy",
  "Caruna Networks Oy",
  "Sitowise Oy",
  "Redeve Oy",
  "Tampereen Energia Sähköverkko Oy",
  "Business Finland Oy",
  "VSB Uusiutuva Energia Suomi Oy",
  "Kymenlaakson Sähköverkko Oy",
  "Nordic Ren-Gas Oy",
  "Helen Sähköverkko Oy",
  "Pohjolan Voima Oyj",
  "Gigawatti Oy",
  "Suomen Hyötytuuli Oy",
  "Fingrid Oyj",
  "Voltalis Finland Oy",
  "Elisa Oyj",
  "Green North Energy Oy",
  "ELTEL Networks Oy",
  "Skarta Energy Oy",
  "Ilmatar Energy Oy",
  "Despro Engineering Oy",
  "Lappeenrannan Energiaverkot Oy",
  "Energiequelle Oy",
  "Valorem Energies Finland Oy",
  "Granlund Oy",
  "Terrafame Oy",
  "Neoen Renewables Finland Oy",
  "Huawei Technologies Oy (Finland) Co. Ltd",
  "FCDC Corp Oy",
  "Lappeenrannan Energia Oy",
  "EPV Energia Oy",
  "Will & Must Oy",
  "FlexiPower Oy",
  "Faast Point Oy",
  "Finnosun Oy",
  "Arctial Group Oy",
  "Caverion Suomi Oy",
  "Oy Filmkompaniet Alpha Ab",
  "Equinix (HE-A) Oy",
  "Liikennevirta Oy",
  "Wega Group Oy",
  "Fortum Oyj",
  "A-Insinöörit Suunnittelu Oy",
  "Myrsky energia oy",
  "Tuulialfa Oy",
  "Vaasan Sähköverkko Oy",
  "Helen Oy",
  "Gasgrid Finland Oy",
  "Kajave Oy",
  "NWB Finland Oy",
  "Vaasan Sähkö Oy",
  "P2X Solutions Oy",
  "Neste Oyj",
  "Enico Oy",
  "Usva Energia Oy",
  "Oy Ahola Group Ab",
  "Nordi Oy",
  "3Flash Finland Oy",
  "Vattenfall Oy",
  "OnZero Finland Oy",
  "Ingrid Capacity Finland 1 Oy"
 ]
}
```

### `q001.py H1b`

```json
{
 "hypoteesi": "H1b",
 "trace_locked_at": "2026-12-02",
 "lausunnonantajia": 202,
 "suurkuorma": [
  "Polarnode Oy",
  "Arctic Sisu Kotka Oy",
  "Nordic Ren-Gas Oy",
  "Verne",
  "Wega Group Oy",
  "Verda Cloud Oy",
  "Google Finland Oy",
  "Finnish Data Center Association"
 ],
 "dt": [
  "Polarnode Oy",
  "Verne",
  "Verda Cloud Oy",
  "Google Finland Oy",
  "Finnish Data Center Association"
 ],
 "ptx": [
  "Arctic Sisu Kotka Oy",
  "Nordic Ren-Gas Oy",
  "Wega Group Oy"
 ],
 "n": 8,
 "ennuste": ">= 5",
 "tulos": "TUETTU"
}
```

### `q001.py H2`

```json
{
 "hypoteesi": "H2",
 "yhteiset": [
  "Bioenergia ry",
  "Energiakaupungit ry",
  "Energiateollisuus ry",
  "Energiavirasto",
  "FiCom ry",
  "Fingrid Oyj",
  "Finnwatch ry",
  "Huoltovarmuuskeskus",
  "Keskuskauppakamari ry",
  "Kiinteistönomistajat ja rakennuttajat Rakli ry",
  "Kristinestads stad / Kristiinankaupunki",
  "Kuluttajaliitto ry",
  "Maa- ja metsätalousministeriö",
  "Maa- ja metsätaloustuottajain Keskusliitto MTK ry",
  "Metsähallitus",
  "Oikeusministeriö",
  "Paikallisvoima ry",
  "Palvelualojen työnantajat PALTA ry",
  "Suomen Kuntaliitto ry",
  "Suomen Omakotiliitto ry",
  "Suomen Sähkönkäyttäjät ry",
  "Suomen luonnonsuojeluliitto Etelä-Karjala ry",
  "Valtiovarainministeriö",
  "Verda Cloud Oy",
  "YIT Oyj",
  "atNorth Oy"
 ],
 "roolit": {
  "Bioenergia ry": "etujarjesto",
  "Energiakaupungit ry": "etujarjesto",
  "Energiateollisuus ry": "etujarjesto",
  "Energiavirasto": "viranomainen",
  "FiCom ry": "etujarjesto",
  "Fingrid Oyj": "toimija",
  "Finnwatch ry": "etujarjesto",
  "Huoltovarmuuskeskus": "viranomainen",
  "Keskuskauppakamari ry": "etujarjesto",
  "Kiinteistönomistajat ja rakennuttajat Rakli ry": "etujarjesto",
  "Kristinestads stad / Kristiinankaupunki": "kunta",
  "Kuluttajaliitto ry": "etujarjesto",
  "Maa- ja metsätalousministeriö": "viranomainen",
  "Maa- ja metsätaloustuottajain Keskusliitto MTK ry": "etujarjesto",
  "Metsähallitus": "viranomainen",
  "Oikeusministeriö": "viranomainen",
  "Paikallisvoima ry": "etujarjesto",
  "Palvelualojen työnantajat PALTA ry": "etujarjesto",
  "Suomen Kuntaliitto ry": "etujarjesto",
  "Suomen Omakotiliitto ry": "etujarjesto",
  "Suomen Sähkönkäyttäjät ry": "etujarjesto",
  "Suomen luonnonsuojeluliitto Etelä-Karjala ry": "etujarjesto",
  "Valtiovarainministeriö": "viranomainen",
  "Verda Cloud Oy": "toimija",
  "YIT Oyj": "toimija",
  "atNorth Oy": "toimija"
 },
 "ei_viranomaisia_min": 20,
 "ei_viranomaisia_max": 20,
 "rooli_tuntematon": [],
 "ennuste": "<= 3",
 "tulos": "KUMOTTU"
}
```

### Herkkyys ja diagnostiikka (`q001_poikkeama_2.py`)

#### `H1`

```json
{
  "hypoteesi": "H1 (herkkyys: canonical)",
  "dt_nimet": [
    "Polarnode Oy",
    "Verne",
    "Verda Cloud Oy",
    "Google Finland Oy",
    "Finnish Data Center Association"
  ],
  "dt_toimijat": [
    "Finnish Data Center Association",
    "Google Finland Oy",
    "Polarnode Oy",
    "Verda Cloud Oy",
    "Verne"
  ],
  "n_dt": 5,
  "tulos": "TUETTU",
  "diag": {
    "tunnus": "TEM043:00/2026",
    "trace_locked_at": "2026-12-02",
    "lausunto_solmuja": 202,
    "laatijattomia": 0,
    "laatijattomat_esimerkit": []
  }
}
```

#### `H1b`

```json
{
  "hypoteesi": "H1b (herkkyys: canonical)",
  "nimet": [
    "Polarnode Oy",
    "Arctic Sisu Kotka Oy",
    "Nordic Ren-Gas Oy",
    "Verne",
    "Wega Group Oy",
    "Verda Cloud Oy",
    "Google Finland Oy",
    "Finnish Data Center Association"
  ],
  "toimijat": [
    "Arctic Sisu Kotka Oy",
    "Finnish Data Center Association",
    "Google Finland Oy",
    "Nordic Ren-Gas Oy",
    "Polarnode Oy",
    "Verda Cloud Oy",
    "Verne",
    "Wega Group Oy"
  ],
  "n": 8,
  "tulos": "TUETTU"
}
```

#### `diag`

```json
[
  {
    "tunnus": "TEM040:00/2026",
    "trace_locked_at": "2026-12-02",
    "lausunto_solmuja": 54,
    "laatijattomia": 1,
    "laatijattomat_esimerkit": [
      "RVL vastaus, lausuntopyyntö luonnoksesta hallituksen esitykseksi eduskunnalle laiksi datakeskusrekis"
    ]
  },
  {
    "tunnus": "TEM043:00/2026",
    "trace_locked_at": "2026-12-02",
    "lausunto_solmuja": 202,
    "laatijattomia": 0,
    "laatijattomat_esimerkit": []
  }
]
```

#### `yva` (H4:n tarkistus, poikkeama 2 C)

```json
{
  "snapshotit": {
    "2026-09": {
      "yva_tapahtumia": 0,
      "virhe": "ei YVA-kyselyä"
    },
    "2026-10": {
      "yva_tapahtumia": 743,
      "virhe": null
    },
    "2026-11": {
      "yva_tapahtumia": 0,
      "virhe": "yva-proxy HTTP 502"
    },
    "2026-12": {
      "yva_tapahtumia": 0,
      "virhe": "yva-proxy HTTP 502"
    }
  },
  "D_nahtavilla_10_11_2026": {
    "tervamaen-datakeskus-iisalmi": {
      "hanke": "Tervamäen datakeskus, Iisalmi",
      "known_at": "2026-10-01",
      "ensin_snapshotissa": "2026-10"
    },
    "vaalan-datakeskus-vaala": {
      "hanke": "Vaalan datakeskus, Vaala",
      "known_at": "2026-10-01",
      "ensin_snapshotissa": "2026-10"
    }
  }
}
```
