# OGAS3 — ohje Claude-istunnoille

Lue tämä ennen kuin muutat mitään. Repo on Marko Ruotsalaisen (ACI) mittausjärjestelmä
suomalaisen lainvalmistelun seurantaan. Kieli: suomi, kuiva ja suora.

## Pysyvät säännöt

- **Lukitut tiedostot eivät muutu.** Ennakkorekisteröinnit (`ennakkorekisteroinnit/*/q*.md`,
  `kehikko.md`, `prompt.md`, `ihminen.json`, `otos.json`) ja niiden mittauskoodi on lukittu
  yhdistettäessä. Korjaus = uusi `poikkeama_N.md` (+ tarvittaessa `*_poikkeama_N.py`),
  kirjattuna ENNEN tulosta, jota se koskee. Ensisijainen tulos lasketaan aina lukitulla koodilla.
- **Muutokset PR:nä**, ei suoraan mainiin. Käyttäjä yhdistää.
- **Snapshotit ovat todisteita**, niitä ei muokata.
- **Ei API-avaimia keskusteluun.** Avaimet ovat GitHub Actions -salaisuuksina:
  `MOONSHOT_API_KEY` (Kimi), `OGAS3ANTH_API_KEY` (Claude API, workspace-rajattu).
- Vain vakiokirjasto (ks. `monthly-snapshot.yml`).

## Kimi K3.1 Pro (Moonshot AI) — kaksi roolia

Otettu mukaan 12.11.2026. Avoimen painon malli, OpenAI-yhteensopiva API
(`https://api.moonshot.ai/v1`, malli `kimi-k3.1-pro`). Ei päivättyjä snapshot-tunnisteita
eikä `system_fingerprint`:iä; knowledge cutoffia ei ole julkaistu.

### 1. Luokittelija (stance) — validoitu, ei vielä tuotannossa

- Tehtävä: lausunnon vastauksen kanta luonnokseen (kannattaa / kannattaa_muutoksin /
  vastustaa / ei_kantaa / epaselva). Kaikki muu putkessa on determinististä.
- Validointi `ennakkorekisteroinnit/stance/`: `kehikko.md` → `otos.json` → `ihminen.json`
  → `stance.py` → `arviointi.md`. Tila ja johtopäätökset: **`tila.md`**.
- Tulos: kaikki neljä (Kimi low/max, Sonnet 5.5 low/high) läpäisivät lukitun säännön;
  valinta **Kimi low** (κ 0,634, toistot 0,947, 0 keksittyä otetta, 0 muotovirhettä).
- Rajoitteet: mittapuu oli nopea käsikoodaus (`rajoite_1.md`), n = 31, luottamusvälit
  päällekkäin. Kehikon aukko: perustelujen täydennyspyyntöjä ei voi luokitella ilman
  luonnoksen sisältöä. **Ennen tuotantoa kehikko v0.2** (lista `tila.md`:ssä).
- Tietohorisontti: varma raja `classified_at`, ehdollinen julkaisupäivä 2026-10-23.
- Tietueet `aci/stance/v0.1`, ei `classification.py`:n `llm_classification`-kenttää.

### 2. Riippumaton katselmoija — käytössä

- `tools/katselmointi.py` + workflow `katselmointi` (käsin). Pyyntö tiedostona
  `katselmoinnit/<nimi>-pyynto.txt`, vastaus committautuu `<nimi>-vastaus-<pvm>.md`.
  Vastaus striimataan (ilman striimausta yhteys katkesi ~17,5 min kohdalla, aether-one).
  Oletus max-effort, katto 48k; molemmat workflow-syötteitä. **Katto sisältää
  päättelytokenit**: Q-001-katselmointi käytti 29 456 / 32 000, josta päättelyä 23 647.
- Katselmointi on **lausunto, ei mittaus**. Jokainen löydös tarkistetaan koodia ja dataa
  vasten ennen kuin siitä kirjataan mitään.
- Ensimmäinen (13.11.2026): Q-001:n mittauskoodi vs esirekisteröinti → Q-001
  `poikkeama_2.md` (toimijoiden yhdistäminen, pudonneet lausunnot) ja YVA-kaappauksen
  502-vika (`yva.py` uudelleenyritys, lähdevirheet punaiseksi).
- Pyyntöön mukaan kaikki, mitä katselmoija tarvitsee (myös apumoduulit kuten `yva.py`,
  `actors.py`): Kimillä ei ole verkkoa eikä repoa. Rivinumerot koodiin. Kielto ehdottaa
  lukittujen rajojen muuttamista.

Katselmoija kannattaa vain, kun ulkoista mittapuuta ei ole. Jos testivektorit, synteesi
tai tahallinen rikkominen (negatiivikontrolli) ratkaisee kysymyksen, ne ovat halvempia
ja varmempia kuin lausunto.

### Mihin Kimiä EI käytetä

- **Lukittuihin mittauksiin** (Q-001 H1–H4 ovat laskentaa kiinteillä listoilla).
- Liitosavaimiin, aikaleimoihin, diaarinumeroiden poimintaan: regex ja koodi.
- Mittapuuksi itselleen: Kimi arvioi huonosti omaa suoritustaan.

## Nord Pool UMM — vain sisäiseen tutkimukseen

Päätetty 16.11.2026. `ummapi.nordpoolgroup.com/messages` vastaa ilman avainta, mutta
Nord Poolin ehdot sallivat lataamisen, tallentamisen ja käytön analyysiin ja
tutkimukseen; uudelleenjulkaisu tai muille saataville asettaminen vaatii kirjallisen
luvan. Repo ja sen Actions-lokit ovat julkisia, joten:

- **UMM-viestejä ei committata** eikä niitä tulosteta Actions-lokeihin tai artefakteihin
  (`umm-testi`-ajon 43860594142 lokit poistettu tästä syystä).
- **Ei julkista proxya**, joka välittäisi viestejä.
- Data haetaan käsin (Nord Poolin UMM-sivun xlsx-vienti) tai suoraan työtilaan, ja
  käsitellään paikallisesti hakemistossa `umm-paikallinen/` (gitignore).
- Siirtokeskeytykset ovat saatavilla myös ENTSO-E:stä; sen ehdot tarkistetaan erikseen,
  jos niitä halutaan julkaista.

## Talvimerenkulku (Digitraffic) — vain koosteet

Päätetty 26.11.2026. `tools/talvimeri.py` + workflow `talvimeri` keräävät jäänmurtaja-avustuksen
odotukset (winter-navigation v2, WAIT) merialueittain SM-024 § 09:n ennakkokirjausta varten.
Data on CC BY 4.0, mutta **julkaistaan vain koosteet** (merialue × kuukausi): ei alusten tai
murtajien tunnisteita, sijainteja eikä yksittäisiä tapahtumia — ei commiteissa, lokeissa eikä
artefakteissa. Kohdistussääntö on lukittu tiedoston docstringissä ennen talven 2026–2027 tulosta;
muutos = poikkeamakirjaus. Työtilasta haku proxyn kautta (`aci-policy-proxy ?meri=`).
Vertailutaso: `data/talvimeri/2025-2026.json` (rajapinnan historia alkaa 11/2025).

## Väiterekisteri — vaihe 1 (työkalu, ei sisältöä)

Päätetty 27.11.2026. `tools/vaiterekisteri.py`: skeema, validointi ja kyselyt korpuksen väitteille.
Määrittely ja hyväksymistesti H1 ovat sivuston repon `SEURANTA.md`:ssä. Yksikkö on väitteen
esiintymä; `same_claim` yhdistää esiintymät eikä niitä koskaan sulauteta. Validointi erottaa
KONE-, IHMINEN- ja AVOIN-ehdot; KONE-läpäisy ei kerro sisällön oikeellisuudesta.

- **H1 on suljettu.** Sitä ei käytetä testinä, regressiona eikä täytön apuna ennen vaihetta 3.
  Testit (`tests/test_vaiterekisteri.py`) käyttävät vain synteettistä aineistoa.
- **Vaihe 2, sokkotäyttö:** WP-020, CN-008, CN-030, SM-024 poimii toimija, joka ei ole nähnyt H1:tä
  (Kimi katselmointi-workflown kautta). Syöte, tuotos ja ihmisen korjaukset tallennetaan erikseen
  ja muuttumattomina. Claude-istunnot, jotka ovat nähneet H1:n, eivät täytä rekisteriä.
- **Vaihe 2 tehty 27.11.2026:** pyyntö, vastaus ja `vaiterekisteri-taytto-kimi.json` (raakatulos, ei muuteta).
  Pyynnön periaate 6 yhdisti "ei merkintää" ja "[—]" arvoksi "—"; skeemaan lisättiin `ei_merkitty`, ja
  `tools/vaiterekisteri_merkinnat.py` siirtää merkinnät mekaanisesti lähdetekstistä erilliseen tiedostoon
  (`…-kimi-merkinnat.json` + raportti). Siirto ei koske suhteisiin.
- **Ihmisen tarkistus on kontaminoitunut:** Marko ja tämän vaiheen Claude-istunnot ovat nähneet H1:n.
  Suhteiden korjaukset tehdään erilliseen tiedostoon tekijöineen ja perusteluineen, mutta ne eivät ole sokkoja.
- **Vaihe 3, vertailujärjestys:** (1) ensisijainen: H1 vs Kimin raakatulos (merkintäsiirto sallittu, koska
  mekaaninen eikä koske suhteita); (2) toissijainen, merkitään kontaminoituneeksi: H1 vs ihmisen korjaama
  versio. Ero 1:n ja 2:n välillä mittaa tarkistajan siirtymää kohti H1:tä. Tulokset kirjataan sellaisinaan.

## Rinnakkaiset Claude-istunnot

Päätetty 1.12.2026. Samassa repossa voi työskennellä kaksi istuntoa samaan aikaan (esim. WEM ja Itämeri).

- **Tunnukset:** uusi Q-numero luetaan mainin `ennakkorekisteroinnit/`-hakemistosta juuri ennen
  käyttöä. Työtilassa käytetty numero ei varaa mitään.
- **Löydökset toisen istunnon koodista** tarkistetaan koodia vasten ennen kirjausta, kuten Kimin
  lausunnot. Lukittuun mittaukseen vaikuttava korjaus tehdään poikkeamana.
- **Toisen istunnon data Q-mittauksessa:** syötetarkistus (yhteenvetoluvut, ei päiväkohtaisia
  arvoja lopputuloksen rinnalla) on sallittu milloin tahansa. Selittävä analyysi on sallittu vasta
  lukitun tuloksen jälkeen, merkittynä jälkikäteiseksi. Testin osaksi toisen istunnon data tulee
  vain poikkeamana ennen tulosta.
- **Ulkoiset lähteet: yksi hakija kerrallaan.** Kohde ei näe istuntoja vaan lähteen: kaikki
  proxyn kautta kulkevat haut tulevat samasta Cloudflare Workerista. 2.12.2026 neljä istuntoa
  haki ymparisto.fi:tä saman Workerin kautta, ja O–Ö-hakemisto palautti 406:n. Raskaan haun
  tekee yksi istunto, ja muut lukevat commitoidun tuloksen (esim. `snapshots/yva-rekisteri.json`).
  Kuivaharjoitukset ja diagnoosit kirjataan ajonumeroineen ja kellonaikoineen PR:ään.
- **Kaappausikkuna.** Kuukausikaappauksen aikana mainiin ei yhdistetä mitään eikä proxyjen
  kautta ajeta raskaita hakuja. Ikkuna alkaa kuun 1. päivän ajastuksesta (06:17 UTC, varmistus
  13:41) ja päättyy, kun `snapshots/<kk>.json` on mainissa. GitHub voi myöhästyttää ajastusta
  tunteja (2.12.2026 ajo käynnistyi vasta 02:14 UTC), joten tarkista mainista, älä kellosta.
- **WEM-tallenne** (`tools/wem_tallenne.py`, `data/wem-tallenne/`) ja **Itämeri** (`tools/itameri*.py`,
  `data/itameri/`) pidetään erillisinä tiedostoina. Lämpötila haetaan kummassakin omasta lähteestään
  tarkoituksella: Open-Meteo vastaa WEM:iä, FMI havaintoja. Syötetarkistus 1.12.2026:
  `ennakkorekisteroinnit/wem-vertailu/syotetarkistus_2026-12-01.md`.

## Menetelmän rajaus

Päätetty 14.12.2026. OGAS3:n tavoite on menetelmä: luotettavuushistoria lukituista mittauksista.
Aihe: **kenelle energiamurroksen riski siirtyy, ja näkyykö se maksajalle.** Tila ja kalenteri:
`ennakkorekisteroinnit/TULOSTAULU.md` — päivitä se jokaisen lukituksen, poikkeaman ja tuloksen yhteydessä.

- Uusia Q-kysymyksiä ei kirjata ennen kalenterin seuraavia rajauksen sisäisiä mittauksia (Q-015 2/2027,
  Q-001 H3 3/2027, Q-011 ja Q-012 4/2027), ellei Marko päätä toisin.
- Uusi Q vain, jos se täyttää portin: nimetyn toimijan väite tai päätös, julkinen aineisto ja mittauspäivä
  tulevaisuudessa. Jos väite on jo nähty, se kirjataan kuvailevaksi lähtötasoksi, ei testiksi.
- Rajauksen ulkopuoliset lukitut Q:t mitataan aikataulussaan, mutta niitä ei laajenneta.
- Tutkivat sarjat (esim. K-PÄÄTÖS ACI-Genossa) eivät mene tulostauluun.

## Tunnetut ansat

- `stance.py`:n jäsennin ottaa `{`…`}` ahneesti (poikkeama 2): Sonnet kirjoitti 6/62
  kertaa JSONin perään korjausyrityksen. Korjattava ennen tuotantoa.
- Workflow-artefaktit: lataa vain jobin omat tiedostot (koko hakemisto ylikirjoitti
  tuoreet tulokset, ajo 43391570301). Tulos-commitissa `git pull --rebase` ennen pushia.
- Re-run ajaa vanhan commitin version; uusi ajo aina "Run workflow" -napista.
- Katselmointi-workflow haaralla: commit-vaihe rebasoi ajohaaran päälle (ennen mainin päälle → push hylättiin, vastaus hävisi, ajo 43918481837).
- Anthropic-avain ilman workspace-rajausta → HTTP 400 ennen mallia.
- Katselmoinnin tyhjä vastaus (`finish_reason` null, 0 merkkiä; ajo 44168187768, pyyntö 165 000 merkkiä): `katselmointi.py` kirjaa striimin virhe-eventit ja muut rivit kenttään `striimi_muut` ja ajon lokiin. Lue ne ennen uudelleenajoa.
- Dispatch toimii vain, jos workflow-tiedosto on mainissa; `ref=<haara>` ajaa haaran version:
  `gh api -X POST repos/AetherContinuity/ogas3/actions/workflows/katselmointi.yml/dispatches -f ref=<haara> -f 'inputs[pyynto]=katselmoinnit/<nimi>-pyynto.txt' -f 'inputs[effort]=max' -f 'inputs[katto]=48000'`
- Ulkoisten mallien (ChatGPT, Gemini, DeepSeek) luennat käsitellään kuten Kimin lausunnot: jokainen luku tarkistetaan lähteestä ennen käyttöä (keksittyjä lukuja on löytynyt), lukitun tulkinnan muutos poikkeamana.
- Eduskunnan rajapinnassa on kutsuraja (2.12.2026: kaksi täyttä kaappausta 37 min välein, jälkimmäinen katkesi).
  `snapshot.py` odottaa 15 + 45 min ja jatkaa. Älä aja kuivaharjoitusta juuri ennen kaappausta.
- Hankeikkunan tekstikentät ovat `{fi, sv, en}`, ja `fi` voi olla tyhjä: käytä `fetchers.kielikentta`. Pelkkä `fi` pudotti
  9/211 lausuntoa (Q-001 poikkeama 4).
- Snapshotin lähdevirhe ei kaada kaappausta; katso `queries[].error`.
- Aikaleimat: `git log` näyttää commitin oman aikavyöhykkeen. Lukitus- ja tulosjärjestys tarkistetaan UTC:nä (`TZ=UTC git log --date=format-local:…`), muuten järjestys voi näyttää väärältä. Työtilan klooni voi olla matala (`git rev-parse --is-shallow-repository`); vanhat commitit näkyvät vasta `git fetch --unshallow`:n jälkeen.

## Aikataulu

- Q-001 H1/H1b/H2: mitataan 1.12.2026 kaappauksen tracesta (lukittu ≥ 8.11.).
  Lisäksi `q001_poikkeama_2.py H1|H1b|diag|yva`.
- H3 maaliskuu 2027, H4 snapshotit 11/2026–4/2027.
