# Katselmointi (Gemini) — lausunto, ei mittaus

Marko ajoi Geminin selaimessa 22.12.2026 samalla pyynnöllä kuin Kimi (`tn025-raportti-pyynto.txt`,
sha256 73ccb4a0…). Alkuperäinen: `tn025-raportti-gemini-vastaus-2026-12-22.pdf`. Alla pdftotext-poiminta sellaisenaan;
mallin versiota ja asetuksia ei tallennettu.

```text
Katselmointiraportti: ACI TN-025
(Kuopion kaukolämpöjärjestelmä)
Raportin TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md tekninen pohjalaskenta on
pääosin johdonmukainen, mutta sen luvun 5 johtopäätökset menevät useassa kohdassa
kokeiden aineistoa pidemmälle tai jättävät pois ratkaisevia reunaehtoja. Vakavimmat puutteet
koskevat PtX:n ja HP2:n jatkon kannattavuusväitteitä, 50 MW:n SMR:n ehdottomana esitettyä
voittoa biokattilasta, VolagHyn käyttämättömän lämmön alarajan puuttumista (18,1 % jää
raportoimatta) sekä FlexTool-tuloksista havaittua noin 1/1,05-eroa SMR:n FOAK- ja sarjahinnan
annuiteettierotuksessa (6,94 vs. 7,285 M€/v). Lisäksi aineistosta puuttuvat kokonaan kokeiden
JSON-raakatulokset sekä parametri- ja säädösrekisterit (rekisteri-v0.1.json, saantely-v0.1.json),
joten osaa mallin syötteistä ja FlexToolin sisäisestä diskonttauksesta ei voi todentaa suoraan.
Yhteensä raportoidaan 23 löydöstä: 8 vakavuusluokkaa A (väärä luku tai johtopäätös
raportissa), 7 vakavuusluokkaa B (väärä tulos mahdollinen tietyillä parametreilla) ja 8
vakavuusluokkaa C (dokumentaatio, pyöristysristiriita tai jäljitettävyys).

1. Yhteenveto vakavimmista löydöksistä (vakavuus A)
Tunnus                  Tiedosto ja rivi(t)      Tiivistelmä               Vakavuus
A1                      TN-025:133–134           PtX:n liikennemyynnin A
                                                 väitetään olevan
                                                 "kannattava reitti" ilman
                                                 kokeiden keskeisiä
                                                 ehtoja ja puuttuvia
                                                 kustannuksia
A2                      TN-025:127–129           HP2:n jatkoa väitetään A
                                                 "järjestelmän rungoksi",
                                                 vaikka yksikään koe ei
                                                 vertaa jatkoa
                                                 investointikustannuksin
                                                 een
A3                      TN-025:130–132           50 MW:n SMR:n             A
                                                 sarjahinnalla väitetään
                                                 voittavan biokattilan,
                                                 vaikka sarjahinnan
                                                 yläpää (130–150 M€)
                                                 ylittää
                                                 kannattavuusrajan
                                                 puun
                                                 nollaluokituksessa
A4                      TN-025:130–131           Johtopäätös "SMR ei A
                                                 kannata, jos HP2:n
                                                 käyttöikää jatketaan"
                                                 yleistää 95 MW:n
Tunnus                  Tiedosto ja rivi(t)      Tiivistelmä             Vakavuus
                                                 kokeen koskemaan
                                                 myös 50 MW:n SMR:ää
A5                      TN-025:73,               VolagHyn                A
                        S1-flextool-volaghy-202 käyttämättömän
                        4.md:34                  lämmön osuudeksi
                                                 ilmoitetaan 30–40 %,
                                                 vaikka 5 €/MWh
                                                 -skenaariossa osuus on
                                                 18,1 % (116/640 GWh)
A6                      TN-025:106,              PtX:n kannattavuusraja A
                        S1-flextool-rfnbo-hinnat talteenoton kanssa
                        -2024.md:32–36           (120–171 / 162–215
                                                 €/MWh) esitetään
                                                 raportissa
                                                 mainitsematta, että
                                                 talteenotto on
                                                 skaalaamaton 10 kt/v
                                                 alaraja
A7                      S1-flextool-smr-suotuis FOAK- ja sarjahinnan A
                        a-2024.md:15–16, 26 erotus FlexToolin
                                                 taulukossa on 6,94
                                                 M€/v, vaikka 125 M€ ×
                                                 annuiteetti(5 %, 40 v)
                                                 on 7,285 M€/v (kerroin
                                                 ~1/1,05)
A8                      TN-025:135–136           Sähkökattilan           A
                                                 ohjauksen arvo ("noin 3
                                                 M€/v") ja varaston
                                                 "enintään noin 1,4
                                                 M€/v" esitetään ilman
                                                 kriittisiä ehtoja
2. Johtopäätösten kantavuus (raportin luku 5)
A1 — raportti/TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md:133–134
(Vakavuus: A). Johtopäätös 3 toteaa ehdottomasti: "Kannattava reitti on erillisen yhtiön
RFNBO-myynti liikenteeseen, mikä vaatii ostosopimussähkön, talteenoton ja nesteytyksen."
Kokeiden aineisto ei osoita liikennemyyntiä kannattavaksi. Kaikki kannattavuusrajat
(S1-flextool-rfnbo-hinnat-2024.md:29–35, 61–62) on laskettu ilman käyttö- ja
kunnossapitokuluja (O&M), pinon vaihtoa, sertifiointia, nesteytyksen ja kuljetuksen pääoma- ja
käyttökuluja, talteenoton muuttuvia kuluja sekä uusiutuvan sähkön ostosopimuksen (PPA)
ajallisen vastaavuuden rajoitetta. Lisäksi 255 €/MWh on seuraamusmaksuun perustuva katto
(sovellettavaksi vasta 2028 alkaen, mutta malli käyttää vuoden 2024 hintoja), ja Saksan
biometaanin noin 200 €/MWh riittää veroluokassa I talteenoton kanssa vain kannattavuusrajan
alapäässä.
A2 — raportti/TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md:127–129
(Vakavuus: A). Johtopäätös 1 sanoo: "Haapaniemi 2:n jatko on järjestelmän runko ilman
VolagHyta." Mikään raportin kokeista ei mallinna HP2:n jatkon kannattavuutta eikä vertaa sen
jatkon investointikustannusta (30–80 M€, mainittu vain S1-flextool-smr-suotuisa-2024.md:49–50
rajoissa) vaihtoehtoisiin ratkaisuihin. Raportti itse toteaa luvussa 6 (TN-025:142), että olemassa
olevilta yksiköiltä (HP2, HP3) puuttuvat kiinteät kulut ja jatkon kustannus on K-PÄÄTÖKSESSÄ.
A3 — raportti/TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md:130–132
(Vakavuus: A). Johtopäätös 2 väittää: "Kun HP2 suljetaan ilman VolagHyta, yksi 50 MW:n SMR
sarjahintaan voittaa biokattilan." Tämä ei pidä paikkaansa koko sarjahintavälillä. Puun ollessa
nollaluokiteltu kannattavuusraja on S1-flextool-smr-suotuisa-2024.md:31, 40–41 mukaan noin
100–130 M€ / reaktori käyttökuluilla 19–25 €/MWh, kun rekisterin sarjayksikön hinta on 75–150
M€. Hintavälin yläosassa (130–150 M€) tai korkeammalla käyttökululla SMR ei voita biokattilaa,
eikä mallissa ole SMR:n kiinteitä O&M-kuluja, lupa-, sijoitus- tai aikatauluriskiä.
A4 — raportti/TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md:130–131
(Vakavuus: A). Johtopäätös 2 toteaa, että SMR "ei kannata, jos HP2:n käyttöikää jatketaan".
Kaikki kokeet, joissa HP2 on mukana (S1-buffer-sweep-2024.md, S1-flextool-smr-ptx-2024.md,
S1-flextool-volaghy-2024.md), ajoivat vain 95 MW:n SMR:ää (2 × LDR-50). Yhtäkään koetta ei
ajettu 50 MW:n SMR:llä HP2:n kanssa, joten aineisto ei sulje pois pienemmän yksikön
mahtumista tai kannattavuutta.
A8 — raportti/TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md:135–136
(Vakavuus: A). Johtopäätös 4 esittää kaksi lukua ilman olennaisia ehtoja. Ensiksi "enintään
noin 1,4 M€/v optimissa" (S1-flextool-vertailu-2024.md:29: 1,37 M€/v, 6,6 GWh) koskee vanhaa
luolaa ilman VolagHyta, vaikka raportti itse (TN-025:46–48) asettaa uuden louhinnan
lähtökohdaksi (0,90 M€/v; VolagHyn kanssa 0,21 M€/v). Toiseksi "Sähkökattilan oikea ohjaus on
arvoltaan suurempi (noin 3 M€/v)" on parannus vain oman mallin 168 h:n liukuvaan
persentiilisääntöön verrattuna (S1-buffer-size-cost-rule-2024.md:25: 3,1–3,2 M€/v), ei
välttämättä laitoksen todelliseen nykyohjaukseen nähden.

3. Lukujen johdonmukaisuus ja kuvien tiedot
(kuvat.py)
A5 — raportti/TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md:73,
experiments/S1-flextool-volaghy-2024.md:34 (Vakavuus: A). Sekä raportti että kokeen
havainto 3 ilmoittavat, että VolagHyn lämmöstä (640 GWh/v) "jää 30–40 % käyttämättä lämmön
hinnasta riippuen". Kokeen oman taulukon (S1-flextool-volaghy-2024.md:12, 15–16) perusteella
osuudet ovat seuraavat:
VolagHyn hinta                    Käyttämätön lämpö (GWh/v)        Osuus 640 GWh:sta
5 €/MWh                           116                              18,1 %
15 €/MWh                          196                              30,6 %
25 €/MWh                          251                              39,2 %
Alin hintapiste (5 €/MWh, 18,1 %) on siis jäänyt pois 30–40 %:n kuvauksesta.
A6 — raportti/TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md:106 (Vakavuus:
A). Raportin luku 3.5 esittää talteenotolliset kannattavuusrajat (120–171 €/MWh luokassa II,
162–215 €/MWh luokassa I) mainitsematta S1-flextool-rfnbo-hinnat-2024.md:32–33 -kokeen
olennaista varausta: rekisterin co2_capture_capex_eur (18–43 M€) koskee 10 kt/v laitosta [H],
vaikka 20 MWe:n PtX tarvitsee liikennemyynnissä 13–16 kt CO2/v. Luvut ovat siis alarajoja.
A7 — experiments/S1-flextool-smr-suotuisa-2024.md:15–16, 26 (Vakavuus: A). Puun
ollessa päästökaupassa FlexToolin kokonaiskulu on 41,72 M€/v (SMR 1 500 €/kW) ja 48,66
M€/v (FOAK 4 000 €/kW), joiden erotus on 6,94 M€/v. Kuitenkin 50 MW × 2 500 €/kW = 125 M€
kerrottuna tavallisella annuiteettitekijällä 0,05 / (1 − 1,05^−40) = 0,058278 antaa 7,285 M€/v.
Erotus on noin 0,345 M€/v (suhde 6,94 / 7,285 = 0,9527, mikä vastaa läheisesti tekijää 1 / 1,05
= 0,9524). Aineistossa ei ole FlexToolin sisäistä diskonttausyhtälöä eikä raakatuloksia, joten
tarkkaa syytä ei voi todentaa tästä aineistosta, mutta havainto viittaa yhden vuoden eteenpäin
diskontattuun annuiteettiin FlexToolissa. Kokeen oma lineaarinen kannattavuusraja käyttää
jakajanaan annuiteettia ilman 1/1,05-tekijää (2,91 M€/v per 1 000 €/kW).
C1 — raportti/kuvat.py:136–137 vs.
raportti/TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md:163 (Vakavuus: C).
Raportti sanoo, että kuvat.py "piirtää ne tulostiedostoista", mutta k3_hukka() kovakoodaa oman
mallin arvot 171.6 ja 142.6 (vastaavat kokeen S1-buffer-sweep-2024.md:24, 27 pyöristettyjä
lukuja 172 ja 143 GWh) sen sijaan, että lukisi ne JSON-tiedostosta.
C2 — raportti/kuvat.py:165–166 (Vakavuus: C). k4_ptx() kovakoodaa annuiteettikaistat (3.4,
4.9) ja (4.8, 8.4) JSON-lukujen sijaan. Luvut täsmäävät kokeen pyöristettyihin lukuihin
(3,37–4,91 ja 4,82–8,36 M€/v).
C3 — experiments/S1-buffer-capacity-2024.md:23–26 (Vakavuus: C). Taulukon sarake "Lisä
nykyiseen MW" poikkeaa yhdellä megawatilla saman taulukon näkyvistä kokonaisluvuista
kolmella rivillä: 2,5 GWh (112 − 100 = 12, ilmoitettu 11), 6 GWh (129 − 100 = 29, ilmoitettu 28) ja
12,5 GWh (175 − 100 = 75, ilmoitettu 74). Euroarvot täsmäävät raportoituihin lukuihin (esim. 74
× 6 207 / 1e6 = 0,459 ≈ 0,46 M€/v), joten kyse on todennäköisesti pyöristämättömien
MW-arvojen erotuksesta.
C4 — raportti/TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md:43–44 (Vakavuus:
C). Väite "säästö ... tasaantuu 12–15 GWh:n jälkeen" hieman aliarvioi kasvua 12,5 → 30 GWh
välillä: omassa mallissa säästö kasvaa vielä 1,41 → 1,62 M€/v (+15 %) ja FlexToolissa 2,04 →
2,36 M€/v (+16 %) (S1-buffer-size-2024.md:24–27, S1-flextool-vertailu-2024.md:21–22).
C5 — raportti/TN-025-KUOPION-LAMPOJARJESTELMA-2026-12-22.md:116 (Vakavuus: C).
Taulukon luku "noin +30 M€/v" puun päästökauppavaikutuksesta ei kerro laskentapohjaa:
vuoden 2024 mallin CHP-lämmöllä (752 GWh, polttoaine 752 × 1,199 / 0,9 = 1 001,6 GWh)
hintaero +26,1 €/MWh (62,3 − 36,2) antaa +26,1 M€/v, kun taas vuosikertomuksen 2024
Haapaniemen lämmöllä (985 GWh, polttoaine 1 311,9 GWh) se antaa +34,2 M€/v.
C6 — experiments/S1-buffer-size-2024.md:22 vs.
experiments/S1-flextool-vertailu-2024.md:19 (Vakavuus: C). Oman mallin säästö 2,5 GWh:n
varastolla on 0,45 M€/v kokoiteroinnissa ja 0,44 M€/v FlexTool-vertailussa (33,18 − 32,74 =
0,44). Eron suuruus on 0,01 M€/v (pyöristys).
C7 — experiments/S1-flextool-rfnbo-hinnat-2024.md:19–27 (Vakavuus: C).
Hintaherkkyystaulukosta puuttuu tuotetun CH4:n määrä (GWh/v), toisin kuin
S1-flextool-rfnbo-2024.md:ssä, vaikka samaa koetta käytetään CO2-tarpeen arviointiin.

4. Johdetut kannattavuusrajat: SMR ja PtX
SMR (S1-flextool-smr-suotuisa-2024.md:23–34)
Annuiteettitekijällä a(0,05, 40) = 0,05827816 1 000 €/kW:n lisäinvestointi 50 MW:n yksikölle on
50 × 0,05827816 = 2,914 M€/v (ilmoitettu 2,9 M€/v). Annetuilla säästöillä ja tuotantomäärillä
uudelleenlaskenta tuottaa seuraavat rajat:
Skenaario           Säästö 1 500          Raja, O&M 19         Raja, O&M 25    Raportissa
                    €/kW:lla              €/MWh                €/MWh           ilmoitettu
Puu nollaluokiteltu 3,33 M€/v             2 643 €/kW (132      2 011 €/kW (101 ~2 600 / ~2 000
(307 GWh)                                 M€)                  M€)             €/kW (~130 / ~100
                                                                               M€)
Puu                   10,02 M€/v        4 939 €/kW (247 4 255 €/kW (213 ~4 900 / ~4 200
päästökaupassa                          M€)                M€)                 €/kW (~250 / ~210
(332 GWh)                                                                      M€)
Aritmeettisesti luvut täsmäävät pyöristystarkkuudella. Huomionarvoisia rajoja ovat kuitenkin
edellä mainittu A7 (FlexToolin mahdollinen 1/1,05-tekijä loiventaisi hinnan vaikutusta) sekä se,
että lineaarinen siirto 19 → 25 €/MWh olettaa tuotantomäärien (307 ja 332 GWh/v) pysyvän
muuttumattomina käyttökulun noustessa.

PtX (S1-flextool-rfnbo-hinnat-2024.md:29–36)
Annuiteettitekijällä a(0,05, 20) = 0,08024259 investointikustannukset ovat 20 MWe
elektrolyysille 38,0–46,0 M€ ja 20 × 0,505 = 10,1 MW CH4 metanoinnille 4,04–15,15 M€,
yhteensä 42,04–61,15 M€ (annuiteetti 3,37–4,91 M€/v, ilmoitettu 3,4–4,9 M€/v). Talteenoton
(18–43 M€) annuiteetti on 1,44–3,45 M€/v (ilmoitettu 1,4–3,5 M€/v), joten kokonaisannuiteetti on
4,82–8,36 M€/v (ilmoitettu 4,8–8,4 M€/v).
Paloittain lineaarinen interpolointi raportoiduista käyttökatteista antaa seuraavat
kannattavuusrajat (€/MWh CH4):
Ehto                               Veroluokka II (laskettu / raportti) Veroluokka I (laskettu / raportti)
Ilman talteenottoa (3,37–4,91 96,3–121,1 / 96–121                      139,9–163,6 / 140–164
M€/v)
Talteenoton kanssa, 10 kt/v        119,7–170,9 / 120–171               162,2–214,6 / 162–215
(4,82–8,36 M€/v)
Kaikki raportoidut rajat ovat aritmeettisesti oikein annetuilla luvuilla.
B1 — experiments/S1-flextool-rfnbo-hinnat-2024.md:32–34 (Vakavuus: B). Jos
CO2-talteenoton pääoma skaalataan lineaarisesti 10 kt/v:sta todelliseen 13–16 kt/v tarpeeseen
(LHV 13,89 MWh/t CH4: 68 GWh → 13,5 kt CO2, 82 GWh → 16,2 kt CO2), talteenoton
annuiteetti kasvaa 1,44–3,45 M€/v:sta 1,88–5,52 M€/v:een. Tämä nostaisi yläpään
kannattavuusrajoja selvästi.

5. FlexTool-mallin rakenne
(vertailu/flextool/build_kuopio.py)
Vastapaine-CHP:n rajoite (rivit 90, 94–96) ja HP3-vaihtoehto (ilman_hp2, rivit 192–196) on
mallinnettu oikein: elec − R × heat = 0 ja kapasiteettina heat + elec. Samoin VolagHy (rivit
125–133) sallii käyttämättömän lämmön jäähdyttämisen pois, mikä vastaa kokeen kuvausta.
CH4:n 255 €/MWh -johto (57,44 + 0,055 × 3 600 = 255,44 €/MWh) ja oman käytön hinta (57,44
+ 64,8 × 0,2016 = 70,50 €/MWh) ovat laskettu oikein. Annuiteettien syöteyksiköt ovat
johdonmukaisia (cavern_tes: €/GWh / 1e6 = k€/MWh; smr: €/50 MW / 50e3 = k€/MW; hob:
€/MW / 1e3 = k€/MW ja kiinteä kulu / 1e3 = k€/MW/v). Seuraavat kohdat vaativat kuitenkin
huomion:
B2 — vertailu/flextool/build_kuopio.py:29–31,
experiments/S1-flextool-rfnbo-hinnat-2024.md:12–13 (Vakavuus: B). Kommentin mukaan
450 €/MWh vastaa kolmea seuraamusmaksua yhteensä: (0,04 + 0,03 + 0,055) €/MJ × 3 600
MJ/MWh = 450,00 €/MWh. Toisin kuin 255 €/MWh -skenaariossa (johon lisättiin korvattavan
maakaasun hinta 57,44 €/MWh), maakaasun hinta puuttuu 450 €/MWh:n luvusta —
johdonmukainen summa olisi 507,44 €/MWh. Tämä ei vaikuta raportin pääjohtopäätöksiin (jotka
käyttävät 200 ja 255 €/MWh), mutta vääristää ch4_450-skenaariota.
B3 — vertailu/flextool/build_kuopio.py:100–117 (Vakavuus: B). invest_uusi ja invest_vanha
asettavat number_of_existing_storages = 0.8, unit_size_flow = 200.0 ja
constraint_flow_capacity_coeff -rajoitteen purku_max = 200 MW. Aineistosta ei näy FlexTool
4.8.0:n sisäistä yhtälöä siitä, skaalaako storage_method = "round_trip_combined_limit" sallittua
virtaustehoa investoidun varastokoon mukana vai estääkö purku_max sen kokonaan (ja
päteekö rajoitus myös latauksen + purun summaan). Tämä on syytä tarkistaa FlexToolin
määrittelystä.
B4 — vertailu/flextool/build_kuopio.py:201–207 (Vakavuus: B). smr_inv määrittelee
invest_method = "invest_total" ja invest_max_total = 50.0 ilman kiinteitä O&M-kuluja (fixed_cost
puuttuu) ja ilman diskreettiä yksikkökokoa. Ajetuissa tapauksissa optimi valitsi aina täyden 50
MW, joten osateho ei vääristänyt tätä koetta, mutta herkemmillä hinta- tai O&M-parametreilla
optimi voi valita epärealistisen osatehoisen reaktorin.
B5 — vertailu/flextool/build_kuopio.py:145–152 (Vakavuus: B). PtX:n lämpösuhderajoite
(ptx_lampo) on mallinnettu yhtäsuuruutena (sense = "equal"): kaikki reaktiolämpö (0,083 / 0,505
× CH4) on pakko syöttää heat-solmuun, eikä ylimääräistä lämpöä voi jäähdyttää pois.
Kesäylijäämän aikana (esim. SMR + PtX) tämä pakottaa PtX:n kuristamaan tuotantoaan tai
syrjäyttämään ilmaista SMR-lämpöä. Juuri tämä ilmiö näkyy pienenä käyttökate-erona
(S1-flextool-smr-ptx-2024.md: 3,57 → 3,38 M€/v; S1-flextool-rfnbo-2024.md: 1,99 → 1,81 M€/v).
B6 — vertailu/flextool/build_kuopio.py:146–149 (Vakavuus: B). Elektrolyysin
other_operational_cost kutsutaan funktiolla sa.sahkokattila_lisa(...) sekä luokalle II että luokalle I
(luokka_i=True). Koska saantely.py ja säädösrekisteri eivät ole mukana aineistossa, ei voida
varmistaa, käyttääkö koodi elektrolyysille oikeita verkko- ja siirtomaksuja vai vain sähkökattilan
parametreja.
C8 — vertailu/flextool/build_kuopio.py:214 (Vakavuus: C). Biomassalämpökattila (hob)
käyttää elinikänään chp_lifetime_y -parametria erillisen kattilaeliniän sijaan. Rekisteriä ei ole
liitetty, joten ei voida tarkistaa ovatko ne samat (25 v).

6. Oma malli (malli/s1_annual_buffer.py)
Purkutehokorjauksessa 22.12.2026 (s1_annual_buffer.py:587–610) ei ole virhettä, joka
muuttaisi raportin lukuja. Korjattu logiikka laskee after_loss = opening_soc * (1 − loss_rate ×
duration) ja vähentää ensimmäisen ajon purun (already = result.storage_discharge_mwth) sekä
tehorajasta (max_discharge_power − already) että energiarajasta (after_loss − already ×
duration − reserve_eff). Purkuteho ei siis voi ylittää varaston purkurajaa tai pudottaa
varaustasoa reservin alle syrjäytyksen takia.
B7 — malli/s1_annual_buffer.py:514–522 (Vakavuus: B). Sähkökattilan kustannussäännön
ehto (eb_cost < chp_fuel_eur_mwh * (1 + r) / chp_total_efficiency − r * price) on matemaattisesti
oikea rajakustannusvertailu CHP:hen nähden. Sääntö kuitenkin lisää
ELECTRIC_BOILER_SOURCE:n interval_charge_priority-jonoon aina, kun ehto täyttyy, ilman
tarkistusta siitä, onko varastoon lataaminen taloudellisesti kannattavaa tulevien tuntien
lämpöarvoon verrattuna tai onko sähkö ylihinnoiteltua SMR:n ylituotantoon nähden (vaikkakin
SMR on charge_priority:ssä ja eb_first_priority:ssä edellä, joten ilmaista SMR-lämpöä ei
suoraan syrjäytetä). Lisäksi sääntö nostaa sähkökattilan Haapaniemen edelle
eb_first_priority:ssä ilman hintakaton suodatusta, mikä voi tietyissä SMR- tai suuren varaston
tapauksissa vähentää optimaalista varaston purkua.

7. Aineistosta ilmenevät puuttuvat vastahypoteesit
Seuraavat vaihtoehdot käyvät ilmi suoraan aineiston rajoista tai rakenteesta, mutta niitä ei ole
ajettu:
   ●​ Yksi 50 MW:n SMR yhdessä HP2:n kanssa. Kokeissa on vain 95 MW:n SMR HP2:n
        kanssa (S1-flextool-smr-ptx-2024.md) ja 50 MW:n SMR ilman HP2:ta
        (S1-flextool-smr-suotuisa-2024.md).
   ●​ HP2:n jatkon ja SMR+biokattilan suora vertailu.
        S1-flextool-smr-suotuisa-2024.md:49–50 toteaa nimenomaisesti, että HP2:n jatko (30–80
        M€) puuttuu ajosta.
   ●​ Joustava VolagHy tai SMR (osakuorma / kesäseisokki).
        S1-flextool-volaghy-2024.md:44 ja s1_annual_buffer.py:381 toteavat, että lähteet on
        oletettu täysin tasaisiksi ilman huoltoja, käyttökatkoja tai säätöä.
   ●​ Suurempi sähkökattilakapasiteetti (yli 60 MW). Vaikka sähkökattilan ajo oli suurin
        yksittäinen säästökohde (3–6 M€/v), kattilan teho on kaikissa kokeissa kiinnitetty 60
        MW:iin (S1-buffer-size-2024.md:53–54).
   ●​ PtX:n koon optimointi ja CO2-kilpailu VolagHyn kanssa. TN-025:109–110, 144
        mainitsee, että PtX on kiinnitetty 20 MWe:iin ja että VolagHy kilpailee Haapaniemen
        biogeenisestä CO2:sta, mutta näiden yhteisvaikutusta ei ole mallinnettu.
Lämpöpumppuja ei mainita missään kohtaa tarkastellussa aineistossa, joten niiden
vaikutuksesta ei voida esittää aineistoon perustuvaa arviota.
```
