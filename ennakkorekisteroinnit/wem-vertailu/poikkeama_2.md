# Q-011 poikkeama 2: lämpötilatunti vain kolmen aseman kanssa

**Kirjattu:** 1.12.2026, ennen yhtään Q-011:n tulosta ja ennen puhtaan osajakson alkua (2.12.).
**Koskee:** vain S6:n syötettä (`tools/wem_tallenne.py`, `hae_lampotilat`). P, B, S1–S5, Y, H1 ja lukitut
tiedostot pysyvät ennallaan.

## Löydös

Löydöksen teki toinen Claude-istunto (Itämeri-keruu) 1.12.2026, ja se tarkistettiin koodista.
Kun yhden aseman Open-Meteo-haku epäonnistui, asema ohitettiin ja jäljelle jääneiden asemien painot
normeerattiin. Tämä on sama käytös kuin WEM:ssä. Puutetta ei kuitenkaan merkitty mihinkään. Siksi
poikkeama 1:n sääntö, jonka mukaan vuorokausi hylätään S6:sta lämpötiladatan ollessa vajaa, ei
voinut laueta osittaisesta asemakadosta. Katoava Rovaniemi (paino 0,25) siirtää painotettua
lämpötilaa ja sitä kautta DP_t:tä.

## Muutos

- Tunnin painotettu lämpötila lasketaan vain, jos kaikki kolme asemaa ovat mukana. Muuten tunti
  jää tyhjäksi.
- Vajaat tunnit lasketaan ikkunakohtaiseen kenttään `n_h_lampotila_asema_puuttui`.
- EPP v3:n kynnys on ennallaan (WEM: vähintään min(6, 0,3·n) lämpötilatuntia). Kun asema puuttuu
  koko ajolta, EPP v3 on tyhjä, ja poikkeama 1:n mukaan S6 hylätään sille vuorokaudelle.
- Takaisinhaku 1.10.–30.11.2026 ajetaan uudelleen muutoksen jälkeen.
- Tämä poikkeaa tietoisesti WEM:n selainkäytöksestä. Tallenteen EPP voi siis puuttua päiviltä,
  joilla WEM näytti arvon.

## Nähty

Arvoja ei ole katsottu. Tarkistuksessa katsottiin vain kattavuus: jokaisella 61 vuorokaudella
vuorokausi-ikkunassa oli 24 lämpötilatuntia ja viikkoikkunassa 168 (normeeratulla laskennalla).
