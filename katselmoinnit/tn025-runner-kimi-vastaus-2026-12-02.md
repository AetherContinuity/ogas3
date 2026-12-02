# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/tn025-runner-kimi-pyynto.txt",
 "pyynto_sha256": "c5261171d19966970b3c34532b5e9c61bc5f4048c977a3ba272bfc57032cc873",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-02T19:29:13+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 22695,
  "completion_tokens": 32559,
  "total_tokens": 55254,
  "completion_tokens_details": {
   "reasoning_tokens": 27246
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 22528
  }
 },
 "hinta_usd": 0.371
}
```

Lausunto perustuu annettuun aineistoon; en ole ajanut koodia uudelleen. Annetun Actions-lokin mukaan kaikki 59 testiä menivät läpi. Käsinlasketut arvot ovat yhtenevät runner-testien numeeristen odotusten kanssa, mutta testeissä on olennaisia peittämättömiä osa-alueita.

## 1. Käsinlaskut R-01, R-02, R-03 ja R-05

### R-01 — lämpö 100 MWth, peruskuorma 50 MW, hinta 10 €/MWh

Sähkökattila on tarjolla, koska \(10\le20\). VE2 ei käy, koska \(10<100\).

**Lämmön dispatch:**

| Lähde | Laskenta | Toimitettu |
|---|---:|---:|
| pitkalahti | \(\min(3{,}5,100)\) | 3,5 MWth |
| dc_hp | \(\min(30,100-3{,}5)\) | 30 MWth |
| sahkokattila | \(\min(60,66{,}5)\) | 60 MWth |
| chp | \(100-3{,}5-30-60\) | 6,5 MWth |
| varakattilat | jäljellä 0 | 0 MWth |

Lämpövaje on 0.

**Lähdekohtainen sähkö:**

- Datakeskuksen lämpöpumppu: \(30\times(1/3)=10\) MW.
- Sähkökattila: \(60\times1=60\) MW.
- Yhteensä `heat_pump_electricity_mw` = \(10+60=70\) MW.
- CHP:n tarjouksen kytketty sähkö täydellä teholla on \(250\times0{,}199=49{,}75\) MW, mutta toimituksesta tulee:
  \[
  6{,}5\times0{,}199=1{,}2935\ \text{MW}.
  \]

**Sähkötase:**

\[
\begin{aligned}
\text{kysyntä} &= 50+500+10+60=620\ \text{MW},\\
\text{tuotanto} &= 1{,}2935+0=1{,}2935\ \text{MW},\\
\text{netto} &=1{,}2935-620=-618{,}7065\ \text{MW},\\
\text{tuonti} &=618{,}7065\ \text{MW},\\
\text{vienti} &=0,\\
\text{jäännös} &=1{,}2935+618{,}7065-620=0.
\end{aligned}
\]

**LNG:** Varasto on aluksi täynnä, joten toimitustila on \(25\,020-25\,020=0\). VE2:n pyyntö on 0, joten toimitukset ja kulutus ovat 0 ja loppuvarasto 25 020 MWh_LHV.

**Vertailu:** Kaikki sopimuksen R-01-odotukset täsmäävät. Testin assertit rivillä `runner/test_runner.py:85-94` ovat numeerisesti oikein. Testi ei kuitenkaan assertoi erikseen HP-sähköä 10 MW, kattilasähköä 60 MW tai VE2-arvoa 0; kaksi ensimmäistä sisältyvät vain kokonaiskysynnän 620 MW assertiin.

### R-02 — lämpö 20 MWth, hinta 50 €/MWh

Sähkökattilan tarjonta on 0, koska \(50>20\). VE2 ei käy, koska \(50<100\).

- Pitkälahti: 3,5 MWth, jälle jää \(20-3{,}5=16{,}5\) MWth.
- Datakeskuksen lämpöpumppu: 16,5 MWth.
- HP:n hylätty tarjonta: \(30-16{,}5=13{,}5\) MWth.
- Sähkökattila: 0.
- CHP: 0, koska kysyntä on jo tyydytetty.
- HP-sähkö: \(16{,}5/3=5{,}5\) MW.
- Lämpövaje: 0.

Täydennyksenä sähkökysyntä olisi \(50+500+5{,}5=555{,}5\) MW ja tuonti 555,5 MW; CHP- ja VE2-tuotanto ovat 0.

**Vertailu:** Testin assertit `runner/test_runner.py:100-104` vastaavat sopimusta. Sopimuksen kohtaa ”CHP 0” ei assertoida erikseen.

### R-03 — saarto, alkuvarasto 600 MWh, hinta 150 €/MWh

Toimitusnopeus on 0, joten kaikkina aikaväleinä toimitukset = 0. Lämpökysyntä on 0, perussähkö 100 MW eikä Mustakorpea ole. Hinnalla 150 VE2 pyytää 490 MW_LHV eli 490 MWh yhden tunnin aikavälillä.

| Väli | Laskenta | VE2-sähkö | LNG loppu | Tyhjeneminen |
|---|---|---:|---:|---|
| t1 | kulutus \(\min(490,600)=490\); served \(=490/490=1\) | \(200\times1=200\) MW | \(600-490=110\) MWh | ei |
| t2 | kulutus \(\min(490,110)=110\); served \(=110/490=0{,}224489795918\ldots\) | \(200\times110/490=44{,}897959183673\ldots\) MW | 0 | \(110/490=0{,}224489795918\ldots\) h t2:n alusta |
| t3 | käytettävissä 0; kulutus 0; served \(=0/490=0\) | 0 MW | 0 | ei uutta tyhjenemistä |

Sopimuksen pyöristetyt arvot 44,8979591837 MW ja 0,2244897959 h ovat oikein.

Sähkötaseina:

- t1: ylijäämä \(200-100=100\) MW → vienti 100 MW, tuonti 0.
- t2: tuonti \(100-44{,}897959183673=55{,}102040816327\) MW.
- t3: tuonti 100 MW.

**Vertailu:** Testin sähkö- ja varasto-odotukset `runner/test_runner.py:108-116` ovat oikein. Testi ei assertoi t2:n tyhjenemisoffsetia, diagnostiikkaa eikä `first_depletion_utc`-arvoa. Rivi `runner/test_runner.py:117` vain toistaa t3:n VE2=0-tarkistuksen.

### R-05 — R-01 kestolla 0,25 h

`dispatch_heat` käsittelee tehoja, joten lämmön toimitukset ja sähkötehot pysyvät R-01:n arvoina:

- lämpö 3,5 / 30 / 60 / 6,5 / 0 MWth;
- HP-sähkö 10 MW, kattilasähkö 60 MW;
- CHP-sähkö 1,2935 MW;
- kysyntä 620 MW;
- tuonti 618,7065 MW, vienti 0.

Polttoaineella:

- VE2:n pyyntöteho on edelleen 0 hinnan vuoksi, joten pyyntöenergia \(0\times0{,}25=0\).
- Toimitusraja olisi \(490\times0{,}25=122{,}5\) MWh, mutta varastossa ei ole tilaa: \(\min(122{,}5,0)=0\).
- Kulutus 0 MWh, loppuvarasto 25 020 MWh.

Näin ollen kaikki nollasta poikkeamattomat aikavälin polttoainevirrat ovat nollia myös R-01:ssä. Ehdotus ”energiat × 0,25” toteutuu vain tyhjänä \(0=0{,}25\times0\); varaston energiamäärää ei tietenkään skaalata.

**Vertailu:** Testin arvot `runner/test_runner.py:127-130` ovat oikein, mutta testi ei osoita nollasta poikkeavan polttoaine-energian skaalautuvan.

## 2. Löydökset

| Nro | Luokka | Tiedosto:rivi | Kuvaus | Vaikutus |
|---:|---|---|---|---|
| 1 | **ESTÄVÄ** | `runner/hour.py:68-75`, `runner/hour.py:85-87` | Hinnan tarve tarkistetaan vain käytössä oleville spekseille, mutta tarjouksen hintavertailu tehdään myös `enabled=False`-lähteelle, jolla on `price_max_eur_mwh`. Jos tällainen lähde on ainoa hintasidonnainen spec, muut speksit eivät vaadi hintaa ja hinta on `None`, rivi 87 evaluoi `None <= raja` ja aiheuttaa `TypeError`:n. | §4.2–4.3:n mukainen kelvollinen skenaario hylätään, vaikka pois kytketyn lähteen tarjonnaksi pitäisi tulla 0 ilman hinnan tarvetta. Annetut S1-konfiguraatiot ja R-testit eivät paljasta tätä. |
| 2 | EI-ESTÄVÄ | `runner/test_runner.py:106-117`; `runner/hour.py:227-239` | R-03 kutsuu `run_hour`:ia kolmesti käsin annetuilla alkuvarastoilla. Se ei testaa varaston siirtämistä `run_series`:ssä, t2:n offsetia, diagnostiikkaa tai ensimmäisen tyhjenemisen aikaleimaa. | Rikkinäinen toteutus, joka jättäisi offsetit aina pois, kirjaisi ensimmäisen tyhjenemisen väärin tai ei siirtäisi varastoa sarjassa, voisi läpäistä kaikki runner-testit. Itse `run_series`-koodi on tarkastettuna oikein. |
| 3 | EI-ESTÄVÄ | `runner/test_runner.py:124-130` | R-05:n nimi väittää energian skaalautuvan, mutta VE2 on pois ja varasto täynnä. Ainoa polttoaineasserti on kulutus 0. | Vaikka runner antaisi varastokutsulle aina keston 1 h, kaikki annetut R-testit voisivat mennä läpi. Nollasta poikkeavaa varttiskaalauksen näyttöä ei ole. |
| 4 | EI-ESTÄVÄ | `runner/test_runner.py:27-44`, `runner/test_runner.py:143-157` | R-06 ei käytä sopimuksen vaatimaa S1a:ta vaan synteettistä R-skenaariota, jossa on muun muassa 30 MWth:n `dc_hp`. `s1_v02_scenario`:ta ei kutsuta missään testissä. Lisäksi hinnalla 0 VE2 on pois ja täysi varasto pysyy täynnä. | S1a-konfiguraation virheet sekä varaston sarjakuljetuksen virheet eivät näy. Sähköjäännösasserti on myös lähinnä rakenteellinen tarkistus, koska tuonti/vienti lasketaan samoista summista `runner/hour.py:176-188`; se ei itsessään todista fysikaalista dispatchia oikeaksi. |
| 5 | EI-ESTÄVÄ | `runner/test_runner.py:28-36`, `runner/test_runner.py:81-104`; `runner/hour.py:170-174` | Yhdessäkään runner-testiskenaariossa ei ole nollasta poikkeavaa `linked_load_mw`:tä. R-01 tarkistaa vain kysynnän summan, ei `<lähde>_sahko`-eriä erikseen. | `linked_load`:n kokonaan pois jättävä runner läpäisisi testit. Myös HP:n ja kattilan sähkökuormien virheellinen nimeäminen tai kohdistaminen voisi jäädä huomaamatta, jos summa säilyy 620 MW:nä. |
| 6 | EI-ESTÄVÄ | `runner/test_runner.py:57-77`, `runner/test_runner.py:83-170`; `runner/hour.py:45-50` | Kaikki runner-testit injektoivat `_fuel_step`:n. Tuotantopolun oletusvalinta `fuel.step_storage`:en jää ilman runner-tason testiä. | Varastomoduulin omat testit eivät paljasta virhettä runnerin oletuskytkemisessä. Annettu `_resolve_fuel_step` itsessään vaikuttaa oikealta. |
| 7 | EI-ESTÄVÄ | `runner/test_runner.py:119-122` | R-04 kattaa vain hinnan `None`. Ei ole tapauksia `NaN`:lle tai äärettömälle hinnalle eikä vastatestiä sille, että hintaa ei vaadita täysin hintariippumattomassa skenaariossa. | Testi menisi läpi myös toteutuksella, joka torjuu vain `None`:n mutta päästää läpi ei-äärelliset hinnat. Varsinainen `hour.py`:n käytössä olevien specsien tarkistus käsittelee myös ei-äärelliset arvot oikein. |
| 8 | HUOMIO | `runner/config.py:86-89` | S0/S1a tallentaa VolagHyn kenttiin 0 / 0 / `None`, kun v0.2:n `Parametrit`-oletukset säilyvät arvoina 640 GWh/v, 250 MW ja 100 €/MWh ja pois käytöstä ilmaisee erillinen lippu. | Runnerin dispatchiin ero ei vaikuta, koska `enabled=False`. Docstringin väite arvojen suorasta kopioinnista ei kuitenkaan ole kirjaimellisesti tosi kenttätasolla; ks. tarkka vertailu alla. |

**Sopimuksen §4:n muut kohdat:** Löydöstä 1 lukuun ottamatta en havainnut kaava- tai järjestyspoikkeamaa. Lähdekohtainen sähkö ja 1e-9-summatarkistus ovat riveillä `runner/hour.py:104-110`; CHP-sähkö riveillä 112–119; VE2:n `served_fraction`-käyttö riveillä 121–164; linked load vain positiivisesta tarjonnasta riveillä 170–174. Tuonti ja vienti on laskettu oikein päin riveillä 176–179. Sähkö-, lämpö- ja polttoainejäännökset tarkistetaan 1e-6-rajalla ilman pyöristystä riveillä 187–188 ja 203–212. Tyhjenemisen ensimmäinen kirjaus on periaatteessa oikein riveillä 234–237. `hour.py`:ssä ei ole skenaariokohtaisia haaroja.

## 3. `s1_v02_scenario`:n arvovertailu

| Asia | v0.2:n lähde ja sääntö | `runner/config.py` | Arvio |
|---|---|---|---|
| Dispatch-järjestys | `LAHTEET`: pitkalahti, pienydinvoimala, volaghy, datakeskus, sahkokattila, chp, varakattilat | Sama järjestys riveillä 82–98 | Täsmää |
| Pitkälahti | 3,5 MWth kaikissa | 3,5 | Täsmää |
| Pienydinvoimala | oletus 0; S1c:ssä 150 MWth | `150.0 if smr else 0.0`, rivit 84–85 | Täsmää |
| VolagHy käytössä | S1b ja S1c | `enabled=volaghy`, rivit 78, 86–89 | Täsmää |
| VolagHy lämpöteho | \(640\,000/8\,760=73{,}0593607306\ldots\) MWth | Sama lauseke S1b/S1c:ssä | Täsmää käytössä olevissa skenaarioissa |
| VolagHy sähkökuorma | 250 MW | 250 MW S1b/S1c:ssä | Täsmää |
| VolagHy kynnys | 100 €/MWh | 100 S1b/S1c:ssä | Täsmää |
| Datakeskuksen lämpö | oletus 0; S1c:ssä 100 MWth | `dc_heat`, rivit 80, 90–92 | Täsmää |
| Datakeskuksen COP | 3 → sähkö \(1/3\) MW/MWth | `1.0 / 3.0`, rivi 92 | Sopimuksen sallima johdos, täsmää |
| Sähkökattila | 60 MWth, kynnys 20 | 60 ja 20, rivit 93–94 | Täsmää |
| Sähkökattilan sähkö | 1,0 MW/MWth, sopimuksen [A]-oletus | 1,0 | Ei uusi itsenäinen skenaario-oletus |
| CHP | 250 MWth, osuus 0,199 | 250 ja 0,199, rivit 95–96 | Täsmää |
| Varakattilat | 362,1 MWth | 362,1, rivi 97 | Täsmää |
| Mustakorven sähkökuorma | S0: 0; S1a/S1b/S1c: 500 MW | Kuorma vain kun `planned`, 500 MW, rivit 105–108 | Täsmää efektiivisesti |
| VE2 käyttö | S0 pois; muut käytössä | `enabled=planned`, rivit 100–103 | Täsmää |
| VE2-arvot | 200 MWe, 490 MW_LHV, kynnys 100 | 200, 490, 100 | Täsmää |
| LNG-kapasiteetti ja alkutäyttö | 25 020 MWh_LHV | Molemmat 25 020, rivit 62–65 ja 115 | Täsmää |
| LNG-toimitusnopeus | \(2\times245=490\) MWh_LHV/h | 490, rivit 61–65 | Sallittu johdos, täsmää |

**Poikkeamat ja uudet arvot:**

- Käytössä olevien S1a/S1b/S1c-ominaisuuksien numeerisista arvoista en löydä muuta poikkeamaa kuin alla mainitun pois kytketyn VolagHyn esitystavan.
- S0/S1a:ssä tallennetut VolagHy-kentät `capacity_mwth=0`, `linked_load_mw=0` ja `price_max_eur_mwh=None` poikkeavat `Parametrit`-objektin säilyvistä oletuskentistä. `None` on uusi esitystapa, ei v0.2:n arvo. Koska lähde on pois käytöstä, runnerin tarjonnaksi ja kuormaksi tulee joka tapauksessa 0.
- Laskut 73,0593607306… MWth, \(1/3\) ja 490 sekä sopimuksen erikseen määräämä sähkökattilan 1,0 eivät ole perusteettomia uusia skenaarioarvoja.
- Provenienssit ovat lähteittäisiä. Siksi esimerkiksi sähkökattilan kapasiteetin [O] ja kynnyksen [A], VolagHy-energian [S] ja kynnyksen [A] tai varakattiloiden nimellistehon [O] ja käytettävyyden [A] eivät eriy omiksi kenttäproveniensseikseen `runner/config.py:83-103`. Tämä on datamallin ilmaisukyvyn rajoitus, ei osoitettu numeerinen laskentavirhe.

Täydellistä v0.2:n tuntikohtaista tulosvertailua en voi tehdä, koska `aja_tunti` ja `aja` eivät ole annetussa otteessa; vertailu on tehty annettuihin `Parametrit`-oletuksiin ja `tee_skenaario`-sääntöihin.

## 4. Kokonaisarvio

**EI HYVÄKSYTTÄVISSÄ — R-laskut ja runnerin pääkaavat täsmäävät, mutta pois kytketyn hintasidonnaisen lähteen käsittely on konkreettinen sopimusrikko, ja R-03/R-05/R-06 eivät todista sarjatyhjenemistä, energiaskaalausta tai S1a-konfiguraatiota.**
