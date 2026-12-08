# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/k-paatos-p10-11-hankeyhtio-pyynto.txt",
 "pyynto_sha256": "112b623b77aebf54150aec7b2d54bae3b4b087f08f7fb1166cc638e6a57ae6d8",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-08T19:24:05+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 26333,
  "completion_tokens": 34814,
  "total_tokens": 61147,
  "completion_tokens_details": {
   "reasoning_tokens": 29520
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 26112
  }
 },
 "hinta_usd": 0.4008
}
```

## Yhteenveto

Kysymysten 1 ja 3 osalta laskentaketju on pääosin oikein: SPV:n ja VolagHyn lämpö hinnoitellaan vain kerran, SPV:n pääoma jää pois KE:n kustannuksista ja pudotusvertailun pääoma on symmetrinen. En löytänyt uutta A-tason laskentavirhettä.

Suurin tulkinnallinen ongelma on jo tunnettu vastaanottojärjestys: se määrää lähes kokonaan sen, kumpi kärsii kesän ylitarjonnasta. Se voi siirtää hankeyhtiöltä VolagHylle noin 11–45 GWh/v hylättyä lämpöä, mutta sen vaikutus KE:n pudotuskustannuksiin on paljon pienempi kuin VolagHyn raportoitu 5–31 M€/v.

Tarkkoja tulosminimejä ja -maksimeja en voi todentaa, koska aineistossa on vain parametrien snapshot, ei JSON-tulostaulukoiden rivejä.

## 1. Hankeyhtiön lämpö, kaasu ja KE:n pääoma

### PtX-lämpö maksetaan täsmälleen kerran

- `v04.py:102–116` lisää PtX-lämmön pakkotuotantoon ja kirjaa verkkoon menneen määrän `ptx_heat_delivered_mwh`. Lämpö itsessään ei lisää `A`:han kustannusta.
- Hylätty matalalämpöinen osuus ja verkon kapasiteettiin ylittävä osuus kirjataan `reject`-funktiossa, `v04.py:85–91,103–110`.
- KE:n lämpömaksu lisätään vasta lopussa:
  - `v10.py:60`: `h * sim["ptx_heat_delivered_mwh"]`
  - `v11.py:45`: sama lisäys sekä VolagHyn `vh * ext`.

Näin ollen **vain absorboitu lämpö maksetaan, hylätystä ei makseta, eikä absorbedusta lämmöstä tule toista veloitusta**. Tämä on yhdenmukainen poikkeaman 10 kanssa, jossa hylätty lämpö erikseen raportoidaan.

### Kaasu on hinnoiteltu g:llä ilman erillistä LNG-lisää tai EUA:ta

- `v10.py:34–39` korvaa maakaasun hinnan arvolla `g` ja nollaa `lng_delivery_premium_eur_mwh` sekä `natural_gas_co2_t_per_mwh`.
- Tämän jälkeen `v04.py:66–67` muodostaa moottorien kaasukustannuksen ilman LNG-lisää ja päästöoikeutta. Lämmöntuotannon kaasuvero lisätään edelleen `gas_heat`:iin.
- Sähköajossa käytetään samaa `g`:tä ilman lämmöntuotannon kaasuveroa, kuten v04:n muussakin laskennassa, `v04.py:172–180`.
- Skenaariohinta `g` itsessään johdetaan fossiilisesta LNG-pariteetista päästöoikeuksineen, `v10.py:42–44,85–92`. P11:ssä käytetään pelkkää pariteettia, `v11.py:72`.

Kun `gas_mult = 1`, SPV- ja P6c-tilojen moottorien polttoainehinta on siten sama ennen PtX-lämmön aiheuttamia ajomuutoksia. Tämä tukee raportin tulkintaa, jonka mukaan pariteetin hyöty tulee pääasiassa lämmöstä eikä kaasun hinnasta. Raportin väitettä täsmälleen samasta polttoaineenkulutuksesta en voi tarkistaa ilman tulosrivejä.

### `fixed_costs("P6c", ...)` sisältää oikeat KE:n erät eikä SPV:n pääomaa

Kutsut ovat `v10.py:58` ja `v11.py:43`. Ne sisältävät:

- moottorien pääoman ja kiinteät kulut yksiköiden perusteella, `v04.py:195–197,259–261`;
- LNG-varaston annuiteetin, `v04.py:198–204`;
- hakekattilan pääoman ja FOM-kulut, `v04.py:226–230`.

PtX-ketjun pääoma, sähkökustannus ja v04:n omaa kaasua koskeva hyvitys jäävät pois, koska ehto on `b in k.PTX`, `v04.py:212–225`, eikä `P6c` kuulu joukkoon `PTX`, `run_k_paatos.py:82`. Näin myös P7:n yksikköjoukolla tehty kutsu käyttäytyy oikein.

VolagHy lisää P11:ssä vain tekstimuotoisen puuttuvan hinnan merkinnän, `v04.py:255–256`; sillä ei ole numeerista vaikutusta. Varsinainen hinta lisätään `v11.py:44–45`. Olemassa olevien laitosten yhteiset kiinteätkulut-puutteet ovat samat kaikissa tiloissa.

**Johtopäätös:** tässä ei ole havaittavaa P7:tä tai VolagHyta suosivaa pääoman lisäystä tai P6c:tä suosivaa puutetta.

## 2. VolagHyn absorptio ja vastaanottojärjestyksen merkitys

### Absorboitu määrä lasketaan tuntitasolla oikein

VolagHyn vakioteho on `640000 / 8760 = 73,059 MW`, `run_k_paatos.py:112–113`. Joka tunnilla:

- otettu määrä on `min(73,059 MW, jäljellä oleva kysyntä)`, `v04.py:106–114`;
- ylittävä osuus kirjataan VolagHyn hylätyksi;
- kuukausittaiset absorptiot summataan `v11.py:44`;
- maksu kohdistuu tähän absorboituun määrään, ei tarjottuun 640 GWh:n vuosimäärään, `v11.py:45`.

Koska VolagHy on PtX:ää edellä, sen absorptio on riippumaton SPV:n läsnäolosta. Täysi- ja `spv_pois`-tilojen VolagHy-lämmön pitäisi siis olla samat.

### Järjestys selittää lähes koko hankeyhtiön 37–48 %:n menetyksen

Järjestys syntyy `v04.py:99–105`: ulkoinen VolagHy-lämpö lisätään `must`-listaan ensin ja PtX vasta sen jälkeen.

Olkoon:

- \(R_0\) SPV:n hylkäys ilman VolagHyta;
- \(R_V\) SPV:n hylkäys VolagHyn kanssa;
- \(D=R_V-R_0\).

Jos PtX otettaisiin ensin, SPV:n toimitus kasvaisi määrällä \(D\) ja VolagHyn toimitus pienenisi samalla määrällä. Yhteenlaskettu hyödyksi otettu ulkoinen lämpö ja KE:n oma tuotanto eivät muuttuisi; vain hylkäyksen ja ostolämpömaksujen jakautuminen muuttuisi.

Raporteista saatava suuruusluokka:

- P11:ssä SPV:n hylkäys VolagHyn kanssa on 11–45 GWh/v.
- P10:ssä ilman VolagHyta vastaava hylkäys on vain 0,1–2,0 GWh/v.

Tarkka \(D\) on laskettava P11:n `taysi`- ja `volaghy_pois`-tilojen erona; koodi tuottaa siihen tarvittavat kentät, `v11.py:86–90`, mutta niiden arvoja ei ole annettu. Raporttien perusteella **suurin osa 11–45 GWh/v:stä on järjestyksen kohdentamaa hylkäystä, ei järjestyksestä riippumatonta VolagHyn aiheuttamaa tuotannon katoamista**.

Vaikutukset:

- **SPV:n lämpötulo:** muutos on \(hD\), eli ääripäiden suuruusluokkana noin 0,05–1,1 M€/v. Toteutuneita hinta–määrä-pareja ei voi päätellä raportin min–max-luvuista.
- **KE:n täyden tilan kustannus:** PtX-ensin-järjestys muuttaisi sitä määrällä \((h-vh)D\). Koska hinnat ovat 5–25 €/MWh ja \(D\) on enintään noin 45 GWh/v, vaikutus on enintään noin **0,9 M€/v**.
- **Pudotuskustannukset:** sama enintään noin 0,9 M€/v:n muutos siirtyy myös `tila − täysi`-eroihin. Se voi olla merkittävä suhteessa SPV:n enintään 1,7 M€/v:n pudotukseen, mutta ei yksinään selitä VolagHyn 5–31 M€/v:n pudotushintaa.

Näin ollen havainto **“VolagHy vie hankeyhtiöltä 37–48 %” ei ole robusti fyysinen kilpailutulos vaan VolagHy-ensisijaisuuden allokointitulos**. Sen sijaan havainto kesän kokonaisylitarjonnasta ja tarpeesta sopia toimitusjärjestyksestä säilyy.

## 3. Onko pudotusvertailu symmetrinen?

Kyllä, ennakkokirjauksen määrittelemällä tavalla.

- Sama `size` ja sama moottori-/varastokokoonpano käytetään kaikissa neljässä tilassa, `v11.py:73–79`.
- `fixed_costs` kutsutaan joka tilassa strategialla `P6c`, `v11.py:43`. VolagHy ja PtX-yksikkö eivät muuta sen numeerista pääomakustannusta.
- `engA` on sama, koska moottorit eivät muutu tilojen välillä.
- SPV:n poistuminen vaihtaa moottorien kaasun SPV-hinnasta fossiiliseen LNG:hen, `v11.py:33–40`. Tämä on tarkoituksellista, koska ennakkokirjauksessa SPV-solmu sisältää sekä lämmön että kaasun. LNG-pariteetilla hintataso on muuten sama.
- Pudotuksen hinta lasketaan oikein pyöristämättömistä arvoista: `(r["A"] - full) * demand / 1e6`, `v11.py:80–85`.

Vertailu ei siis anna millekään tilalle erilaista KE:n pääomaa eikä hinnoittele pudotusta siten, että SPV:n tai VolagHyn investoinnit olisi ensin lisätty ja sitten jätetty hukkapääomaksi. Se ei myöskään ole vaihtoehtoinen kokonaisuudistussuunnittelu ilman solmuja; juuri tämä kiinteän korvauskaluston oletus on tärkeä tulosten tulkinnassa.

## 4. Ennakkokirjausten noudattaminen ja raporttien tukema tulkinta

### Pääosin noudatettu

Ruudukot ja tilat vastaavat dokumentaatiota:

- P10: 384 yhdistelmää, q 40/60 %, hinnat ja kaasukertoimet sekä P6c-/paras-polttava-vertailut, `v10.py:22–26,77–104`.
- P11: 288 yhdistelmää, q 60 %, LNG-pariteetti, neljä solmutilaa ja molemmat lämmön hinnat, `v11.py:22–27,66–92`.
- P11 tuottaa ennakkokirjauksen vaatimat SPV:n lämpömäärät, hylkäyst ja lämpötulot sekä VolagHyn hylkäyst, öljyn ja vajeen, `v11.py:84–92`.

Raporttien pääväitteiden ehdollisuus on pääosin esitetty oikein:

- P10:n 0–4 M€/v etu koskee LNG-pariteettia; 1,5-kertaisella kaasuhinnalla osa tapauksista menee raportinkin mukaan P6c:n yli.
- VolagHyn 5–31 M€/v koskee halpaa 5–15 €/MWh lämpöä. Jo 25 €/MWh hinnalla taulukossa on negatiivinen pudotushinta, joten riippuvuus ei ole yleispätevä kaikilla hinnoilla.
- VolagHyn ja SPV:n roolien ero on mallin sisällä loogisesti yhteensopiva: VolagHy korvaa noin 608 GWh/v, kun taas SPV on VolagHyn jälkeen paljon pienempi lisäys.

### Tarkennettavat raportointikohdat

1. **P10:n 25–62 €/MWh:n kääntöhinta on osin ekstrapolaatio.**  
   Ruudukko päättyy 25 €/MWh:hen, `v10.py:24,91–104`. Mallissa kustannus on h:n suhteen täsmälleen lineaarinen, koska h ei vaikuta ajotunteihin, lämpömäärään tai dispatchiin. Kääntöhinta voidaan siis johtaa riveistä, mutta yli 25 €/MWh:n arvot eivät ole interpolointia. `v10.py` ei myöskään laske tai kirjaa kääntöhintaa erikseen. Ilman JSON-rivejä raportin 25–62 €/MWh -väliä ei voi todentaa.

2. **P11:n kilpailun hinta olisi syytä erottaa raakahylkäyksestä.**  
   Ennakkokirjauksen mittari on lämpötuloero `taysi` versus `volaghy_pois`. Jos raportin 11–45 GWh/v on pelkkä täyden tilan `spv_rejected`, siihen sisältyy myös se 0,1–2,0 GWh/v, joka hylätään ilman VolagHytakin. Tällöin VolagHylle attribuoitu menetys ja “lämpötulo pienenee samassa suhteessa” ovat lievästi yläkanttiin. Annetusta aineistosta ei käy ilmi, kumpaa laskutapaa prosenttien muodostamisessa on käytetty.

### Mikä oletus kääntäisi päähavainnot?

Yhteinen ratkaiseva oletus on, että **ulkoinen lämpö on KE:lle nettohalpaa korvaavaa lämpöä, eikä sen hankintaan liity muita KE:n kustannuksia tai yhtä edullista korvaavaa lämmönlähdettä**.

- **P10:** sama varmuus ei itsessään tuota säästöä; säästö syntyy syrjäytetyn tuotannon ja lämpömaksun \(hQ\) erotuksesta. Jos h ylittää tapauskohtaisen kääntöhinnan tai KE joutuu maksamaan SPV:lle kiinteän vuosimaksun, joka ylittää raportoidun 0–4 M€/v edun, etu katoaa. Tämä on erityisen olennaista, koska SPV:n kannattavuutta ei laskettu.
- **VolagHy:** 5–31 M€/v edellyttää, että noin 608 GWh/v toimitus korvataan vain mallin nykyisellä KE:n kalustolla ja rajatulla SPV:llä. Yhtä halpa korvaava lähde pienentäisi pudotushintaa oleellisesti. Pelkkä hinta voi myös kääntää merkin, kuten 25 €/MWh:n taulukkorivi jo osoittaa.
- **Vastaanottojärjestys ei ole tämä yhteinen pääassio:** se kääntää ennen kaikkea 37–48 %:n SPV-menetyksen ja sen lämpötulovaikutuksen, ei koko VolagHyn pudotushavaintoa.

## Löydökset vakavuusjärjestyksessä

Ei uusia A-tason löydöksiä.

1. **B — SPV:n ajotuntimäärä ei välttämättä ole tasan q %**  
   **Paikka:** `v10.py:47–50`; käytössä myös `v11.py:68`.  
   **Ongelma:** koodi valitsee kaikki tunnit, joiden hinta on `<=` kvantiilikynnys. Yksikäsitteisillä hinnoilla valikoituu `int(q*n)+1` tuntia; kynnystasolla olevat samanhintaiset tunnit voivat kasvattaa määrän paljonkin yli q:n.  
   **Vaikutus:** lisätunnit lisäävät SPV:n lämpöä ja mahdollisesti hylkäystä. Matalalla h:lla tämä suosii helposti P10:tä, korkealla h:lla vaikutus voi olla päinvastainen. Aineistosta ei käy ilmi, esiintyikö kynnystason hintatietoja, joten toteutunutta virhettä ei voi määrällisesti todeta.

2. **B — VolagHyn 640 GWh/v muuttuu karkausvuonna**  
   **Paikka:** `run_k_paatos.py:112–113`; sama `pts` käytetään molemmilla hintavuuosilla `v11.py:61–68`.  
   **Ongelma:** vuosimäärä jaetaan aina 8760:lla, mutta tunnit lasketaan aineiston todellisen pituuden mukaan. Jos sarjassa on 8784 tuntia, tarjottu määrä on 641,753 GWh eikä 640 GWh.  
   **Vaikutus:** yli 0,27 % lisää tarjottua lämpöä. Halvalla lämmöllä tämä suosii lievästi VolagHy-tilaa ja voi suurentaa sen pudotushintaa; korkealla hinnalla suunta voi kääntyä. Lämpömaksun yläraja lisämäärästä olisi 1,753 GWh × 25 €/MWh ≈ 0,044 M€, joten kyse on pienestä korjaustarpeesta.

3. **C — P10:n kääntöhintaraportointi ei erota interpolointia ekstrapolaatiosta**  
   **Paikka:** `v10.py:24,91–104`; `K-PAATOS-poikkeama-10.md § 4`; `K-PAATOS-tulokset-p10.md § 2.2`.  
   **Ongelma:** hinnat yli 25 €/MWh ovat välttämättä ruudukon ulkopuolista ekstrapolaatiota, eikä kääntöhintaa ole tulostettu erikseen.  
   **Vaikutus:** ei strategiaa suosivaa laskentavaikutusta, mutta 25–62 €/MWh -välin toistettavuus ja tulkinnan varmuus jäävät raportista liian vahvoiksi.

4. **C — P11:n kilpailumenetys ja hylkäys eivät ole täsmälleen sama mittari**  
   **Paikka:** `v11.py:86–90`; `K-PAATOS-poikkeama-11.md § 3`; `K-PAATOS-tulokset-p11.md § 3.3`.  
   **Ongelma:** ennakkokirjattu mittari on toimitetun lämmön ja lämpötulon muutos tilojen välillä. Raportin sanamuoto voi sen sijaan tulkita täyden tilan koko hylkäyksen VolagHyn aiheuttamaksi.  
   **Vaikutus:** jos näin on laskettu, SPV:n haitta on hieman yliarvioitu, koska perushylkäys ilman VolagHyta jää erottamatta. Suurempi, jo tunnettu ja raportoitu tulkinnanvaraisuus on kuitenkin itse vastaanottojärjestys.
