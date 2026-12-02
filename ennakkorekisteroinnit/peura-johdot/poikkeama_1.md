# Q-014 poikkeama 1: IPv4 ja uudelleenyritys haussa

**Kirjattu:** 2.12.2026, ennen tulosta. Q-014 lukittiin 2.12.2026 05:34:44 UTC (yhdistämiscommit 76f6ba2).

## Mitä tapahtui

| Ajo | Tulos |
|---|---|
| 46818148881 | Fairdata yritys 1 HTTP 502, yritys 2 onnistui. OSM-johtokysely (Overpass) HTTP 502, keruu kaatui. |
| 46818401256 | Fairdatan neljä yritystä: `URLError: [Errno 101] Network is unreachable`. |

Lokissa ei ole tuloksia, vain virheet ja tiivisteet.

Tilapäiset palvelinvirheet tulevat Overpassilta ja Fairdatalta. *Network is unreachable* johtuu siitä,
että ajokone yrittää IPv6-osoitetta ilman IPv6-yhteyttä. Sama havaittiin Q-013:n saatavuuskokeessa,
jossa IPv4-pakotus korjasi sen. Vika vaihtelee ajokoneittain: Q-013:n mittausajo onnistui ilman
pakotusta.

## Korjaus

`q014_poikkeama_1.py` tekee seuraavat muutokset ja ajaa sitten lukitun `q014.main()`:n:

1. Nimipalvelun haku palauttaa vain IPv4-osoitteet. Jos niitä ei ole, käytetään alkuperäisiä.
2. `q013._get` yrittää uudelleen enintään kuusi kertaa, kun tulee HTTP 429, 500, 502, 503 tai 504
   tai verkkovirhe. Odotus kasvaa 30 sekunnista 180 sekuntiin. Muut HTTP-virheet nostetaan heti.

Mittari, aineisto, maski, rajat ja päätössääntö eivät muutu. Testi kattaa uudelleenyrityksen,
virheen, jota ei yritetä uudelleen (404), ja IPv4-suodatuksen.

## Mittaus

Uusi workflow `q014-p1` ajaa keruun ja mittauksen poikkeamaskriptillä. Lukittu `q014.yml` jää ennalleen.
