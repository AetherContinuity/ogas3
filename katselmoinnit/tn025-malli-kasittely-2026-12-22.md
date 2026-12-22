# TN-025-mallin katselmoinnin käsittely (22.12.2026)

Pyyntö `tn025-malli-pyynto.txt`, vastaus `tn025-malli-vastaus-2026-12-22.md` (Kimi K3.1 Pro, max, ajo 50999020454,
43 696 tokenia, 0,53 USD). Kohde ACI-Geno `tn-025-scenario-lab/` commit 0cfd672. Katselmointi on lausunto, ei mittaus.
Löydökset tarkistettiin koodia vasten; tarkistamattomat on merkitty.

## Ennakkotarkistukset

- Vuoden 2024 kontrolliajo toistuu täsmälleen: 45/45 lukua (ajo 50997173435 vs `experiments/S1-control-2024-result.json`).
- Testit 159/159.
- Julkaistuista teksteistä vain TN-025 Liite B käyttää mallia: 15 GWh / 55 MW / 50 % ≈ 136 h ja viikko ≈ 18,5 GWh.
  Laskut pitävät; ne ovat energiatasetta, eivät ajomallin tuloksia. Yksikään löydös ei koske niitä.

## Löydösten tila

| # | Kimi | Tila | Peruste |
|---|---|---|---|
| 1 | A | **Vahvistettu, vakavuus B** | `s1_annual.py:252–254` summaa Haapaniemen lämmöksi vain suoran toimituksen; lataus menee erikseen kenttään `charge`. Vaikuttaa vain, kun lataus on päällä (`charge_surplus_from_haapaniemi`, oletus False). Kentän nimi on harhaanjohtava; Haapaniemen kokonaislämpö = suora + lataus. |
| 2 | A | **Vahvistettu, legacy** | `s1_tase.py:122, 127, 154`: datakeskuksen lämpö ja lämpöpumppusähkö lasketaan täytenä hylkäyksestä riippumatta, ja SMR ottaa `min(smr, q)` eikä jäännöstä. Koskee vain vanhaa `s1_tase.py`:tä (S1c), jota modulaarinen polku ei käytä. |
| 3 | B | **Vahvistettu** | `s1_control.py:35–50`: reservi rajaa vain aktiivisen purun; `balance_s1_hour` voi purkaa passiivisesti reservin alle. |
| 4 | B | **Vahvistettu** | `s1_annual.py:176–180`: lataus oletuksena pois, alkutila aina 0; tehot, nollahäviö ja hyötysuhde 1 jäävät voimaan, kun kapasiteettia kasvatetaan. |
| 5 | B | Uskottava, osin tarkistettu | Vuosiajo: suora dispatch → lataus vain Haapaniemen jäännöksestä → purku vain vajeeseen. Varasto ei syrjäytä kallista tuotantoa eikä varaudu pakkaseen. |
| 6 | B | **Vahvistettu** | S2 `run_integrated_annual.py:190, 207`: talven puolitus rajaa vain latausta; assert vertaa täyteen kapasiteettiin. |
| 7 | B | Uskottava | S2 käyttää aina tuntiaskelia; ei vaikutusta nykyajoihin. |
| 8–11 | B | Tarkistamatta | Sisäisen lokin konventio, kronologiatarkistus, "hours"-laskurit puolen tunnin askelilla, 15 min → tunti -ryhmittely. Ei vaikutusta tuntisarjoihin; kirjataan testitarpeiksi. |
| 12 | B | Tarkistamatta | Savukaasulämmön talteenotto nollakuormalla; apuri ei ole oletusdispatchissa. |
| 13–16 | C | Kirjattu | Oletusalkutila 0, ei CHP-sähköä modulaarisessa vuosipolussa, SMR ei oletusdispatchissa, verkostopuskurin peruste puuttuu. |

## Johtopäätös

Nykyiset julkaistut tulokset eivät muutu. Mallin keskeinen rajoite suuren lämpöbufferin kannalta on löydös 14 yhdessä
löydösten 4 ja 5 kanssa: **modulaarinen vuosipolku ei laske CHP:n sähköä**, ja varaston ohjaus on myooppinen
(purku vain vajeeseen). Siksi `run_annual_s1` ei voi mitata sitä, mitä bufferin pitäisi tuottaa: CHP:n sähkön
ajoittamista, sähkökattiloiden pois kytkemistä tiukkoina tunteina ja tasaisesti ajavan SMR:n lämmön siirtämistä.
Pelkkä `storage_energy_capacity_mwhth`-kokosarja antaisi taseessa olevia mutta harhaanjohtavia lukuja.

## Ennen bufferin kokosarjaa (vastauksen § 4, karsittuna)

1. Haapaniemen kokonaislämpö = suora + lataus, ja vuositaseeseen hylky, häviö ja ΔSOC (löydös 1).
2. Alkutila skenaarioparametriksi; kausivarastolle alku- ja lopputilan herkkyys tai monivuotinen ajo (löydös 4).
3. Lataus- ja purkuteho sekä häviö erikseen suurelle varastolle (löydös 4).
4. CHP-sähkö vuosipolkuun samassa ajossa, jotta varastoon ladattu CHP-lämpö näkyy sähkönä (löydös 14).
5. Ohjaustavoite: purku myös kalliin tuotannon syrjäyttämiseen ja varaus pakkaseen; A/B/C-vertailu 7.12. portin mukaan (löydös 5).
6. Monivälinen analyyttinen testi suurella kapasiteetilla (nollasta poikkeava alkutila, häviö, tehorajat, vaje).
7. Reservin merkitys `s1_control`:ssa korjattava tai dokumentoitava (löydös 3).

7.12. katselmuksen portit ovat edelleen auki (vastauksen § 5); tämä katselmus ei sulje niitä.
Korjaukset tehdään ACI-Genoon omana PR:nään, kun Marko päättää kokosarjan käynnistämisestä.
