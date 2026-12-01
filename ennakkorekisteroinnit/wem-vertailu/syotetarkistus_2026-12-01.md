# Q-011: lämpötilasyötteen tarkistus 1.12.2026

Tarkistetaan syöte, ei mittaria. Tämä ei ole poikkeama, eikä se muuta mitään. Sallittu Itämeri-istunnon
ehdotuksen a mukaisesti: tuloksesta raportoidaan vain yhteenvetoluvut, eikä päiväkohtaisia arvoja
listata EPP:n tai Y:n rinnalla.

- **Verrattavat:** `wem-tallenne` `vrk.lampotila_ka` (Open-Meteo, Helsinki/Kuopio/Rovaniemi
  0,45/0,30/0,25, poikkeaman 2 mukaan vain kolmen aseman tunnit) ja FMI:n havainnot
  (`data/itameri/lampotila-2025-2027.json`) samoin painoin. Helsinki on sama asema. Jyväskylä korvaa
  Kuopion, ja Oulun ja Sodankylän keskiarvo korvaa Rovaniemen, joten nämä kaksi ovat likiarvoja.
- **Jakso:** 1.10.–30.11.2026, Helsingin vuorokaudet, joilla FMI:ltä on vähintään 20 tuntia kaikilta
  neljältä asemalta.
- **Tulos:** n = 56 vrk. Harha (Open-Meteo − FMI) +0,16 °C, RMSE 0,46 °C, suurin ero 1,43 °C. Yli 3 °C:n
  eroja 0 vuorokautena.
- **Tulkinta:** syötteessä ei ole systemaattista virhettä, joka siirtäisi DP_t:tä. C_exp:n
  lämpötilakerroin on 153 MW/°C, ja 0,16 °C:n harha vastaa noin 25:tä megawattia, kun σ on 700 MW.
  Toimenpiteitä ei tarvita.

## Liite: oikeat asemat (Itämeri-istunto 1.12.2026, toistettu WEM-istunnossa)

Itämeri-istunto lisäsi FMI-havaintoihin Kuopio Savilahden ja Rovaniemen rautatieaseman (#106).
Vertailu tehtiin samoilla painoilla, ja mukaan otettiin vain vuorokaudet, joilla kaikilta kolmelta
asemalta on 24 tuntia. Tulos toistettiin WEM-istunnossa repon datasta.

| | n | Harha (OM − FMI) | RMSE | Suurin ero |
|---|---|---|---|---|
| Korvaavat asemat (yllä) | 56 | +0,16 °C | 0,46 °C | 1,43 °C |
| Oikeat asemat, Itämeri-istunto | 56 | +0,15 °C | 0,25 °C | 0,55 °C |
| Oikeat asemat, toisto | 55 | +0,16 °C | 0,25 °C | 0,55 °C |

Toistossa n = 55, kun Itämeri-istunnossa n = 56. Ero johtuu todennäköisesti siitä, miten
24 tunnin ehto rajaa yhden vuorokauden. Johtopäätös on sama: harha on pieni ja tasainen,
noin 25 MW C_exp:ssä. Korvaavat asemat kasvattivat hajontaa mutta eivät aiheuttaneet harhaa.
Asemakohtaista erittelyä ei voi tehdä, koska tallenne tallentaa vain painotetun keskiarvon.
Toimenpiteitä ei tarvita.
