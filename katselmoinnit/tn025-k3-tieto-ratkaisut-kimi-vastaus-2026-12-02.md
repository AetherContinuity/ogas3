# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/tn025-k3-tieto-ratkaisut-kimi-pyynto.txt",
 "pyynto_sha256": "b7f9fb4f60344cf2102a514a70d4f83823358883ceb782adc6ebbc58d4e7b991",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-02T21:57:43+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 23457,
  "completion_tokens": 37550,
  "total_tokens": 61007,
  "completion_tokens_details": {
   "reasoning_tokens": 29403
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 23296
  }
 },
 "hinta_usd": 0.4224
}
```

Validaattorin `validoi_tieto.py` lähdekoodia ei ole annettu, joten sen osalta hyväksyntä perustuu tehtävässä kuvattuun toteutukseen ja on ehdollinen alla oleville testeille. `CONTRACT.md`:n rivinumeroita ei ole aineistossa; viittaan siksi sen §-kohtiin.

## 1. Ratkaisut P1–P7

| Kohta | Ratkaisu | Perustelu |
|---|---|---|
| **P1 Polkujuuri** | **SOPIMUSMUUTOS; toteutettu ACI-Geno-juuri hyväksytään.** | Sopimuksen §2:n repokuvaus oli virheellinen. Kerääjän `--repo-juuri` ja siihen liittyvät `tieto/...`-polut ovat oikein ACI-Genon juuressa (`era5_tuntisarja.py:77,83–88`). `tn-025-scenario-lab` on alihakemisto, ei vaihtoehtoinen moduulijuuri. |
| **P2 Julkaisuobjekti** | **SOPIMUSMUUTOS; kenttärakenne hyväksytään.** | Toteutuksen `luokka`, `lahdeviite` ja `lisenssi` täyttävät §3.3:n sisältövaatimuksen (`era5_tuntisarja.py:152–157`). Kenttänimet ja enum on nimensä mukaisesti kirjoitettava sopimukseen. Ei-tyhjiyden tarkistus ei ole todiste lisenssin oikeellisuudesta. Jos `data` ei ole `null`, luokka ei saa olla `ei-julkaistu`. |
| **P3 ERA5-ikkuna** | **KERÄÄJÄN TOTEUTUS HYVÄKSYTÄÄN; SOPIMUSMUUTOS tarkentaa validoinnin.** | Syötemuoto `[alku,loppu)`, 1–400 vrk:n ennakkotarkistus ja proxyn `end=loppu−1 vrk` ovat oikein (`era5_tuntisarja.py:69–70,90–97,103–104`). Myös odotettu tuntimäärä ja manifestin puoliavoin väli ovat yhdenmukaiset (`:48–50,138`). Moduulin sääntö `end−start+1 ≤ 400` sallii enintään 400 sisältyvää vuorokautta eli on yhden päivän proxyn erorajaa tiukempi. Aikaleimatarkistus kohdistuu manifestin data-ikkunaan `loppu_utc−alku_utc`, ei lokirivin sekunneissa mitattuun verkkohakuun. |
| **P4 Fingrid DS 105** | **SOPIMUSMUUTOS; kuvattu tiukempi toteutus hyväksytään.** | Vapaan `tarkoitus`-tekstin tulkitseminen hintasarjaksi olisi epädeterminististä ja helposti ohitettavaa. Onnistunut julkinen `ds=105`-haku hylätään jatkossa riippumatta tarkoituskekstistä. Epäonnistuneen haun turvallinen lokirivi säilyy jäljitettävyyttä varten. Tämä on tietoinen, konservatiivinen [A]-tiukennus, ei väite DS 105:n muusta semantiikasta. |
| **P5 Aineistotunniste ja ylikirjoituskielto** | **SOPIMUSMUUTOS; pääratkaisu hyväksytään, yksi toteutusyksityiskohta MUUTETAAN.** | Muoto ja molempien tiedostojen ennakkotarkistus ennen verkkokutsua ovat oikein (`era5_tuntisarja.py:31,80–88`). Rivi 80 käyttää kuitenkin `match`:ia, ja Pythonin `$` voi täsmätä ennen lopun rivinvaihtoa. Kokonaistäsmäys on toteutettava esimerkiksi `fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", arvo)`:lla. Validaattorin on käytettävä samaa koko merkkijonon sääntöä. |
| **P6 Ihmistarkastus Actions-rivillä** | **TOTEUTUS MUUTETAAN + SOPIMUSMUUTOS. ChatGPT on oikein.** | Ajon lopun `nyt()` ei ole myöhemmän ihmistarkastuksen aika, `runko_ja_ansat=ok` on automaattitulos eikä `julkaisu_ja_salaisuus=True` ole vielä ihmisen vakuutus (`era5_tuntisarja.py:182–183`). Ennakolta annettu workflow-syöte ei muuta tilannetta (`tieto-lampotila.yml:12,35,38`). Valitsen yhdistelmän **(a)+(b)**: Actions-artefakti sisältää ei-kanonisen ehdokkaan, jonka ihmistarkastus on yksikäsitteisesti odottavassa tilassa; ihminen viimeistelee sen PR:ssä. Koko artefaktin sisällön muuttamattomuus korvataan kapealla säännöllä: CSV ja manifesti säilyvät muuttumattomina ja lokirivistä saa täydentää vain ihmistarkastuksen sekä PR-viitteen. |
| **P7 `tulos.tyyppi`** | **KANONISESSA LOKISSA RAKENTAJA ON OIKEIN; AJON VAIHEISTUS MUUTETAAN + SOPIMUSMUUTOS.** | PR:ään tulevalle CSV:lle oikea lopullinen tyyppi on `repo-polku`; polku ja tiiviste muodostetaan jo ajossa (`era5_tuntisarja.py:126–161`). Niiden vaihtaminen pysyvästi `actions-ajo`:ksi katkaisisi manifestin ja repo-tiedoston linkin. Actions-ajossa rivi on kuitenkin vasta ehdokas: ehdokasvalidointi tarkistaa polun ja tiivisteen runnerin työtilasta väittämättä tiedoston olevan jo yhdistetty repoon. PR:n lopullinen validointi tekee saman tarkistuksen PR-puusta. `actions-ajo` jää tuloksille, joita ei toimiteta repo-tiedostona. |

### P6:n ja P7:n konkreettiset toteutusmuutokset

1. Poista pakollinen `--tarkistaja` kerääjältä (`era5_tuntisarja.py:75`) ja workflow’n syötteen käsittely (`tieto-lampotila.yml:12,35,38`).
2. Korvaa `era5_tuntisarja.py:182–183` ehdokkaan odottavalla ihmistarkastuksella: kaikki neljä nykyistä kenttää ovat `null`. Automaattinen tulos säilyy jo kentissä `tila` ja `yritykset[].runko`.
3. Muuta workflow’n validointikomento (`tieto-lampotila.yml:42`) käyttämään `--vaihe actions-ehdokas`.
4. Säilytä `era5_tuntisarja.py:161`:n `repo-polku`, polku ja SHA-256 ennallaan.
5. PR:n todellinen tarkastaja täyttää tarkastajan, tarkastusajan ja vakuutukset sekä tarvittaessa `ajotodiste.pr`:n. Tämän jälkeen oletusvaiheen validoinnin on läpäistävä PR-puu.

## 2. Sopimusmuutokset v0.1.1

### 2.1 Otsikko ja §2: repojuuri

**Vanha → uusi otsikko**

```text
# Tietomoduuli — rajapinta v0.1
```

```text
# Tietomoduuli — rajapinta v0.1.1
```

**§2, korvaa ensimmäisen kappaleen alku:**

> Polut ovat suhteessa ACI-Geno-repon juureen. `tn-025-scenario-lab` on ACI-Genon alihakemisto, eikä sitä käsitellä omana repojuurenaan. `tieto/LAHTOAINEISTO.md` ja muut tässä kohdassa luetellut moduulitiedostot sijaitsevat ACI-Genon juuren alla. Validointityökalun `--repo-juuri` ja Actions-workflow’n työjuuri osoittavat tähän juureen. Olemassa olevaa `tieto/LAHTOAINEISTO.md`:tä ei kirjoiteta oppaaksi eikä hakulokiksi.

### 2.2 §3.2: ERA5:n päiväparametrit ja validointivaihe

**Korvaa workflow’n kahta ensimmäistä vaatimusta vastaavat kohdat seuraavasti:**

> - ottanut haun `alku`- ja `loppu`-parametrit muodossa `YYYY-MM-DD`; ne tarkoittavat puoliavointa dataväliä `[alku,loppu)`, jonka loppupäivä ei sisälly hakuun. Kalibrointivuotta ei saa arvata;
> - muodostanut proxypyynnön niin, että `start=alku` ja `end=loppu−1 vrk`. Molemmat proxyparametrit ovat päivämääriä `YYYY-MM-DD`, ja proxyn `end` on sisältyvä;
> - tarkistanut ennen verkkokutsua, että `(loppu−alku).days` on välillä 1–400. Tämä vastaa proxyn päivämääräparametreista laskettua sisältyvää päivämäärää `end−start+1`;

**Korvaa validointikohta:**

> - ajanut §8.1:n `actions-ehdokas`-vaiheen validoinnin ennen artefaktin muodostamista. Ehdokasvalidointi ei ole kanonisen lokin hyväksyntä.

### 2.3 §3.3: `aineisto_id`, ylikirjoituskielto ja `julkaisu`

**Korvaa manifestitaulukon `aineisto_id`-rivi:**

| Kenttä | Tyyppi | Vaatimus |
|---|---|---|
| `aineisto_id` | merkkijono | Koko merkkijonon on täsmättävä muotoon `^[a-z0-9][a-z0-9_-]{0,63}$`; pituus on 1–64 merkkiä. Tunniste on yksikäsitteinen ja vastaa tiedostonimeä. |

**Lisää taulukon jälkeen:**

> Kerääjä tarkistaa tunnisteen ennen verkkopyyntöä. Jos joko `tieto/syotteet/<aineisto_id>.csv` tai `tieto/syotteet/<aineisto_id>.json` on jo olemassa, kerääjä pysähtyy tekemättä verkkopyyntöä eikä muuta kumpaakaan tiedostoa.

**Korvaa `julkaisu`-rivi:**

| Kenttä | Tyyppi | Vaatimus |
|---|---|---|
| `julkaisu` | objekti | Pakolliset kentät `luokka`, `lahdeviite` ja `lisenssi` alla kuvatulla tavalla. |

**Lisää välittömästi taulukon jälkeen:**

> `julkaisu.luokka` on jokin arvoista `julkinen`, `kooste` tai `ei-julkaistu`. `lahdeviite` on ei-tyhjä lähdeviite ja `lisenssi` ei-tyhjä lisenssi-/käyttöoikeusselvitys; pelkkä välilyöntien tai muun tyhjän merkkijonon kaltainen sisältö ei kelpaa. Jos `data` ei ole `null`, `luokka` ei saa olla `ei-julkaistu`. Ei-julkaistun aineiston selvitys voi kuvata lähteen ja sen, miksi julkaisua ei tehdä. Validaattori tarkistaa vain rakenteen ja ei-tyhjiyden, ei lisenssin, lähdeviitteen tai julkaisuoikeuden oikeellisuutta.

### 2.4 §4.2: ehdokkaan odottava ihmistarkastus

**Korvaa nykyisen `ihmistarkastus`-taulukon jälkeinen “Totuusarvo `true`…” -kappale seuraavalla tekstillä; lopullisen rivin taulukko säilyy ennallaan:**

> Totuusarvo `true` on ihmisen vakuutus. Validaattori ei voi todistaa, että runko todella luettiin tai että lisenssi todella tarkistettiin.
>
> Julkisella Actions-**ehdokasrivillä** saa olla seuraava odottava ihmistarkastus:
>
> ```json
> {
>   "tarkistaja": null,
>   "aika_utc": null,
>   "runko_ja_ansat": null,
>   "julkaisu_ja_salaisuus": null
> }
> ```
>
> Tämä ei ole ihmistarkastus eikä ihmisen vakuutus. Automaattista rungon tai parserin tulosta ei kirjoiteta näihin kenttiin. Odottava tila hyväksytään vain §8.1:n `actions-ehdokas`-vaiheessa ja vain riville, jolla `laji=julkinen-haku` ja `ymparisto=actions`. Oletusvaiheen validointi hylkää sen. Myös osittain täytetty odottava tila hylätään. UMM-tapahtumalla ei ole julkista ehdokasartefaktia eikä tämä poikkeus koske sitä.
>
> PR:ssä tuotoksen nähnyt ihminen täyttää lopulliset kentät. `tarkistaja` on todellisen tarkastajan julkinen alias ja `aika_utc` tarkastuksen päättymisaika, ei Actions-ajon päättymisaika. Onnistuneessa haussa `runko_ja_ansat=true` ja aina `julkaisu_ja_salaisuus=true` vasta, kun ihminen on tehnyt kyseiset tarkastukset. Jos tarkastus ei mene läpi, ehdokasta ei yhdistetä kanoniseen lokiin.

### 2.5 §4.3: tulostyypit ja tiivistelinkki

**Korvaa ristiinsääntö 5:**

> 5. `tulos.tyyppi=repo-polku` tarkoittaa samaan PR:ään ja lopullisesti repoon tulevaa repasuhteista tiedostoa. Se edellyttää ei-tyhjän polun ja SHA-256-tiivisteen. Validaattori tarkistaa tiedoston ja tiivisteen sekä ehdokas- että lopullisessa vaiheessa: ehdokasvaiheessa ne löytyvät ajon työtilasta, lopullisessa vaiheessa validoidusta PR-/repopuusta. Ehdokasrivi ei ole väite, että tiedosto olisi jo yhdistetty kanoniseen repoon. Jos tulos jää vain Actions-ajoon tai sen artefaktiin eikä sitä toimiteta repo-tiedostona, tyyppi on `actions-ajo`. Tyyppiä `actions-ajo` ei saa käyttää ohittamaan manifestin osoittaman repo-tiedoston polku- tai tiivistetarkistusta.

**Täydennä sääntöä 11 koskeva manifestin ja lokin linkitys §8.2:ssa seuraavasti:**

> Jos manifestin `data` ei ole `null`, sen `haku_id`:n osoittaman lokirivin `tulos.tyyppi` on `repo-polku`, `tulos.paikannin` vastaa tiedostoa `tieto/syotteet/<data>` ja `tulos.sha256` on sama kuin manifestin `sha256`.

### 2.6 §4.5: kaksivaiheinen Actions → PR -menettely

**Korvaa koko §4.5:n “Julkinen Actions-haku” -luettelo ja sitä seuraavat kaksi kappaletta ennen §4.6:ta seuraavasti:**

> Julkinen Actions-haku:
>
> 1. muodostaa saman JSONL-skeeman mukaisen **ehdokasrivin**;
> 2. käyttää `haku_id`:na muotoa `actions:<run_id>:<run_attempt>`;
> 3. kirjoittaa ehdokaslokin ja mahdollisen syötteen ajon työtilaan;
> 4. merkitsee ihmistarkastuksen §4.2:n odottavaan tilaan eikä anna ihmisen puolesta vakuutuksia;
> 5. käyttää PR:ään tulevalle tiedostolle jo ajossa lopullista `repo-polku`-paikanninta ja SHA-256-tiivistettä;
> 6. ajaa `--vaihe actions-ehdokas` -validoinnin ennen artefaktin muodostamista;
> 7. lataa vain julkisen haun validoidut ja turvalliset ehdokastuotokset yhdeksi artefaktiksi;
> 8. toimittaa artefaktin sisällön PR:ään ilman automaattista push-oikeutta tai PR-bottia.
>
> PR:ssä CSV- ja manifestitiedostot säilytetään tavu-identtisinä. Ehdokkaaksi muodostetusta uudesta lokirivistä saa täydentää vain `ihmistarkastus`-objektin §4.2:n mukaisesti ja `ajotodiste.pr`-kentän viittaamaan tarkastus-PR:ään. Muita koneen tuottamia arvoja ei muuteta samalla perusteella. Jos dataa, manifestia, pyyntöä, tulospolkua tai tiivistettä on muutettava, ehdokasta ei esitetä muuttumattomana ajon tuotoksena; tarvitaan uusi ajo tai erikseen perusteltu korjaus-PR.
>
> Lopullisessa Actions-rivissä `ajotodiste.pr` on ei-tyhjä viite PR:ään, jossa ihmistarkastus tehtiin. Ennen yhdistämistä koko PR-puu on validoitava oletusvaiheessa. Vasta PR:iin yhdistetty `haut.jsonl` on kanoninen loki. Artefaktin ja PR:n välisen sallitun täydennyksen oikeellisuus on PR-tarkastajan menettelyllinen vastuu; repossa oleva validaattori ei lataa artefaktia vertailua varten.
>
> Myös epäonnistuneen haun turvallinen ehdokaslokirivi on säilytettävä ja viimeisteltävä samalla menettelyllä. Pelkkä Actions-ajonumero ei korvaa kanonista lokia.
>
> Tämä menettely ei väitä, että GitHub-artefaktit olisivat pysyvä tai täydellinen auditointivarasto.

### 2.7 §5: korvaavat S-10- ja S-11-rivit

| Tunnus | Sääntö | Koneellinen tarkistus |
|---|---|---|
| S-10 | DS 105:ää ei hyväksytä spot-hinnan lähteeksi. [A] Moduuli hylkää konservatiivisesti jokaisen onnistuneen julkisen Fingrid-haun, jonka `ds=105`, riippumatta vapaasta tarkoitustekstistä. | `tila=ok` ja pyynnön `ds=105` johtavat virheeseen `E-FINGRID-DS105`. `tarkoitus`-kenttää ei tulkita koneellisesti hintasarjan tunnistamiseksi. Epäonnistuneen haun muutoin kelvollinen lokirivi sallitaan. Oppaaseen ohjataan ENTSO-E-day-ahead-hakuun. |
| S-11 | ERA5-haun data-ikkuna on enintään 400 vrk. | Reitin `/era5/hourly` `start`- ja `end`-parametrit ovat päivämääriä `YYYY-MM-DD`, ja `end` on sisältyvä. Lasketaan `D=end−start+1`; `D<1` tai `D>400` hylätään ennen hakua ja lokin validoinnissa. Tasan 400 päivää hyväksytään. ERA5-manifestin puoliavoimesta välistä lasketaan lisäksi `loppu_utc−alku_utc`, ja yli 400 vuorokauden kesto hylätään. Lokirivin verkkohaun `alku_utc` ja `loppu_utc` eivät ole tämä data-ikkuna. |

### 2.8 §8.1: validoinnin vaihe

**Lisää valinnaisiin argumentteihin:**

```bash
python3 tieto/tools/validoi_tieto.py \
  --repo-juuri <polku> \
  --vaihe actions-ehdokas
```

**Lisää normatiivinen teksti:**

> `--vaihe` saa arvot `lopullinen` ja `actions-ehdokas`; oletus on `lopullinen`. Oletusvaihetta käytetään työtilan, PR:n ja kanonisen repon validointiin. `actions-ehdokas` hyväksyy ainoastaan §4.2:n kuvaaman julkisen Actions-rivin odottavan ihmistarkastuksen ja sallii `ajotodiste.pr`:n olla vielä `null`. Kaikki muut tarkistukset, mukaan lukien `repo-polku`-tiedoston olemassaolo, polun rajaus, SHA-256 ja manifestilinkit, suoritetaan myös ehdokasvaiheessa. Ehdokasvaiheen paluuarvo 0 ei oikeuta yhdistämään riviä kanoniseen lokiin.

### 2.9 §8.2–§8.3: tarkistusten rajaus

**Korvaa §8.2:n kohdat 8 ja 11:**

> 8. Julkisen repo-tuloksen olemassaolon ja SHA-256-tiivisteen sekä ehdokas- että lopullisessa vaiheessa; ehdokasvaiheessa tiedosto on ajon työtilan tuotos, ei vielä todiste yhdistetystä repo-tiedostosta.  
> 11. Manifestin ja hakulokin `haku_id`-linkin sekä ei-null-`data`-tiedoston tapauksessa manifestin ja `repo-polku`-tuloksen polun ja tiivisteen keskinäisen yhtäpitävyyden.

**Lisää §8.2:n luetteloon:**

> 14. Ihmistarkastuksen vaiheen: odottavan Actions-ehdokkaan vain ehdokasvaiheessa sekä lopullisen rivin pakolliset ihmistarkastuskentät. Ehdokkaasta viimeistellyllä julkisella Actions-rivillä on oltava lopullisessa vaiheessa ei-tyhjä PR-viite.

**Lisää §8.3:n luetteloon:**

> - Actions-artefaktin ja PR:n lokirivin vertaamista siten, että vain §4.5:n sallimat täydennykset on tehty.

### 2.10 §9: ERA5-perusesimerkki ja hyväksymisportti

**Korvaa `B`:n ERA5-parametrien `start` ja `end`:**

```json
"start": "2026-01-01",
"end": "2026-01-01"
```

Kyseessä on yksi sisältyvä proxypäivä. `B`:n muut kentät säilyvät ennallaan.

**Korvaa T-20:**

| Tunnus | Synteettinen syöte tai muutos | Odotettu tulos |
|---|---|---|
| T-20 | `B`:n ERA5-päiväparametreihin muodostetaan tasan 400 sisältyvää vuorokautta; erikseen 401 vuorokautta tai käänteinen väli. | Tasan 400 vuorokautta hyväksytään tämän säännön osalta. 401 vuorokautta ja käänteinen väli tuottavat paluuarvon 1 ja `E-ERA5-IKKUNA`-virheen. Manifestin yli 400 vuorokauden aikaleimaväli testataan myös T-44:ssä. |

**Korvaa §9.3:n testivaatimus:**

> 1. T-01–T-50 läpäisevät. T-14:n “kelvollinen” Fingrid-perusrivi ei käytä arvoa `ds=105`, joka on S-10:n erikseen hylkäävä tapaus.

## 3. Uudet testit T-41–T-50

| Tunnus | Synteettinen syöte tai muutos | Odotettu tulos |
|---|---|---|
| **T-41** | Väliaikaishakemistoon rakennetaan ACI-Geno-juuri ja sen alihakemisto `tn-025-scenario-lab`; kelvollinen moduulifixture on ACI-Genon juuressa ja alihakemistossa on harhauttava erilainen rakenne. Ajo tehdään juuren `--repo-juuri`:lla. | Paluuarvo 0; käytetään ACI-Genon juuren `tieto/...`-polkuja eikä alihakemiston polkuja. |
| **T-42** | Kelvollisesta manifestista poistetaan vuorollaan `julkaisu.luokka`, `lahdeviite` tai `lisenssi`; testataan myös tyhjät/pelkän whitespacen sisältävät arvot, tuntematon luokka ja `data != null` yhdessä `luokka=ei-julkaistu` kanssa. | Jokainen alitapaus palauttaa 1 ja sisältää `E-SYOTE-JULKAISU`. Kelvolliset `julkinen`-, `kooste`- ja johdonmukainen `ei-julkaistu`-fixture hyväksytään rakenteen osalta. |
| **T-43** | Kerääjä ajetaan verkkokutsu korvattuna testikaksoisella: `alku=2024-12-31`, `loppu=2025-01-02`. Testikaksoiselta saadaan synteettinen 48 tunnin vastaus. | Pyynnössä `start=2024-12-31` ja `end=2025-01-01`; CSV:ssä on 48 tuntia ja manifestin väli on `[2024-12-31T00:00:00Z, 2025-01-02T00:00:00Z)`. Verkkoa ei käytetä. |
| **T-44** | ERA5-pyynnön päivämääräparametreilla testataan 400 ja 401 sisältyvää päivää sekä käänteinen väli. Manifestin aikaleimoilla testataan erikseen tasan 400 vuorokautta ja yli 400 vuorokautta. | Molemmat 400 vuorokauden rajatapaukset hyväksytään S-11:n osalta; 401 päivää, käänteinen parametriväli ja yli 400 vuorokauden manifestiväli tuottavat `E-ERA5-IKKUNA`. |
| **T-45** | Kaksi muutoin kelvollista onnistunutta `ds=105`-Fingrid-riviä, joissa `tarkoitus` on erilainen eikä kumpaakaan tarvitse tulkita hintatekstiksi. | Molemmat palauttavat 1 ja `E-FINGRID-DS105`. Tulos ei muutu tarkoitustekstin mukaan. |
| **T-46** | Testataan tunnisteet: tyhjä, iso kirjain, alkava `-`/`_`, `/`, `.`, 65 merkkiä ja `abc\n`. Lisäksi kelvolliset yhden ja 64 merkin tunnisteet. | Kelvottomat hylätään kerääjässä ennen verkkokutsua ja validaattorissa `E-SYOTE-ID`-virheellä; myös lopun rivinvaihto hylätään. Kelvolliset hyväksytään tunnisteen osalta. |
| **T-47** | Ennen kerääjän ajo on olemassa joko `<id>.csv` tai `<id>.json`. Verkkokutsu on testikaksoisella instrumentoitu. Kaksi alitapausta. | Paluuarvo 2; verkkokutsua ei tehdä, olemassa olevien tiedostojen tavut eivät muutu eikä uutta lokiriviä kirjoiteta. |
| **T-48** | Julkinen Actions-ehdokas, jonka kaikki neljä ihmistarkastuskenttää ovat `null`. Ajetaan molemmat validointivaiheet. Testataan lisäksi osittain täytetty odottava tila sekä odottava UMM-/työtilarivi. | Julkinen Actions-ehdokas hyväksytään vain `actions-ehdokas`-vaiheessa. Oletusvaiheessa tulee `E-IHMISTARKASTUS-ODOTTAA`. Osittainen tila sekä UMM-/työtilapoikkeus hylätään molemmissa vaiheissa. |
| **T-49** | T-48:n ehdokas viimeistellään todellisen tarkastajan tiedoilla ja PR-viitteellä. Alitapauksina puuttuva tarkastaja/PR, tarkastusaika ennen `loppu_utc`:ta sekä onnistuneella haulla `runko_ja_ansat=false` tai `julkaisu_ja_salaisuus=false`. | Oikein viimeistelty rivi läpäisee oletusvaiheen. Virheet tuottavat `E-IHMISTARKASTUS`, `E-IHMISTARKASTUS-AIKA` tai `E-TODISTE`. |
| **T-50** | Ehdokas sisältää `repo-polku`-tuloksen, staged CSV:n ja manifestin. Testataan puuttuva CSV, väärä tiiviste, oikea ehdokas, ihmistarkastuksen jälkeinen lopullinen PR-puu sekä yritys korvata tyyppi `actions-ajo`:lla manifestin repo-datan säilyessä. | Oikea ehdokas hyväksytään ehdokasvaiheessa, mutta puuttuva tiedosto tai väärä tiiviste hylätään myös siinä. Lopullinen PR hyväksytään samalla polulla ja tiivisteellä. Manifestin repo-datan ja `actions-ajo`-tyypin yhdistelmä tuottaa `E-TULOS-TYYPPI`. |

## 4. Avoimet kysymykset valvojalle

1. **[?] PR-menettelyn muutos:** Hyväksyykö Marko, että koko artefaktin sisällön muuttamattoman kopioinnin vaatimus korvataan §4.5:n kapealla viimeistelyllä? Jos ei, nykyiset lokirivin ihmisvakuutukset ja täysi muuttamattomuus eivät ole yhtä aikaa toteutettavissa; silloin tarvitaan erillinen PR-metatietoon perustuva ratkaisu.
2. **[?] Kalibrointivuosi:** Tarkka ensimmäisen Kuopion haun kalibrointivuosi on edelleen valvojan päätettävä. P3 ratkaisee vain ikkunan laskennan, ei sitä, mikä vuosi haetaan.
3. **[?] ERA5:n julkaisu:** `era5_tuntisarja.py:152–157`:n konkreettista lähdeviite- ja lisenssitekstiä ei voida varmistaa annetusta aineistosta. Ihmisen ja valvojan on tarkistettava ne ennen CSV:n yhdistämistä; P2:n ei-tyhjyskenttävalidointi ei ole julkaisulupa.
