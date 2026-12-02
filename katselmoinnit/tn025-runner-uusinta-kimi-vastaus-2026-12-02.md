# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/tn025-runner-uusinta-kimi-pyynto.txt",
 "pyynto_sha256": "7ba53773702de7d5cab26ddc00f931346739f1e568ba682ebe61560bbb7284c1",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-02T21:09:11+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 20989,
  "completion_tokens": 20746,
  "total_tokens": 41735,
  "completion_tokens_details": {
   "reasoning_tokens": 17790
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 20989
  }
 },
 "hinta_usd": 0.2494
}
```

Arvio perustuu annettuun `bc65c9a`-aineistoon. Liitetty Actions-ajo on 61/61 OK, mutta se ei itsessään osoita testien riittävyyttä.

## 1. Löydösten 1–7 uusintatarkastus

| Nro | Tila | Perustelu ja testin kyky paljastaa virhe |
|---|---|---|
| 1 | **KORJATTU** | Hinnan vertailu tehdään nyt vain käytössä olevalle hintasidonnaiselle lähteelle (`runner/hour.py:85–87`). Myös hintavaatimus rajautuu käytössä oleviin lähteisiin (`runner/hour.py:68–75`). Testi `runner/test_runner.py:149–166` käyttää pois kytkettyä lähdettä ja hintaa `None`. Alkuperäisellä rivillä 86 vertailu `None <= 20.0` aiheuttaisi `TypeError`:n, joten testi ei menisi läpi rikkinäisellä toteutuksella. |
| 2 | **KORJATTU** | R-03 käyttää nyt `run_series`iä (`runner/test_runner.py:107–121`) ja assertoi jokaisen tunnin VE2-sähkön, varaston lopputilan ja kulutuksen (`:122–134`) sekä ensimmäisen tyhjenemisen aikaleiman ja sarjan loppuvaraston (`:135–137`). Nämä kulkevat varastonsiirron ja tyhjenemiskäsittelyn kautta (`runner/hour.py:232–237`). Varastonsiirron laiminlyönti muuttaisi t2:n ja t3:n tuloksia, eikä testi menisi läpi. Offsetia ei assertoida erikseen, mutta aikaleima lasketaan samasta offsetista, joten sen virhe paljastuu aikaleimavertailussa. Pelkkä diagnostics-merkkijonon muotoilu jää testaamatta. |
| 3 | **OSITTAIN** | Uusi nollasta poikkeava polttoainetapaus on hyvä: `runner/test_runner.py:168–188` assertoi VE2-tehon, 122,5 MWh:n kulutuksen ja loppuvaraston. Jos `run_hour` jättäisi keston välittämättä varastolle, kulutus olisi 490 MWh eikä testi menisi läpi. Korjausohjeessa vaadittiin kuitenkin **lisätapausta**, mutta vanha R-05 korvattiin. CONTRACT §5:n mukaista R-01:n lämpö- ja sähködispatchia kestolla 0,25 h ei enää testata; uudessa tapauksessa lähteitä ei ole ja lämmönkysyntä on nolla (`:169–182`). |
| 4 | **KORJATTU** | R-06 kutsuu nyt nimenomaan `s1_v02_scenario("S1a")` (`runner/test_runner.py:201–215`, erityisesti `:204`). Myös R-07 käyttää S1a:ta (`:217–223`). Siten alkuperäinen aukko, jossa sopimuksen vaatimaa skenaariopolkua ei kutsuttu lainkaan, on suljettu. R-06 on edelleen pelkkä tasetestit: sellaiset skenaarion sisällön virheet, jotka säilyttävät jäännökset nollina, eivät välttämättä paljastu siitä. |
| 5 | **OSITTAIN** | Uusi testi assertoi suoraan sekä `linked_linked_load`- että `linked_sahko`-erän ja niiden summan (`runner/test_runner.py:225–248`). Erän puuttuminen tai väärä avain aiheuttaisi virheen, eikä testi menisi läpi. Korjausohjeessa vaaditut R-01:n omat eräassertit on kuitenkin jätetty lisäämättä: R-01 on edelleen muodossa `runner/test_runner.py:82–95`, eikä siinä assertoida `dc_hp_sahko = 10` tai `sahkokattila_sahko = 60`. R-01:ssä kahden erän keskinäinen virhe, joka säilyttää summan 620 MW, voisi edelleen mennä läpi. |
| 6 | **KORJATTU** | R-06 ja R-07 kutsuvat `run_series`iä ilman injektiota (`runner/test_runner.py:204,221–222`). S1a:ssa on varasto, joten oletuspolku valitsee oikean `step_storage`n (`runner/hour.py:45–50,141,151`; `runner/config.py:114–115`). Jos oletuspolku edelleen edellyttäisi injektiota, nämä testit hajoaisivat. Rajoituksena molemmat ajavat oletuspolkua vain nollakulutuksella: vuosisyötteen hinta on 0 (`runner/test_runner.py:193–197`), jolloin S1a:n VE2 ei pyydä polttoainetta 100 EUR/MWh:n kynnyksellä (`runner/config.py:101–103`). Nollasta poikkeava tuotanto-`step_storage`-integraatio jää siis testaamatta. |
| 7 | **KORJATTU** | R-04 kattaa nyt `None`:n lisäksi NaN:in, `inf`:n ja `-inf`:n (`runner/test_runner.py:139–147`). Toteutus tarkistaa hinnan äärellisyyden (`runner/hour.py:68–75`). Vain `None`:n tarkistanut rikkinäinen toteutus ei nostaisi vaadittua `ValueError`:a kaikissa uusissa alitapauksissa, joten testi paljastaisi sen. |

## 2. Uusien testien käsinlaskut

### R-03: `run_series`, varastonsiirto ja osittainen moottoritunti

Toimitusnopeus on nolla, joten toimituksia ei tule. Hinta 150 ≥ 100, joten VE2 pyytää jokaisena tuntina 490 MW_LHV. Yhden tunnin kestolla energiapyyntö on siis 490 MWh. Kalibroinnin sähkömäärä vastaa lisäksi 300 MWh / 3 h = 100 MW:n peruskuormaa; se ei vaikuta seuraaviin VE2/LNG-laskuihin.

| Väli | Alkuvarasto | Kulutus | Loppuvarasto | `served_fraction` | VE2-sähkö |
|---|---:|---:|---:|---:|---:|
| t1 | 600 MWh | min(490, 600) = **490 MWh** | **110 MWh** | 1 | **200 MW** |
| t2 | 110 MWh | min(490, 110) = **110 MWh** | **0 MWh** | 110/490 = **0,224489795918…** | 200 × 110/490 = **44,8979591837 MW** |
| t3 | 0 MWh | **0 MWh** | **0 MWh** | 0 | **0 MW** |

Nämä täsmäävät assertteihin `runner/test_runner.py:122–134`.

Tyhjeneminen tapahtuu t2:lla. Koska `duration_h = 1`, offset on:

\[
\frac{110\ \mathrm{MWh}}{490\ \mathrm{MW}}
= 0{,}224489795918\ldots\ \mathrm{h}
\]

eli sopimuksen pyöristetty **0,2244897959 h**. Aikaleima on:

- t2:n alku **2026-01-01 01:00 UTC**
- plus 0,224489795918… h
- eli noin **2026-01-01 01:13:28.163265 UTC**.

Tämä vastaa `expected_depletion`-laskentaa ja tarkkaa aikaleima-assertia (`runner/test_runner.py:135–136`). Sarjan loppuvarasto 0 MWh vastaa assertia `:137`.

### R-05: nollasta poikkeava polttoaine, kesto 0,25 h

- Hinta 150 ≥ 100, joten moottori käy.
- Pyyntöteho: **490 MW_LHV**.
- Pyyntöenergia: \(490 \times 0{,}25 = \mathbf{122{,}5}\) MWh.
- Alkuvarasto 25 020 MWh riittää kokonaan, joten `served_fraction = 1`.
- VE2-sähkö: \(200 \times 1 = \mathbf{200}\) MW.
- Loppuvarasto: \(25\,020 - 122{,}5 = \mathbf{24\,897{,}5}\) MWh.
- Toimituksia ei tule, koska nopeus on nolla.

Assertit VE2 = 200 MW, kulutus = 122,5 MWh, loppuvarasto = 24 897,5 MWh ja kesto = 0,25 h ovat kaikki oikein (`runner/test_runner.py:185–188`).

### `linked_load`-testi

Lähteen tarjolla oleva kapasiteetti on 5 MWth ja lämmönkysyntä 4 MWth:

- toimitettu lämpö = **4 MWth**;
- `<lähde>_sahko` = \(4 \times 0{,}5 = \mathbf{2{,}0}\) MW;
- `linked_load` = **12,5 MW**, koska lähde on tarjolla; sitä ei kerrota toimitusosuudella;
- peruskuorma = **50 MW**;
- muita kuormia tai tuotantoa ei ole.

Siten:

\[
\text{demand\_total} = 50 + 12{,}5 + 2 = \mathbf{64{,}5}\ \mathrm{MW}.
\]

Assertit 12,5 MW, 2,0 MW ja 64,5 MW ovat oikein (`runner/test_runner.py:246–248`).

## 3. Uudet löydökset

| Tunnus | Luokitus | Löydös |
|---|---|---|
| U-01 | **EI-ESTÄVÄ** | **R-05:n sopimustapaus on korvautunut toisella testillä.** CONTRACT §5 vaatii R-01:n ajan kestolla 0,25 h, mutta uusi testi käyttää pelkkää VE2-skenaariota ilman lämpölähteitä (`runner/test_runner.py:168–188`). Aiemmat 620 MW:n kysynnän ja 618,7065 MW:n tuonnin varttituntiassertit on poistettu. Uusi polttoainetapaus kannattaa säilyttää, mutta sopimuksen R-05-kattavuus tulee palauttaa. |
| U-02 | **HUOMIO** | **Uusi linked-load-testi ei testaa toimituksesta riippumattomuutta nollatoimituksella.** Testissä toimitus on 4 MWth (`runner/test_runner.py:229–243`). Virheellinen toteutus, joka kytkisi kuorman ehdolla `delivered > 0` eikä tarjollaolon perusteella, menisi testistä läpi. Tuotantokoodi itsessään käyttää oikeaa tarjollaolo-ehtoa (`runner/hour.py:170–172`), joten tämä on testauksen rajoitus, ei osoitettu tuotantovirhe. |

## 4. Kokonaisarvio

**HYVÄKSYTTÄVISSÄ KORJAUKSIN — estävät löydökset 1 ja 4 on korjattu eikä uutta estävää tuotantokoodivirhettä näy, mutta R-05:n sopimuskattavuus ja R-01:n eräkohtaiset assertit vaativat vielä täydennyksen.**
