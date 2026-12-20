import pandas as pd
import numpy as np
import folium
import streamlit as st
from streamlit_folium import st_folium   # foliumin kartta Streamlit-sivulle
from math import radians, cos, sin, asin, sqrt
from scipy.signal import butter, filtfilt 

# ---------------------------------------------------------------------------------------------------
#   FUNKTIOT
# ---------------------------------------------------------------------------------------------------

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

def lowpassFilter(data, cutoff, fs, order=3):
    """
    Butterworth-alipäästösuodatin.
    Päästää läpi 'cutoff'-taajuutta (Hz) hitaammat vaihtelut ja poistaa nopean tärinän/kohinan.
    """
    nyquist = fs / 2   # Nyqvistin taajuus: suurin taajuus, jonka näytteenotolla voi esittää
    # butter() laskee suodattimen kertoimet; rajataajuus annetaan suhteena Nyqvistin taajuuteen (0..1)
    b, a = butter(order, cutoff / nyquist, btype='low')
    # filtfilt ajaa suodattimen eteen- ja taaksepäin,
    # jolloin suodatettu signaali ei siirry ajassa alkuperäiseen verrattuna
    return filtfilt(b, a, data)



# ---------------------------------------------------------------------------------------------------
#   Datan lukeminen ja leikkaus(poistetaan virheellisiä pisteitä)
# ---------------------------------------------------------------------------------------------------

#Molempien mittausten data saadaan github reposta näiden URL linkkien kautta
url_gps = "https://raw.githubusercontent.com/jmitteli/streamlit-data-visualization/main/data/Location.csv"
url_accel = "https://raw.githubusercontent.com/jmitteli/streamlit-data-visualization/main/data/LinearAccelerometer.csv"


# Luetaan GPS-data
df_gps = pd.read_csv(url_gps)
#Luetaan kiihtyvyys data
df_accel = pd.read_csv(url_accel)

#Datan tallennuksen alkaessa GPS sijainti pomppii muutaman sekunnin kunnes tasoittuu, leikataan seuraavaksi epäkurantti data
#Leikataan epätarkka osuus GPS datasta alusta
maxAccuracyMeters = 6
df_gps = df_gps[df_gps['Horizontal Accuracy (m)'] < maxAccuracyMeters].reset_index(drop=True)

#Leikataan muu data myöskin vastaamaan GPS datan ajan hetkeä
gpsStart = df_gps['Time (s)'].min()
gpsEnd = df_gps['Time (s)'].max()
df_accel = df_accel[(df_accel['Time (s)'] >= gpsStart) & (df_accel['Time (s)'] <= gpsEnd)].reset_index(drop=True)

latitudes = df_gps["Latitude (°)"]
longitudes = df_gps["Longitude (°)"]



# ---------------------------------------------------------------------------------------------------
#   GPS: Matka ja nopeus
# ---------------------------------------------------------------------------------------------------

#Alustetaan tyhjät sarakkeet dataframeen
df_gps['dist'] = np.zeros(len(df_gps))                              # peräkkäisten pisteiden välimatka (m)
df_gps['time_diff'] = np.zeros(len(df_gps))                         # peräkkäisten pisteiden välinen aika (s)

for i in range(len(df_gps)-1):
    # kahden peräkkäisen pisteen välimatka metreinä
    df_gps.loc[i, 'dist'] = haversine(df_gps['Longitude (°)'][i], df_gps['Latitude (°)'][i],
                                      df_gps['Longitude (°)'][i+1], df_gps['Latitude (°)'][i+1]) * 1000
    # peräkkäisten pisteiden välinen aika
    df_gps.loc[i, 'time_diff'] = df_gps['Time (s)'][i+1] - df_gps['Time (s)'][i]

#Lasketaan nopeus jokaisella välillä sekä kuljettu kokonais matka
df_gps['velocity'] = df_gps['dist']/df_gps['time_diff']             # nopeus jokaisella välillä (m/s)
df_gps['tot_dist'] = np.cumsum(df_gps['dist'])                      # kuljettu matka kertymänä (m)

#Kokonaismatka, kokonaisaika ja keskinopeus
totalDistance = df_gps['tot_dist'].iloc[-1]                         # kokonaismatka = kertymän viimeinen arvo
totalTime = df_gps['Time (s)'].max() - df_gps['Time (s)'].min()     # mittauksen kesto (s)
averageSpeed = totalDistance / totalTime                            # keskinopeus (m/s)



# ---------------------------------------------------------------------------------------------------
# KIIHTYVYYS: TEHOSPEKTRI JA FOURIER-ASKELMÄÄRÄ
# ---------------------------------------------------------------------------------------------------

#Valittu Y komponentti koska se on puhelimen asennon mukaan pystysuora komponentti eli ylös/alas
signal = df_accel['Y (m/s^2)']        # analyysiin valittu kiihtyvyyden komponentti
timeAccel = df_accel['Time (s)']      # kiihtyvyysdatan aika-akseli

N = len(signal)                                   # näytteiden lukumäärä
dt = (timeAccel.max() - timeAccel.min()) / N      # näytteenottoväli (s)

fourier = np.fft.fft(signal, N)                   # Fourier-muunnos 
psd = np.real(fourier * np.conj(fourier)) / N     # teho = |X|^2, np.real poistaa nollan suuruisen imaginaariosan
freq = np.fft.fftfreq(N, dt)                      # kutakin FFT:n tulospistettä vastaava taajuus (Hz)

# FFT:n tulos on peilikuva: otetaan vain positiiviset taajuudet, ohitetaan indeksi 0 (keskiarvo)
L = np.arange(1, N // 2)

# Kootaan tehospektri DataFrameen piirtämistä varten
psdData = pd.DataFrame({'freq': freq[L], 'psd': psd[L]})
psdData = psdData[psdData['freq'] < 10]           # näytetään vain kiinnostava alue 0–10 Hz

# Askelmäärä Fourier-analyysin perusteella
duration = timeAccel.max() - timeAccel.min()      # mittauksen kesto sekunteina
fMax = freq[L][np.argmax(psd[L])]                 # tehospektrin suurimman piikin taajuus (askeltaajuus)
fourierSteps = fMax * duration                    # askeltaajuus x kesto = askelmäärä





# ---------------------------------------------------------------------------------------------------
# KIIHTYVYYS: SUODATUS JA ASKELMÄÄRÄ
# ---------------------------------------------------------------------------------------------------

fs = 1 / dt              # näytteenottotaajuus (Hz)
cutoff = 1 / 0.28        # rajataajuus ≈ 3,6 Hz (säilyttää yli 0,28 s kestävät askeleet)

# Suodatetaan y-kiihtyvyys ja tallennetaan uudeksi sarakkeeksi
df_accel['filtered'] = lowpassFilter(df_accel['Y (m/s^2)'], cutoff, fs)

# Lasketaan askeleet suodatetusta datasta nollan ylitysten avulla
filteredSignal = df_accel['filtered'] - df_accel['filtered'].mean()   # keskitetään signaali nollan ympärille
signs = np.sign(filteredSignal)                   # -1 kun arvo on alle nollan, +1 kun yli
zeroCrossings = np.sum(np.diff(signs) != 0)       # kohdat, joissa etumerkki vaihtuu
filteredSteps = zeroCrossings / 2                 # yksi askel = yksi aalto = kaksi nollan ylitystä





# ---------------------------------------------------------------------------------------------------
# STREAMLIT-SIVU
# ---------------------------------------------------------------------------------------------------

# Sivun otsikko
st.title("Kävelylenkki")

# Rakennetaan kartta
routePoints = list(zip(latitudes, longitudes))   # [(lat, lon), (lat, lon), ...]
routeMap = folium.Map(location=[latitudes.mean(), longitudes.mean()],
                      zoom_start=16, tiles="OpenStreetMap")
folium.PolyLine(routePoints, color="red", weight=4).add_to(routeMap)
folium.Marker(routePoints[0], icon=folium.Icon(color="green")).add_to(routeMap)
folium.Marker(routePoints[-1], icon=folium.Icon(color="red")).add_to(routeMap)

# Näytetään kartta sivulla
st_folium(routeMap, width=1000, height=600)

#Esitetään lasketut arvot
st.metric("Askeleet (suodatus)", f"{filteredSteps:.0f} kpl")    #Kiihtyvyysdatasta suodatuksella saatu askel määrä kpl
st.metric("Askeleet (Fourier)", f"{fourierSteps:.0f} kpl")      #Kiihtyvyysdatasta Fourier analyysillä saatu askelmäärä
st.metric("Askelpituus", f"{totalDistance / filteredSteps * 100:.0f} cm")   #Kokonaismatka jaettuna suodatuksella saadulla askelmäärällä, muutettu senttimetreiksi
st.metric("Kokonaismatka", f"{totalDistance/1000:.2f} km")      #GPS datasta laskettu kokonaismatka, laskettu datapisteiden välimatkoista
st.metric("Keskinopeus", f"{averageSpeed:.2f} m/s")             #GPS datasta lasketun kokonaismatkan ja kokonaisajan perusteella laskettu keskinopeus

#Kuvaajat 
st.subheader("Kuljettu matka")
st.line_chart(df_gps, x= 'Time (s)', y='tot_dist', x_label='Aika',y_label='Etäisyys, metriä')#Kuljettu kokonaismatka

st.subheader("Nopeus")
st.line_chart(df_gps, x='Time (s)', y='velocity', x_label='Aika (s)', y_label='Nopeus (m/s)')#Hetkellinen nopeus GPS-pisteiden välillä

st.subheader("Suodatettu kiihtyvyysdatan y-komponentti")
st.line_chart(df_accel, x='Time (s)', y='filtered', x_label='Aika (s)', y_label='Suodatettu a_y (m/s^2)')#Suodatettu kiihtyvyysdata

st.subheader("Tehospektri")
st.line_chart(psdData, x='freq', y='psd', x_label='Taajuus (Hz)', y_label='Teho')#Y-komponentin tehospektri




