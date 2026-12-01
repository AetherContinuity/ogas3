# Q-011 poikkeama 1: EPP v3 toissijaiseksi mittariksi S6

**Kirjattu:** 1.12.2026, ennen yhtään Q-011:n tulosta. Q-011 lukittiin samana päivänä (commit c33cc15).
**Muuttaa:** lisää toissijaisen mittarin. Lukittua `q011.md`:tä ja `q011.py`:tä ei muuteta.
**Ei muuta:** ensisijaista mittaria P, vertailukohtaa B, lopputulosta Y, kelpoisuussääntöjä, H1:tä,
bootstrap-asetuksia eikä puhdasta osajaksoa.

## Syy

Q-011 jätti EPP v3:n pois, koska `wem-tallenne` ei tallentanut lämpötilaa ja DP_t vaatii sen.
Tallenteeseen lisättiin 1.12.2026 lämpötilat ja EPP v3 WEM v2.16.7:n kaavalla (`tools/wem_tallenne.py`,
docstring). Laskenta on tarkistettu WEM:n JavaScriptiä vasten: C_exp antaa kuudella testisyötteellä
samat arvot. Lisäys tekee mahdolliseksi vastata kysymykseen, jonka EPP:n jäädytys 30.9.2026 jätti auki:
olisiko jäädytetty indeksi erotellut fyysisesti kireät vuorokaudet?

## Lisäys

| Tunnus | Kenttä | Rooli |
|---|---|---|
| S6 | `w168.epp_v3` (päivä d−1) | toissijainen, verrataan B:hen kuten S1–S5 |

- Lasketaan tiedostolla `q011_poikkeama_1.py`. Se tuo lukitun `q011.py`:n ja lisää S6:n, ja sen tulos
  kirjoitetaan erilliseen tiedostoon `tulokset/q011_poikkeama_1.json`.
- Ensisijainen tulos (H1) lasketaan aina lukitulla `q011.py`:llä. Poikkeaman tiedostossa H1 voi
  näkyä uudelleen, mutta lukitun ajon H1 on se, joka pätee.
- S6:lle ei ole päätössääntöä. AUC ja ero B:hen 95 %:n luottamusväleineen raportoidaan sellaisinaan.
- Jos EPP v3 puuttuu päivältä d−1 (lämpötila- tai kerrosdata vajaa), vuorokausi hylätään vain
  S6:n laskennasta, ei muista. Hylättyjen määrä raportoidaan.

## Nähty

Lämpötiloja tai EPP v3 -arvoja ei ole nähty yhdeltäkään päivältä, koska Open-Meteo ei vastaa
työtilasta. Työtilan testiajossa nähtiin 30.11.2026:n W168-ikkunasta FS_wem 0,42 ja WR 0,37. Päivä
kuuluu jo kontaminoituneeseen alkujaksoon, sillä sen lopputulospäivä on 1.12.
