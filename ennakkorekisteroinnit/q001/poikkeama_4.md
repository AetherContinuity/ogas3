# Q-001 — poikkeama 4: muut kuin suomenkieliset lausunnot puuttuivat traceista

**Kirjattu:** 2026-12-23, **tulosten jälkeen** (H1, H1b ja H2 mitattu 2.12.2026). Jälkikäteinen.
**Lukitut tiedostot** (`q001.md`, `q001.py`, `lahto_*.json`), tracet ja `q001-tulokset.md` ovat ennallaan.
Ensisijaiset tulokset ovat edelleen 2.12.2026 kirjatut.

## Vika

`snapshot_trace.py` luki asiakirjan nimestä vain `fi`-kentän ja ohitti muut nimettöminä duplikaatteina
ilman merkintää. Hankeikkunassa nimi voi olla vain `sv`- tai `en`-kentässä.

| Hanke | LAUSUNTO-asiakirjoja | Tracessa | Puuttui |
|---|---|---|---|
| TEM043:00/2026 | 211 | 202 | 9 |
| TEM040:00/2026 | 55 | 54 | 1 |

TEM043: Ålands landskapsregering, Blackstone and QTS, XTX Finland Oy, Microsoft, Sesterce SAS,
Centrica Energy Trading A/S, Arcem AS, Eurowind Energy Oy, Freija Group Oy. TEM040: Ålands landskapsregering.

Kaikki on kirjattu Hankeikkunaan lokakuussa 2026, joten ne olivat saatavilla 2.12.2026. Metatiedot:
`poikkeama_4_asiakirjat.json` (haettu 23.12.2026 Suomen aikaa).

`q001-tulokset.md`:n "laatijattomat 0/202 ja 1/54" (poikkeama 2 B) laskettiin tracen solmuista, joten se ei
voinut näyttää näitä. Tracen `_state` kertoi luvun 211; eroa ei huomattu mittauksessa.

## Herkkyys

`q001_poikkeama_4.py` ajaa lukitun `q001.py`:n funktiot 2.12.2026 tracella, johon puuttuneet on lisätty.

| | Kirjattu | Täydennetty | Tulos |
|---|---|---|---|
| H1 (≥ 3) | 5 | 6 (Microsoft) | TUETTU, ei muutu |
| H1b (≥ 5) | 8 | 9 | TUETTU, ei muutu |
| H2 (≤ 3) | 20 | 20–21 | KUMOTTU, ei muutu |

H2:n väli johtuu siitä, että `actors.py` ei tunne roolia nimelle "Ålands landskapsregering". Roolia ei
lisätty, jotta kirjattu laskenta pysyy samana.

DT-luettelon ulkopuolisia datakeskustoimijoita puuttuneissa olivat ainakin Blackstone and QTS, XTX ja
Sesterce. Lukitun määritelmän mukaan niitä ei lasketa.

## Korjaus instrumenttiin

- Nimi ja laatija luetaan järjestyksessä fi, sv, en (`fetchers.kielikentta`).
- Ohitetut asiakirjat syineen kirjataan traceen (`_state.asiakirjat_ohitettu`).
- Seuraavassa tracessa puuttuneet näkyvät `_diff.uudet`-listalla. Ne eivät ole uusia lausuntoja.
- `q001.py` valitsee uusimman tracen: tammikuun jälkeen ajettuna se antaa täydennetyt luvut, ei kirjattuja.

Muut tarkistetut: TEM061:00/2023 23/23 asiakirjaa tracessa. Stance-otoksen kaikilla 20 lausunnolla on nimi
ja laatija; `stance/otos.py` on lukittu eikä sitä muutettu.
