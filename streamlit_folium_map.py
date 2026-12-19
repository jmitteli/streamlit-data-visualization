import pandas as pd
import folium
import streamlit as st
from streamlit_folium import st_folium   # foliumin kartta Streamlit-sivulle
from math import radians, cos, sin, asin, sqrt


def haversineDistance(lat1, lon1, lat2, lon2):
    """Palauttaa kahden GPS-pisteen välisen etäisyyden metreinä."""
    earthRadius = 6371000
    lat1, lon1, lat2, lon2 = radians(lat1), radians(lon1), radians(lat2), radians(lon2)
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return earthRadius * 2 * asin(sqrt(a))

url = "https://github.com/jmitteli/streamlit-data-visualization/Location.csv"

# Luetaan GPS-data
df = pd.read_csv(url)
latitudes = df["Latitude (°)"]
longitudes = df["Longitude (°)"]

# Lasketaan kokonaismatka pisteestä pisteeseen
totalMeters = 0.0
for i in range(1, len(df)):
    totalMeters += haversineDistance(latitudes[i - 1], longitudes[i - 1],
                                     latitudes[i], longitudes[i])

# Sivun otsikko ja tunnusluku
st.title("Kävelylenkki")
st.metric("Kokonaismatka", f"{totalMeters / 1000:.2f} km")   # iso numerolaatikko

# Rakennetaan kartta
routePoints = list(zip(latitudes, longitudes))   # [(lat, lon), (lat, lon), ...]
routeMap = folium.Map(location=[latitudes.mean(), longitudes.mean()],
                      zoom_start=14, tiles="OpenStreetMap")
folium.PolyLine(routePoints, color="red", weight=4).add_to(routeMap)
folium.Marker(routePoints[0], icon=folium.Icon(color="green")).add_to(routeMap)
folium.Marker(routePoints[-1], icon=folium.Icon(color="red")).add_to(routeMap)

# Näytetään kartta sivulla
st_folium(routeMap, width=900, height=600)