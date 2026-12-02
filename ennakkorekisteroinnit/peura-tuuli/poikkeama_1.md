# Q-013 poikkeama 1: tiilitetty GeoTIFF ja nodata-vertailu

**Kirjattu:** 2.12.2026, ennen tulosta. Q-013 lukittiin 2.12.2026 05:00:27 UTC (yhdistämiscommit b719f15).

## Mitä tapahtui

Mittausworkflow `q013` ajettiin kolme kertaa:

| Ajo | Tulos |
|---|---|
| 46813949553 | Fairdatan lataus HTTP 500 |
| 46814043399 | Fairdatan lataus HTTP 500 |
| 46814222403 | Lataus onnistui (lokissa vain SHA-256-tiivisteet), lukitun koodin TIFF-lukija pysähtyi: `ValueError: tiilet ei tuettu` |

Diagnoosiajot (haara `q013-diag`) tulostivat vain HTTP-tilat ja TIFF-tagit:

- Lataus toimii sekä oletusasetuksilla että IPv4:llä, joten HTTP 500 oli palvelimen tilapäinen vika.
  Koodiin ei tehdä muutosta sen takia.
- Kaikki kolme rasteria ovat yksikanavaisia, pakkaamattomia float32-tiedostoja, joissa on yksi
  128 × 128 -tiili. Rasterin koko on kesällä 95 × 76, talvella 49 × 57 ja vaelluksella 55 × 67.
- Nodata on GDAL-tagissa (42113), 25 merkkiä eli float32-ääriarvon tekstiesitys. Lukittu koodi
  vertaa nodataa tarkalla yhtäsuuruudella, joten tekstin pyöristys voisi päästää nodata-ruudut
  kelpaaviksi.
- Rasterien ulottuvuudet eroavat kausittain. Tämä on lukitun suunnitelman mukaista, koska kunkin
  kauden rasteri määrittää oman tarkastelualueensa.

Pikseliarvoja, R-lukuja tai voimaloiden sijainteja ei ole nähty.

## Korjaus

`q013_poikkeama_1.py` korvaa kaksi funktiota ja ajaa sitten lukitun `q013.main()`:n:

1. `lue_tiff` lukee tiilet (tagit 322–325), leikkaa reunatiilten täytteen pois ja kutsuu
   raitarasterille lukitun funktion sellaisenaan.
2. `Ruudukko.kelpaa` hylkää nodatan suhteellisella toleranssilla 1e-6 sekä NaN- ja ääretön-arvot.

Mittari, rajat, aineisto, kynnykset, bootstrap ja päätössääntö eivät muutu.

**Tarkistus:**
- Synteettinen testi kattaa yhden ja usean tiilen tapaukset, reunatäytteen ja nodatan.
- Tulos on tarkistettu työtilassa tifffile-kirjastoa vasten, joka ei ole repon riippuvuus. Kaikki
  neljä muotoa luettiin oikein, myös 95 × 76 yhdessä 128-tiilessä.

## Mittaus

Uusi workflow `q013-p1` ajaa saman keruun ja mittauksen poikkeamaskriptillä. Lukittu `q013.yml` jää
ennalleen. Ensisijainen tulos on tämän poikkeaman mukainen, koska lukittu koodi ei pysty lukemaan
aineistoa lainkaan, eikä vertailukelpoista lukitun koodin tulosta ole olemassa.
