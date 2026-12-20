# Kävelylenkin analyysi

Kurssiprojekti: *Soveltava matematiikka ja fysiikka ohjelmoinnissa* (Oamk).

Streamlit-sovellus, joka analysoi puhelimella samanaikaisesti mitattua kiihtyvyys- ja GPS-dataa
kävely- ja juoksulenkiltä. Mittaukset on tehty Phyphox-sovelluksella (Linear Acceleration ja Location).

## Mitä sovellus laskee

- **Askelmäärä suodatuksella**: kiihtyvyyden y-komponentti suodatetaan Butterworth-alipäästösuodattimella
  (rajataajuus ≈ 3,6 Hz) ja askeleet lasketaan signaalin nollan ylityksistä.
- **Askelmäärä Fourier-analyysillä**: tehospektrin suurimman piikin taajuus (askeltaajuus) kerrottuna mittauksen kestolla.
- **Kokonaismatka**: GPS-pisteiden välimatkat Haversinen kaavalla laskettuna ja summattuna.
- **Keskinopeus**: kokonaismatka jaettuna mittauksen kestolla.
- **Askelpituus**: kokonaismatka jaettuna askelmäärällä.

## Kuvaajat

- Suodatettu kiihtyvyysdatan y-komponentti
- Tehospektri
- Kuljettu matka ja nopeus ajan funktiona
- Reitti kartalla

## Datan esikäsittely

- GPS-datasta poistetaan pisteet, joiden tarkkuus on huonompi kuin 6 m (GPS hakee paikkaa mittauksen alussa).
- Kiihtyvyysdata rajataan samalle aikavälille kuin GPS-data.

## Data

Mittausdata on kansiossa `data/`, ja sovellus lukee sen suoraan GitHubista raw-osoitteiden kautta:

- `data/Location.csv` – GPS-sijainti
- `data/LinearAccelerometer.csv` – lineaarinen kiihtyvyys

## Käyttö

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Teknologiat

Python, pandas, NumPy, SciPy, Streamlit, Folium

## Tekijä

Jussi ([jmitteli](https://github.com/jmitteli))