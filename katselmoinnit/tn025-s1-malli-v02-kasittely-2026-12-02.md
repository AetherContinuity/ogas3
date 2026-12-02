# TN-025 S1-tuntitasemalli v0.2 — käsittely

**Rakentaja:** Kimi K3.1 Pro (ajo 46932499812, max, 27 556 tokenia, josta päättelyä 20 223; 0,29 $)
**Raakatulos:** `tn025-s1-malli-v02-vastaus-2026-12-02.md` (ei muokattu). Koodia ei muokattu.

## Ajo
- `s1_tase.py` 281 riviä, `test_s1_tase.py` 136 riviä; 10/10 testiä läpi.
- Kolme käsin laskettua tuntitestiä tarkistettu käsin uudelleen: (a) q = 35 + 2·37 = 109 MW,
  CHP 105,5 MW, sähkö 20,9945 MWh — oikein; (b) hylätty 176,559 MW — oikein; (c) LNG 300/490 h — oikein.
- v0.1:n kolme korjausta toteutuvat synteettisellä vuodella: q0 = 35 MW, huippu 296,7 MW (ei
  pakotettu); normaalitilassa VE2 käy 1 911 h, saartotilassa 51 h ja varasto loppuu; datakeskuksen
  lämpöpumppujen sähkö mukana.
- Peruskuorma: mallin huippu 115,7 MW vs raportoitu 121,17 MW (ero −5,5 MW synteettisellä
  säällä). Oletus 30 % lämpötilariippuvuutta vaikuttaa kohtuulliselta; tarkistetaan oikealla säällä.

## Havainnot

| # | Havainto | Vakavuus |
|---|---|---|
| 1 | Pakkokäyttöiset lähteet eivät leikkaudu kysynnän mukaan: datakeskuksen lämpöpumput kuluttavat 33 MW sähköä tuottaakseen lämpöä, joka hylätään (testi b). Lämpöpumpun pitäisi pysähtyä, kun lämmölle ei ole käyttöä. Syy: pyynnön sääntö "ylijäämä kirjataan hylätyksi". | korjattava v0.3 |
| 2 | Pienydinvoimala = min(150, q), ei min(150, jäljellä). Sama syy. Ydinlämpö on hidasta säätää, joten hylkäys voi olla oikein; ratkaistaan parametrilla. | täsmennettävä |
| 3 | Malli ajetaan toistaiseksi vain synteettisellä säällä. Ilmatieteen laitos ja Open-Meteo eivät vastaa työtilasta; hinnat saadaan ENTSO-E-proxysta. | aineisto puuttuu |

## Tila
v0.2 on käyttökelpoinen runko. Tulokset ovat mallin käytöksen tarkistuksia, eivät TN-025:n lukuja,
ennen kuin ajo tehdään Kuopion toteutuneella säällä ja hinnoilla.
