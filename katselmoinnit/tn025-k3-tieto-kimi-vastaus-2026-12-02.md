# Katselmointi (LLM) — lausunto, ei mittaus

```json
{
 "pyynto": "katselmoinnit/tn025-k3-tieto-kimi-pyynto.txt",
 "pyynto_sha256": "166695feffdcb83588035946224941dcc08412294a529ae02a511fee2fbef587",
 "malli": "kimi-k3.1-pro",
 "response_model": "kimi-k3.1-pro",
 "effort": "max",
 "aika": "2026-12-02T20:43:03+00:00",
 "finish_reason": "stop",
 "usage": {
  "prompt_tokens": 10613,
  "completion_tokens": 43451,
  "total_tokens": 54064,
  "completion_tokens_details": {
   "reasoning_tokens": 26536
  },
  "prompt_tokens_details": {
   "cache_write_tokens": 10496
  }
 },
 "hinta_usd": 0.4557
}
```

# Tietomoduuli — rajapinta v0.1

**Tila:** normatiivinen rakennussopimus kierrokselle 3.  
**Rakentaja:** Claude. **Tarkastaja:** ChatGPT. **Valvoja:** Marko.  
**Rajapinnan omistaja:** Kimi. Rakentaja ei muuta tätä sopimusta. Ristiriita tai mahdottomuus kirjataan PR:ään kohtana **Sopimuspoikkeama**; sitä ei korjata hiljaa toteutuksessa.

Viittaukset lähtöaineistoon on tehty sen pyydössä näkyviin §-kohtiin, koska aineistossa ei ole rivinumeroita. Validointityökalun ja testien virheviittaukset sen sijaan sisältävät tiedoston ja rivinumeron.

Määritelmät:

- **on pakollista / ei saa** = hyväksymisen edellytys;
- **ihmistarkastus** = kone voi tarkistaa merkinnän olemassaolon, mutta ei sen totuudenmukaisuutta;
- **[A]** = arkkitehdin tekemä oletus tai lähtöaineistoa tiukempi menettelyvalinta;
- **[?]** = valvojan ratkaistava kysymys, lueteltu myös dokumentin lopussa.

## 1. Rajaus ja suhde olemassa olevaan rekisteriin

### 1.1 Moduuli on

1. Proxyjen ja Actions-suorahakujen **käyttöopas sekä hakujen jäljitettävyysrekisteri**.
2. Yhteinen, koneluettava hakulokiskeema ja siihen liittyvä validointityökalu.
3. Säästeliään käytön ja julkaisurajojen tarkistettava menettely.
4. Ohut, eksplisiittinen syötekerros julkisista tai julkaistavista aineistoista.
5. Ensimmäinen vertikaali viipale: Kuopion tuntilämpötilasarjan haku GitHub Actionsista, normalisoitu syötetiedosto, metatiedot ja hakulokimerkintä.

Moduuli kattaa hakukohteiden **katalogina kaikki lähtöaineiston §2:ssa nimetyt 12 proxya**. Koneelliset erikoissäännöt toteutetaan vain niille kohteille, joihin lähtöaineisto antaa riittävät faktat. Tämä ei tarkoita, että jokaiselle proxylle keksitään puuttuvat reitit tai parametrit.

### 1.2 Moduuli ei ole

- uusi proxy, välimuistipalvelu, hakupalvelu, tietokanta tai jatkuvasti ajettava palvelu;
- olemassa olevien `ogas3`-työkalujen tai tulosten korvaus;
- paikallisten Kuopion aineistoaukkojen täyttö arvaamalla;
- tietopyyntöjen lähettämistä;
- UMM:n tai off-record-aineiston tallennus- tai jakamisympäristö;
- mallin `heat_balance`-, `demand`- tai muun laskentasopimuksen muutos;
- sähkön, CO₂/metaaniketjun tai skenaariovertailun laajennus; ne kuuluvat kierrokseen 4.

### 1.3 Suhde `S0-S1-aineistorekisteri.md`:hen

`S0-S1-aineistorekisteri.md` säilyy aineistarajoitteiden, tietoaukkojen ja S0–S1-päätelmien lähteenä. Tietomoduuli **laajentaa sitä viittauksin, ei kopioi sen taulukoita**.

Syötemanifesti voi viitata esimerkiksi rekisterin §3:een tai §5:een. Hakuloki ja manifestit lisäävät vain:

- miten ja milloin aineisto haettiin;
- mitä pyyntöä käytettiin, jos pyynnön julkaisu on sallittua;
- missä julkaistava tulos on ja mikä sen tiiviste on;
- miten aineisto on tarkastettu;
- millä provenienssilla se syötetään malliin.

Jos hakutulos ja rekisteri ovat ristiriidassa, kumpaakaan ei muuteta automaattisesti. Ristiriita kirjataan PR:ään. Lähdedata ei muuta mallin sopimusta eikä mallin sopimus lähdedataa.

## 2. Tiedostorakenne

Polut ovat suhteessa `tn-025-scenario-lab`-repon juureen. Olemassa olevaa `tieto/LAHTOAINEISTO.md`:tä ei kirjoiteta oppaaksi eikä hakulokiksi.

```text
tieto/
  CONTRACT.md                    # tämä sopimus
  LAHTOAINEISTO.md               # olemassa oleva lähtöaineisto, ei muuteta toteutuksessa
  PROXYOPAS.md                   # ihmisille tarkoitettu opas, rakentaja täyttää sisällön
  proxyt.json                    # koneellinen proxykatalogi ja dokumentaation tila
  hakuloki-skeema.json           # koneellinen kenttäkuvaus, versio tn025-haku/1
  loki/
    haut.jsonl                   # kanoninen julkinen hakuloki
  syotteet/
    README.md                    # syötekerroksen lyhyt käyttöohje ja rajaus
    <aineisto_id>.json           # syötemanifesti
    <aineisto_id>.csv            # manifestin osoittama julkaistava data, jos sellainen on
  tools/
    validoi_tieto.py             # ainoa pakollinen validointityökalu
    era5_tuntisarja.py           # ensimmäisen Actions-haun ohut haku- ja normalisointivaihe
  tests/
    test_validoi_tieto.py        # stdlib unittest-testit
    fixtures/                    # vain synteettisiä syötteitä
.github/
  workflows/
    tieto-lampotila.yml          # manuaalisesti käynnistettävä ensimmäinen haku
```

Vaihtoehtoiset tiedostonimet tai alihakemistot eivät ole sallittuja ilman sopimuksen muutosta.

`hakuloki-skeema.json` on tämän sopimuksen koneellinen kenttäkuvaus, ei väite täyden JSON Schema -toteutuksen tuesta. `validoi_tieto.py` lukee sen ja toteuttaa lisäksi §4–§5:n ristiinsidonnaiset säännöt. Jos kuvaus ja sopimus eroavat, toteutus ei ole hyväksyttävä.

`proxyt.json`:ssa on täsmälleen yksi alkio jokaiselle seuraavalle lähtöaineistossa nimetylle proxylle:

- `aci-fingrid-proxy`
- `aci-entsoe-proxy`
- `aci-entsoe-proxy` ei saa esiintyä kahtena korttina eikä uutena aliaksena;
- `aci-pxweb-proxy`
- `aci-policy-proxy`
- `aci-ecb-proxy`
- `aci-yva-proxy`
- `aci-avoimuus-proxy`
- `aci-nve-proxy`
- `aci-corine-proxy`
- `aci-metsa-proxy`
- `aci-baltic-proxy`
- `aci-transmission-proxy`

Edellinen luettelo sisältää tahattoman toiston korjattuna seuraavasti: katalogissa on yksi `aci-entsoe-proxy`-alkio, joten eri proxynimien kokonaismäärä on 12. Validointi hylkää kaksoiskappaleet ja tuntemattomat nimet.

`aci-transmission-proxy`:n reittitietoa ei täydennetä arvaamalla. Sen kortti merkitään puutteelliseksi, eikä sen kautta tehdä uusia moduulin hakuja ennen kuin vähimmäiskortin pakolliset käyttötiedot on täytetty. Tämä ei mitätöi mahdollisia aiemmin olemassa olevia hakuja.

## 3. Syötekerros ja ensimmäinen käyttötapaus

### 3.1 Erottelu mallista

Hakutyökalu tai workflow ei kirjoita suoraan mallin parametreja. Se tuottaa:

1. hakulokimerkinnän;
2. julkaisurajan sallimassa tapauksessa datatiedoston;
3. syötemanifestin.

Mallin käyttöön ottaminen on myöhempi, erikseen katselmoitava muutos, jossa kuluttaja valitsee `aineisto_id`:n ja manifestin SHA-256-tiivisteen. Tässä kierroksessa ei lisätä automaattista kytkentää `demand`- tai `heat_balance`-moduuleihin.

### 3.2 Kuopion lämpötilan Actions-haku

[A] Ensimmäisessä vertikaalisessa viipaleessa käytetään dokumentoitua reittiä `aci-nve-proxy/era5/hourly` ja testattuja Kuopion koordinaatteja **62,89 N / 27,68 E**. Näin sopimus ei keksi suoraa Open-Meteo-reittiä, jota lähtöaineisto ei anna. Haku tehdään Actionsista manuaalisesti käynnistettävällä workflow’lla.

Workflow’n on:

- ottanut haun alku ja loppu parametreina; kalibrointivuotta ei saa arvata;
- tarkistanut ennen verkkokutsua, että jakso on enintään 400 vuorokautta;
- estänyt saman workflow’n rinnakkaiset ajot GitHub Actions `concurrency`-ryhmällä;
- käyttänyt vain Pythonin vakiokirjastoa haussa ja normalisoinnissa;
- pitänyt API-vastauksen raakarungon poissa Actions-lokin tulosteista;
- pysähtyneet virheeseen, jos odotettu aikaleima- tai lämpötilarakenne puuttuu;
- olla täyttämättä aukkoja interpoloimalla;
- tuottanut lokin, manifestin ja datan vain samana kokonaisuutena;
- ajanut validoinnin ennen artefaktin muodostamista.

Raakavastauksen kenttänimiä ei määrätä tässä sopimuksessa, koska niitä ei ole annettu. Rakentaja saa toteuttaa jäsennimen todellisen vastauksen perusteella, mutta sen on hylättävä tuntematon rakenne äänekkäästi. Synteettinen testivastaus ei ole todiste oikean rajapinnan rakenteesta.

### 3.3 Normalisoitu CSV ja manifesti

CSV:n tunnisteet ovat täsmälleen:

```csv
aika_utc,lampotila_c
```

- `aika_utc`: RFC 3339 UTC-aikaleima, jonka lopussa on `Z`.
- `lampotila_c`: äärellinen desimaaliluku, desimaalipiste; tyhjä arvo, `NaN` ja `inf` ovat kiellettyjä.
- Rivit ovat aidosti kasvavassa aikajärjestyksessä.
- Jatkuvaksi ilmoitetussa tuntisarjassa naapuririvien erotus on täsmälleen yksi tunti.
- Aikaväli on puoliavoin `[alku_utc, loppu_utc)` eli loppuaika ei ole datarivinä.
- UTC on laskennallinen aikaleima. Paikallisaikaa ei käytetä aukkojen tai kaksoistuntien täyttämiseen.

Manifestin pakolliset kentät:

| Kenttä | Tyyppi | Vaatimus |
|---|---|---|
| `skeema` | merkkijono | vakio `tn025-syote/1` |
| `aineisto_id` | merkkijono | yksikäsitteinen; vastaa tiedostonimeä |
| `haku_id` | merkkijono | löytyy hakulokista |
| `data` | merkkijono tai `null` | suhteellinen tiedostonimi; ei absoluuttista polkua eikä `..`:tä |
| `sha256` | 64 heksamerkkiä tai `null` | pakollinen, jos `data` ei ole `null` |
| `suure` | merkkijono | ensimmäisessä haussa `ulkolampotila` |
| `yksikko` | merkkijono | ensimmäisessä haussa `°C` |
| `aikaleima` | merkkijono | vakio `UTC` |
| `vali_sekuntia` | kokonaisluku | tuntisarjassa `3600` |
| `alku_utc`, `loppu_utc` | aikaleima | CSV:n kattama puoliavoin väli |
| `rivit` | kokonaisluku | vähintään nolla; validaattori laskee uudelleen |
| `kattavuus` | enum | `jatkuva-vali` tai `kalibrointivuosi` |
| `provenienssi` | objekti | alla määritellyt kentät |
| `rekisteri_viite` | merkkijono | viittaus olemassa olevaan rekisteriin, ei sen kopio |
| `julkaisu` | objekti | julkaisuluokka, lähdeviite ja lisenssi-/käyttöoikeusselvitys |

`provenienssi` sisältää vähintään:

```text
luokka            O, P, S, A, H tai ?
aineistolaji      havainto, reanalyysi, laskettu tai ennuste
kuvaus            ei-tyhjä merkkijono
lahde_url         julkinen lähteen viite; ei rajattua kohdetta
paikannin         asema, reitti, taulukko, tiedosto tai muu tarkentava viite
epavarmuus        erillinen kuvaus; ei saa olla upotettu pelkkään luokkakirjaimeen
korvaa_paikallisen_havainnon
                  true/false
```

Tämä lisää vain kuvailevan `aineistolaji`-kentän. Se ei lisää uusia INTERFACE-CONTRACTin tilaluokkia.

Jos `kattavuus` on `kalibrointivuosi`, jakson on oltava kokonainen UTC-kalenterivuosi ja validaattorin on laskettava odotettu tuntimäärä alusta ja lopusta. Tulos on 8 760 tai 8 784 tuntia vuodesta riippuen. Itse ilmoitettu rivimäärä ei riitä todisteeksi.

## 4. Hakuloki

### 4.1 Tiedosto ja kirjoittamistapa

Kanoninen loki on UTF-8-koodattu `tieto/loki/haut.jsonl`.

- Yksi JSON-objekti riviä kohden, yksi rivi yhtä verkkopyyntöä tai yhtä rajattua hakutapahtumaa kohden.
- Tyhjä tiedosto on kelvollinen alkutila.
- Tyhjät rivit, kommentit, JSON-taulukko koko lokina ja puuttuva lopun rivinvaihto eivät ole sallittuja.
- JSON-kaksoisavaimet, `NaN` ja äärettömät luvut hylätään.
- Tuntemattomat kentät hylätään. Näin uusi sisältökenttä ei pääse vahingossa lokiin.
- Lokin normaali muutos on uuden rivin lisääminen. Jo yhdistetyn rivin oikaisu vaatii oman PR:nsä ja perustelun; virheellistä JSON:ia ei saa jättää “historian” varjolla rikkomaan validointia.
- Rivejä ei vaadita olemaan aikajärjestyksessä. Ristiintarkistukset tehdään aikaleimoista, ei tiedoston järjestyksestä.
- `haku_id` on koko lokissa yksikäsitteinen.

Lokiin ei kirjoiteta vastausriviä, vastausotosta, raaka-URL:ia salaisuuksineen, analyysitekstiä tai aineiston data-arvoja. Julkinen pyyntö voidaan kirjata, koska se tarvitaan haun toistamisen ymmärtämiseen.

### 4.2 Yhteiset kentät

| Kenttä | Tyyppi / arvo | Pakollisuus | Kone / ihminen |
|---|---|---|---|
| `skeema` | vakio `tn025-haku/1` | aina | kone |
| `haku_id` | ei-tyhjä merkkijono | aina | kone: muoto ja uniikkius; ihminen: tunnistettavuus |
| `alku_utc`, `loppu_utc` | UTC-aikaleima, `Z` | aina | kone: syntaksi ja järjestys |
| `ymparisto` | `tyotila` tai `actions` | aina | kone |
| `tekija` | rooli tai julkinen alias | aina | kone: ei-tyhjä; ihminen: oikeellisuus |
| `laji` | `julkinen-haku` tai `umm-tapahtuma` | aina | kone |
| `ihmistarkastus` | alla kuvattu objekti | aina | rakenne kone, sisältö ihminen |

`ihmistarkastus`:

| Kenttä | Julkinen haku | UMM-tapahtuma |
|---|---|---|
| `tarkistaja` | ei-tyhjä julkinen alias | pakollinen |
| `aika_utc` | aikaleima, ei ennen `loppu_utc`:ta | sama |
| `runko_ja_ansat` | totuusarvo; onnistuneessa haussa pakollisesti `true` | pakollisesti `null` |
| `julkaisu_ja_salaisuus` | pakollisesti `true` | pakollisesti `true` |

Totuusarvo `true` on ihmisen vakuutus. Validaattori ei voi todistaa, että runko todella luettiin tai että lisenssi todella tarkistettiin.

### 4.3 `julkinen-haku`-rivin lisäkentät

Kaikki seuraavat ovat pakollisia, vaikka arvo olisi `null`:

| Kenttä | Rakenne ja merkitys |
|---|---|
| `tarkoitus` | Ei-tyhjä, julkaistava selitys siitä, miksi haku tarvitaan. |
| `kohde` | `{ "lahde": string, "proxy": string\|null }`. Proxyn on oltava katalogissa. Suorassa haussa `proxy` on `null`. |
| `pyynto` | `{ "menetelma": "GET"\|"POST"\|null, "reitti": string\|null, "parametrit": object, "post_runko": JSON\|null }`. Ei HTTP-vastauksen runkoa. |
| `yritykset` | Vähintään yksi alla kuvattu yritys. Uudelleenyritykset kuuluvat samaan riviin. |
| `tila` | `ok`, `virhe` tai `tyhja`. |
| `raskas` | Totuusarvo. Luokittelu on ihmisen päätös, koska lähtöaineisto ei anna yleistä volyymikynnystä. |
| `valmis_haku` | `{ "tarkistettu": true, "viitteet": [string], "perustelu": string }`. Viitteet voivat olla tyhjä vain, jos perustelu kertoo miksi valmista tulosta ei ole. |
| `uudelleenhaku` | `null` tai `{ "edellinen_haku_id": string, "syy": string }`. |
| `tulos` | `{ "tyyppi": "repo-polku"\|"actions-ajo"\|"ei-julkaistu", "paikannin": string\|null, "sha256": string\|null }`. |
| `opas_viite` | Muotoa `PROXYOPAS.md#<ankkuri>@<tarkistusviite>`. Viite voi olla commit, PR tai muu tarkastettavissa oleva versio. |
| `kuivaharjoitus` | Totuusarvo. Diagnoosi kirjataan myös tällä merkinnällä. |
| `ajotodiste` | `{ "actions_run_id": string\|null, "actions_run_attempt": integer\|null, "pr": string\|null }`. |

Yritysobjekti:

```text
jarjestys       kokonaisluku, alkaen yhdestä ja kasvava yhdellä
alku_utc        aikaleima
loppu_utc       aikaleima
http_tila       kokonaisluku 100–599 tai null, jos HTTP-tilaa ei saatu
runko           ok, lahde_virhe, tyhja tai epailyttava
virhe_luokka    null, fingrid-429 tai muu
```

`virhe_luokka` ei sisällä vapaata virherunkoa. `muu` tarkoittaa vain luokittelematonta julkista virhettä.

Ristiinsäännöt:

1. Yritysten on oltava sisällä lokirivin kokonaisvälissä eivätkä ne saa mennä päällekkäin.
2. `tila=ok` edellyttää, että viimeinen yritys on HTTP 2xx ja `runko=ok`.
3. `runko=lahde_virhe` tai `runko=epailyttava` ei voi johtaa `tila=ok`-tilaan ilman myöhempää onnistunutta yritystä.
4. HTTP 200 ei yksin osoita onnistumista.
5. `tulos.tyyppi=repo-polku` edellyttää polun ja SHA-256-tiivisteen olemassaoloa. Validaattori tarkistaa ne julkiselle tiedostolle.
6. `tulos.tyyppi=ei-julkaistu` edellyttää, että sekä `paikannin` että `sha256` ovat `null`.
7. Actions-ympäristössä run ID ja attempt ovat pakollisia. Työtilassa ne ovat `null`.
8. Kuivaharjoituksella ja diagnoosilla on oltava PR-viite. Actions-kuivaharjoituksella on lisäksi ajanumero ja attempt.
9. Salaisuuden nimiset pyyntökentät, kuten `authorization`, `token`, `secret`, `password`, `api_key` ja vastaavat, hylätään rekursiivisesti. Tämä ei korvaa ihmistarkastusta.

### 4.4 Kirjoittaminen työtilasta

Työtilassa tehdyn haun tekijä:

1. tarkistaa ensin valmiit tulokset ja lokin;
2. käyttää vain työtilasta sallittua proxyä;
3. kirjaa heti haun jälkeen yhden JSONL-rivin, myös epäonnistuneesta tai tyhjästä hausta;
4. ei liitä vastausdataa lokiin;
5. lisää sallitun tuloksen ja manifestin samaan PR:ään tai merkitsee tuloksen julkaisemattomaksi;
6. ajaa validaattorin ennen PR:ää.

Työkalua ei voida pakottaa havaitsemaan sellaista työtilahakua, jota tekijä ei kirjaa. Tämä on menettelyllinen, ei teknisesti täydellinen auditointi. PR-tarkastajan on erityisesti etsittävä puuttuvan lokin merkkejä, kuten uusi datatiedosto ilman `haku_id`:tä.

### 4.5 Kirjoittaminen GitHub Actionsista

[A] Automaattista push-oikeutta ei oleteta, koska repon asetuksia ei ole annettu.

Julkinen Actions-haku:

1. muodostaa saman JSONL-skeeman mukaisen rivin;
2. käyttää `haku_id`:na muotoa `actions:<run_id>:<run_attempt>`;
3. kirjoittaa lokin ja mahdollisen syötteen ajon työtilaan;
4. validoi ne;
5. lataa vain julkisen haun validoidut tuotokset yhdeksi artefaktiksi;
6. liittää artefaktin sisällön muuttamattomana PR:ään. Vasta PR:iin yhdistetty `haut.jsonl` on kanoninen loki.

Myös epäonnistuneen haun turvallinen lokirivi on säilytettävä. Pelkkä Actions-ajonumero ei korvaa kanonista lokia.

Tämä menettely ei väitä, että GitHub-artefaktit olisivat pysyvä tai täydellinen auditointivarasto. Se myös rajaa sopimuksen yhden kierroksen toteutukseksi ilman automaattista PR-bottia.

### 4.6 Nord Pool UMM ja off-record

**UMM**

Julkinen repo saa sisältää vain `umm-tapahtuma`-rivin. Sen sallitut kentät ovat täsmälleen:

```text
skeema
haku_id
alku_utc
loppu_utc
ymparisto             (pakollisesti actions)
tekija
laji                  (umm-tapahtuma)
ihmistarkastus
```

Tapahtuma tarkoittaa vain sitä, että haku tehtiin. Siihen ei lisätä onnistumis-, tulos- tai sisältötietoja. Erityisesti kiellettyjä ovat muun muassa:

- URL, reitti, parametrit, aikaväli ja hakutermit;
- HTTP-runko, virheviesti ja vastausotos;
- raaka tai normalisoitu data;
- aggregaatti, laskelma tai muu johdos, joka paljastaisi UMM-sisältöä;
- tiedostopolku, artefaktin nimi tai Actions-run-viite, jos se johtaisi sisältöön;
- vapaa `tarkoitus`- tai `huomautus`-kenttä.

UMM-haun ajon aikana vastausta ei tulosteta. Siitä ei tehdä Actions-artefaktia, välimuistia, commitia eikä julkista proxya. Mahdollinen sallittu analyysi jää tämän moduulin ulkopuolelle. Julkaisulupa ei oleteta.

**Off-record**

Off-record-aineistoa ei käsitellä tässä moduulissa. Siitä ei kirjoiteta edes lähteestä tai tekijästä tunnistavaa “tapahtumalokia” julkiseen repoon. Tuntematon `off-record`-laji tai vastaava loki-/manifestikenttä hylätään validoinnissa. Tämä on tiukempi rajaus kuin UMM:llä, koska lähtöaineiston §7 kieltää off-record-aineiston repoonsaattamisen missään muodossa.

Jos UMM- tai off-record-sisältöä pääsee vahingossa Actions-lokiin, sitä ei kopioida PR:ään, issueen tai uuteen virheilmoitukseen. Valvoja päättää julkisen ajo- ja lokitiedon käsittelystä. Repossa oleva validaattori ei voi puhdistaa GitHubin omia lokeja.

## 5. Säästeliään käytön tarkistettavat säännöt

Säännöt koskevat vain lokiin kirjattuja hakuja. Validaattori ei voi todistaa, ettei samanaikaisia kirjaa mattomia hakuja ole.

| Tunnus | Sääntö | Koneellinen tarkistus |
|---|---|---|
| S-01 | Valmis haku ja olemassa oleva tulos tarkistetaan ennen uutta hakua. | `valmis_haku.tarkistettu=true` ja ei-tyhjä perustelu. Tarkistuksen aitous on ihmisen vastuulla. |
| S-02 | Täsmälleen sama julkinen kohde + kanonisoitu pyyntö on uudelleenhaku, jos aiempi rivi on jo lokissa. | Duplikaatti vaatii `uudelleenhaku.edellinen_haku_id`:n ja syyn. Kanonisointi: avaimet järjestettynä, tiivis UTF-8-JSON, ei merkkien määräävää tulostusta lokiin. |
| S-03 | [A] Samaa proxyä käyttävät verkkovälit eivät saa mennä päällekkäin moduulin haussa. | Lokirivien `[alku,loppu)`-välit lajitellaan proxyittain; päällekkäisyys on virhe. Tämä on tiukempi kuin pelkkä raskaiden hakujen rajoitus. |
| S-04 | Raskasta hakua ei tehdä kaappausikkunassa. | [A] Koska tarkkaa kaappausaikaa ei annettu, moduulin varovainen koneellinen kieltoalue on koko kuun ensimmäinen UTC-vuorokausi. Raskas väli ei saa leikata sitä. |
| S-05 | Fingrid-datasarjahauissa käytetään `start`, `end` ja `size`; vaikuttamattomia korvikkeita ei hyväksytä. | `startTime`, `endTime`, `page`, `pageSize` ja `limit` hylätään. `start`/`end` ovat ISO-aikaleimoja ja `size` on kokonaisluku. |
| S-06 | Pitkät Fingrid-haut viipaloidaan. | Moduulin uudessa datasarjahaussa `size` on välillä 1–380. Näin 400 rivin ylärajaa ei käytetä viipaleiden suunnittelurajana. |
| S-07 | Fingrid-kutsut ovat peräkkäisiä eikä niitä pommiteta. | S-03 lisäksi seuraavan Fingrid-haun alun on oltava vähintään 1,8 s edellisen lopun jälkeen. |
| S-08 | Fingrid-virheen jälkeen käytetään backoffia eikä loputonta uudelleenyritystä. | Enintään kolme yritystä. Virheyrityksen lopusta seuraavaan alkuun vähintään 6 s; ohjeistettu kohdeväli oppaaseen on 6–8 s. |
| S-09 | HTTP 200 + `Fingrid returned 429` on virhe. | `runko=lahde_virhe`, `virhe_luokka=fingrid-429`; tällainen yritys ei voi olla onnistunut. |
| S-10 | DS 105:ää ei hyväksytä spot-hinnan lähteeksi. | Onnistunut julkinen haku, jonka `ds=105` ja tarkoitus on hintasarja, hylätään. Oppaaseen ohjataan ENTSO-E-day-ahead-hakuun. |
| S-11 | ERA5-haun ikkuna on enintään 400 vrk. | Aikaleimoista laskettu kesto yli 400 vuorokautta hylätään ennen hakua ja lokin validoinnissa. |
| S-12 | VTV:n haku on kevytä ja samaa tulosta uudelleenkäytetään 30 vrk. | `aci-avoimuus-proxy`-rivi ei saa olla `raskas=true`. Sama onnistunut pyyntö alle 30 vrk:n sisällä edellisestä on virhe, vaikka siihen liittyisi uudelleenhaun perustelu. |
| S-13 | VTV:n 403 tai 429 tarkoittaa lopetusta. | Kyseisen yrityksen jälkeen samassa lokirivissä ei saa olla uutta yritystä. Jälkikäteen ei voida todistaa, ettei tekijä aloittanut erillistä kirjaa matonta hakua. |
| S-14 | Yksi hakija tekee raskaan haun, muut käyttävät tulosta. | S-03 havaitsee lokitettujen hakujen päällekkäisyyden. Actions `concurrency` estää vain saman workflow’n omat rinnakkaisuudet. |
| S-15 | Kuivaharjoitukset ja diagnoosit ovat jäljitettäviä eivätkä näy normaalina onnistumisena. | `kuivaharjoitus=true`, PR-viite sekä Actionsissa run ID ja attempt ovat pakollisia. |

Valmiiden aineistojen tarkistuksessa TN-025:n Fingrid- ja ENTSO-E-tarpeissa on erikseen tarkastettava SM-020:n kattavuus. Sitä ei saa ohittaa pelkällä väitteellä “ei ehditty katsoa”.

Reaaliaikaista lukkoa työtilan ja Actions-ajojen välille ei rakenneta. Sellainen vaatisi erillisen palvelun tai repon ulkopuolisen koordinointikanavan, jotka ovat tämän kierroksen ulkopuolella.

## 6. Käyttöehdot ja julkaisurajat

| Lähde tai aineisto | Moduulin pakollinen käsittely |
|---|---|
| Nord Pool UMM | Vain §4.6:n minimitapahtuma. Ei dataa, johdoksia, lokeja sisällöstä, artefakteja tai julkista proxya. |
| Off-record | Ei moduulin käsittelyyn eikä repoon. |
| Digitraffic talvimerenkulku | Lokin pyyntö voi olla julkinen, mutta julkaistava tulos on vain kooste merialue × kuukausi. Manifestissa on ilmoitettava tämä aggregaatti; sen semanttinen oikeellisuus on ihmistarkastus. |
| VTV Avoimuusrekisteri | Kevyt käyttö, S-12 ja S-13. Moduuli ei väitä rakentavansa Workers Cache -välimuistia. |
| `budjetti.vm.fi` | Automaattinen haku ja proxy kielletty. Moduuli ei tarjoa sille hakureittiä. Mahdollinen manuaalinen lähdekäsittely ei ole moduulin automaattihaku. |
| Hankeikkuna ja Valtiokonttori | CC BY 4.0 -lähdeviite säilytetään manifestissa ja jatkojalostetussa julkaistussa aineistossa. |
| Fingrid | Rekisterissä mainittu lähde- ja CC BY -lisenssitieto säilytetään jatkojalostetussa aineistossa. |
| Muut julkiset lähteet | Lisenssiä tai julkaisuoikeutta ei arvata. Ennen datan commitia `julkaisu`-kenttä on täytettävä ja ihminen on tarkistanut sen. |

Validaattori voi tarkistaa kenttien olemassaolon, tiedostopolun ja aggregaatin **ilmoitetun muodon**. Se ei voi päätellä lisenssin oikeellisuutta tai sitä, sisältääkö näennäinen kooste edelleen kiellettyä yksityiskohtaista aineistoa.

## 7. Proxyoppaan rakenne ja ajantasaisuus

### 7.1 Korttimuoto

`PROXYOPAS.md`:ssa on yksi `## <proxynimi>`-osio jokaista `proxyt.json`:n alkiota kohden. Jokaisessa kortissa on seuraavat kentät tässä järjestyksessä:

1. **Tila ja todennettu ajankohta**  
   Mitä on todettu, milloin ja millä todisteella. “Todennettu 29.8.” ei saa muuttua väitteeksi “toimii aina”.
2. **Lähteet ja käyttöympäristö**  
   Työtila, Actions tai ei käytössä. Suoria työtilahakuja ei lisätä oppaaseen lähtöaineiston §4:n vastaisesti.
3. **Omat lähdemateriaalit**  
   Proxyrepon ja sen README:n viitteet. README on toteutuksen ensisijainen lähde reiteille; tämä opas on ACI:n käyttömenettelyn lähde.
4. **Reitit, parametrit ja metodit**  
   Vain todetut tiedot. Puuttuva tieto merkitään `ei dokumentoitu lähtöaineistossa`.
5. **Vastauksen tarkistus ja hiljaiset ansat**  
   Mitä rungosta tai paluutunnisteesta on vertailtava ennen kuin haku voidaan merkitä onnistuneeksi.
6. **Säästeliäs käyttö**  
   Peräkkäisyys, viipaleet, yritykset, tunnetut rajat, kaappausikkuna ja tulosten uudelleenkäyttö.
7. **Käyttöehdot ja julkaisu**  
   Lähdeviite, sallittu julkaisumuoto ja kielletyt lokikentät.
8. **Olemassa olevat työkalut ja valmiit tulokset**  
   Viittaukset tiedostoihin tai tuloshakemistoihin, ei niiden sisällön kopioiminen.
9. **Provenienssi ja syötekerros**  
   Havainto, reanalyysi, laskettu aineisto tai ennuste sekä tarvittava ihmissijoituspäätös.
10. **Tuntemattomat ja muutoshistoria**  
    Avoimet kohdat ja viimeisin käyttäytymisen muutos tai uusintatesti.

Uusia reittejä, parametreja, aikaleikkoja tai lukemia ei kirjoitata oppaaseen “todennäköisinä”. Puuttuva tieto jää avoimeksi.

### 7.2 Päivitysmekanismi

- Jos haun aikana havaitaan, että opas ja käyttäytyminen eroavat, tulosta ei merkitä luotettavaksi pelkän HTTP-statuksen perusteella.
- Reitin, parametrin tai ansa­käyttäytymisen muutos päivitetään oppaaseen **samassa PR:ssä** kuin uusi hakukoodi tai uusi havainto, tai PR:ään kirjataan erikseen miksi opasta ei vielä voida päivittää.
- Jokainen lokirivi sitoo haun `opas_viite`-kentällä käytettyyn oppaan tarkistusversioon.
- Oppaan muutoshistoria erottaa vanhat havaintopäivät uusimmasta tarkistuksesta.
- Validointi tarkistaa korttien ja katalogin rakenteen, mutta **ei** hae proxyn README:ta verkosta eikä voi todistaa oppaan ajantasaisuutta.
- Kiinteää “vanhenemispäivää” ei keksitä. Uusi havainto ja ennen uutta reittiä tehtävä ihmistarkastus ovat päivityslaukaisijat.

## 8. Validointityökalu

### 8.1 Nimi ja rajapinta

Työkalu on `tieto/tools/validoi_tieto.py`, vain Pythonin vakiokirjasto.

```bash
python3 tieto/tools/validoi_tieto.py --repo-juuri .
```

Valinnaiset testaukseen tarkoitetut argumentit:

```bash
python3 tieto/tools/validoi_tieto.py \
  --repo-juuri <polku> \
  --loki <haut.jsonl> \
  --syotteet <syotehakemisto>
```

Jos `--loki` tai `--syotteet` jätetään pois, käytetään §2:n kanonisia polkuja.

Paluuarvot:

- **0**: kaikki tarkistukset hyväksytty;
- **1**: yksi tai useampi validointivirhe;
- **2**: käynnistys-, argumentti- tai I/O-virhe, esimerkiksi lukupyynnön kohdetiedostoa ei voi avata.

Rikkinäinen JSON on validointivirhe eli paluuarvo 1, ei käyttövirhe.

Virherivi:

```text
ERROR <virhekoodi> <tiedosto>:<rivi> <lyhyt viesti ilman syotearvoa>
```

Manifestin tai muun ei-JSONL-tiedoston rivi voi olla `0`, jos tarkkaa lähderiviä ei ole saatavilla. Virheessä ei tulosteta lokirivin sisältöä, parametrien arvoja, UMM-rivin kenttää tai epäillyn salaisuuden arvoa.

Työkalu:

- ei tee verkkopyyntöjä;
- ei muuta tiedostoja;
- ei lataa GitHub Actions -lokeja;
- ei tulosta validoitavaa dataa;
- käyttää determinististä järjestystä virheissä ja ristiintarkistuksissa.

### 8.2 Mitä työkalu tarkistaa

1. JSONL:n syntaksin, kaksoisavaimet, skeeman, tyypit, pakollisuudet, enumit ja tuntemattomat kentät.
2. Aikaleimat, välien järjestyksen, yritysjärjestyksen ja uniikit `haku_id`:t.
3. Proxykatalogin ja oppaan vähimmäiskorttien vastaavuuden.
4. Työtilan suoran haun kiellon. Työtilassa `kohde.proxy=null` ei ole sallittu moduulin automaattisessa haussa.
5. UMM-rivin tarkan sallittujen kenttien joukon ja off-record-merkintöjen kiellon.
6. HTTP-statuksen ja rungon ristiriidat.
7. §5:n koneellisiksi merkityt säästeliäässäännöt.
8. Julkisen repo-tuloksen olemassaolon ja SHA-256-tiivisteen.
9. Syötemanifestin skeeman, CSV-linkin, tiivisteen, rivimäärän, tuntivälin, aukottomuuden ja aikavälin.
10. Kalibrointivuoden lasketun tuntimäärän.
11. Manifestin ja hakulokin `haku_id`-linkin.
12. ERA5:n ja FMI:n provenienssisäännöt §9.5:n mukaisesti.
13. Ettei virhetuloste toista syötteen arvoja.

### 8.3 Mitä työkalu ei tarkista

- lokin täydellisyyttä eli kirjaa mattomia hakuja;
- reaaliaikaista lukkoa eri istuntojen välillä;
- pyynnön todellista lähettämistä tai palvelimen vastausta;
- `valmis_haku`- ja `ihmistarkastus`-vakuutusten totuutta;
- `raskas`-luokituksen oikeellisuutta;
- lisenssin oikeellisuutta tai julkaisuluvan olemassaoloa;
- vapaassa tekstissä olevan salaisuuden tai UMM-sisällön semanttista tunnistamista kaikissa tapauksissa;
- oppaan tai proxy-README:n ajantasaisuutta verkosta;
- fysikaalisen lämpötilan oikeellisuutta tai mallinnumeerisia tuloksia;
- aikaisemmin julkiseen Actions-lokiin päässyneen sisällön poistamista.

## 9. Hyväksymistestit

### 9.1 Testiajuri

Testit käyttävät vain `unittest`:a, väliaikaishakemistoja ja synteettisiä tietoja:

```bash
python3 -m unittest discover -s tieto/tests -v
```

Jokainen testi rakentaa oman repojuuren, vähimmäiskatalogin, oppaan ja syötehakemiston. Testit eivät käytä verkkoa eivätkä vaadi oikeaa Kuopion aineistoa.

Seuraava `B` on testien kelvollinen perusrivi. Muutokset tehdään syväkopioon.

```json
{
  "skeema": "tn025-haku/1",
  "haku_id": "actions:100:1",
  "alku_utc": "2026-12-03T10:00:00Z",
  "loppu_utc": "2026-12-03T10:00:01Z",
  "ymparisto": "actions",
  "tekija": "synteettinen-testi",
  "laji": "julkinen-haku",
  "tarkoitus": "Validaattorin synteettinen testi",
  "kohde": {
    "lahde": "ERA5",
    "proxy": "aci-nve-proxy"
  },
  "pyynto": {
    "menetelma": "GET",
    "reitti": "/era5/hourly",
    "parametrit": {
      "lat": 62.89,
      "lng": 27.68,
      "start": "2026-01-01T00:00:00Z",
      "end": "2026-01-02T00:00:00Z"
    },
    "post_runko": null
  },
  "yritykset": [
    {
      "jarjestys": 1,
      "alku_utc": "2026-12-03T10:00:00Z",
      "loppu_utc": "2026-12-03T10:00:01Z",
      "http_tila": 200,
      "runko": "ok",
      "virhe_luokka": null
    }
  ],
  "tila": "ok",
  "raskas": false,
  "valmis_haku": {
    "tarkistettu": true,
    "viitteet": [],
    "perustelu": "Synteettinen testi, ei todellista aineistotarvetta"
  },
  "uudelleenhaku": null,
  "tulos": {
    "tyyppi": "actions-ajo",
    "paikannin": "100/1",
    "sha256": null
  },
  "opas_viite": "PROXYOPAS.md#aci-nve-proxy@SYNTEETTINEN",
  "kuivaharjoitus": false,
  "ajotodiste": {
    "actions_run_id": "100",
    "actions_run_attempt": 1,
    "pr": "PR-SYNTEETTINEN"
  },
  "ihmistarkastus": {
    "tarkistaja": "synteettinen-tarkastaja",
    "aika_utc": "2026-12-03T10:00:02Z",
    "runko_ja_ansat": true,
    "julkaisu_ja_salaisuus": true
  }
}
```

`B` ei väitä, että kyseinen ajo on todella tapahtunut.

Kelvollinen UMM-perusrivi `U` on:

```json
{
  "skeema": "tn025-haku/1",
  "haku_id": "umm:synteettinen:1",
  "alku_utc": "2026-12-03T11:00:00Z",
  "loppu_utc": "2026-12-03T11:00:01Z",
  "ymparisto": "actions",
  "tekija": "synteettinen-testi",
  "laji": "umm-tapahtuma",
  "ihmistarkastus": {
    "tarkistaja": "synteettinen-tarkastaja",
    "aika_utc": "2026-12-03T11:00:02Z",
    "runko_ja_ansat": null,
    "julkaisu_ja_salaisuus": true
  }
}
```

### 9.2 Testitaulukko

| Tunnus | Synteettinen syöte tai muutos | Odotettu tulos |
|---|---|---|
| T-01 | Pelkkä `B`. | Paluuarvo 0; ei virheitä. |
| T-02 | Tyhjä `haut.jsonl` ja tyhjä syötehakemisto. | Paluuarvo 0. |
| T-03 | Ensimmäinen rivi on `B`; toinen rivi on `{"skeema":`. | Paluuarvo 1; `E-JSON`, viittaus `haut.jsonl:2`; rikkinäistä sisältöä ei tulosteta. |
| T-04 | `B`:stä poistetaan `haku_id`. | Paluuarvo 1; `E-PAKOLLINEN`, rivi 1 ja kenttäviittaus. |
| T-05 | `B`:hen lisätään tuntematon kenttä `vastaus_otos`. | Paluuarvo 1; `E-LISAKENTTA`. |
| T-06 | JSON sisältää saman avaimen kahdesti samassa objektissa. | Paluuarvo 1; `E-KAKSOISAVAIN`. |
| T-07 | Pelkkä `U`. | Paluuarvo 0. Lokissa ei ole UMM-pyyntöä tai tulosta. |
| T-08 | `U`:hun lisätään `pyynto`, jonka arvo sisältää merkkijonon `UMM-SALAINEN-SISALTO`. | Paluuarvo 1; `E-RAJOITUS`. Virhetuloste ei sisällä merkkijonoa `UMM-SALAINEN-SISALTO`. |
| T-09 | `U`:hun lisätään `tulos.paikannin = "tieto/umm.csv"` tai muu tuloskenttä. | Paluuarvo 1; `E-RAJOITUS`, eikä validaattori avaa kyseistä polkua. |
| T-10 | `U`:n `ymparisto` muutetaan arvoon `tyotila`. | Paluuarvo 1; `E-RAJOITUS-YMPARISTO`. |
| T-11 | Rivin `laji` on `off-record-tapahtuma` tai vastaava itse keksitty rajattu loki. | Paluuarvo 1; `E-OFFRECORD`. |
| T-12 | `B` muutetaan työtilan `aci-nve-proxy`-hauksi; Actions-kentät nollataan ja PR-viite säilytetään. | Paluuarvo 0. |
| T-13 | Työtilarivi, jossa `kohde.lahde="FMI"` ja `proxy=null`. | Paluuarvo 1; `E-YMPARISTO`. |
| T-14 | Fingridin kelvollinen rivi: parametrit `ds`, `start`, `end`, `size=2`; yksi yritys; runko `ok`. | Paluuarvo 0. |
| T-15 | Fingrid-rivissä `startTime` korvaa `start`:n, `size` puuttuu tai `size=381`. Kolme alitapausta. | Jokainen paluuarvo 1; `E-FINGRID-PARAMETRI`. |
| T-16 | Fingrid-rivissä `http_tila=200`, `runko=lahde_virhe`, `virhe_luokka=fingrid-429`, mutta kokonaisrivin `tila=ok`. | Paluuarvo 1; `E-RUNKO-200`. |
| T-17 | Fingridissä kaksi yritystä, joista ensimmäinen on virhe ja toinen alkaa 2 s myöhemmin. | Paluuarvo 1; `E-FINGRID-BACKOFF`. Kun väli on vähintään 6 s ja kokonaisloppu korjataan, rivi hyväksytään muilta osin. |
| T-18 | Fingrid-rivissä neljä yritystä. | Paluuarvo 1; `E-FINGRID-YRITYKSET`. |
| T-19 | Kaksi Fingrid-riviä niin, että toinen alkaa alle 1,8 s edellisen lopusta eikä päällekkäisyyttä ole. | Paluuarvo 1; `E-FINGRID-VALI`. |
| T-20 | `B`:n ERA5-jakso muutetaan yli 400 vuorokauden pituiseksi. | Paluuarvo 1; `E-ERA5-IKKUNA`. Tasan 400 vuorokauden synteettinen jakso hyväksytään tämän säännön osalta. |
| T-21 | Kaksi eri `haku_id`:tä, sama proxy ja leikkaavat verkkovälit; pyynnöt muutetaan erilaisiksi, jotta duplikaattisääntö ei peitä virhettä. | Paluuarvo 1; `E-PARALLELLI`. |
| T-22 | `B`:n `raskas=true` ja verkkoväli osuu kuun ensimmäiselle UTC-vuorokaudelle. | Paluuarvo 1; `E-KAAPPAUSIKKUNA`. |
| T-23 | Kaksi täsmälleen samaa julkista pyyntöä eri `haku_id`:llä ilman `uudelleenhaku`-viitettä. | Paluuarvo 1; `E-UUDELLEENHAKU`. Viite ja ei-tyhjä syy täyttävät yleisen säännön. |
| T-24 | Kaksi onnistunutta identtistä `aci-avoimuus-proxy`-pyyntöä alle 30 vrk:n sisällä; jälkimmäisessä on kyllä uudelleenhaun viite. | Paluuarvo 1; `E-VTV-30VRK`. |
| T-25 | VTV-rivissä HTTP 403 tai 429 ja sen jälkeen toinen yritys. Kaksi alitapausta. | Paluuarvo 1; `E-VTV-LOPETA`. |
| T-26 | `aci-avoimuus-proxy`-rivissä `raskas=true`, mutta ei kaappausikkunaa. | Paluuarvo 1; `E-VTV-RASKAS`. |
| T-27 | `B`:ssä `kuivaharjoitus=true` mutta `ajotodiste.pr=null`. | Paluuarvo 1; `E-TODISTE`. |
| T-28 | `B`:n proxy muutetaan arvoon `aci-olematon-proxy`. | Paluuarvo 1; `E-PROXY`. |
| T-29 | Katalogissa on sama proxy kahdesti tai oppaasta puuttuu katalogin vaatima kortti. Kaksi alitapausta. | Paluuarvo 1; `E-KATALOGI` tai `E-OPAS-KORTTI`. |
| T-30 | Kelvollinen kolmen peräkkäisen tunnin CSV ja manifesti; tiiviste lasketaan testissä; lokin `tulos` osoittaa CSV:hen. | Paluuarvo 0; kolme riviä, ei aukkoja. |
| T-31 | T-30:n CSV:stä poistetaan keskimmäinen tunti ja manifestin `rivit` muutetaan vastaamaan tiedostoa. | Paluuarvo 1; `E-SYOTE-AUKKO`. Rivimäärän korjaaminen ei hyväksy aukkoa. |
| T-32 | T-30:n manifestin SHA-256 muutetaan vääräksi. | Paluuarvo 1; `E-SYOTE-SHA256`. |
| T-33 | CSV:hen lisätään tyhjä lämpötila, `NaN` tai kaksoisaikaleima. Kolme alitapausta. | Paluuarvo 1; `E-SYOTE-ARVO` tai `E-SYOTE-AIKA`. |
| T-34 | `kattavuus=kalibrointivuosi`, mutta UTC-alku ja -loppu eivät muodosta täyttä kalenterivuotta tai tuntimäärä on väärä. | Paluuarvo 1; `E-SYOTE-VUOSI`. |
| T-35 | ERA5-manifesti, jossa `aineistolaji=reanalyysi`, `korvaa_paikallisen_havainnon=true` ja `luokka=O`. | Paluuarvo 1; `E-PROVENIENSSI`. Luokka `A` hyväksytään, kun kuvaus ja epävarmuus kertovat sijoituksen. |
| T-36 | FMI-asemahavainnon manifesti: `aineistolaji=havainto`, `luokka=O`, `korvaa_paikallisen_havainnon=false`, aseman paikannin mukana. | Paluuarvo 0 provenienssin osalta. |
| T-37 | Manifestin `haku_id`:tä ei löydy lokista. | Paluuarvo 1; `E-SYOTE-HAKULINKKI`. |
| T-38 | Julkinen `repo-polku` osoittaa puuttuvaan tiedostoon tai hakemiston ulkopuolelle `..`:lla. | Paluuarvo 1; `E-TULOS-POLKU`; tiedoston avaamista ulkopuolelle ei tehdä. |
| T-39 | T-08:n ja T-03:n virhetulosteet sekä onnistuneen ajan standardituloste tutkitaan merkkijonoina. | Missään ei toisteta syötteen parametriarvoja, UMM-kanaria tai rikkinäisen rivin sisältöä. |
| T-40 | Testiajuri estää verkkokutsut korvaamalla `socket.socket`:n poikkeusta heittävällä testikaksoisella ja ajaa kaikki edelliset testit. | Verkkokutsuja ei tapahdu; tulokset ovat samat kuin ilman tätä suojausta. |

Testi saa tuottaa useamman virheen samasta syötteestä, mutta taulukossa mainitun virhekoodin on oltava mukana. Hyväksymistesti ei saa vaatia virheiden epädeterminististä järjestystä.

### 9.3 Toteutuksen hyväksymisportti

Automaattisen hyväksynnän edellytykset:

1. T-01–T-40 läpäisevät.
2. `python3 tieto/tools/validoi_tieto.py --repo-juuri .` palauttaa 0.
3. Kaikki 12 proxykorttia ovat olemassa, mutta puutteelliset tiedot on merkitty puutteellisiksi.
4. Oppaassa ei ole uusia lähtöaineistossa tai rakentajan myöhemmin todistamattomasti esittämissä tiedoissa olevia reittejä tai rajoja.
5. Lokissa ei ole testiaineistoa kanonisena tuotantolokina.

Ensimmäinen oikea Actions-haku hyväksytään lisäksi vain, kun:

- valvoja on ratkaissut lopun [?]-kysymykset;
- loki, manifesti ja julkaistava CSV tulevat samaan PR:ään;
- täysi kalibrointivuosi on validaattorin laskemana 8 760 tai 8 784 tuntia;
- CSV:n tiiviste ja `haku_id` täsmäävät;
- Actions-tulosteessa ei ole raakavastausdataa;
- ihminen on tarkistanut lähdeviitteen, julkaisuoikeuden, provenienssin ja sen, ettei ERA5:ta esitetä FMI-asemahavaintona.

## 10. Vastaukset lähtöaineiston §9:n avoimiin kysymyksiin

### 9.1 Kattaako moduuli kaikki proxyt vai vain TN-025:n käyttämät?

**Päätös:** katalogi ja oppaan rakenne kattavat kaikki lähtöaineiston 12 proxya; toteutetut koneelliset erikoissäännöt ja ensimmäinen testattu haku kohdistetaan TN-025:n tarpeisiin.

Perustelu: pelkkä TN-025:n proxyjen opas jättäisi muut haut ilman yhteistä kirjaustapaa ja aiheuttaisi myöhemmin toisen lokin. Kaikkien reittien yksityiskohtainen dokumentointi yhdellä kierroksella sen sijaan johtaisi arvailuun. `aci-transmission-proxy`:n tapainen puutteellinen kortti on siksi parempi kuin keksitty täydellinen kortti.

### 9.2 Mihin hakuloki kirjoitetaan, kun haku tehdään työtilasta?

**Päätös:** samaan `tieto/loki/haut.jsonl`-tiedostoon kuin Actions-haut. Tekijä lisää yhden rivin ja tuo sen PR:ään; myös epäonnistunut haku kirjataan.

Perustelu: kaksi erillistä lokia rikkoisi duplikaatti-, rinnakkaisuus- ja uudelleenkäyttötarkistukset. Työtilan kirjauksen täydellisyyttä ei voida teknisesti taata ilman välityspalvelinta, joten rajoitus on nimenomaisesti tunnustettu.

### 9.3 Miten UMM-haku kirjataan ilman vuotoa?

**Päätös:** UMM:stä kirjataan vain hakutapahtuman olemassaolo, aika, ympäristö, julkinen tekijäalias ja ihmisen salaisuustarkastus. Off-record-aineistosta ei kirjata julkista tapahtumalokiakaan.

Perustelu: UMM-tapauksessa pelkkä tapahtuma täyttää jäljitettävyystarpeen ilman hakuehtoja tai johdoksia. Off-record-kielto on laajempi, joten UMM:n minimilokia ei automaattisesti sovelleta siihen.

### 9.4 Miten opas pysyy ajan tasalla?

**Päätös:** proxyjen README:t ovat toteutuksen lähteitä, `PROXYOPAS.md` on ACI:n käyttömenettelyn ja havaittujen ansojen lähde. Kortit sisältävät havaintopäivän, todisteen, tuntemattomat kohdat ja muutoshistorian. Lokirivi sitoutuu `opas_viite`-versioon, ja havaittu käyttäytymismuutos vaatii opaspäivityksen tai eksplisiittisen poikkeaman samassa PR:ssä.

Perustelu: kaikkien README:iden kopiointi vanhenisi heti. Staattinen CI ei voi todistaa ulkoisen proxyn ajantasaisuutta, joten siitä ei tehdä näennäistä “opas on tuore” -tarkistusta.

### 9.5 Lasketaanko ERA5 ja FMI samaksi suureeksi?

**Päätös:** ne voivat edustaa samaa fyysikalista suuretta ja yksikköä, mutta ne eivät ole samaa provenienssia.

- FMI:n aseman havainto voi olla `luokka=O`, `aineistolaji=havainto`, kun asema, aikaleima, kattavuus ja paikannin on kirjattu.
- ERA5 on `aineistolaji=reanalyysi`. Kun ERA5-ruutua käytetään Kuopion paikallisen lämpötilan sijaisena, mallin syötteen `luokka=A`, `korvaa_paikallisen_havainnon=true`, eikä sitä merkitä asemahavainnoksi.
- Jos FMI-asemaakin käytetään jonkin muun paikan sijaisena, itse havainto voi olla O, mutta sijoituspäätös ja sen epävarmuus on merkittävä erikseen.
- Sarjoja ei saa nimetä yhteiseksi “mitatuksi Kuopion lämpötilaksi” tai silottaa yhteen ilman erillistä johdettua aineistoa ja uutta provenienssia.

Perustelu: yhteinen suure helpottaa syötekerrosta, mutta luokkarajapinnan säilyttäminen ja `aineistolaji`-tarkenne estävät reanalyysin muuttumisen näennäisesti havaituksi paikallisarvoksi.

## 11. Arkkitehdin [A]-oletukset yhteenvetona

- [A] Kaikki kuun ensimmäisen UTC-vuorokauden raskaat haut estetään, koska tarkkaa kaappauksen kestoa ei annettu.
- [A] Kaikki saman proxyn lokitellut verkkovälit pidetään erillisinä, ei vain raskaat haut.
- [A] Actions-tuotokset viedään artefaktina PR:ään; automaattista push-oikeutta ei oleteta.
- [A] Ensimmäisessä täyden vuoden haussa käytetään dokumentoitua ERA5-proxyreittiä ja testattuja Kuopion koordinaatteja.
- [A] Kalibrointivuosi tarkoittaa syötemanifestissa täyttä UTC-kalenterivuotta; paikallisen vuoden rajojen käyttö vaatisi erillisen aikavyöhykepäätöksen.
- [A] ERA5:n käyttö Kuopion paikallisena sijaisarvona on mallinnusoletus A, vaikka ERA5 olisi julkaistu historiallinen reanalyysiaineisto.

## [?]-kysymykset valvojalle

1. **[?] Kalibrointivuosi:** Mikä on ensimmäisen Kuopion Actions-haun tarkka kalibrointivuosi ja hyväksyykö valvoja sen toteuttamisen täytenä UTC-kalenterivuotena? Lähtöaineisto ei anna yksikäsitteistä vuotta eikä aloitus- ja lopetusaikaa.
2. **[?] ERA5:n julkaisu:** Vahvistatko ennen CSV:n commitia ERA5/Open-Meteo-aineiston julkaisu-, lisenssi- ja lähdeviitevaatimukset? Niitä ei ole annettu lähtöaineistossa, eikä sopimus oleta julkaisuoikeutta pelkän teknisen saatavuuden perusteella.
3. **[?] Koordinointi ja PR-menettely:** Hyväksyykö valvoja, että tällä kierroksella rinnakkaisuus estetään vain lokitarkistuksin, ihmismenettelyllä ja saman workflow’n `concurrency`-asetuksella, ja että Actions-tuotokset viedään artefaktin kautta PR:ään ilman automaattista push-oikeutta? Samalla hyväksyttäisiin konservatiivinen koko kuun ensimmäisen UTC-vuorokauden raskaiden hakujen kielto.
4. **[?] UMM-minimitiedot:** Hyväksyykö valvoja julkiseen repoon tasan §4.6:n UMM-tapahtumatiedot eli sen, että UMM-haku tehtiin, sen alku- ja loppuajan, Actions-ympäristön, julkisen tekijäaliaksen ja salaisuustarkastuksen? Jos jopa nämä ovat liikaa, UMM-loki on jätettävä kokonaan pois eikä sitä saa korvata vapaamuotoisella merkinnällä.
