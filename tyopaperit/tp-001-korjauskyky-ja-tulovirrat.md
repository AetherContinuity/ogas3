# TP-001 — Korjauskyky, tulovirrat ja niukkuuden tuoton allokointi

**Työpaperi, sisäinen.** Ei julkaisu eikä ennakkorekisteröinti. Kokoaa 28.11.2026 käsittelyn:
mitatut tulokset, avoimet mittaukset sekä tulkinnat, joita ei ole testattu. Merkinnät:
**[M]** mitattu ennakkokirjauksella, **[L]** lähteestä tarkistettu luku, **[A]** arvio, tulkinta tai
muistin varassa oleva tieto, jota ei ole tarkistettu tässä käsittelyssä.

Kirjoittanut Claude (Opus 5.5) Marko Ruotsalaisen kanssa käydyn keskustelun pohjalta. Mukana on
ulkoisten mallien (ChatGPT) arvioita. Niiden luvut on tarkistettu ennen käyttöä, ja virheet on
merkitty (§ 7).

---

## § 1 Lähtökysymys

Puuttuuko Suomesta korjauskykyyn tarvittava aineellinen ja institutionaalinen kapasiteetti, vai
puuttuuko toimija, jolla olisi yhtä aikaa valta, kannustin ja kyky käynnistää muutos?

Korpuksessa vastaus on jo olemassa, ja tämä käsittely päätyi siihen uudelleen:

- **CN-004** (*Distributed Optimisation Without a Common Function*): toimijat optimoivat omia
  mittareitaan, eikä kenelläkään ole yhteistä tavoitefunktiota. Kierteestä palautuminen vaatii
  politiikan korjauksen lisäksi institutionaalisen kapasiteetin palauttamista.
- **SM-007** (konvergenssilöydös): rakenteellinen epäonnistuminen ei synny resurssipulasta vaan siitä,
  ettei mikään mekanismi muuta tulevaa epäonnistumisriskiä yhdenkään toimijan nykyhetken
  päätöskustannukseksi.
- **CN-005:** mitä alemmalle kapasiteetti ehtii pudota ennen tunnistamista, sitä rajumpi pakottava
  tapahtuma korjaukseen tarvitaan.
- **DRD-06:** hystereesi ja *critical slowing down*. Palautumisaika pitenee ennen kriittistä
  kynnystä, ja se on mitattava varoitusmerkki.

Tämän käsittelyn tulkinta [A]: kapasiteettia on, mutta se ei yhdisty toiminnaksi. Toimijavaje
kuitenkin kuluttaa kapasiteettia ajan myötä, joten jälkimmäinen tilanne muuttuu vähitellen
ensimmäiseksi.

## § 2 Mitatut tulokset

| Kirjaus | Hypoteesi | Tulos | Arvo |
|---|---|---|---|
| Q-002 H1 [M] | NKT/as:n lasku on suomalainen, ei pohjoismainen | **tuettu** (poikkeama 1) | 2008→2025: FI −4,9 %, SE +11,2 %, DK +19,2 %; ero −20,1 pp |
| Q-002 H2 [M] | tuotannollinen nettoinvestointi (pl. asunnot, aseet) on pudonnut ≥ 1 pp | **kumoutui** | ka 2005–08 3,00 % → ka 2022–25 2,26 % BKT |
| Q-002 H3 [M] | Venäjän FDI-tuotto ≥ 25 % ensitulojen pudotuksesta | **kumoutui** | 13,5 % |
| Q-003 H1–H3 [M] | tuontikiellon kustannus siirtyi maidontuottajille | **tuettu** | hinta FI/EU −8,8 %, tilojen väheneminen kiihtyi 1,3 pp/v, määrä +5,2 % |
| Q-006 H1 [M] | ulkomaisten tytäryhtiöiden henkilöstöpaino kasvoi ≥ 10 % | **kumoutui** | +1,6 % (2010→2024) |
| Q-006 H2 [M] | ulkomaisen omistuksen osuus Suomen yritysten henkilöstöstä +2 pp | **tuettu** | 14,9 % → 22,5 % |

**Kumoutuneet tulokset kuuluvat kuvaan.** Kolme kuudesta puhuu yksinkertaista
rapautumiskertomusta vastaan. Tuotannollinen investointi ei romahtanut, vaan pudotus on valtaosin
asuntoja. Venäjän FDI-kanava on pieni. Tuotannon painopiste ei ole siirtynyt ulkomaille.

**Q-003:n paino on pieni.** Maito valittiin, koska siitä sai helposti mitattavan aineiston, ei
koska sillä on kansantaloudellista painoa. Ruotsin hinta laski 13 %, Suomen 17 %, ja kiintiöiden
päättyminen 2015 sekoittaa tulosta. Ruotsi-vertailu jätetään pois.

**Jälkikäteinen kuvaus Q-002:n sarjasta (ei testi)** [L, laskettu tulostiedostosta]:

| NKT/as | 2008→2015 | 2015→2019 | 2019→2025 |
|---|---|---|---|
| FI | −9,3 % | +7,8 % | −2,6 % |
| SE | +6,0 % | +3,0 % | +1,9 % |
| DK | +0,8 % | +7,0 % | +10,5 % |

Jäämä syntyi pääosin vuosina 2008–2015. Vuodet 2015–2019 osoittavat, että suunta kääntyi.
Väite, ettei Suomi pysty muuttamaan kehityskulkuaan, on siksi testaamaton (Q-005). Pysyvä
tasomenetys on havaittu.

## § 3 Avoimet mittaukset

| Kirjaus | Kysymys | Mittaushetki |
|---|---|---|
| Q-002 H4 | mikä erä joustaa, kun puolustusmenot kasvavat (kuvaileva) | ~2/2029 |
| Q-004 (+ poikkeama 1) | kasvattavatko datakeskusinvestoinnit BKT:ta enemmän kuin kansantuloa; H2:n kumoutuminen ei todista arvon jäämistä (cost-plus, laskutus pääkonttorimaan kautta) | ~12/2030 |
| Q-005 | palautuuko Suomi shokista B (2020–26) huonommin kuin shokista A (R_A ≈ 0,20) | syksy 2029–2031 |

**Mitattavissa nyt, ei kirjattu:** suorien sijoitusten tuotot ulkomaisille omistajille
(`ssij 12gu`, NII, 2013–) suhteessa Q-006:n omistusosuuden kasvuun. Tämä erottaa, onko omistuksen
kasvu tulovuotoa vai uutta pääomaa.

## § 4 Vuotokanavat

Kaksi erillistä kanavaa, joita mitataan eri mittarilla:

1. **Tuotanto ulos** (näkyy NKT:ssa). Salcomp: Nokian omistuksessa 1983–1999, myyty ruotsalaisilta
   omistajilta Lingyi iTechille 2019 hintaan 88 M€. Liikevaihto 2023 noin 1,25 mrd €, henkilöstö
   noin 25 000 [L]. Nokian Renkaat: 80 % henkilöautonrenkaista valmistettiin Venäjällä, ja
   korvaava tehdas rakennettiin Romaniaan (650 M€, 500 työpaikkaa) [L]. **Q-006 H1:** kanava ei ole
   kasvanut henkilöstöllä mitattuna vuoden 2010 jälkeen.
2. **Omistus sisään** (näkyy nettokansantulossa). Oura: suurimmat omistajat yhdysvaltalaisia,
   emoyhtiö Delawaressa 2/2026, listautumishakemus Yhdysvaltoihin. Noin puolet tuhannesta
   työntekijästä Suomessa, ja Ouluun jäävät Euroopan pääkonttori ja T&K [L]. HE 125/2025
   mahdollistaa veroneutraalin flip-järjestelyn myös ETA-alueen ulkopuolelle [L]. Supercell
   (Tencent) ja Rovio (Sega) [A]. **Q-006 H2:** kanava on kasvanut.

Irlanti on vertailukohta [L]: GNI* oli 55,4 % BKT:sta vuonna 2025, ja ero selittyy pääosin
T&K-tuonnin ja aineettoman omaisuuden poistoilla. Datakeskukset käyttävät 23 % Irlannin sähköstä,
ja niissä työskentelee suoraan noin 3 300 ihmistä (Bresnihan, HS 28.11.2026). Irlannissa
pääkonttorit laskuttavat Euroopan asiakkaat. Suomessa datakeskus on tyypillisesti konsernin
sisäinen palveluntuottaja (cost-plus, ks. SM-023). Irlannissa BKT paisuu, Suomessa resurssit
sitoutuvat ilman vastaavaa tilinpidon jälkeä.

## § 5 Venäjä-kanavat

Kirjaamatta jäi, mitä vientiosuus ei näytä [L ellei toisin merkitty]:

- **Energia:** maakaasusta 92 % oli venäläistä (2021), ja Venäjän osuus sähkön nettotuonnista
  oli 51 %. Venäjältä tuodun energian osuus kokonaiskulutuksesta laski 34 %:sta 7 %:iin kahdessa
  vuodessa. Suomen Pankin mukaan sähköntuonnin loppuminen oli suurin yksittäinen syy talven
  2022–23 hintapiikkiin.
- **Raaka-aineet:** puuta ja haketta tuotiin yli 8 milj. m³, josta Stora Enson osuus oli noin
  2 milj. m³ kuitupuuta. Raakapuun tuonti laski 2022 yli 60 %. Tuontihakkeesta yli 80 % oli
  venäläistä (2020).
- **Varallisuus:** Fortumin Venäjä-investoinnit olivat noin 6 mrd € vuodesta 2008, nettokassatappio
  noin 2 mrd € ja alaskirjaus 1,7 mrd €. Fortumin kokonaisvahinko oli 5,3 mrd €. Hanhikiveen
  suomalaiset omistajat pääomittivat noin 470 M€, joista Lahti Energia ~17, Imatran Seudun Sähkö ~9
  ja Haminan Energia ~9 M€. Pörssin laskelman mukaan suomalaisyhtiöiden tappiot olivat yli 4 mrd €.
- **Elintarvikkeet 2014:** Valion Venäjän-liikevaihto oli noin 400 M€ eli viidennes, ja Venäjä oli
  49 % Valion viennistä vuonna 2013.
- **Hyötyjät:** vaneri (ennen sotaa ~80 % maailman koivuvanerista tuli Venäjältä, Valko-Venäjältä
  ja Ukrainasta) ja metsänomistajat (puun hinta). Pakotteet vuotavat: venäläistä vaneria on tuotu
  Kiinan kautta EU:hun yli 1,5 mrd € edestä.
- **Q-002 H3:** FDI-tuottojen kanava on pieni. Vaikutus kulkee hintojen, raaka-aineiden,
  varallisuuden ja vaihtoehtoiskustannusten kautta, eivätkä ne näy kansantalouden tilinpidon
  tulovirroissa.

**Suomalainen erityispiirre** [A]: tappiot kulkivat omistusrakenteen kautta suoraan kansalaisille
ja paikallisille rakenteille. Reittejä on neljä: valtionyhtiö (Fortum → osingot), kuntien
energiayhtiöt Mankala-rakenteessa (Hanhikivi → kuntatalous), osuuskunnat (Valio →
tuottajahinnat) ja metsänomistajat. Tämä on konkreettinen muoto väitteelle, että kansalaisten
aseman heikkeneminen murentaa myös heitä edustavia järjestelmiä.

## § 6 Valtionyhtiöt ja valtio: kaksi vertailuparia

### 6.1 Fortum ja LKAB

- **Fortum–Google PPA** [L]: 22 vuotta, vuodesta 2028, 50 % Loviisan kapasiteetista 2030–2049.
  Loviisa tuottaa 10 % Suomen sähköstä. Fortumin mukaan laitos ei voisi jatkaa vuoden 2030 jälkeen
  ilman investointeja, joiden arvo on noin 1 mrd € vuoteen 2050 mennessä. Vuonna 2025 Fortum
  investoi Loviisaan noin 70 M€. Sopimus tukee 14 %:n RONA-tavoitetta (11,0 % LTM).
- **Tulkinta** [A]: miljardi 25 vuodessa on Fortumille hoidettavissa. Sopimus on hintariskin
  siirto, ei kyvyn puutetta. Tuottotavoitteella ohjattu valtionyhtiö, jonka tase kärsi Venäjä- ja
  Uniper-tappioista, myy perusvoimaa ulkomaiselle ostajalle. Suoraa näyttöä siitä, että se olisi
  ilman tappioita tehnyt toisin, ei ole.
- **Uusi ydinvoima** [L]: Fortumin mukaan ei mahdollinen ilman kumppaneita ja valtion tukea. VM:n
  mukaan itsenäiset sähkömarkkinat ovat tuottaneet hyviä tuloksia.
- **LKAB** [L]: 400 mrd kr 20 vuodessa (2020) ja alkuperäinen sähköntarve 70 TWh vuonna 2050.
  Kiirunan rautasieni on siirretty 2040-luvulle infrastruktuurin rajoitteiden takia, ja Gällivaren
  demonstraatiolaitoksen investointipäätös on lykätty. Riksrevisionen: valtio kantaa
  taloudelliset seuraukset.
- **Ero** [A]: LKAB käyttää sähköä kotimaisen malmin jalostamiseen kotimaassa, ja Ruotsin valtio
  ottaa riskin tietoisesti. Fortum myy puolet Loviisasta ulkomaiselle datakeskukselle. Ruotsin
  linja on hitaampi kuin julkisuuskuva, mutta se on teollisuuspolitiikkaa. Suomen linja on
  salkunhoitoa.

### 6.1b Fortumin ketju ja ohjausmekanismi (lisätty 28.11.2026)

| Vuosi | Tapahtuma [L] |
|---|---|
| 2007–08 | Venäjä-päätös. TE:n saaman muistion mukaan yritysostot suuntautuivat Venäjälle, koska strateginen liikkumatila oli rajallinen. Venäjä lupasi sijoitetulle pääomalle 14 %:n tuoton ja velvoitti korjaamaan voimalaitokset. Hallitus oli yksimielinen. TGC-10: ensin 29 % 0,8 mrd €:lla, myöhemmin yli 90 %. |
| 2013 | Suomen ja Ruotsin sähkönsiirtoverkot myytiin Carunalle, mikä toi yli 9 mrd € (Yle). |
| 2017–20 | Uniperin osakkeisiin käytettiin noin 7 mrd € Caruna-kaupan rahoista (Yle). |
| 2022 | Uniper myytiin Saksan valtiolle 0,5 mrd €:lla. Rauramon mukaan sijoitus oli 7,5 mrd €, osingot noin 0,9 mrd € ja nettokustannus vajaat 6 mrd €. Venäjän toiminnot otettiin haltuun. Omistajaohjausministeri Tuppurainen: Uniper-ostos on jälkikäteen vakava virhe. |
| 9/2026 | PPA Googlen kanssa tukee 14 %:n RONA-tavoitetta. |
| 11/2025 | Strateginen mittari: liukuvan 10 vuoden tuotantovolyymin suojattu osuus > 25 % vuoden 2028 loppuun mennessä. |
| 26.11.2026 | Johtoryhmä uudistetaan 1.2.2027 alkaen. Kolme liiketoimintayksikköä: Corporate Customers and Markets (johtajana Kati Levoranta, lakiasiainjohtaja vuodesta 2025), Consumer Solutions ja Generation (Mikael Lemström). Ryhmästä lähtevät Lundström, Strannegård, Ollus ja Albayrak. CCM on ollut olemassa vuodesta 2023 Generation-segmentin osana; uutta on, että se on nyt tuotannon rinnalla omana yksikkönään. |

**Tulkinta** [A]: kotimainen luonnollinen monopoli eli jakeluverkko myytiin, ja tuotto käytettiin
ulkomaiseen laajentumiseen, joka menetettiin. Kansalaiset maksavat siirtomaksuja verkosta, jonka he
ennen omistivat valtion kautta. Ohjausmekanismi on pysynyt samana: pääomalle vaaditaan tuottoa, ja
sitä haetaan sieltä, missä sitä luvataan (Venäjä 2008, Saksan kaasu 2017, datakeskusten pitkät
sopimukset 2026). Luku 14 % toistuu vuosien 2008 ja 2026 tuottotavoitteissa, mutta yhteistä lähdettä
ei väitetä. Uniperin jälkeen vaihtuivat johto ja strategia, mutta tuottovaatimus jäi. Kustannus on
kuitattu, mutta syy ei ole korjautunut.

**Hallitus ja omistaja** [L]: yhtiökokous 31.3.2026 valitsi uusiksi jäseniksi Mika Anttosen
(St1:n perustaja, 1 540 761 osaketta Keele Oy:n kautta) ja Emmanuelle Verger-Chabotin.
Puheenjohtaja Mikael Silvennoinen jatkaa. Hän perusteli 26.11.: "today's emerging opportunities can
become the core of Fortum's future." [A]: Hallitus toimii omistajan raameissa. Jos valtion
omistajaohjaus asettaa vain tuottotavoitteen, hallitus myy tuotantoa sille, joka maksaa varmimmin.
Kotimaiseen jalostukseen, CfD:hen tai Mankala-osuuksiin tähtäävä allokaatio vaatisi omistajan
ohjausta.

**Microsoft** [L]: yhteishanke vuodesta 2022 koskee hukkalämpöä. Kun alue on valmis, se kattaa noin
40 % Espoon, Kauniaisten ja Kirkkonummen noin 250 000 kaukolämmön käyttäjän tarpeesta. Microsoft
kertoo tehneensä Suomessa yli 200 MW:n sähkön PPA:t, mutta vastapuolta ei kerrota. Microsoftin ja
Fortumin välistä ydin- tai vesivoiman PPA:ta ei löytynyt. [A]: hukkalämpö on ainoa havaittu kohta,
jossa datakeskuksen sitoma sähkö tuottaa paikallista hyötyä kiinteistöveron ja rakennusvaiheen
lisäksi. Samalla perushyödyke sidotaan ulkomaisen yhtiön palvelinsalien käyttöön, eikä
riskinjako ole julkinen.

**Valtion kaksi roolia Google-hankkeessa** [L]:
- Neuvottelut alkoivat huhtikuussa 2024 pääministeri Orpon puhelusta, kun Googlen ylin johto oli
  ottanut yhteyttä pääministeriin. Neuvotteluja veti TEM:n alivaltiosihteeri Petri Peltonen.
  Kesällä 2025 hallituksen ilmoittama datakeskusten sähköveron kiristys muutti neuvottelujen
  tunnelmaa tilapäisesti. Peltosen mukaan 13 mrd € on ensimmäinen vaihe (HS 13.9.2026, ingressi).
- Omistajaohjausministeri Strand kertoi kuulleensa investoinneista vasta valmistelun
  loppuvaiheessa: VNK:n omistajaohjausosaston suunnalta asiaan ei liity poliittista valmistelua
  (Demokraatti 9/2026).
- Julkistuksessa Orpo sanoi, että sähkön riittävyydestä "on vakuutettu hyvin uskottavasti", ja
  kertoi samalla hallituksen valmistelevan kotitalouksille sähkön hintakattoa kriisien varalle
  (MTV 9/2026).
- Eduskunnan tarkastusvaliokunta (TrVM 10/2026 vp) linjasi Uniper-kaupan opiksi, että valtion
  enemmistöomisteisten yhtiöiden hallituksessa pitää aina olla valtion edustaja. Puheenjohtaja
  Ojala-Niemelä (sd.) vetosi tähän Google-sopimuksen osalta (Uusi Suomi 9/2026). Fortumin
  hallitukseen valittiin 2026 riippumattomia jäseniä.

[A]: Valtio neuvotteli noin 2,5 vuotta investoinnin isäntänä, mutta omistajana se ei osallistunut
valmisteluun. Juuri omistajana valtio olisi päättänyt Loviisan tuotannon kohdentamisesta.
Sisäpiirisäännöt ovat erottelulle pätevä peruste. Seurauksena kuitenkin kukaan ei edustanut
enemmistöomistajaa tuoton jaossa: PPA:sta päätti Fortumin hallitus tuottovaatimuksensa
perusteella, ja valtio esiintyi julkistuksessa sopimuksen puolesta. Hintariski jää kotitalouksille
ja valtiolle, siitä kertoo hintakatto, ja tuotto on sidottu ostajalle 22 vuodeksi.
Avoinna: oliko Loviisa osa TEM:n neuvottelupakettia, ja kuka sen toi mukaan. Saatavilla on vain
HS:n jutun ingressi.

**Jatkumo: Caruna, Uniper, Google** (lisätty 2.12.2026) [L]:
- **Caruna.** Fortum myi Suomen sähkönjakelun 12.12.2013 Suomi Power Networksille 2,55 mrd eurolla.
  Ostajina olivat Borealis (OMERS), First State ja suomalaiset eläkeyhtiöt. Fortum kirjasi myyntivoittoa
  1,9 mrd €, ja Ruotsin jakelu myytiin 2014 (6,6 mrd €). Verkon markkinaosuus Suomessa oli noin 20 %.
- **Uniper.** Fortum sijoitti Uniperiin noin 7–7,5 mrd € ja sai siitä osinkoina noin 0,9 mrd €.
  Saksan valtio lunasti osuuden 2022 noin 0,5 mrd eurolla. Rauramon mukaan kustannus oli
  "vajaa kuusi miljardia" (Verkkouutiset 21.9.2022). Fortumin 8 mrd euron hätärahoitus palautettiin.

[A]: Kolmessa kaupassa on sama kaava. Kotimaista, vakaasti tuottavaa infrastruktuuria muutetaan rahaksi
tai riskiksi pääoman tuottotavoitteen nimissä, ja valtio-omistaja hyväksyy päätöksen. Caruna myi
monopolin kassavirran. Uniperissa samat rahat ja enemmän sijoitettiin ulkomaiseen fossiiliriskiin.
Google-PPA myy Loviisan hinnannousun ulkomaiselle ostajalle 22 vuodeksi. Ero aiempiin on se, että
Google-hankkeessa valtio ei ollut passiivinen: se neuvotteli itse, mutta isäntänä eikä omistajana.
Kaava on havainto kolmesta tapauksesta, ei testattu väite. Vastaesimerkkejä, kuten Loviisan
käyttöiän jatkoa, ei ole käyty läpi.

**Seuranta:** Q-007 (`ennakkorekisteroinnit/fortum-allokointi/`).

### 6.2 Puola ja Suomi

- **Kehitys** [L]: Puolan BKT/as (PPS) oli 44 % EU:n keskiarvosta 1995 ja 81 % 2025. Suomi on yksi
  viidestä EU-maasta, joissa BKT/as 2025 on alle vuoden 2019 tason, ja Suomen yksilöllinen kulutus
  laski 2 pp suhteessa EU:hun.
- **Ydinvoima** [L]: valtion omistama PEJ, kolme AP1000-reaktoria (3,75 GW, noin 42 mrd €). Valtio
  kattaa noin 30 % pääomana, takaa koko velan ja tarjoaa 40 vuoden kaksisuuntaisen CfD:n. EU
  hyväksyi tuen ennätysajassa. EU:n sääntely ei siis estä valtion tukea, vaan ero on kotimainen
  valinta.
- **Puolustus** [L]: 4,8 % BKT:sta 2026 (2,2 % 2022). Alijäämä 6,5 % BKT:sta 2026.
- **2014** [A, muistin varassa]: Puola rakensi Świnoujścien LNG-terminaalin (2016) ja Baltic Pipen
  (2022) irtautuakseen venäläisestä kaasusta. Suomi teki samaan aikaan Hanhikiven
  Rosatom-sopimuksen, ja Fortum kasvatti Venäjä-panostustaan.
- **Rajoitukset:** kuroutuva talous kasvaa luonnostaan nopeammin, Puolalla on oma valuutta, ja
  Puola on EU:n suurin nettosaaja. Tasoja ei voi verrata, vain päätöksiä.

## § 7 Niukkuuden tuoton allokointi

Fyysistä sähköä ei ohjata. Elektronit menevät kulutukseen, ja ainoat välineet ovat liittymäjärjestys
(TEM043:n etusijamenettely) ja verkon mitoitus. **Tuotto ja hintariski ohjautuvat sopimuksilla:**

| Malli | Kuka saa niukkuuden tuoton, kun hinta nousee |
|---|---|
| PPA (Fortum–Google) | ostaja. Kiinteä hinta toimii samalla vakuutuksena hinnannousua vastaan, jota ostaja itse aiheuttaa |
| Kaksisuuntainen CfD (Puola) | valtio tai kuluttajat. Ylijäämä palautuu |
| Mankala (TVO, Kemijoki) | omistajat. Riippuu siitä, keitä omistajat ovat: kotimainen teollisuus vai datakeskusyhtiö |
| Alkuperätakuu (GoO) | takuun ostaja saa ympäristöarvon. Suomalaisille kuluttajille jää jäännösjakauma |

Julkinen keskustelu käsittelee, riittääkö sähkö. Kuka saa tuoton, on jäänyt käsittelemättä.

**Alkuperätakuut** (lisätty 28.11.2026) [L ellei toisin merkitty]: Fingridin mukaan 95 % Suomen
uusiutuvasta sähköntuotannosta on alkuperätakuilla varmennettua. Takuiden hinta on 1–2 €/MWh
(Wood Mackenzie; vuoden 2023 alussa 7–8 €/MWh), ja pohjoismaisen vesivoiman vuoden 2024 takuut
olivat Veytin mukaan noin 0,20 €/MWh (3/2025). Rahallisesti erä on pieni suhteessa sähkön hintaan.
Sen merkitys on kirjanpidollinen [A]. Takuu myydään erillään sähköstä, ja kun ulkomainen ostaja peruu
sen, ostaja saa ilmoittaa sähkönsä uusiutuvaksi. Suomalaisen kuluttajan ilmoitettu jäännösjakauma
muuttuu fossiilisemmaksi kuin Suomen tuotanto todellisuudessa on. Datakeskusten väitteet
"100 % uusiutuvasta" nojaavat tähän kirjanpitoon. Laki on muuttumassa: HE 253/2026 vp, voimaan
pääosin 1.1.2027 [L], käsittelee myös jäännösjakaumaa. Sisältöä ei ole tarkistettu. Avoin
kysymys: kuinka suuri osa suomalaisista takuista viedään ja kuinka suuri osa perutaan Suomessa.
Fingrid on rekisterin ylläpitäjä.

**Miksi tuoton jako sivuutetaan** [A]:
1. **Hiljaisuus palvelee lähes kaikkia.** Hallitus haluaa investointeja, kunnat kiinteistöveroa,
   tuottajat varmaa tuloa ja datakeskukset sähköä ja vakuutusta.
2. **Kysymys ei kuulu kenellekään** (CN-004). Investoinnit kuuluvat TEM:lle, talous VM:lle,
   omistajaohjaus VNK:lle, liittymät Fingridille ja Energiavirastolle.
3. **Kustannus näkyy jo, mutta kukaan ei kanna sitä päätöshetkellä** (SM-007). *Korjattu 28.11.2026:*
   alkuperäinen versio väitti, että niukkuuden tuotto on nyt nolla. Se ei pidä paikkaansa.
   Pohjoismainen systeemihinta oli 39,7 €/MWh vuonna 2025 ja 82,4 €/MWh vuonna 2026 (toteutunut ja
   ennuste, LSEG 5/2026) [L], ja hydrologinen vaje oli −24,3 TWh maaliskuussa 2026 [L]. Suomen
   aluehintaa ei ole tarkistettu. Fortum–Google-sopimus tehtiin 9/2026, jolloin niukkuus oli jo
   näkyvissä. Mekanismin kuvaus muuttuu: kyse ei ole siitä, että kustannus olisi vasta
   tulevaisuudessa, vaan siitä, ettei mikään toimija joudu kantamaan sitä sopimusta tehdessään.
4. **Selitys on rakenteellinen eikä etupohjainen.** PPA ei palvele edes valtion etua Fortumin
   omistajana, koska hinnannousun tuotto jää Googlelle eikä tule osinkoina valtiolle.

## § 8 Muuta käsittelyssä noussutta

- **Euro ja pakottava mekanismi** [A]: markka-aikana valuutta ja korot pakottivat korjaukseen,
  eikä euroalueella ole vastaavaa pakkoa. Suomessa korkoshokki oli 2022 euroalueen suurin,
  koska uusien asuntolainojen korot nousivat 3,91 pp marraskuusta 2021 [L]. Suomen Pankissa
  näyttö kulutusvaikutuksen voimistumisesta on rajallinen [L].
- **Irlannin korjaus tuli fyysisestä verkkorajasta, ei poliittisesta päätöksestä:** Dublinin
  seudun uudet datakeskukset keskeytettiin, kun verkko ei kestänyt [L, HS]. Suomessa vastaava
  kohta on liittymäjono.
- **Telakat** [L]: Meyer Turku työllistää noin 2 000 työntekijää ja alihankkijoineen noin 13 000.
  Liikevaihto oli 2,1 mrd € vuonna 2025 ja oikaistu liikevoittomarginaali 5,0 %. Ala on syklinen ja
  ulkomaisessa omistuksessa, ja osa riskistä on Finnveran kautta valtiolla.
- **Siirtohinnat** [L]: Energiaviraston mukaan siirtohinnat ovat reaalisesti vuoden 2020 tasoa
  alempana. Itä-Suomessa ne voivat nousta 50 % säävarmuusvelvoitteen takia, joka on kotimainen
  päätös.
- **Futuurit** (WEM): vain systeemihinnan sopimus (NSBY) on markkinan odotus. EPAD-sopimuksissa ei
  ole rahoitusosapuolia. PPA-volyymit eivät näy pörssihinnassa, joten indikaattori kuvaa
  jäännösmarkkinaa.

## § 9 Ulkoisten mallien virheet (tarkistettu)

- ChatGPT: kotitalouksien oikaistu tulo 2015–2023 "+12,6 %". Oikea luku on +7,1 %.
- ChatGPT: alijäämä 2025 "9,6 mrd €". Oikea luku on 10,7 mrd € (3,8 % BKT:sta).
- ChatGPT: tuottajamäärä väheni "yli puolella" H3-jaksolla. Puolittuminen koskee jaksoa 2008–2019,
  ei H3-jaksoa.
- ChatGPT:n Q-006-katselmointi löysi kaksi aitoa virhettä: saumalippu ei muuttanut tulosta, ja
  hypoteesi oli muotoiltu kausaalisesti. Molemmat korjattiin ennen lukitusta.

## § 10 Seuraavat askeleet

1. Kirjaus: FDI-tuotot ulkomaisille omistajille vs Q-006:n omistusosuus (§ 3).
2. Päätöksenteon riskiarvio (Fortum Krimin jälkeen, Hanhikivi 2014, vaihtuvakorkoinen velka)
   aloitetaan vasta Q-005:n tuloksen jälkeen, jotta selitys ei muotoudu ennen mittausta.
3. Tuoton allokointi omana kirjauksenaan: PPA-, Mankala- ja CfD-volyymit sekä niiden osuus
   suomalaisesta perustuotannosta. Aineistolähde on vielä selvittämättä.
4. Datakeskusten arvonlisä per TWh, kun TEM040-rekisteri antaa kulutuksen (Q-004 poikkeama 1).
5. Q-008 (`ennakkorekisteroinnit/fortum-nakyvyys/`): mittaa, tekeekö CCM:n eriyttäminen
   1.2.2027 pitkän myynnin näkyväksi raportoinnissa (volyymi, kesto, vastapuolet). Q-007 mittaa,
   laajeneeko pitkä myynti. Yhdessä ne erottavat institutionalisoinnin ja näkyvyyden.

## Lähteet

Ennakkokirjaukset ja tulokset: `ennakkorekisteroinnit/nkt/`, `venaja-ketju/`, `datakeskus-nkt/`,
`palautuminen/`, `vuotokanavat/`. Tilastokeskus PxWeb (ntp 15a9, 15ae, 15af, 15ah; ssij 12gu; stu;
ulkoy), Eurostat (nama_10_gdp, nasa_10_nf_tr, nama_10_pe, apri_ap_anouta), Luke (maitot, tuohin).
Verkkolähteet on haettu 28.11.2026: Fortum (PPA-tiedote 9.9.2026, Loviisan investointiohjelma),
World Nuclear News, Yle, Kaleva, Kauppalehti/Oura, CSO Ireland (ANA 2025), HS 28.11.2026
(Irlanti), HS 13.9.2026 (Sajari, Google-neuvottelut), Demokraatti, MTV ja Uusi Suomi 9/2026,
TrVM 10/2026 vp, Fortum (pörssitiedote 12.12.2013, sähkönjakelun myynti), Yle (Uniper 9/2022, Ruotsin jakelu 2014),
Verkkouutiset 21.9.2022 (Rauramo), Kaleva 9/2022, Riksrevisionen 2025 (LKAB), Notes from Poland, Polskie Radio, Euroopan komissio (SA.109707),
Tilastokeskus (energia 2021–2023), Suomen Pankki, Finnvera, Luke, Metsäteollisuus, VM
(EU-nettomaksu), Energiavirasto.
