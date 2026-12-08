# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/k-paatos-p8-12-varasto-pyynto.txt",
 "pyynto_sha256": "9e08a7650fc6ad625a42bc0153a25a5f8c533b31d0696433e9453fdee79e7c70",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-08T19:29:04+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 31274,
  "completion_tokens": 44292,
  "total_tokens": 75566,
  "completion_tokens_details": {
   "reasoning_tokens": 36593
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 31232
  }
 },
 "hinta_usd": 0.5055
}
```

## Kokonaisarvio

Varastojen **massataseessa ei näy koodin rakenteesta virhettä**, joka yleisesti tyhjentäisi varaston alle nollan, täyttäisi sen yli kapasiteetin tai kirjaisi saman poltetun MWh:n kahdesti. Sen sijaan löysin kaksi olennaista B-luokan ongelmaa:

1. **v08:n kassavirta on ennakkokirjauksen mukainen, mutta se ei yleisesti vastaa alkuvarasto mukaan lukien laskettua painotetun keskihinnan mukaista polttoainekustannusta.** Virheen suuntaa ei voi päätellä raportoiduista luvuista.
2. **v12 käyttää kaikissa tapauksissa alkuvaraston arvona LNG-hintaa**, myös silloin kun täydennystä tulee vain PtX:stä. Tämä poikkeaa viitatusta poikkeaman 8 ajosäännöstä ja voi muuttaa fyysistä ajoakin, koska arvo ohjaa ansiojärjestystä ja sähköajon kynnystä.

En löydä näyttöä A-luokan virheestä, joka yksin osoittaisi pää tulokset vääriksi. Raporttien johtopäätöksissä on kuitenkin tulkintoja, joita annetut aggregaatit eivät täysin tue.

MD-dokumenteissa ei ole rivinumeroita aineistossa, joten viittaan niissä §-kohtiin. Raaka-JSON-rivejä, hinta-aineistoja eikä `v10.fossil_gas`-funktiota ole annettu; niiden tuottamia yksittäisiä ajotuloksia en voi riippumattomasti todentaa.

---

## 1. Varaston kirjanpito ja kassavirta

### 1.1 v08: massatase ja kapasiteetti ovat kunnossa

v08:ssä varasto alkaa täytenä (`v08.py:50`), ja tuotanto hyväksytään vain, jos koko tunnin tuotanto mahtuu varastoon (`v08.py:61–66`). Näin varasto voi ylittää kapasiteetin enintään koodin käyttämän numerisen `1e-9`-toleranssin verran.

Polttoaineen poistot on rajattu varastossa olevaan määrään:

- taloudellinen lämpöajo pohjan yläpuolelta: `v08.py:101–107`
- vajeen estävä pohjan alapuolinen käyttö: `v08.py:117–130`
- pelkkä sähköajo pohjan yläpuolelta: `v08.py:134–145`.

Negatiivista tasoa ei näiden ehtojen perusteella pitäisi syntyä muuten kuin korkeintaan liukulukujen pyöristystasolla.

Koska v08:ssä ei ole LNG-täydennystä, jokaisen tapauksen toteemana pitää päteä:

\[
E=S+H_{\rm PtX}\,{\rm prod}-F,
\]

missä \(S\) on alkuvarasto, \(E\) loppuvarasto, \(H_{\rm PtX}\) tuotantotuntien määrä ja \(F\) `engine_fuel_mwh`. Koodi kirjaa polttoaineen kulutuksen tähän taseeseen ja `engine_fuel_mwh`-suureeseen kerran kullakin kolmella käyttötavalla (`v08.py:105–107, 124–127, 142–145`). Lämpö- ja sähköajon yhteenlaskettu moottoriteho on myös rajoitettu `spare`-suureella, joten sama moottorikapasiteetti ei käyty kahdesti.

**Johtopäätös:** en näe näyttöä negatiivisesta tasosta, ylitäytöstä tai polttoaineen kaksinkertaisesta määräkirjauksesta. Raportin väitettä siitä, ettei vajetta tai pohjan käyttöä ole yhdessäkään 144 tapauksessa, en voi tarkistaa ilman JSON-rivejä.

### 1.2 v08: polttoaineen eurokirjaus ei ole yleisesti sama kuin todellinen painotettu keskihintakustannus

Moottorien kustannukseen ei lisätä polttoaineesta `avg`-hintaa polttohetkellä; mukaan tulevat vain kaasuvero, VOM ja sähkötulo (`v08.py:109,129`). Tämä **ei itsessään ole polttoaineen unohtamista**, koska lopuksi lisätään PtX-sähkö ja varaston nettomuutos (`v08.py:153–154`).

Olkoon:

- \(S\) alkuvarasto,
- \(E\) loppuvarasto,
- \(C\) toteutuneiden PtX-tuntien sähkökustannus,
- \(v_0\) alkuvarastolle laskettu `first_unit_cost`,
- \(v_1\) loppuvaraston `end_avg`.

Koodin polttoaineeseen liittyvä kustannus on:

\[
K_{\rm koodi}=C-(E-S)v_1=C+(S-E)v_1.
\]

Jos sen sijaan alkuvarasto arvostetaan sen dokumentoidulle jälleenhankinta-arvolle ja loppuvarasto loppukeskiarvoon, kustannus olisi:

\[
K_{\rm varasto}=Sv_0+C-Ev_1.
\]

Niiden eroksi tulee:

\[
K_{\rm koodi}-K_{\rm varasto}=S(v_1-v_0).
\]

Tämä tarkoittaa:

- jos \(v_1<v_0\), koodi alijäämäisesti hinnoittelee kulutuksen verrattuna edellä olevaan varastokirjanpitoon ja **suosii P7:ää**;
- jos \(v_1>v_0\), vaikutus on päinvastainen;
- jos \(v_1=v_0\), tulokset ovat samat.

Koodi tallentaa `first_unit_cost`-arvon (`v08.py:52–53,152`), mutta sitä ei kirjoata tulostiedostoon (`v08.py:198–211`). Siksi raportista ei voi päätellä edes vaikutuksen suuntaa.

Tämä **ei ole ennakkokirjauksen kirjaimen vastainen toteutus**: poikkeama 8 §1 määrää nimenomaan PtX-sähkön ostohetkellä ja varaston nettomuutoksen loppukeskihintaan. Kyse on kuitenkin siitä, että kyseinen hybridi — osin kassavirta, osin loppuvaraston arvostus — ei yleisesti ole kulutetun polttoaineen painotettu kustannus eikä sisällä alkuvaraston arvonmuutosta. **Vakavuus B**, koska euromääräinen ero syntyy, kun \(v_0\ne v_1\).

Pääomapuolella sähköä tai ostokaasuhyvitystä ei sen sijaan kirjata kahdesti: `p7_cost` kutsuu `fixed_costs`-funktiota tyhjällä PtX-tuntijoukolla (`v08.py:164`), jolloin sen oma sähkökulu ja `own`-kaasuhyvitys ovat nollia (`v04.py:219–223`). Ketjun annuiteetti jää mukaan, ja simuloinnin toteutunut sähkökulu tulee `v08.py:154`:stä.

### 1.3 Alkuvaraston arvostus ei ole neutraali q-pyyhkäisyssä

Alkuvaraston arvo lasketaan kaikista niistä tunneista, joiden spot alittaa q-kynnyksen — ei vain tunneista, joina PtX todella tuottaa (`v08.py:48–52` verrattuna tuotantoehtoon `v08.py:61`). Tämä on eroavaisuus, jos poikkeama 8 §1:n ilmaus ”vuoden PtX-tunnit” tarkoittaa toteutuneita tuotantotunteja. Aineisto ei täsmennä tätä tarkemmin.

Lisäksi sama q riippuu kolmesta asiasta yhtä aikaa:

1. milloin PtX tuottaa (`v08.py:61`);
2. mikä on alkuvaraston ja myöhemmin varaston keskihinta (`v08.py:48–52,64`);
3. milloin moottori on lämpö- ja sähköajossa taloudellinen (`v08.py:80–91,140`).

Siksi q-pyyhkäisy ei mittaa pelkästään ”lisätuntien ja lisämetaanin” vaikutusta. Alkuvaraston arvo ja ajo muuttuvat samalla. Tämä on ennakkokirjauksen mukainen valinta, mutta se heikentää tulosraportin §2.5:n kausaalitulkintaa.

Myös väite siitä, että hintakvantiili olisi ainoa tulevaisuustieto, on liian vahva: koko vuoden hintajakaumaa käytetään sekä kynnykseen että alkuvaraston arvoon (`v08.py:48–52`). Alkuarvostus on tosin itsessään nimenomaisesti ennakkokirjattu.

### 1.4 v12: massatase toimii, mutta alkuarvo ohjaa ajo eri tavalla kuin v08:ssä

v12:n tase on vastaavasti:

\[
E=5000+{\rm lng\_bought}+{\rm ptx\_mwh}-{\rm engine\_fuel}.
\]

LNG-täydennys täyttää varaston enintään kapasiteettiin (`v12.py:61–65`), PtX-tuotanto vaatii tilan (`v12.py:66–70`), ja kaikki kolme käyttötapaa vähentävät tasoa ja lisäävät `engine_fuel`-suuretta kerran (`v12.py:96–101,107–116,121–134`). L1 voi tarkoituksella viedä tason pohjan alle ja nollaan; se ei ole kirjanpidon virhe.

Kustannuksia ei lasketa, mikä on K-TALVI v0.4 §5:n mukaista. Sen sijaan **v12:n ongelmallinen arvo on `avg = lng_price` kaikissa tapauksissa** (`v12.py:54–55`). Oma-10MW-tapauksessa ja LNG-poikki-hankeyhtiössäkään alkuvarastoa ei siis arvosteta PtX-jälleenhintaan kuten v08:ssä. Tämä vaikuttaa:

- moottorin lämpöajon ansiojärjestykseen (`v12.py:84–86`);
- pelkän sähköajon hintakynnykseen (`v12.py:127–130`).

Kyse ei siis ole pelkästä kosmeettisesta hintavalinnasta: se voi muuttaa varaston kulutusta ja siten myös T7:n lukemia. Korkeampi alkuarvo voi esimerkiksi hillitä aiempaa käyttöä ja säästää kaasua yli 200 €/MWh:n tunneille, mutta kokonaisvaikutuksen suuntaa tai suuruutta ei voi päätellä ilman uutta herkkyysajoa. **Vakavuus B.**

---

## 2. Ennakkokirjausten noudattaminen

### Poikkeama 8

Koodi toteuttaa pääosin kirjauksen:

- q = 10/25/40 % ja 50 %:n pohja: `v08.py:27–28,48–50`
- tuotanto elektrolyysin ja metanoinnin miniminä: `v08.py:42–45`
- taloudellinen lämpö- ja sähköajo vain pohjan yläpuolelta: `v08.py:101–107,139–145`
- pohjan alapuolinen kaasu vasta muiden yksiköiden ja varakattiloiden jälkeen: `v08.py:97–117`
- P0/P1c/P6c poikkeaman 6 laskennalla: `v08.py:189–190`
- vaaditut varasto-, vaje-, pohjakäyttö- ja öljysuureet tulostetaan: `v08.py:206–211`.

Metanoinnin rajoite ei annetuilla mitoilla muuta tuotantoa: Satamassa \(20\times0{,}505=10{,}1<13{,}89\) MWh/h ja Light 1:ssä \(10\times0{,}505=5{,}05<6{,}945\) MWh/h.

### K-TALVI v0.4

Myös pääsäännöt toteutuvat:

- L1 = 200 €/MWh, pohja 50 %, q = 60 %: `v12.py:25–27`
- tapaukset ja niiden LNG-oikeudet: `v12.py:28–33,167–174`
- yksi moottori ja 5 GWh:n varasto: `v12.py:162,170`
- L1 sallii pelkän sähköajon koko varastosta, mutta vain yli 200 €/MWh:n tunteina: `v12.py:121–132`
- mittarit vastaavat kirjattuja suureita: `v12.py:135–146`.

**Normaalitilan täydennysjärjestys on kuitenkin tärkeä lisävalinta.** LNG täytetään ensin (`v12.py:61–65`), minkä jälkeen `level == cap`, eikä hankeyhtiön PtX voi enää tuottaa (`v12.py:66`). Hankeyhtiötapauksien `ptx_mwh` on siis normaalitilassa nolla. Tulosraportin havainto 4 kertoo tämän oikein. Ennakkokirjaus ei kuitenkaan täsmennä, oliko tarkoitus PtX ensin ja LNG vasta lopuksi; siksi tätä ei voi merkitä kirjauksen rikkomukseksi. LNG-poikki-tuloksiin ja T7:ään tämä järjestys ei vaikuta.

---

## 3. P6c:n ja P7:n vertailukelpoisuus

### Samat oletukset

Aineistosta näkyy, että seuraavat on pidetty samoina:

- kysyntä ja sää: sama `read_weather`, `peak_matched_base` ja `demand_series` -ketju (`v06.py:85–92`; `v08.py:174–180`);
- samat koot, moottorimäärä, varastokoko, kulmat, vuodet ja hakkeen ETS-kääre: `v06.py:25,29–48,66–69`; `v08.py:159–164,181–193`;
- moottorien, LNG-säiliön ja hakekattilan pääoma samalla `fixed_costs`-funktiolla (`v04.py:195–203,226–230`);
- P7:n lisäpääomana vain PtX-ketju, jonka avustuslaskenta on lineaarinen ketjukustannuksen suhteen.

### Tarkoitukselliset erot ja niiden suosimissuunta

| Ero | Kumpaa suosii? |
|---|---|
| P6c:llä on v04:ssä rajoittamatonta ostokaasua eikä varastotasetta; P7 on sidottu varastoon ja tuotantoon (`v04.py:59–187`; `v08.py:31–156`) | **Suosii P6c:tä operatiivisesti**, erityisesti sähkön hintapiikkien hyödyntämisessä |
| P6c maksaa silti LNG-säiliön annuiteetin (`v04.py:198–203`) | P6c ei saa simuloinnissa säiliölle operatiivista varmuushyötyä; tämä **suosii suhteellisesti P7:ää** |
| P7 alkaa täydellä varastolla ja sen polttoaineen arvo voi olla matala (`v08.py:50–53`) | **Suosii P7:ää**, mutta nettotyhjennys veloitetaan loppuarvolla |
| P6c:n kaasu sisältää LNG-lisän ja EUA:n; P7:n e-metaanilla niitä ei ole (`v04.py:66–67`; `v08.py:80–91`) | Ennakkokirjattu polttoaine-ero, **suosii P7:ää** |
| Molemmissa lämmöntuotannon kaasuvero; pelkässä sähköajossa sitä ei ole (`v04.py:65–67,172–180`; `v08.py:109,140–148`) | Johdonmukainen käsittely |
| Puun biogeeninen ETS tulee molemmille saman `Wrap`-kääreen kautta | Yksikköhinta on vertailukelpoinen, kokonaisvaikutus riippuu eri ajoista |

Näiden yhteisvaikutusta ei voi tiivistää yhteen suuntaan. Erityisesti väite, että koko P7–P6c-ero johtuisi vain P7:n polttoainerajoitteesta, ei seuraa pelkästä koodista tai raportoiduista aggregaateista.

### PtX-ketjun käyttökustannukset

`fixed_costs` sisältää PtX:lle ketjun annuiteetin ja sähkön, mutta ei erillisiä elektrolyysin, metanoinnin tai CO₂-talteenoton FOM/VOM-kustannuksia (`v04.py:212–225`). Parametrien tilannekuvassakaan ei ole tällaisia suureita. Aineisto ei kerro, onko ne tarkoituksella oletettu nolliksi vai jääneet rajauksen ulkopuolelle.

Jos mittarin 1 on tarkoitus kattaa koko ketjun vuosikustannus, nolla oletus **suosii P7:ää**. Samalla P6c:ltä puuttuu jo dokumentoitu nesteytys/vastaanotto (`v04.py:204`), joten puuttuvien kustannusten nettovaikutusta ei voi arvioida. En arvioi puuttuvien eurosuuruuksien oikeellisuutta tai suuruutta.

---

## 4. Tukevatko tulosraporttien väitteet dataa?

### 4.1 Poikkeama 8

**”E-metaanin hinta ei ole ongelma” on hyväksyttävä vain muuttuvana varaston kirjanpitohintana.** Raportin 11–25 €/MWh CH₄ on `avg_cost_eur_mwh_ch4`, joka muodostuu sähköstä, verkkomaksusta ja sähköverosta (`v08.py:51–52,62–64`). Se ei sisällä ketjun pääomaa, koska se lisätään erikseen (`v08.py:164–166`).

Annetuista parametreistä ja 20 vuoden, 5 %:n annuiteetista (`m1.py:34–36`) Light 1:n ketjun annuiteetiksi tulee noin **2,47–4,41 M€/v** ja Sataman noin **4,94–8,81 M€/v**. Nämä ovat samaa suuruusluokkaa kuin koko raportoitu option hinta. Siksi kokonaiskustannustulkinnassa pääoma ja pieni tuotantomäärä ovat keskeisiä; pelkkä varaston muuttuvan hinnan vertaaminen ostokaasuun ei riitä.

**Ostokaasun ”noin 65–75 €/MWh” on rajattava perusvuosiin ja low-kulmaan.** Koodin kaasuhinta on polttoaine + LNG-lisä + EUA (`v04.py:66`). Annetuilla luvuilla:

- 2024 low: \(57{,}44+64{,}8\times0{,}2016\approx70{,}50\) €/MWh;
- 2025 low: \(52{,}90+74\times0{,}2016\approx67{,}82\) €/MWh;
- high-kulmassa lisätään 20 €/MWh;
- kaasustressissä 96,78 €/MWh tai 153,23 €/MWh hinta on selvästi korkeampi.

Lämmöntuotannon kaasuvero tulee vielä päälle. Väite ei siis kata koko 144 tapauksen ruudukkoa, vaikka se on likimäärin oikea perusvuosien low-kulmassa.

**Kääntäjä päähavainnolle:** aineistossa osoitettu yksittäinen kääntäjä on **ketjun pääoman/avustuksen oletus**. Raportin oma taulukko kertoo, että 60 %:n avustuksella Satama-koossa P7 on jo halvempi kahdessa tapauksessa ja option hinnan alaraja on −0,1 M€/v. Näin ollen ”P7 on aina kalliimpi kuin P6c” ei pidä paikkaansa edes raportin omassa aineistossa. Sen sijaan ilman avustusta esitetyt vaihteluvälit ovat positiivisia. Light 1:n kaikkien tapausten kääntävästä yksittäisestä oletuksesta ei ole näyttöä; pyöristetty 0,0 M€/v ei myöskään riitä todistamaan tiukkaa positiivista erotusta.

### 4.2 K-TALVI v0.4

T7:n kumoaminen on raportin lukujen perusteella oikein:

- kaikki suhteet ovat alle 2;
- 2025 high -suhde 2 747/1 865 ≈ 1,47 allekirjoittaa lukitun alle 1,5:n kumoamisehdon.

Myös ”enintään 3 447 MWh” ja 0,9–1,4 GWh:n erot ovat laskennallisesti yhdenmukaisia: \(187\times18{,}434\approx3\,447\) MWh, ja taulukon erot ovat noin 0,882–1,435 GWh.

Sen sijaan palveluprosentit ovat tarkalleen:

- 110/187 = 58,8 %
- 123/187 = 65,8 %
- 84/149 = 56,4 %
- 102/149 = 68,5 %.

Raportin **55–68 %** alaraja on siis noin prosenttiyksikön liian alhainen; luvuista saadaan noin **56–68 %**. Palvelua menetetään 31,5–43,6 % tunneista, joten ”noin kolmannes” on karkea ja heikentää erityisesti kahta huonointa tapausta. Lisäksi `high_hours_served` tarkoittaa mitä tahansa yli `1e-6` MWh:n tuotantoa, ei erikseen täyden tehon palvelua (`v12.py:136–140`). Tässä aineistossa sähkömäärä palveluita tunteja kohden on kuitenkin lähellä moottorin nimellistehoa.

**Täysi alkuvarasto on keskeinen yksittäinen oletus.** 5 GWh polttoainetta vastaa enintään \(5\,000\times0{,}502=2\,510\) MWh moottorisähköä. P6c:n raportoitu kalleimpien tuntien sähkö, 1,53–2,25 GWh, mahtuu siis pelkän alkuvaraston energiamäärään. Tämä tukee raportin huomiota alkuvaraston merkityksestä, mutta ei yksin todista ajallista väitettä ”tammi–helmikuun kalliit tunnit ehtivät käyttää sen”.

Jos alkuvarasto olisi tyhjä, LNG-poikki-P6c:ssä ei olisi lainkaan täydennyslähdettä: `lng_ok` on epätosi eikä `prod` tuota (`v12.py:48,54,61–69,169–174`). Moottorisähköä ei silloin syntyisi, ja palveluosuus olisi 0 %. Tämä seuraa suoraan koodista, ei uudesta oletetusta ajosta. Suhde T7:ssä muuttuisi samalla määrittelemättömäksi, kun jakaja on nolla.

Sen sijaan raportin väitteet siitä, että syksyllä alkava tai toiselle talvelle jatkuva katko **kasvattaisi** eroa, ovat perusteltuja mutta ajamattomia vastafaktuaaleja. Niitä ei pidä esittää mallin osoittamina. Samoin 55–68 % on tämän keskihintaohjatun ajosäännön tulos, ei P6c:n varaston teoreettinen paras mahdollinen varmuussuoritus.

Hankeyhtiön yhtä hyvä varmuus on puolestaan ehdollinen ennakkokirjattuun oletukseen, että sen tuotanto on aina KE:n käytössä, kun varastossa on tilaa. Malli ei testaa toimitus- tai sopimus-riskiä.

---

## Löydökset vakavuusjärjestyksessä

### A — tulos väärä

Ei varmistettuja A-luokan löydöksiä annetusta aineistosta.

### B — tulos voi olla väärä tietyissä oloissa

1. **`v08.py:50–53,63–65,150–154,198–211` — alku- ja loppuvaraston arvostus ei yleisesti täsmää polttoaineen todelliseen painotettuun kustannukseen.**  
   Koodin ja alkuvarasto mukaan lasketun varastokustannuksen ero on \(S(v_1-v_0)\). Jos \(v_1<v_0\), se suosii P7:ää; jos \(v_1>v_0\), se epäsuosii. Alkuarvoa ei raportoida, joten suunta ja suuruus ovat auki. Koodi on kuitenkin poikkeaman 8 nimenomaisen kassavirtasäännön mukainen.

2. **`v12.py:54–55,68,84–86,127–130` — alkuvarasto arvostetaan LNG-hintaan myös PtX-tapauksissa.**  
   Tämä poikkeaa K-TALVI §2:n viittaamasta poikkeaman 8 ajosäännöstä. Koska `avg` ohjaa ansiojärjestystä ja sähköajon kynnystä, se voi muuttaa varaston kulutusta, kalleimpien tuntien sähköä ja T7-suhdetta. Vaikutuksen suuruutta ei voi päätellä ilman uutta poikkeama-ajoa.

### C — dokumentaatio, tulkinta tai rajaus

3. **`v08.py:48–53,80–91,140,150–154`; K-PÄÄTÖS-tulokset-p8.md §2.5 — q-pyyhkäisy ei eristä pelkän tuotantokynnyksen vaikutusta.**  
   Sama q muuttaa myös alkuvaraston arvoa, moottorien ajo ja loppuarvostusta. Lisäksi alkuarvo käyttää kaikkia kynnyksen alittavia tunteja, ei pelkkiä toteutuneita tuotantotunteja. Koko vuoden hinnan käyttö tekee myös ”ainoa tulevaisuustieto” -to teamuksen liian suppeaksi.

4. **`v12.py:61–70`; K-TALVI-tulokset-v0.4.md, havainto 4 — LNG-first-täydennys estää hankeyhtiön PtX-tuotannon kokonaan normaalitilassa.**  
   Toteutus ja raportti ovat tästä yhdenmukaisia, mutta ennakkokirjaus ei täsmennä PtX:n ja LNG:n prioriteettia. Tämä ei vaikuta LNG-poikki-tuloksiin.

5. **`v04.py:212–225`; `v08.py:164–166` — PtX-ketjun erillisiä FOM/VOM-kustannuksia ei lasketa.**  
   Jos niitä ei ole tarkoituskaan olettaa nolliksi, rajaus on dokumentoitu puutteellisesti ja suosii P7:ää. Aineistosta ei käy ilmi tarkoitus eikä euromäärä; toisaalta P6c:n nesteytys-/vastaanottopuute on jo kirjattu.

6. **K-PÄÄTÖS-tulokset-p8.md §2.1 — e-metaanin 11–25 €/MWh esitetään liian helposti polttoaineen ”hintana”.**  
   Se on varaston sähköperustainen kirjanpitoarvo, ei pääoman sisältävä kokonaishinta. Light 1:n ketjun annuiteetti on annetuilla parametreilla noin 2,47–4,41 M€/v. Saman kohdan ostokaasun 65–75 €/MWh koskee vain osaa ruudukosta.

7. **K-TALVI-tulokset-v0.4.md, havainnot 1–2 — palveluväli ja kausaaliset jatkoväitteet vaativat täsmennystä.**  
   Luvuista saadaan noin 56–68 %, ei 55–68 %; menetetty osuus on 31,5–43,6 %. Täyden alkuvaraston merkitys on ilmeinen, mutta syksyn alkamis- ja toisen talven vaikutuksia ei ole ajettu. Palveluprosentti on myös ajosäännön tulos, ei tekninen maksimi.

Lopuksi: `v10.fossil_gas`-funktiota ei ole aineistossa, joten en voi tarkistaa, sisältääkö `lng_price` jo kaasuveron. Jos sisältäisi, `v12.py:86` lisäisi sen lämpöajon ansiohintaan uudelleen; ilman funktiota en merkitse tätä virheeksi.
