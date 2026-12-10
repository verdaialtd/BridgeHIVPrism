"""Country, province, district and area lookups used for mapping layers and drop downs.
Coordinates are approximate district centres for map display only."""

GEO = {
    "Zambia": {
        "Lusaka": {"Lusaka": (-15.42, 28.28), "Chongwe": (-15.33, 28.68), "Kafue": (-15.77, 28.18), "Chilanga": (-15.55, 28.27), "Luangwa": (-15.62, 30.43), "Rufunsa": (-15.07, 29.60)},
        "Copperbelt": {"Ndola": (-12.97, 28.64), "Kitwe": (-12.82, 28.21), "Mufulira": (-12.55, 28.24), "Chingola": (-12.53, 27.85), "Luanshya": (-13.14, 28.40), "Kalulushi": (-12.84, 28.09), "Chililabombwe": (-12.37, 27.82), "Mpongwe": (-13.51, 28.15), "Masaiti": (-13.25, 28.30), "Lufwanyama": (-12.95, 27.40)},
        "Southern": {"Livingstone": (-17.85, 25.86), "Choma": (-16.81, 26.99), "Mazabuka": (-15.86, 27.75), "Monze": (-16.28, 27.48), "Kalomo": (-17.03, 26.48), "Sinazongwe": (-17.26, 27.46), "Siavonga": (-16.54, 28.71), "Gwembe": (-16.50, 27.62), "Namwala": (-15.75, 26.43)},
        "Eastern": {"Chipata": (-13.64, 32.65), "Petauke": (-14.25, 31.33), "Katete": (-14.07, 32.05), "Lundazi": (-12.29, 33.17), "Nyimba": (-14.55, 30.82), "Chadiza": (-14.07, 32.45), "Mambwe": (-13.27, 31.78)},
        "Northern": {"Kasama": (-10.21, 31.18), "Mbala": (-8.84, 31.37), "Mpulungu": (-8.77, 31.11), "Luwingu": (-10.26, 29.92), "Mporokoso": (-9.37, 30.12), "Mungwi": (-10.38, 31.37)},
        "Central": {"Kabwe": (-14.45, 28.45), "Kapiri Mposhi": (-13.97, 28.68), "Mkushi": (-13.62, 29.39), "Serenje": (-13.23, 30.23), "Mumbwa": (-14.99, 27.06), "Chibombo": (-14.65, 28.07), "Itezhi-Tezhi": (-15.76, 26.00)},
        "Luapula": {"Mansa": (-11.20, 28.89), "Samfya": (-11.36, 29.55), "Kawambwa": (-9.79, 29.08), "Nchelenge": (-9.35, 28.73), "Mwense": (-10.38, 28.70)},
        "Western": {"Mongu": (-15.25, 23.13), "Kaoma": (-14.80, 24.80), "Senanga": (-16.11, 23.27), "Sesheke": (-17.47, 24.30), "Kalabo": (-14.99, 22.68), "Lukulu": (-14.38, 23.24)},
        "North-Western": {"Solwezi": (-12.18, 26.40), "Kabompo": (-13.60, 24.20), "Zambezi": (-13.54, 23.10), "Mwinilunga": (-11.74, 24.43), "Kasempa": (-13.46, 25.84), "Mufumbwe": (-13.00, 24.80)},
        "Muchinga": {"Chinsali": (-10.55, 32.07), "Mpika": (-11.83, 31.45), "Isoka": (-10.16, 32.63), "Nakonde": (-9.33, 32.76), "Mafinga": (-10.35, 33.20)},
    },
    "Uganda": {
        "Central": {"Kampala": (0.35, 32.58), "Wakiso": (0.40, 32.46), "Masaka": (-0.34, 31.73)},
        "Eastern": {"Jinja": (0.42, 33.20), "Mbale": (1.08, 34.18)},
        "Western": {"Mbarara": (-0.61, 30.65)},
        "Northern": {"Gulu": (2.77, 32.30)},
    },
    "South Africa": {
        "KwaZulu-Natal": {"uMkhanyakude": (-27.90, 32.20), "eThekwini": (-29.86, 31.02), "Msunduzi": (-29.60, 30.38)},
        "Gauteng": {"Johannesburg": (-26.20, 28.04)},
        "Western Cape": {"Cape Town": (-33.92, 18.42)},
    },
}

AREA_TYPES = ["urban", "peri-urban", "suburban", "rural"]
ACTIVE_COUNTRIES = ["Zambia"]  # country drop down; Uganda and South Africa entries kept for later use
# Example area names (compounds, townships, suburbs) offered as suggestions; any name can be typed.
AREAS = {
    "Lusaka": ["Kalingalinga", "Matero", "Chilenje", "Kabwata", "Woodlands", "Chelstone", "Kanyama", "Chawama", "Garden", "Mandevu", "Ng'ombe", "Emmasdale"],
    "Ndola": ["Chifubu", "Itawa", "Kansenshi", "Masala", "Twapia", "Northrise"],
    "Kitwe": ["Chimwemwe", "Nkana East", "Riverside", "Wusakile", "Ndeke", "Kwacha"],
    "Livingstone": ["Dambwa", "Maramba", "Libuyu", "Ngwenya"],
    "Kabwe": ["Bwacha", "Makululu", "Highridge", "Kasanda"],
}
DEVELOPMENT_LEVELS = ["low", "medium", "high"]
LIVELIHOODS = ["subsistence farming", "informal trade", "formal employment", "casual labour",
               "student", "unemployed", "other"]

def flat_districts():
    out = []
    for c, provs in GEO.items():
        for p, ds in provs.items():
            for d, (la, lo) in ds.items():
                out.append({"country": c, "province": p, "district": d, "lat": la, "lon": lo})
    return out

def lookup(country, province, district):
    try:
        return GEO[country][province][district]
    except KeyError:
        return None
