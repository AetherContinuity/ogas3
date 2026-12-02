# Q-013 tulos

**Mitattu:** 2.12.2026, ajo 46814759693 (workflow `q013-p1`, poikkeama 1). OSM-tilanne 2026-12-02T05:07:04Z.
Luke-zipin SHA-256 4cd060eb…fae24c. Täydet luvut: `tulokset/q013.json`.

## Ensisijainen (H1, kesä)

**Kasautuu.** R = 2,59, 95 %:n väli 1,52–3,94.

- Peura-ruutuja on 647 / 7 220, eli B = 9,0 %.
- Puistovoimaloita on 1 064, joista 247 on peura-ruuduissa, eli A = 23,2 %.
- Puistoja on 84.

## Toissijaiset

| | R | 95 %:n väli | Huom. |
|---|---|---|---|
| Talvi | 1,56 | 0,74–2,60 | 154 / 758 voimalaa, B 13,0 % |
| Vaellus | 1,44 | 0,84–2,17 | 263 / 989 voimalaa, B 18,5 % |
| S2 kesä, kaikki voimalat | 2,46 | – | 1 119 voimalaa |
| S2 talvi | 1,53 | – | |
| S2 vaellus | 1,40 | – | |
| S3 kesä, tihein neljännes | 2,97 | 0,78–5,79 | |
| S3 talvi | 0,73 | 0,04–1,70 | 18 voimalaa |
| S3 vaellus | 2,50 | 0,86–4,60 | |

Suomessa on OSM:n mukaan 1 854 tuulivoimalaa ja 140 vähintään kolmen voimalan puistoa, joissa on
yhteensä 1 751 voimalaa.

## Jälkikäteiset huomiot (2.12.2026, tuloksen jälkeen, eivät muuta H1:tä)

1. **Merialue nostaa R:ää.** `q013.md` väitti, ettei vesialue vääristä suhdetta järjestelmällisesti.
   Väite on väärä:
   - Kesärasterissa ei ole nodata-ruutuja (kaikki 7 220 kelpaavat), ja se ulottuu länsirannikolle.
     Merialue kasvattaa ruutujen kokonaismäärää ilman peuroja ja lähes ilman voimaloita, mikä
     pienentää B:tä enemmän kuin A:ta.
   - Karkea arvio: jos 15 % ruuduista on merta, kesän R olisi noin 2,2. Tätä ei ole mitattu.
     Maa/vesi-korjaus olisi uusi analyysi, ei osa testiä.
2. **Voimajohdot eivät ole mukana.** Mittaus koskee voimaloiden pistesijainteja. Pohjanmaan
   tuulivoiman 400 kV:n ja 110 kV:n johdot kulkevat Suomenselän poikki. Viivamaisen rakenteen vaikutus
   vaeltavaan lajiin (reittien katkaisu, petojen kulkureitit, reunavaikutus) on eri kuin pisteen.
   Mahdollinen jatkotesti on Q-014, jossa voimajohdot verrataan vaellusrasteriin. Se ei ole sokko,
   koska vaellusrasterin koko- ja R-tason luvut on nähty.
3. **Muu luonto ei ole mukana.** Tulos koskee yhtä lajia ja yhtä osakantaa 5 km:n ruudukolla. Se ei
   kerro metson soidinpaikoista, petolinnuista, suoluonnosta eikä lajien välisistä yhteisvaikutuksista.
   5 km:n ruutu kertoo alueellisesta kasautumisesta, ei paikallisesta elinympäristöstä.
4. **Saalistusta ei ole erotettu.** Luke nimeää metsäpeuran uhaksi myös hirvieläin–suurpetoyhteisön
   muutoksen (näennäiskilpailu, sivusaalistus). Jos infrastruktuuri lisää saalistusta, tulos ei näytä
   sitä, eikä kasautumisen ja kannan kehityksen välistä yhteyttä ole mitattu.

Suunta on yhä tulkitsematta. Kasautuminen voi tarkoittaa, että voimalat on sijoitettu peura-alueille,
tai että peurat käyttävät nykyisin alueita, joille voimalat on rakennettu. Pantojen keräysvuosia ei
lueta Luken metatiedoista mittauskoodissa; ne on tarkistettava ennen kuin tulosta tulkitaan.
