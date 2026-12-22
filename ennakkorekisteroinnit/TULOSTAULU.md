# Tulostaulu ja mittauskalenteri

Päivitetty 14.12.2026 (main `3c878c8`), Q-001 23.12.2026. Lähteet: kunkin kysymyksen `q*.md`, poikkeamat, tulostiedostot ja
main-historian lisäyshetket (`TZ=UTC git log --diff-filter=A --date=format-local`; ilman UTC-muunnosta aikaleimat sekoittuvat, koska commitit on tehty eri aikavyöhykkeillä). Tämä tiedosto on hakemisto, ei lukittu:
ristiriidassa lukittu tiedosto voittaa.

## Rajaus (päätetty 14.12.2026)

Menetelmän aihe: **kenelle energiamurroksen riski siirtyy, ja näkyykö se maksajalle.** Sen sisällä olevat
kysymykset muodostavat menetelmän kertymän. Muut pysyvät repossa sellaisinaan ja mitataan lukitun
aikataulunsa mukaan, mutta niitä ei laajenneta eikä niille kirjata jatkokysymyksiä.

Uusia Q-kysymyksiä ei kirjata ennen kuin kalenterin seuraavat rajauksen sisäiset mittaukset (Q-015 2/2027,
Q-001 H3 3/2027, Q-011 ja Q-012 4/2027) on tehty. Poikkeus vain Markon päätöksellä.

## Lajit

- **Ennuste:** lukittu ennen kuin mitattava aineisto on olemassa. Vain nämä kerryttävät näyttöä siitä, että
  menetelmä näkee eteenpäin.
- **Jälkikäteinen:** lukittu historiallisesta aineistosta ja mitattu heti (minuutteja tai tunteja). Rehellinen
  testi kirjatulle kehykselle, ei ennuste. Nähty aineisto on kirjattu (`nahty.md` / "Mitä on jo nähty").
- **Kuvaileva:** ei kumoutumisehtoa.
- **Työkalu:** menetelmän osan validointi, ei väite maailmasta.

## Taulu

| Q | Kysymys | Laji | Rajaus | Lukittu (UTC) | Poikkeamat | Tulos | Seuraava mittaus |
|---|---|---|---|---|---|---|---|
| Q-001 | Näkyykö datakeskuskuorma lainsäädännössä? | ennuste | sisällä | 30.9.2026 06:03 | 4: kolme ennen tulosta, yksi jälkeen (23.12.) | H1 tuettu, H1b tuettu, H2 kumottu (2.12.2026); poikkeama 4 ei muuta | H3 3/2027; H4 snapshotit 11/2026–4/2027 |
| Q-002 | Kuluuko Suomen tuotantopohja? | jälkikäteinen (H1–H3), ennuste (H4 kuvaileva) | ulkona | 28.11. 10:45 | 1, ennen tulosta | H1 tuettu (poikkeaman sarjalla), H2 kumoutui, H3 kumoutui (28.11.) | H4 kuvaileva, noin 2/2029 |
| Q-003 | Siirtyikö tuontikiellon kustannus maidontuottajille? | jälkikäteinen | ulkona | 28.11. 11:31 | 0 | H1–H3 tuettu (28.11. 11:49) | — |
| Q-004 | Kasvattaako datakeskusinvestointi BKT:ta enemmän kuin kansantuloa? | ennuste | ulkona | 28.11. 11:45 | 1, ennen tulosta | — | noin 12/2030 |
| Q-005 | Hidastuuko palautuminen shokki shokilta? | ennuste (shokki B), vertailutaso (A) | ulkona | 28.11. 12:22 | 0 | — | aikaisintaan syksy 2029 |
| Q-006 | Tuotanto ulos, omistus sisään | jälkikäteinen | ulkona | 28.11. 12:50 | 0 | H1 kumoutui, H2 tuettu, H3 kuvaileva (28.11. 12:56) | — |
| Q-007 | Myykö Fortum perusvoimansa tuoton etukäteen suurasiakkaille? | ennuste | ulkona | 28.11. 17:08 | 0 | — | noin 2/2029 |
| Q-008 | Tuleeko Fortumin perusvoiman myynti näkyväksi? | ennuste | ulkona | 28.11. 18:18 | 0 | — | noin 2/2028 |
| Q-009 | Jääkö huippukerronta elämään, kun mitattu suoritus heikkenee? | jälkikäteinen | ulkona | 30.11. 08:39 | 0 | **hylätty mittaamatta 14.12.2026** (Marko: ei arvoa menetelmälle). Ajoa ei tehty, tulosta ei ole nähty. | — |
| Q-010 | Energia- ja puolustusvirtojen välimittarit 2027–2030 | ennuste | ulkona | 30.11. 10:22 | 0 | — | vuosittain 2028–2031 |
| Q-011 | Erottelevatko WEM:n mittarit kireät vuorokaudet? | ennuste | sisällä | 1.12. 06:56 | 2, ennen tulosta | — | aikaisintaan 2.4.2027 |
| Q-012 | Tuleeko Virosta sähköä kylmimpinä tunteina? | ennuste | sisällä | 1.12. 10:43 | 0 | — | aikaisintaan 6.4.2027 |
| Q-013 | Tuulivoimalat ja metsäpeura-alueet | jälkikäteinen | ulkona | 2.12. 04:58 | 1, ennen tulosta | `peura-tuuli/tulos.md` (2.12. 05:18) | — |
| Q-014 | Voimajohdot ja metsäpeuran vaellusalueet | jälkikäteinen | ulkona | 2.12. 05:32 | 1, ennen tulosta | `peura-johdot/tulos.md` (2.12. 07:03) | — |
| Q-015 | Kuka maksaa ennakoivasti rakennetun verkon? | ennuste (H1), kuvaileva (H2) | sisällä | 14.12. 16:12 | 1, ennen tulosta | H2 laskettu: 54–205 M€/v | H1 2/2027 ja 8/2027 |
| SYNAPSI-1 | Ehdokassynapsit, talvi 2026–2027 | ennuste (menetelmä) | sisällä (työkalu) | 27.11. 22:16 | 2, ennen ajoa | — | aikaisintaan 2.4.2027 |
| stance | Lausuntojen kanta-luokittelija | työkalu | sisällä (työkalu) | 12.11. 20:32 | 2 | Kimi low valittu (`stance/tila.md`) | ennen tuotantoa kehikko v0.2 |

## Yhteenveto 14.12.2026

- Lukittuja: 15 Q-kysymystä + 2 työkalua.
- Ennusteita 9 (Q-001, Q-004, Q-005, Q-007, Q-008, Q-010, Q-011, Q-012, Q-015). Mitattu niistä 1 (Q-001: kaksi
  tuettu, yksi kumottu).
- Jälkikäteisiä 6 (Q-002 H1–H3, Q-003, Q-006, Q-009, Q-013, Q-014), joista Q-009 hylätty mittaamatta. Kumoutuneita hypoteeseja mitatuissa 3.
- Rajauksen sisällä: Q-001, Q-011, Q-012, Q-015 ja työkalut. Q-004, Q-007 ja Q-008 (hyödyn jako
  energiaintensiivisessä kasvussa) rajattu ulos 14.12.2026 (Marko); mitataan aikataulussaan.

## Avoimet tarkistukset

1. **Q-001 poikkeama 3** yhdistettiin minuuttia ennen tuloksia (2.12. 06:54 / 06:55 UTC). Järjestys on oikea, mutta
   väli kertoo, että poikkeama ja tulos tehtiin samassa istunnossa. Poikkeama koskee YVA-kaappausta eikä
   H1–H2:n laskentaa; kirjataan näkyviin.
2. **Q-015:** lukituscommitin `3c878c8` otsikko on PR:n vanha otsikko "ei vielä lukittavissa". Lukitus on
   `q015.md`:n merkinnän ja yhdistämishetken mukainen; otsikko on virheellinen, sisältö ei.
3. **Q-009** hylättiin ennen mittausta. Lukittu `q009.md` ja `q009.py` jäävät ennalleen todisteeksi siitä, mitä
   olisi mitattu; workflow `q009` on poistettu käytöstä (GitHubin workflow-asetus), jotta ajoa ei tehdä vahingossa.
4. **Q-001 poikkeama 4** on kirjattu tulosten jälkeen: traceista puuttui 9 + 1 lausuntoa, joiden nimi ei ollut
   suomeksi. Tulokset eivät muutu (H1 5 → 6, H1b 8 → 9, H2 20 → 20–21).

## Kalenteri

| Ajankohta | Mittaus | Lähde / ajo |
|---|---|---|
| 2/2027 | Q-015 H1, piste 1 | Fingridin tilinpäätöstiedote 2026, `tools/q015.py` Actionsista |
| 3/2027 | Q-001 H3 | kausi 6 julkaistu |
| 4/2027 | Q-001 H4 | snapshotit 11/2026–4/2027 |
| ≥ 2.4.2027 | Q-011, SYNAPSI-1 | WEM-L1-keruun jälkeen |
| ≥ 6.4.2027 | Q-012 | Itämeri-keruun jälkeen |
| 8/2027 | Q-015 H1, piste 2 | Fingridin puolivuosikatsaus 2027 |
| noin 2/2028 | Q-008 | |
| noin 2/2029 | Q-007, Q-002 H4 | |
| syksy 2029 → | Q-005 | Eurostat |
| 2028–2031 | Q-010 | vuosittain |
| noin 12/2030 | Q-004 | |
