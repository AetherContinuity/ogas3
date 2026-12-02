# TN-025 S1-tuntitasemalli v0.1 — Kimin rakennustyön käsittely

**Rakentaja:** Kimi K3.1 Pro (ajo 46929272446, max, 38 541 / 48 000 tokenia, josta päättelyä 33 433; 0,39 $)
**Raakatulos:** `tn025-s1-malli-vastaus-2026-12-02.md` (ei muokattu)
**Käsittelijä:** Claude-istunto (liaison). Koodia ei muokattu; havainnot alla.

## Ajo
- Koodilohkot poimittu sellaisenaan: `s1_tase.py` 225 riviä, `test_s1_tase.py` 75 riviä.
- Kimin omat testit: 7/7 läpi ensimmäisellä ajolla (Python 3.13).
- Itsenäinen ajo synteettisellä vuodella (sinimuotoinen lämpötila ja hinta + 7 vrk pakkasjakso;
  luvut [A], vain mallin käyttäytymisen tarkistukseen, ei tuloksiksi).

## Havainnot

| # | Havainto | Kenen | Vakavuus |
|---|---|---|---|
| 1 | Kalibrointi kiinnittää 300 MW vuoden kylmimpään tuntiin. Leudolla vuodella (minimi noin −14 °C) q0 < 0 ja ajo pysähtyy virheeseen. 300 MW on Haapaniemen huipputeho eli kapasiteetti, ei vuoden 2024 toteutunut huippu. | pyynnön virhe (Claude) | korjattava |
| 2 | LNG:n täydennys oletuksena 0: VE2 kuluttaa varaston hintapiikkeihin ensimmäisellä viikolla (51 h, 5.1.) ja on tyhjä varsinaisessa pakkasjaksossa. Vuosiajossa epärealistinen; lautakunnan mukaan täysi teho vaatii noin kaksi säiliöautoa tunnissa. | pyynnön virhe (Claude) | korjattava |
| 3 | Datakeskuksen hukkalämpö ei kuluta sähköä. Lämpöpumppujen sähkö (COP) puuttuu. | pyynnön puute | korjattava |
| 4 | Nettosähkö sisältää vain uudet kuormat; Kuopion nykyinen kulutus puuttuu. Kimi rajasi tämän itse oletuksissa. | rajaus | täydennettävä |
| 5 | Testit ovat rakentajan omia. Itsenäisiä testivektoreita (käsin laskettu tunti) ei ole. | menetelmä | lisättävä |

Kimin omat oletukset ([A]: kynnykset 20/100/100 €/MWh, osakäyttö, varakattiloiden täysi käytettävyys) on kirjattu ja ovat järkeviä lähtöarvoja.

## Mitä synteettinen ajo näyttää mallin käytöksestä (ei tulos)
- S1c:ssä CHP:n lämpö putoaa lähes nollaan ja Haapaniemen sähkö katoaa (0,7 GWh/v); hylättyä lämpöä syntyy enemmän kuin kaupunki kuluttaa. Mekanismi on TN-025:n hypoteesi.
- VE2 on jousto, ei kesto: ilman täydennystä varasto on tyhjä, kun sitä tarvitaan.

## Seuraava kierros (pyyntö v0.2)
Kalibrointi vuosienergiasta ja kesäkuormasta (q0 [A]), huippu raportoidaan eikä pakoteta; LNG:n täydennysraja säiliöautoina tunnissa (0 = saarto); datakeskuksen lämpöpumppujen COP; Kuopion nykyinen sähkökuorma parametrina; kolme käsin laskettua testitarkistusta.
