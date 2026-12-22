# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/tn025-malli-pyynto.txt",
 "pyynto_sha256": "0d708b39f26b51d66d837f7c35f7a3eb64f93fba465d9d5a40058d6cf09375b8",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-22T07:45:56+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 48707,
  "completion_tokens": 43696,
  "total_tokens": 92403,
  "completion_tokens_details": {
   "reasoning_tokens": 33281
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 48640
  }
 },
 "hinta_usd": 0.5344
}
```

Käytän vakavuudet pyynnön määritelmän mukaisesti. **“Ei näy” tarkoittaa vain liitettyä aineistoa**, ei sitä, ettei toteutus voisi olla muualla repossa. Erityisesti `heat/dispatch.py`, `s1_market.py`, varsinaiset testitiedostot ja sähkörunner puuttuvat, joten niiden sisäistä logiikkaa ei voi katselmoida.

## Löydökset vakavuusjärjestyksessä

### 1. A — Vuosiyhteenvedon Haapaniemen lämpömäärä puuttuu varaston lataus

**Näyttö:** `malli/s1_annual.py:176–178,252–254,266–268`; vertaa `malli/heat_balance/CONTRACT.md:150–156,303–314`.

`haapaniemi_heat_mwhth`:hin summataan vain `result.base.delivered_by_source_mwth`, eli suora kysyntään toimitettu lämpö. Haapaniemen varastoon lataama teho summataan erikseen `storage_charge_mwhth`:hin, mutta ei Haapaniemen lämpömäärään.

Koska vuosiajon latausprioriteetissa voi olla vain Haapaniemi, kenttä aliraportoi Haapaniemen kokonaiskäytetyn lämmön **tasan latausenergian verran**:

```text
Haapaniemen käytetty lämpö =
    suora toimitus + varaston lataus
```

Tämä ei riko tuntikohtaista vaje- tai SOC-laskentaa, mutta vuosiyhteenveto on väärä Haapaniemen kokonaistuotantona. Se myös johtaisi virheeseen, jos tästä kentästä johdettaisiin CHP-sähköä tai polttoaineenkulutusta. Jos kentän on tarkoitettu tarkoittavan vain suoraa toimitusta, sen nimi ja dokumentaatio ovat harhaanjohtavat.

---

### 2. A — Legacy-S1c kuluttaa datakeskuksen lämpöpumppusähköä myös kokonaan hylätystä lämmöstä

**Näyttö:** `malli/s1_tase.py:119–138,152–170,255–265`; `malli/heat_balance/CONTRACT.md:480,504`.

Datakeskuksen lämpö on aina `p.dc_lampo_mw`, riippumatta jäljellä olevasta kysynnästä. Sen sähkönkulutus on kuitenkin aina:

```python
dc_lp = p.dc_lampo_mw / p.dc_cop
```

eikä se perustu hyödynnettyyn lämpöön. Hylätty lämpö lasketaan myöhemmin vain aggregaattina.

Koodista johdettu esimerkki S1c:n parametreilla, kun `q=35 MW` ja Volaghy on pois päältä:

- Pitkälahti: 3,5 MW
- SMR: `min(150,35)=35 MW`
- datakeskus: 100 MW
- tuotanto: 138,5 MW
- hylky: 103,5 MW
- CHP ja muut myöhemmät lähteet: 0 MW
- datakeskuksen lämpöpumppusähkö: silti `100/3 = 33,333… MWh`

Datakeskuksen koko lämpö on tässä hylkyä, mutta sen sähkö vähennetään edelleen `nettosahko_uudet_mwh`:sta ja `nettosahko_mwh`:sta. CONTRACT tunnistaa tämän nimenomaisesti vanhan v0.2:n hylättyyn lämpöön liittyväksi sähkövirheeksi. Modulaarinen `balance.py` korjaa periaatteen: sähkö lasketaan vain `direct + charge` -lämmöstä (`balance.py:267–276`).

---

### 3. B — `s1_control.py`:n varastoreservi ei rajoita passiivista purkua

**Näyttö:** `malli/s1_control.py:25–26,35–39,45–50,52–59`.

`reserve_mwh` rajoittaa vain aktiivisen C-tilan purun laskentaa:

```python
active = min(..., max(0., pre-reserve)/h)
```

Tämän jälkeen `balance_s1_hour` saa kuitenkin purkaa varastoa normaalisti jäljellä olevaan vajeeseen. Passiivinen purku ei tiedä reservistä. Myös A- ja B-tiloissa reservi jää pelkän kapasiteettivalidoinnin lisäksi käyttämättä aktiivisena rajoitteena.

Esimerkiksi nollahäviöllä, alkutilalla 100 MWh, reservillä 50 MWh ja purkuteholla 100 MW voidaan:

1. purkaa aktiivisesti 50 MW reserviin asti;
2. purkaa sen jälkeen passiivisesti jäljellä oleva 50 MWh vajeeseen;
3. päätyä tilaan 0 MWh.

Molemmat funktion lopputarkistukset menevät läpi, vaikka lopputila alittaa reservin. Jos reservin on tarkoitus koskea vain aktiivista ennakoivaa purkua, sen merkitys pitää dokumentoida eksplisiittisesti; nykyinen parameternimi viittaa varaston yleiseen reserviin.

---

### 4. B — Suuren varaston kapasiteettiparametri jättää oletusohjauksen, tehorajat ja nollahäviön voimaan

**Näyttö:** `malli/s1_annual.py:75–84,123–180`; `malli/s1_hourly.py:109–150`.

`storage_energy_capacity_mwhth=15000` tai `90000` hyväksytään numeerisesti, eikä 800 MWh:n rajaa ole kovakoodattu varaston yleiseksi enimmäisarvoksi. Pelkkä kapasiteetin muutos ei kuitenkaan tarkoita suuren varaston skenaariota:

- lataus on oletuksena pois päältä: `charge_surplus_from_haapaniemi=False`;
- alkutila on aina 0 MWh: `s1_annual.py:180`;
- lataus- ja purkuteho jäävät oletuksena 85 MW:iin;
- seisontahäviö jää nollaksi;
- lataus- ja purkuhyötysuhteet ovat CONTRACTin mukaisesti yksi (`CONTRACT.md:231–233`).

Jos lataus kytketään päälle, 90 000 MWh:n täyttäminen 85 MW:lla veisi idealisoituna vähintään noin **1 058,8 tuntia**, eikä tämäkään ota huomioon tarjolla olevan ylijäämän rajaa. Verrannon 200 MW purkuteho pitää antaa erikseen `storage_discharge_power_mwth`:lla; sitä ei johdeta kapasiteetista.

Nollahäviöllä ja yksikön hyötysuhteilla kaudenvaihteen yli varastoiva 15–90 GWh:n varasto säilyttää energiansa täydellisesti. Tämä on erityisen voimakas oletus juuri suurella, pitkäaikaisella varastolla.

---

### 5. B — Vuosisuuren varaston ohjaus on myooppinen eikä mittaa sitä, mitä hinta- tai CHP-syrjäytymisanalyysi vaatisi

**Näyttö:** `malli/s1_annual.py:176–180,230–250`; `malli/heat_balance/balance.py:154–156,200–248`; `malli/s1_hourly.py:215–227`.

Vuosiajon järjestys on:

1. suora dispatch kaikilla tarjouksilla;
2. lataus vain Haapaniemen suoran dispatchin jäännöksestä;
3. purku vain jäljellä olevaan lämpövajeeseen.

Tästä seuraa:

- varasto ei purkaudu korvaamaan tarjolla olevaa lämpökeskusta tai CHP:tä, jos suora tarjonta riittää kysyntään;
- varastoa ei varata tulevaan pakkanen- tai hintapiikkiin;
- lataus ei voi tulla lämpökeskuksista, sähkökattilasta tai SMR:stä tässä runnerissa;
- verkon vastaanottoraja on pois käytöstä;
- `s1_control.py`:n kustannus- ja ennakointiohjauksia ei käytetä `run_annual_s1`:ssä.

Suuren varaston tulos voi siis olla laskennallisesti taseessa, mutta se kertoo tämän yksinkertaisen säännön tuloksen, ei varaston taloudellista tai teknistä potentiaalia. Alkutilan pakottaminen nollaan ja vuoden lopun vapaasti jäävä SOC vaikuttavat erityisesti kausivaraston vertailuun: alkuvuoden puutteellinen varaus ja loppuvuoden varastoon jäävä energia on käsiteltävä erikseen.

---

### 6. B — Verkostopuskurin “talvella puolitettu kapasiteetti” on vain latauskatto, ei varaston tilan katto

**Näyttö:** `s2/run_integrated_annual.py`:186–207 otteessa.

Talvikuukausina:

```python
cap = network_buffer_mwh * 0.5
```

mutta lopputilan assert vertaa edelleen täyteen `network_buffer_mwh`:hen:

```python
assert network_stock <= args.network_buffer_mwh + 1e-8
```

Jos marraskuun lopussa varastossa on 30,24 MWh, seuraava tunti tuottaa:

- häviö: `30,24 × 0,002 = 0,06048 MWh`;
- `network_open = 30,17952 MWh`;
- talven latauskatto: 15,12 MWh.

Jos purkua ei tapahdu, tila jää yli 15,12 MWh:n eikä assert huomaa mitään. Uusi lataus estyy, mutta olemassa olevaa ylikapasiteettia ei pureta eikä leikata talvikattoon. Jos tarkoitus oli vain rajoittaa talvella uutta latausta, koodi on johdonmukainen; jos tarkoitus oli puolittaa fyysinen käytettävä kapasiteetti, se ei ole.

---

### 7. B — Verkostopuskurin MW/MWh- ja häviölasku on yksikköjohdonmukainen vain tunnin askelilla

**Näyttö:** `s2/run_integrated_annual.py`:186–206 otteessa.

Otteessa:

- `cap-network_open` on MWh;
- sitä verrataan suoraan `network_buffer_mw`:hon ja `surplus`:een, jotka ovat MW;
- `network_flow` lisätään suoraan varastoon ilman kestokertoimella;
- häviö on `0,002 × varasto` **joka iteraatiolla**, ei eksplisiittisesti joka tunti.

Yhden tunnin askelilla lukuarvot ovat yhteensopivat: 1 MW × 1 h = 1 MWh. Ote ei näytä aika-askeleen `duration_h`:ta, joten muilla askelpituuksilla yksikköjohdonmukaisuutta ei voida hyväksyä. Samoin 0,2 %:n häviön tulkinta “tunnissa” edellyttää, että jokainen iteraatio on tunti.

---

### 8. B — Aktiivisen purun yhteydessä `s1_control`:n sisäinen varastoloki ei kuvaa alkuperäistä tuntia

**Näyttö:** `malli/s1_control.py:40–62`.

Aktiivinen purku toteutetaan muuttamalla sekä kysyntää että runnerille annettavaa alkutilaa:

```python
adjusted = opening - active*h/factor
reduced = heat_demand - active
```

Siksi palautetun `result["balance"].storage`:n:

- `opening_mwhth` on `adjusted`, ei todellinen alkutila;
- `standing_loss_mwhth` lasketaan muutetusta alkutilasta;
- `discharge_output_mwhth` sisältää vain passiivisen purun.

Uloin paluuarvo sisältää erikseen todellisen `opening_mwh`, `loss_mwh` ja `total_discharge_mw`. Funktion tekemät yhdistetyt tase- ja kysyntätarkistukset ovat tämän konvention kanssa oikein; **aktivisen purun ja häviön välissä ei ole näkyvää kaksinkertaista häviölaskua**. Riski on siitä, että jatkojo tai arkisto aggregoi suoraan sisäisen `balance.storage`:n. Silloin tunti- ja vuositulokset menevät väärin. Aineistossa ei näy kutsujan käyttävän kenttiä, joten toteutunutta virhettä ei voi todeta.

---

### 9. B — Vuosiajo ei tarkista tuntien kronologiaa tai aukottomuutta

**Näyttö:** `malli/s1_annual.py:200–209,243–250,280–287`; `malli/heat_balance/CONTRACT.md:20,54,167`.

`run_annual_s1` kulkee `demand_points`:in annetussa järjestyksessä ja siirtää SOC:n aina seuraavaan alkioon. Se ei vertaa peräkkäisten `start_utc`-arvoja eikä tarkista aikaleimojen kaksinkertaisuutta, aukkoja tai keston ja seuraavan alkamisajan yhteensopivuutta.

Tämä ei ole sama asia kuin CONTRACTin kieltämä tuntien optimoiva uudelleenlajittelu. Puuttuva tarkistus tarkoittaa, että väärän järjestyksen tai aukon sisältävä syöte hyväksytään ja varastoa käytetään väärässä kausaalisessa järjestyksessä. Oikein muodostetulla 8 784 tunnin sarjalla tämä ei muuta tulosta.

---

### 10. B — “Hours”-kentät laskevat aikavälejä, eivät tunteja, kun `duration_h ≠ 1`

**Näyttö:** `malli/s1_annual.py:30,33,37,39,257–278`.

Seuraavat laskurit kasvavat yhdellä jokaista ehdon täyttävää aikaväliä kohden:

- `heat_centres_active_hours`;
- `unmet_heat_hours`;
- `storage_charge_hours`;
- `storage_discharge_hours`.

Puolen tunnin aikaväleillä kaksi peräkkäistä vajeväliä raportoituu siis kahdeksi tunniksi, vaikka niiden kokonaiskesto on yksi tunti. Energiat summataan sen sijaan oikein `duration_h`:lla. Tuntisarjoissa 2024-ajoissa tämä ei aiheuta virhettä.

---

### 11. B — Legacy-tunniksi ryhmittely hyväksyy puutteellisen 15 minuutin aineiston täytenä tuntina

**Näyttö:** `malli/s1_tase.py:62–77`; `malli/README.md:9`.

`tunneiksi` ryhmittelee havainnot UTC-tunnin alkuun ja ottaa ryhmän keskiarvon riippumatta siitä, onko ryhmässä yksi, kaksi vai neljä havaintoa. Jatkuvuustarkistus koskee vasta muodostettuja tunteja.

Näin esimerkiksi tuntisarja, jossa joka tunnilta on vain yksi 15 minuutin havainto, hyväksytään jatkuvaksi. Puuttuvia neljännestunteja ei merkitä puuttuviksi eikä aineiston painotusta tarkisteta. Tämä voi muuttaa sekä kalibroinnin että kaikkia skenaariotuloksia. Täydestä tuntiaineistosta tai täydestä 15 minuutin aineistosta virhettä ei synny.

---

### 12. B — Savukaasulämmön talteenotto voi tuottaa lämpöä nollakuormalla ilman polttoainetta

**Näyttö:** `malli/chp_envelope.py:64–85,126–135`.

`recovered_heat_mwth` validoidaan vain erillistä nimellisrajaa vastaan. Sitä ei sidota `load_fraction`:iin. Esimerkiksi Haapaniemi 2:n lokakuun 2016 variantilla:

```python
evaluate_nominal_line(unit, 0.0, recovered_heat_mwth=50.0)
```

palauttaa:

- kokonaislämpö 50 MWth;
- sähkö 0 MWe;
- polttoaine 0 MW.

Jos tämä on tarkoituksellinen itsenäinen skenaariokytkentä, se on dokumentoitava sellaiseksi. Jos talteenotto edellyttää CHP- tai kattilakuormaa, rajoite puuttuu. Tämä apuri ei ole kytketty oletusvuosidispatchiin, joten kyseessä ei ole osoitettu nykyajojen virhe.

---

### 13. C — “Alkutila annetaan aina eksplisiittisesti” ei pidä paikkaansa sovittimen oletusparametrissa

**Näyttö:** `malli/s1_hourly.py:153–169`; `malli/README.md:29`; `malli/heat_balance/CONTRACT.md:107–109`.

`balance_s1_hour` määrittelee:

```python
opening_storage_mwhth: float = 0.0
```

joten kutsuja voi jättää alkutilan antamatta. Vuosirunner antaa sen eksplisiittisesti ja ketjuttaa tilan oikein, mutta yhden tunnin rajapinta ei pakota dokumentoitua käytäntöä. Tämä voi piilottaa virheellisen nolla-alkutilan uusissa kutsuissa.

---

### 14. C — Liitetyssä modulaarisessa vuosipolussa ei ole CHP-sähkötulosta

**Näyttö:** `malli/s1_hourly.py:36–61`; `malli/s1_annual.py:22–41,289–308`; `malli/heat_balance/types.py:35–46`; `malli/README.md:95–103`.

Oletus-Haapaniemen `HeatOffer` jättää `coupled_electricity_mw`:n nollaan. `HeatBalanceResult` ei sisällä CHP-sähkökenttää, eikä vuosiyhteenveto laske sähköä lainkaan.

`balance.py` skaalaa jäännöstarjousten CHP- ja polttoainekenttiä (`balance.py:210–223`), mutta itse tulos sisältää vain lämmön ja sähkösuhdetta käyttävien lähteiden sähkönkulutuksen. CONTRACT osoittaa CHP-sähkön johdettavan runnerissa (`CONTRACT.md:303–314,416–419`), mutta kyseistä runneria ei ole liitetty.

Tämä on README:n dokumentoima integraatiorajoitus, ei ristiriita. Sen vuoksi liitetystä vuosipolusta ei voi laskea SMR:n tai varaston vaikutusta CHP-sähköön.

---

### 15. C — Uusi `s1_smr.py`-tarjous ei ole kytketty oletus-Kuopio-dispatchiin

**Näyttö:** `malli/s1_smr.py:27–40`; `malli/s1_hourly.py:22–33,36–106`.

SMR-moduuli tuottaa lämpötarjouksen, mutta se ei esiinny oletustarjouksissa eikä `KUOPIO_PRIORITY`:ssä. Sen tuotantojärjestystä modulaarisessa mallissa ei siis ole määritelty tässä tiedostossa; kutsujan on annettava sekä tarjous että prioriteetti tai kustannus. Legacy-`s1_tase.py`:n SMR-järjestys on erillinen ja selkeästi määritelty.

---

### 16. C — 30,24 MWh:n ja 0,2 %:n häviön fyysinen peruste ei käy ilmi puskuriotteesta

**Näyttö:** `s2/run_integrated_annual.py`:71,186–191 otteessa.

Ote sisältää vain parametrien sallitut alueet ja käyttölogiikan. Siitä ei käy ilmi:

- miten 30,24 MWh on johdettu;
- miksi talvikapasiteetti on puolet;
- mistä 0,2 %:n häviö per iteraatio tulee;
- mikä aika- tai lämpötilaskaalaus näitä vastaa.

Tästä syystä 30,24 MWh:n hyväksymistä tai hylkäämistä suhteessa noin 170 MWh:n arvioon ei voi perustella otteen itsensä avulla.

---

## 1. Lämpötaseen ja varaston menetelmän vastaavuus

`step_heat_balance` on pääosin CONTRACTin mukainen:

- suora kysyntä ja verkon raja muodostetaan ensin (`balance.py:154–184`);
- häviö lasketaan alkutilasta kaavalla `E0 × λ × h` (`balance.py:186–198`);
- lataus kohdistuu vain suoran dispatchin jäännöstarjouksiin ja sitä rajoittavat latausteho, kapasiteetin vapaa tila ja verkon jäännös (`balance.py:200–230`);
- purku rajoitetaan energiassa vajeeseen, purkutehoon ja häviön jälkeiseen tilaan (`balance.py:232–243`);
- lataus ja purku eivät voi olla samanaikaisia (`balance.py:244–245,330–331`);
- lopputilan, tehojen, lähdetaseiden ja koko energiataseen tarkistukset ovat mukana (`balance.py:297–346`);
- sähkönkulutus lasketaan suorasta toimituksesta ja latauksesta, ei hylätystä lämmöstä (`balance.py:267–276`).

Vuosirunner siirtää jokaisen tunnin `closing_mwhth`:n seuraavan alkutilaksi oikein (`s1_annual.py:280–283`) ja käyttää `duration_h`:ta energiasummissa. `TimeStep` vaatii UTC-alkuajan ja positiivisen äärellisen keston (`core/types.py:43–56`). Paikallinen latausikkuna muunnetaan UTC:stä `Europe/Helsinki`-aikaan (`s1_annual.py:204–209`), joten kesä- ja talviajan käsittely perustuu aikavyöhykkeeseen.

**Testirajoite:** testien sisältöä ei ole liitetty. Siksi ei voi luotettavasti väittää, että tietty tapaus olisi testaamatta. CONTRACTin B-01…B-10 ovat testivaatimuksia, eivät näyttöä niiden toteutumisesta. Samoin 159 läpäistyä testiä ja 45/45-lukujen regressio osoittavat toistettavuuden, mutta eivät yksin kata edellä kuvattuja varastoreservin, suuren varaston, kronologian tai S2-puskurin tapauksia.

---

## 2. CHP:n lämpö–sähkö-kytkentä

### Vastapainerajat ja osakuorma

`chp_envelope.py` tarjoaa vain päivättyjen nimellispisteiden lineaarisen skaalauksen:

- lämpö, sähkö ja polttoaine kerrotaan samalla kuormaosuudella (`chp_envelope.py:52–85`);
- HP2:lokakuu 2016: 200 MWth / 70 MWe / 280 MW polttoaine, erillinen talteenotto 50 MWth (`:126–135`);
- HP3-variantit: 100 MWth / 50 MWe, polttoaine 159 tai 180 MW (`:151–169`).

Tässä ei ole mitattua käyttöaluetta, minimikuormaa, ramppeja eikä tuntikohtaista saatavuutta. `s1_chp_units.py:6–20` muuttaa nämä skenaariotarjouksiksi ja pitää sähkön sekä polttoaineen suhteessa tarjottuun lämpöön. Turbiinin ohitus on erikseen lämpöonly-tila, jonka lämpökatto on skenaariosyöte, sähkö nolla ja polttoaine tuntematon (`chp_envelope.py:88–120`).

### Menoveden lämpötila

**Menoveden lämpötilan vaikutusta ei mallinneta.** CONTRACT sulkee meno- ja paluulämpötilat sekä useat lämpötilatasot nimenomaisesti pois (`CONTRACT.md:43,334`). Tarjousten oletetaan jo olevan toimituskelpoisia. Ulkolämpötilan käyttö kysyntäprofilissa ei ole menoveden lämpötilan mallinnusta.

### Voiko sähköä tai lämpöä syntyä erikseen?

- Legacy-CHP:ssä sähkö on aina `CHP-lämpö × 0,199`; CHP-sähköä ilman CHP-lämpöä ei synny (`s1_tase.py:131–155`).
- Nimellispisteen lineaarisella viivalla sähköä ei synny ilman CHP-lämpöä.
- Ohitustilassa lämpöä voi syntyä ilman sähköä, nimenomaisesti suunnitellusti.
- Löydöksen 12 mukaisesti erillinen talteenotto voi nykyrajapinnassa tuottaa lämpöä jopa nollakuormalla ja nollapolttoaineella.
- VE2:n sähköntuotanto legacy-mallissa on hinta- ja LNG-ehtoista eikä CHP-lämpökytkentää (`s1_tase.py:140–150`).
- `s1_chp_units`-tarjousten sähkön toteutunut skaalaus dispatchissa on runnerin vastuulla; sitä ei voi tarkistaa ilman runneria.

---

## 3. SMR:n tuotantojärjestys ja CHP-vaikutus

### Legacy `s1_tase.py`

Oletusjärjestys on Pitkälahti → SMR → Volaghy → datakeskus → sähkökattila → CHP → varakattilat (`s1_tase.py:6–7,39`). S1c asettaa SMR:n 150 MW:iin ja datakeskuksen lämmön 100 MW:iin (`:255–265`).

SMR tarjoaa `min(smr_mw, q)`, ei `min(smr_mw, jaljella)` (`:121–122`). CHP sen sijaan käyttää jäljellä olevan kysynnän (`:131–132`). Näin SMR voi:

- pienentää CHP:n lämpöä ja sitä kautta sähköä;
- pienellä kysynnällä täyttää koko `q`:n jo ennen CHP:tä;
- aiheuttaa ylijäämää yhdessä aiempien tai myöhempien pakotettujen lähteiden kanssa.

CHP-sähkö lasketaan vasta kaikkien korkeamman prioriteetin lähteiden jälkeen (`:155–160`), joten SMR:n yksittäistä vaikutusta ei voi lukea pelkästä 150 MW:sta. Volaghy ja datakeskus vaikuttavat samaan jäljellä olevaan kysyntään. SMR ei itsessään tuota sähköä.

### Modulaarinen `s1_smr.py`

Tarjous on enintään 150 MWth:n lämpöenveloppi, jonka määräävät moduulit, verkkofraktio, saatavuus ja käyttöönottovuosi (`s1_smr.py:14–40`). Sähkökylkiäinen on nolla, eikä apusähköä tai ydinpolttoainetta mallinneta. Koska tarjous ei ole oletusdispatchissa, sen CHP-vaikutus riippuu kutsujan valitsemasta prioriteetista:

- jos SMR syrjäyttää CHP-lämpöä, lineaarinen CHP-kytkentä pienentää myös CHP-sähköä;
- jos SMR:n lämpö jää hylkyyn, CHP-sähkön vähenemä voi olla pienempi tai nolla;
- liitetystä oletusvuosiajosta tätä ei voi laskea, koska siinä ei ole SMR:ää eikä CHP-sähkötulosta.

---

## 4. Ennen 15–90 GWh:n kokosarjaa tarvittavat muutokset ja testit

**Tekninen vastaus:** kapasiteetti voidaan syöttää ja yhden tunnin varastofysiikka skaalautuu siihen. **Tulosvalidi vastaus:** pelkkää `storage_energy_capacity_mwhth`-parametria ei voi käyttää suuren kausivaraston kokosarjan perusteena.

Vähimmäistyö ennen sarjaa:

1. **Korjaa tai nimeä vuosilähteen lämpölaskenta.**  
   Testissä Haapaniemen kokonaiskäytetyn lämmön on oltava `direct + charge`. Vuositaseessa on näytettävä myös hylky, häviö ja `ΔSOC`, jotta tarjottu energia voidaan sulkea toimitukseen, varaston muutokseen, häviöön ja hylkyyn.

2. **Tee alkutila skenaarioparametriksi.**  
   Testaa vähintään tyhjä, osittain täysi ja täysi alkutila. Älä pakota loppu-SOC:a hiljaa alkutilaan. Kausivarastolle tarvitaan alku- ja lopputilan herkkyys tai useamman vuoden ajo; pelkkä vuoden lopun SOC ei ole varaston arvon mitta.

3. **Aseta suurelle varastolle erikseen kaikki tehot ja häviöt.**  
   Testaa esimerkiksi 15 000 ja 90 000 MWh, 85 MW:n oletusteho sekä erikseen 200 MW:n purkuteho. Lataustehoa ei pidä olettaa purkutehosta. Vertaa nollahäviötä nollasta poikkeavaan häviöön ja raportoi myös lataus/purkuhyötysuhteiden oletus.

4. **Testaa varaston todellinen ohjaustavoite.**  
   Erillisillä vastaesimerkeillä on osoitettava, purkaantuuko varasto vain fyysisessä vajeessa vai myös korvatakseen kallista tuotantoa. Jos tavoitteena on CHP:n tai lämpökeskusten syrjäyttäminen, nykyinen `run_annual_s1` ei yksin testaa sitä.

5. **Lisää monivälinen analyyttinen testi suurella kapasiteetilla.**  
   Sen tulee sisältää nollasta poikkeava alkutila, häviö, latauskatto, purkukatto, vaje ja `duration_h ≠ 1`, sekä tarkistaa lopputilan rajat ja koko jakson energiataseen. Pelkkä 800 MWh:n lyhyen jakson testi ei falsifioi kausivaraston oletuksia.

6. **Testaa CHP- ja sähkökirjanpito samassa sarjassa.**  
   Varastoon ladatun CHP-lämmön tulee CONTRACTin mukaan vaikuttaa CHP:n käyttötilaan, hylätyn lämmön ei. Tämä on erityisen tärkeää, jos suuren varaston etu esitetään sähkö- tai polttoainetuloksena.

7. **Lisää syötteen kronologia- ja kestotestit.**  
   Aukko, duplikaattiaikaleima, väärä järjestys ja puolen tunnin aikavälit eivät saa muuttua hiljaa hyväksytyiksi vuositunneiksi.

---

## 5. REVIEW-DISPOSITIONin portit tässä commitissa

| Portti | Liitetystä koodista näkyvä tila |
|---|---|
| **Tuntitalous: kustannukset/tulot, null-propagaatio, varannon arvo** | **Vain osittain näkyvissä.** `s1_chp_units.py:22–31` välittää polttoaine-, ETS-, muu kustannus- ja sähkötuloparametrit `chp_net_heat_cost`:iin. Sen toteutus puuttuu `s1_market.py`:n mukana. `s1_control.py:27–39` käyttää tuntikustannuksia ja tulevaisuuden kustannusarvoa. Vuosiyhteenvedossa ei ole kustannus-, tulo- tai varannonarvokenttiä (`s1_annual.py:22–41`). Null-propagaatiota, tunnettuja osasummia tai puuttuvien arvojen nollaamisen estävää vuosiaggregointia ei voi todeta. |
| **Analyyttiset testit ja regressio eri testityyppeinä** | **Ei todennettavissa liitetystä aineistosta.** CONTRACT määrittelee analyyttiset B-01…B-10-testit (`CONTRACT.md:458–480`), mutta varsinaiset testit puuttuvat. Ilmoitettu 45/45-kontrolli on regressiotodiste, ei kaikkien analyyttisten vaatimusten todiste. |
| **Pysyvä tuntiarkisto, hash, takaisinluku ja lisenssit** | **Ei näy liitetyssä koodissa.** Vuosirunner palauttaa yhteenveto-olion ja legacy tulostaa JSON:a; arkiston kirjoitusta, varmennettua takaisinlukua tai hajautusta ei näy. Tämä ei sulje pois toteutusta muualla repossa. |
| **A kiinteä sääntö / B hetkellinen nettokustannus / C kausaalinen 24 h ennakointi** | **Ohjausrunko on osittain toteutettu.** A käyttää syötejärjestystä, B kustannusjärjestystä (`s1_control.py:27`), C yhtä `future_cost`-skalaaria ja spreadiä (`:30–39`). Ei näy 24 tunnin ennustesARJAA, sen kausaalisuuden validointia, 72 tunnin hintaprofiilia, kustannusjärjestyksen kääntymiskoetta tai hypoteesin falsifiointia. C on ennakkoon annettu kustannuskynnys, ei osoitettu 24 h ennakointivertailu. |
| **K03: kassavirta → NPV ja rahoitus** | **Ei näy vaadittuna kokonaisuutena.** `s1_smr.py:42–47` laskee vain pääoman vuosiannuiteetin. 60 vuoden NPV:tä, 30/40 vuoden herkkyyksiä, viidettä sopimuspolkua tai rahoitus- ja omistajariskiä ei näy. |
| **K05: jäännösvajeen mekanismi, useat häiriöt ja kestot** | **Osittaisia aineksia.** Vuosimalli raportoi lämpövajeen ja tarjontaherkkyksiä; S2-ote sisältää stressiparametreja. Useiden samanaikaisten häiriöiden ja kestojen mekanismia ei voi todeta otteesta. |
| **K06: varautumisen kustannus ja maksaja** | **Ei näy liitetyssä koodissa.** Myöskään tapahtumatodennäköisyyksien perustelua ei voi arvioida. |
| **Verkostopuskurin kustannusmekanismit** | **Ohjausmekanismit näkyvät, kustannustodiste ei.** Hinta- ja palautuslämpöperusteinen ajoitus sekä prediktiivinen varaus ovat otteessa. CHP-syrjäytymisen tai nettokustannuksen testausta ei näy. |

Näin ollen liitetty koodi tukee johtopäätöstä, että **toteutuksen portit ovat edelleen avoinna**, kuten `REVIEW-DISPOSITION-2026-12-07.md:13` toteaa. Ainoastaan A/B/C-ohjauksen perusrunko ja osa kustannuslaskennan rajapinnoista on selvästi näkyvissä.

---

## 6. Verkostopuskuri: 30,24 MWh ja noin 170 MWh

### Nykyisen 30,24 MWh:n logiikka

Otteessa varasto toimii tunnin askelulla seuraavasti:

- muiden kuin talvikuukausien latauskatto on 30,24 MWh;
- joulukuussa–helmikuussa latauskatto on 15,12 MWh;
- lataus on positiivinen `flow`: se kasvattaa mallinnetta lämpökysyntää ja varastoa;
- purku on negatiivinen `flow`: se pienentää lämpökysyntää ja varastoa;
- purkua rajoittavat tehoraja, varaston häviön jälkeinen sisältö ja tunnin lämpökysyntä;
- uusi tunti hyväksytään vain, jos lämpövaje pysyy toleranssissa eikä sähkövaje huonone;
- ennen virtausta varastosta vähennetään 0,2 % joka iteraatio (`run_integrated_annual.py`:185–206 otteessa).

Etumerkit ja varaston päivitys ovat tämän yhden tunnin konvention kanssa johdonmukaiset. Poikkeukset ovat löydöksissä 6 ja 7: talvikatto ei rajoita olemassa olevaa tilaa, eikä yleinen aika-askel ole tuettu.

### Jos parametriksi annettaisiin 170 MWh

Sama ohjaus käyttäisi:

- 170 MWh:n latauskattoa muina kuin talvikuukausina;
- 85 MWh:n latauskattoa talvikuukausina, ellei puolitussääntöä muuteta;
- ennallaan olevaa `network_buffer_mw`-tehorajaa, hintakynnyksiä ja stressisääntöjä.

Kapasiteetit olisivat siis noin **5,62-kertaiset** nykyisiin latauskattoihin verrattuna. Jos 170 MWh tarkoittaisi fyysistä ympärivuotista kapasiteettia, mallin talven 85 MWh ei edelleenkään kuvaisi sitä.

0,2 %:n suhteellinen häviö pysyisi samana, mutta absoluuttinen häviö kasvaisi varaston täyttyessä:

| Varasto ennen häviötä | Häviö yhdessä tunnin iteraatiossa |
|---:|---:|
| 30,24 MWh | 0,06048 MWh |
| 15,12 MWh | 0,03024 MWh |
| 170 MWh | 0,34 MWh |
| 85 MWh | 0,17 MWh |

Suurempi kapasiteetti voi siten ottaa vastaan enemmän palautuslämpöä ja siirtää enemmän energiaa, mutta vain tehojen, hintatapahtumien, ylijäämien ja tuntihyväksyntöjen sallimissa rajoissa. Se myös lisää häviön absoluuttista määrää korkealla SOC:lla. Prediktiivisessä ohjauksessa suurempi `cap` voi lisätä `reserve_room`:ia ja siten rajoittaa hintaperusteista latausta aiempaa enemmän (`:193–198`).

**Vuositason vaikutusta lämpöhylkyyn, vajeeseen, CHP-sähköön tai kustannuksiin ei voi päätellä otteesta.** Se vaatisi koko runnerin ja ajoaineiston. Noin 170 MWh:n arvion ero 30,24 MWh:iin on energiakapasiteetin ero; se ei itsessään kerro purkutehoa, käyttöstrategiaa eikä sitä, miten suuri osuus verkoston lämpötilajoustosta on ohjauksellisesti käytettävissä.
