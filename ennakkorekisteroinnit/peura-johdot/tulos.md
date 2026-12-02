# Q-014 tulos

**Mitattu:** 2.12.2026, ajo 46828966810 (workflow `q014-p1`, poikkeama 1). OSM-johdot 2026-12-02T07:00:35Z.
Täydet luvut: `tulokset/q014.json`.

## Ensisijainen (H1: vaellus, ≥ 110 kV, maaruudut)

**Ratkaisematon.** R = 0,93, 95 %:n väli 0,71–1,17.

- Maaruutuja 2 870, joista 671 on peura-ruutuja (B = 23,4 %).
- Johtoa 6 816 km, josta 1 488 km on peura-ruuduissa (A = 21,8 %).
- Väli ylittää alarajan 0,80, joten tulos ei ole "ei olennaista eroa".
- Ennen dataa kirjattu odotus R > 1 ei saa tukea.

## Toissijaiset

| | R | 95 %:n väli |
|---|---|---|
| S2 kesä, ≥ 110 kV | 1,17 | 0,89–1,48 |
| S2 talvi, ≥ 110 kV | 1,15 | 0,83–1,50 |
| **S1 kesä, ≥ 220 kV** | **1,88** | **1,24–2,65** |
| S1 talvi, ≥ 220 kV | 1,59 | 0,90–2,24 |
| S1 vaellus, ≥ 220 kV | 1,15 | 0,74–1,56 |
| S3 vaellus ilman maamaskia | 1,15 | – |
| S3 kesä ilman maamaskia | 1,40 | – |
| S3 talvi ilman maamaskia | 1,33 | – |

Suomessa on OSM:n mukaan 22 863 km vähintään 110 kV:n johtoa, joista 7 030 km vähintään 220 kV:n.

Kesärasterin 7 220 ruudusta 5 687 on maaruutuja. Merta ja suuria järviä on siis 21 %.

## S4: Q-013 maaruuduilla (jälkikäteinen, ei testi)

| Kausi | R | 95 %:n väli | Q-013 (ilman maskia) |
|---|---|---|---|
| Kesä | 2,10 | 1,20–3,17 | 2,59 (1,52–3,94) |
| Talvi | 1,31 | 0,62–2,18 | 1,56 |
| Vaellus | 1,16 | 0,67–1,74 | 1,44 |

Vesialue nosti Q-013:n kesän R:ää noin 0,5 yksikköä. Maaruuduillakin kesän R täyttäisi Q-013:n
"kasautuu"-ehdon. Q-013:n lukittu tulos ei muutu.

## Lukeminen

- Kaikista ≥ 110 kV:n johdoista ei näy kasautumista vaellusreiteille. Väli on leveä, eikä
  välttämistäkään voi päätellä.
- Kantaverkko (≥ 220 kV) kasautuu metsäpeuran kesäalueille (S1, väli yli 1). Tämä on toissijainen
  tulos ilman päätössääntöä, ja se on yksi kuudesta toissijaisesta luottamusvälistä.
- Kesäalueille kasautuvat sekä voimalat (S4) että kantaverkko (S1). Vaellusreiteillä kumpikaan ei
  erotu.
- Maamaski pienensi kaikkia R-arvoja (S3). Q-013:n vesialuevirhe oli todellinen.

`q014.md`:n *Mitä tulos ei kerro* -kohdan rajaukset pätevät edelleen: aikajärjestys, estevaikutus,
saalistus, Kainuu ja 5 km:n ruutu.

## Ajot ja diagnoosit (CLAUDE.md: kirjataan ajonumeroineen)

| Ajo | Tulos |
|---|---|
| 46818148881 (`q014`) | Overpass HTTP 502 |
| 46818401256 (`q014`) | Network is unreachable (IPv6), johti poikkeamaan 1 |
| 46820467136 (`q014-p1`) | Overpass ei vastannut viiteen yritykseen, ajo katkesi 30 minuutin aikarajaan |
| 46824389397 (`q013-diag`) | Overpass-saatavuus: overpass-api.de ja maps.mail.ru vastasivat, muut peilit eivät |
| 46828966810 (`q014-p1`) | Onnistui, tulos |
