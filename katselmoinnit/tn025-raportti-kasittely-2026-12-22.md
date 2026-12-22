# TN-025-raportin katselmointien käsittely (22.12.2026)

Pyyntö `tn025-raportti-pyynto.txt` (sha256 73ccb4a0…). Raportti: ACI-Geno PR #168
(`tn-025-scenario-lab/raportti/TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md`).

## Kimi K3.1 Pro

Ajo 51101487477: `finish_reason` length, 48 000 / 48 000 tokenia, joista päättelyä 47 997. Vastaus tyhjä
(`tn025-raportti-vastaus-2026-12-22.md`). Ei löydöksiä. Uusi ajo vasta korjatulle raportille.

## Gemini

Marko ajoi selaimessa samalla pyynnöllä; raakatulos `tn025-raportti-gemini-vastaus-2026-12-22.{pdf,md}`. 23 löydöstä.
Jokainen tarkistettiin koodia, tulostiedostoja tai FlexTool 4.8.0:n lähdekoodia vasten. Korjaukset ACI-Genon haarassa
`tn025-raportti`, commit dadd1e7.

| Löydös | Tarkistus | Ratkaisu |
|---|---|---|
| A1 PtX "kannattava reitti" | Pitää: O&M, pino, sertifiointi, nesteytys puuttuvat; katto 2028– | Johtopäätös 3: "ainoa reitti, jolla kate ylittää annuiteetin; kannattavuus avoin" |
| A2 HP2 "runko" ilman jatkon kustannusta | Pitää | Johtopäätös 1: jatkon 30–80 M€ ei verrattu, viite K-PÄÄTÖKSEEN |
| A3 SMR sarjahinnalla voittaa | Pitää: raja alittaa sarjahinnan yläpään | Johtopäätös 2: "vain hinnan alapäässä" |
| A4 50 MW + HP2 ajamatta | Pitää | Ajettu: Actions 51118934805, `S1-flextool-smr-hp2-2024`. Raja HP2:n rinnalla noin 60–95 M€ (nollaluokiteltu), 220–255 M€ (päästökaupassa). Johtopäätös muuttui: ratkaiseva ehto on puun asema päästökaupassa, ei HP2 |
| A5 VolagHy 30–40 % | Pitää: 18,2 / 30,6 / 39,3 % | 18–39 % |
| A6 talteenoton 10 kt/v -alaraja puuttuu raportista | Pitää | Lisätty luku 3.5:een, skaalattu annuiteetti 1,9–5,5 M€/v |
| A7 FlexTool 1/1,05 | Pitää. Syy: FlexTool 4.8.0 `engine/preprocess/params/_npv.py`, annuiteetti r/(1−(1+r)^−n)·(1+r)^(off−1), `discount_offset_investment` oletus 0 (`_discount.py`) | Menetelmään kuvaus; SMR-rajat FlexToolin tekijällä: 100–135 / 220–255 M€ (ennen 100–130 / 210–250) |
| A8 varasto 1,4 ja kattila 3 M€/v ilman ehtoja | Pitää | Johtopäätös 4: uusi louhinta 0,9 M€/v, vanha luola yläraja; kattilan säästö suhteessa oman mallin sääntöön |
| B1 talteenoton skaalaus | Pitää | Sama kuin A6 |
| B2 450 €/MWh ilman maakaasua | Pitää (johdonmukainen 507) | Huomautus kokeeseen; raportti ei käytä 450:tä, ei uusintaa |
| B3 varaston purkuraja | Ei virhe: lataus- ja purkurajat erillisinä rajoitteina, työtilan tulokset toistettu Actionsissa (51067705099) | Ei muutosta |
| B4 SMR osateho, ei kiinteitä kuluja | Pitää rajoitteena; ajot valitsivat aina 50 MW | Rajat-lukuun |
| B5 PtX-lämpö pakko syöttää | Pitää (`sense` equal) | Rajat-lukuun; vaikutus pieni |
| B6 elektrolyysin maksut | Ei virhe: `saantely.py` `sahkokattila_lisa` = sähkövero (luokka) + verkon energiamaksu, sopii elektrolyysille | Ei muutosta |
| B7 kustannussääntö ei arvioi latauksen arvoa | Pitää, tunnettu alarajasääntö | Rajat-lukuun |
| C1, C2 kuvat kovakoodattu | Pitää; myös kuva 5 oli kovakoodattu | `kuvat.py` lukee tulostiedostot ja rekisterin |
| C3 MW-erotus ±1 | Pyöristys | Huomautus kokeeseen |
| C4 "tasaantuu" | Pitää | "kasvu hidastuu", luvut 12,5 ja 30 GWh |
| C5 +30 M€/v ilman pohjaa | Pitää | +26–34 M€/v, pohjat näkyviin |
| C6, C7 | Pyöristys / dokumentointi | Ei muutosta |
| C8 biokattila käyttää `chp_lifetime_y` | Pitää nimeämisenä; arvo 25 v sama | Ei numerovaikutusta, ei muutosta |
| Puuttuvat vastahypoteesit | Joustava VolagHy/SMR, yli 60 MW kattila, PtX-koko | Rajat-lukuun; ei ajettu |

## Arvio

Gemini löysi yhden johtopäätöstä muuttavan aukon (A4). Muut A-löydökset koskivat ehtoja ja yhtä väärää lukua (A5).
Laskennasta ei löytynyt virhettä; Geminin omat uudelleenlaskut täsmäsivät. Gemini ei nähnyt `saantely.py`:tä eikä
rekisteriä (jätetty pyynnöstä koon vuoksi), mistä B6 ja C8 seurasivat.
