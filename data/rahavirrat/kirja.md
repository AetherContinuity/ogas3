# Rahavirtakirja 2019–2025: energia, puhdas teknologia, puolustus

**Tila:** kuvaileva kerros 1, 30.11.2026. Ei hypoteesia, ei tulkintaa yli datan.
**Data:** `data/rahavirrat/` (raaka) → `tools/rahavirrat_laske.py` → `kirja.json`. Haku: ogas3-workflow `rahavirrat`.
**Merkinnät:** [M] lähteen arvo, [L] laskettu lähteen arvoista, [A] arvio tai päätelmä, [—] ei saatavilla tai ei mitattu.

## 1. Energian nettokauppa (HS 27, mrd USD, Comtrade) [M]/[L]

| | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|
| USA netto | −10 | +16 | +56 | +57 | +69 | **+92** |
| Kiina netto | −301 | −363 | −471 | −455 | −450 | −391 |
| Intia netto | −108 | −114 | −179 | −131 | −144 | −150 |

EU (Eurostat SITC 3, EU:n ulkopuolinen tuonti, mrd EUR) [M]: 2019 363 · 2021 391 · **2022 831** · 2023 546 · 2024 470 · 2025 418 · 2026 tammi–syys 383 (9 kk).

## 2. EU:n energiatuonti kumppaneittain (Eurostat SITC 3, mrd EUR ja osuus) [M]/[L]

| | 2021 | 2022 | 2025 | 2026 (9 kk) |
|---|---|---|---|---|
| USA | 33,5 (8,6 %) | 103,4 (12,4 %) | 71,1 (17,0 %) | 75,1 (19,6 %) |
| Venäjä | 104,0 (26,6 %) | 147,2 (17,7 %) | 17,6 (4,2 %) | 13,9 (3,6 %) |
| Norja | 29,9 (7,7 %) | 68,2 (8,2 %) | 45,2 (10,8 %) | 52,5 (13,7 %) |

Tarkistus: EU-maiden Comtraden mukaan raportoima HS 27 -tuonti USA:sta 2025 = 80,6 mrd USD, mikä on linjassa Eurostatin 71,1 mrd EUR:n kanssa [L].
Vuoden 2026 yhdeksän kuukauden tuonti USA:sta ylittää jo koko vuoden 2025. Ajallisesti tämä osuu Hormuzinsalmen häiriöihin; syy-yhteyttä ei ole tässä testattu [A].

## 3. Venäjän energiavienti peilinä (tuojien raportoima HS 27 -tuonti Venäjältä, mrd USD) [M]/[L]

| | EU27 | Kiina | Intia | Turkki | Japani+Korea | USA | Yht. (alaraja) |
|---|---|---|---|---|---|---|---|
| 2021 | 126,9 | 53,8 | 4,7 | 14,3 | 21,9 | 18,1 | 239,7 |
| 2022 | 165,2 | 85,4 | 34,0 | 41,8 | 21,4 | 5,3 | 353,0 |
| 2025 | 21,2 | 78,1 | 53,8 | 29,9 | 7,0 | 0,0 | 190,1 |

Venäjä ei raportoi Comtradeen. Peiliaineisto kattaa vain luetellut tuojat, joten summa on alaraja [—].

## 4. Puhdas teknologia (aurinkopaneelit HS 854142+854143, Li-ion 850760, sähköautot 870380; mrd USD) [M]/[L]

Nettovienti: Kiina 2022 +111 · 2023 +138 · 2024 +120 · 2025 **+138**; USA −28 / −47 / −54 / −37; Intia −3 / −6 / −6 / −7.
EU27:n tuonti Kiinasta: 2022 42,5 · 2023 57,1 · 2024 44,7 · 2025 **51,6** (josta Li-ion 35,9, aurinkopaneelit 8,2, sähköautot 7,5).
Vuotta 2022 aiempia lukuja ei verrata: HS 2017:n koodi 854140 sisältää myös LEDit [—]. IEA:n laajempi luku Kiinan viennille on yli 165 mrd USD (2025), koska se sisältää myös tuulivoiman, elektrolyysilaitteet ja lämpöpumput.

## 5. Sotilasmenot (SIPRI, mrd USD vuoden 2024 hinnoin) [M]/[L]

| | 2021 | 2025 | muutos |
|---|---|---|---|
| USA | 933 | 929 | 0 % |
| EU27 (jäsenmaiden summa) | 281 | 430 | **+53 %** |
| Kiina | 263 | 335 | +28 % |
| Venäjä | 69 | 158 | +131 % |
| Intia | 80 | 93 | +17 % |
| Maailma | 2 228 | 2 771 | +24 % |

## 6. Suurten asejärjestelmien kauppa (SIPRI TIV, milj., Maailmanpankin WDI:n kautta) [M]/[L]

EU27-aggregaatti: tuonti 2021 2 507 → 2025 **9 516**; vienti 7 843 → 8 895; netto **+5 336 → −621**.
Aggregaatin netto on EU:n ulkopuolinen netto, koska jäsenmaiden välinen kauppa näkyy sekä tuonnissa että viennissä [L]. Vuonna 2025 EU oli suurten asejärjestelmien nettotuoja; jaksolla 2015–2024 netto oli joka vuosi positiivinen (+1 759 … +5 674) [L]. Aiempia vuosia ei haettu [—].
USA netto +10 679 → +13 235. Ukraina: tuonti 44 → 2 264 (huippu 2024: 5 341).
TIV on volyymi, ei rahaa. Toimittajajakaumaa EU:n tuonnille ei saa tästä sarjasta. SIPRIn julkaisema luku: 48 % Euroopan tuonnista USA:sta, 58 % eurooppalaisten Nato-maiden tuonnista (2021–25) [M]. Euromääräistä jakoa EU:n puolustusrahasta toimittajamaittain ei ole julkisesti saatavilla [—].

## Rajat

- Comtrade (USD, nimellinen) ja Eurostat (EUR, nimellinen) eivät ole keskenään inflaatiokorjattuja. SIPRIn sarja on vakiohinnoin.
- Comtraden vuoden 2025 luvut voivat vielä tarkentua.
- SITC 3 on laajempi kuin Eurostatin uutisten "energy products".
- Kauppatilastojen kumppanimaa on alkuperämaa. Uudelleenviety LNG ja jalostetut tuotteet (esim. intialaiset tuotteet venäläisestä raakaöljystä) näkyvät jalostajan maassa.
