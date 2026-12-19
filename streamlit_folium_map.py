import pandas as pd
import numpy as np
import folium
import streamlit as st
from streamlit_folium import st_folium   # foliumin kartta Streamlit-sivulle
from math import radians, cos, sin, asin, sqrt

def step_count(df_gps, acc_col= 'acc', time_col = 'Time'):
    """
    Calculate the number of steps from acceleration data
    """
    signal = df_gps[acc_col]
    t = df_gps[time_col] #Time in seconds
    N = len(signal) #Number of samples
    dt = np.max(t)/N #Sampling interval

    #Fourier-analysis
    fourier = np.fft.fft(signal,N) #Fourier
    psd = fourier*np.conj(fourier)/N #PSD
    freq = np.fft.fftfreq(N,dt) #Freq
    L = np.arange(1,int(N/2)) #Remove negative 
    f_max = freq[L][psd[L] == np.max(psd[L])][0] 
    #T = 1/f_max #Askeleeseen kuluva aika, eli jaksonaika (oletettaen, että dominoiva taajuus on askeltaajuus)
    steps =  f_max*np.max(t) #Askelmäärä. Voi laskema myös np.max(t)/T
    return steps


#Haversinen kaava pisteiden välimatkojen laskemiseen
def haversine(lon1, lat1, lon2, lat2):
    """
    Calculate the great circle distance in kilometers between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 6371 # Radius of earth in kilometers. Use 3956 for miles. Determines return value units.
    return c * r

url_gps = "https://raw.githubusercontent.com/jmitteli/streamlit-data-visualization/main/data/Location.csv"
url_accel = "https://raw.githubusercontent.com/jmitteli/streamlit-data-visualization/main/data/Accelerometer.csv"

# Luetaan GPS-data
df_gps = pd.read_csv(url_gps)
df_accel = pd.read_csv(url_accel)


maxAccuracyMeters = 10
df_gps = df_gps[df_gps['Horizontal Accuracy (m)'] < maxAccuracyMeters].reset_index(drop=True)

latitudes = df_gps["Latitude (°)"]
longitudes = df_gps["Longitude (°)"]

#Lasketaan nopeus ja matka

#Alustetaan tyhjät sarakkeet dataframeen
df_gps['dist'] = np.zeros(len(df_gps)) #Etäisyys
df_gps['time_diff'] = np.zeros(len(df_gps)) #aika pisteiden välillä


for i in range(len(df_gps)-1):
    #Tämä on kahden peräkkäisen pisteen välimatka
    df_gps.loc[i, 'dist'] = haversine(df_gps['Longitude (°)'][i], df_gps['Latitude (°)'][i], df_gps['Longitude (°)'][i+1], df_gps['Latitude (°)'][i+1])*1000
    #Lasketaan myös peräkkäisten pisteiden välinen aika
    df_gps.loc[i,'time_diff'] = df_gps['Time (s)'][i+1] - df_gps['Time (s)'][i]
    df_gps['velocity'] = df_gps['dist']/df_gps['time_diff']
    df_gps['tot_dist'] = np.cumsum(df_gps['dist'])

stepCount = step_count(df_accel, acc_col='Linear Acceleration y (m/s^2)', time_col='Time (s)')

# Sivun otsikko ja tunnusluku
st.title("Kävelylenkki")
totalDistance = df_gps['tot_dist'].iloc[-1]
st.metric("Kokonaismatka", f"{totalDistance/1000:.2f} km")  
st.metric("Keskinopeus", f"{np.mean(df_gps['velocity']):.2f} m/s")   
st.line_chart(df_gps, x= 'Time (s)', y='tot_dist', x_label='Aika',y_label='Etäisyys, metriä')
st.line_chart(df_gps, x= 'Time (s)', y='velocity',x_label='Aika',y_label='Nopeus, m/s')

# Rakennetaan kartta
routePoints = list(zip(latitudes, longitudes))   # [(lat, lon), (lat, lon), ...]
routeMap = folium.Map(location=[latitudes.mean(), longitudes.mean()],
                      zoom_start=14, tiles="OpenStreetMap")
folium.PolyLine(routePoints, color="red", weight=4).add_to(routeMap)
folium.Marker(routePoints[0], icon=folium.Icon(color="green")).add_to(routeMap)
folium.Marker(routePoints[-1], icon=folium.Icon(color="red")).add_to(routeMap)

# Näytetään kartta sivulla
st_folium(routeMap, width=900, height=600)