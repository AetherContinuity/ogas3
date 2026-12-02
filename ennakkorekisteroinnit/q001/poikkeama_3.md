# Q-001 — poikkeama 3: joulukuun kaappaus ja YVA:n O–Ö-hakemisto

**Kirjattu:** 2026-12-02, ennen H4:n mittausta (snapshotit 11/2026–4/2027, mitataan 4/2027)
ja ennen H1–H2-mittausta.
**Lukitut tiedostot** (`q001.md`, `q001.py`, `lahto_*.json`) ovat ennallaan.
Ensisijaiset tulokset lasketaan lukitulla `q001.py`:llä.

## A. Joulukuun kaappaus syntyi 2.12.2026, ja sitä on kaksi versiota

- Ajastettu ajo käynnistyi vasta 2.12.2026 klo 02:14 UTC (ajo 46793524483, `schedule`).
  Se kaappasi 15 071 tapahtumaa, mutta push hylättiin, koska mainiin oli yhdistetty
  PR:iä kaappauksen aikana. Artefaktia ei tallennettu, joten kaappaus hävisi.
- Käsiajo (46800693299, `workflow_dispatch`, 2.12.2026 klo 03:11 UTC) on commitoitu:
  `snapshots/2026-12.json`, 11 511 tapahtumaa. Siinä Eduskunnalta tuli 75 kyselyyn
  HTTP 502, äänestyskaappaus pysähtyi 429:ään, ja YVA puuttuu.
- Korjaus instrumenttiin: `monthly-snapshot` tekee `git pull --rebase` ennen pushia (PR #112).
- `snapshots/2026-12.json` on todiste, eikä sitä korvata uudella ajolla.

**Vaikutus H1, H1b ja H2:** mitataan 2.12.2026 tracesta (`traces/TEM04000-2026-trace-2026-12-02.json`,
`TEM04300-…`). Lukitus vaatii tracen ≥ 8.11.2026, joten ehto täyttyy. Aikataulussa ollut
1.12. siirtyy päivällä. Eduskunnan ja äänestysten puutteet eivät koske H1–H2:ta, sillä ne
lasketaan Hankeikkunan traceista.

## B. YVA puuttuu sekä 2026-11 että 2026-12 snapshotista samasta syystä

Poikkeama 2 (C) oletti marraskuun YVA-katkon olevan kertaluonteinen 502 ja joulukuun
ajon palauttavan tiedot. Oletus ei pitänyt. Proxyn `?diag` (2.12.2026) näytti, että
ymparisto.fi:n nginx palauttaa O–Ö-lyhytosoitesivulle HTTP 406 Cloudflare Workerin
pyynnöille kaikilla kokeilluilla otsakkeilla. A–N vastasi pääosin 200, ja O–Ö-sivu
aukeaa selaimella (sivu päivitetty 23.11.2026, sama osoite). Proxy välitti 406:n
502:na, ja `yva.py`:n uudelleenyritykset eivät auttaneet. Koska `index=all` kaatui,
myös A–N-hankkeiden sivut jäivät hakematta, ja koko YVA puuttui kummastakin
kuukaudesta.

O–Ö-osiossa on useita H4:n regexiin osuvia datakeskushankkeita (esim. Pennala,
Pukinselkä, Sarvenmaa, Seppälänkangas, Tervamäki, Tuusula, Uus-Olkkola, WMO), joten
osion puuttuminen vaikuttaisi H4:ään suoraan.

**Korjaus instrumenttiin (ei muuta tapahtumamäärittelyä):** jos proxyn `index=all`
epäonnistuu, `yva.py` hakee A–N:n proxyn kautta ja O–Ö:n suoraan ymparisto.fi:stä
samalla linkkisäännöllä kuin proxyn jäsennin. Hankesivut haetaan edelleen proxyn
kautta. Turvakynnys 100 hanketta pätee kierrossakin. Käytetty reitti kirjataan
snapshotin YVA-lokiin (`hakemisto_reitti`). Testit: `test_yva_index_fallback_*`.

**Vaikutus H4:ään:** H4 yhdistää tapahtumat slugin mukaan kaikista snapshoteista
`known_at`-päivän perusteella, ja aikataulurivit säilyvät hankesivuilla. Jos tammikuun
2027 kaappaus onnistuu, loka–joulukuun nähtävilläolot tulevat sen mukana oikeine
päivineen. Ensisijainen H4 lasketaan lukitulla koodilla muuttamatta.

**Tarkistus tammikuun ajon jälkeen:** `q001_poikkeama_2.py yva` ja snapshotin
`hakemisto_reitti`. Jos YVA puuttuu yhä, se kirjataan tähän ennen H4-tulosta, ja
H4:n tulokseen liitetään tieto puuttuvista kuukausista.

**Jäännösriski:** hankesivu, joka on poistunut tai jonka aikataulurivi on muuttunut
loka–joulukuun aikana, ei palaudu. Sen määrää ei voi tietää jälkikäteen.
