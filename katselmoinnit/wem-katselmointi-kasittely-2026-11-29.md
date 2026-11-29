# WEM-katselmoinnin käsittely 29.11.2026

**Katselmoitava:** `tools/ACI-INSTRUMENT-v2.html`, v2.16.5. Kyseessä on sivuston repo.
**Lausunto:** `wem-katselmointi-vastaus-2026-11-29.md` (Kimi K3.1 Pro, max-effort, 0,75 $). Lausuntoa ei muuteta.
**Korjaukset:** sivuston PR:t #93 (vanhenemisvaroitus) ja #94 (v2.16.6).

Katselmointi on lausunto, ei mittaus. Jokainen löydös tarkistettiin koodia vasten ennen tämän kirjauksen tekemistä.

## Katselmoijan ulkopuolelta: juurisyy

Kimi ei voinut löytää varsinaista syytä 29.11.2026:n synteettiseen dataan, koska sillä ei ollut pääsyä proxyyn. Syy selvisi testaamalla proxya työtilasta:

- Fingrid-proxy palauttaa 429:n HTTP 200:lla ja rungolla `{"error":"Fingrid returned 429"}`.
- `fetchRange` luki rungon kutsulla `(j.data||j).filter`. Kutsu kaatui TypeErroriin, jonka viestissä ei ole merkkijonoa "429", joten uudelleenyritystä ei tehty ja sivu putosi synteettiseen dataan.
- Lisäksi 168 tunnin ikkunan puoliskot haettiin rinnakkain. Testissä toinen rinnakkainen pyyntö sai 429:n.

Korjattu #94:ssä.

## Löydökset

| # | Vak. | Tila | Huomio |
|---|---|---|---|
| 1 | B | **korjattu** | Varmistettu: `buildW168` voi palauttaa synteettisen datan live-haarassa. Tila on nyt Demo-data, ja virhe näkyy. |
| 2 | B | **korjattu** | §10:n "LIVE-HAVAINTO", EPP-trendin lähde ja backtestin nykyrivi seuraavat nyt synthetic-lippua. CEB ei laske demo-datasta. |
| 3 | B | avoin | Vähimmäiskattavuusvaatimusta ei ole. Kohta 4 lieventää ongelmaa, mutta ei poista sitä. |
| 4 | B | **korjattu** | Ikkunat rajataan aikaleimoista (`lastHours`). |
| 5 | B | **korjattu** | Aukko (> 1,5 h) katkaisee stressijakson. |
| 6 | B | **korjattu** | Open-Meteo haetaan GMT:nä ja jäsennetään UTC:nä. `mergeData` pyöristää UTC:ssä. Kuukausi ja vuosi luetaan edelleen paikallisaikana (vähäinen vaikutus, avoin). |
| 7 | B | avoin | Varmistettu: osittainen asemahaku normeeraa painot uudelleen ilman merkintää. |
| 8 | B | avoin | Varmistettu: kuusi lämpötilatuntia riittää. Puuttuvan tuulen termi asetetaan nollaksi. |
| 9 | B | avoin | `eppMode` ei näy. Fallback-kaava poikkeaa tekstistä. |
| 10 | B | avoin | FS:n ja WR:n osoittaja ja nimittäjä tulevat eri havaintojoukoista. Koodin oma diagnostiikka tuntee ongelman. |
| 11 | B | avoin | Edellisen haun arvoja jää näkyviin. |
| 12 | B | avoin | Sama ongelma §12/§14/§16/§17:n virhepoluissa. |
| 13 | B | avoin | RP_margin: kattavuutta ei tarkisteta (size=400). |
| 14 | A | **korjattu** | Varmistettu: `slice(0,96)` piirsi 24 h. |
| 15 | B | **korjattu** | CEB laskee aikaikkunasta eikä demo-datasta. |
| 16 | B | avoin | DS 245:n resoluutiopäätelmä. |
| 17 | B | avoin | Nordic-WR ja viikkohinta: osittaiset ikkunat. |
| 18 | B | avoin | BCI:n otoskoko ei näy. |
| 19 | B | **korjattu** | Varmistettu sivulta: 5,6× = tuonti / netto. Nyt (tuonti + vienti) / netto. Ikkunan sisäiset suunnanvaihdot puuttuvat yhä (avoin). |
| 20 | B | avoin | Backtestin rivijärjestystä ei varmisteta. Tarkistettava JSON:sta. |
| 21 | B | avoin | CHP-arvion ja mitatun CHP:n sekoittuminen. |
| 22 | B | avoin | §03:n aurinko- ja varastokerroksia ei haeta. |
| 23 | A | **korjattu** | Varmistettu: kaukolämmön osuus oli keksitty min(chp, 300). Nyt käytetään mitattua DS 201:tä. Kulutusviivan ja kerrosten indeksikohdistus puuttuvien tuntien kohdalla on yhä auki. |
| 24 | B | avoin | Pearson NaN. |
| 25 | B | avoin | §17:n keskiarvot ja DS 424:n järjestys. |
| 26 | B | avoin | Päällekkäiset `init()`-ajot. |
| 27 | C | **korjattu** | C_exp-kaavan teksti on nyt koodin mukainen kahdessa kohdassa. |
| 28 | B | avoin | Skenaariossa `cexpOffset` lisätään katon päälle. Tämä voi olla tarkoituksellista (datakeskuskuorma C_exp:ssä); päätös tarvitaan. |
| 29 | B | **korjattu** | SP-kynnyksen teksti on nyt koodin mukainen (c − p > 5 % c). |
| 30 | B | avoin | §10:n CHP-kanavateksti vs. `calcWindowScenario`. |
| 31 | B/C | osittain | Trenditekstiin lisätty preemio ja maininta lyhyemmistä alkuikkunoista. |
| 32 | C | **korjattu** | MD_proxy-nimike on nyt "Import-gapin hajonta / keskikulutus". |
| 33 | C | **korjattu** | §07:n TRR-viittaukset muutettu BCI:ksi. |
| 34 | C | avoin | Staattinen 42,8 %. |
| 35 | C | avoin | Backtestin tulkintateksti on kiinteä. |
| 36 | C | osittain | Varmistettu `_content_hash`-kentästä: rp-margin rev 3 = 11b0dc5b68a2. Tekstit korjattu. FS-rivin "(1−DC in EPP)" on yhä auki. |
| 37 | C | avoin | Lähteettömien lukujen lista. Käydään läpi vanhenemisvaroituksen ja lähdemerkintöjen yhteydessä. |

**Yhteenveto:** 14 korjattu, 3 osittain, 20 avoinna. Vääriä löydöksiä ei havaittu. Kaikki varmistetut löydökset olivat koodissa sellaisina kuin Kimi ne kuvasi.

## Testaus

Testattu jsdom:lla kahdella tavalla:
- **Stubattu 429:** sivu menee Demo-data-tilaan, punainen palkki näkyy ja virheviesti "Fingrid returned 429" näkyy tilarivillä.
- **Stubattu live-data:** tila on Live, lämpötila kohdistuu UTC:ssä oikein, ja kulutus näkyy oikein.
