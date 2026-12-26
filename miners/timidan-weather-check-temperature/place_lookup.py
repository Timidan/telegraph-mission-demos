"""Resolve explicit coordinates or an exact city name and optional region or country."""
import json
import re
from public_data import fetch

def locate(place):
    fields = [part.strip().casefold() for part in place.split(",")]
    if len(fields)==2 and all(re.fullmatch(r"[-+]?\d{1,3}(?:\.\d{1,9})?", f) for f in fields):
        lat, lon = map(float, fields)
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return lat, lon
        raise ValueError("Coordinates out of bounds")
    if not 1 <= len(fields) <= 3 or not all(1 <= len(f) <= 80 for f in fields):
        raise ValueError("Expected city, optional region and country, or latitude,longitude")
    names = {"uk":"gb","usa":"us","u.s.":"us","u.k.":"gb"}
    region = {names.get(part, part) for part in fields[1:]}
    data = json.loads(fetch("geocoding-api.open-meteo.com","/v1/search",name=fields[0],count=50,language="en"))
    matches = [row for row in data.get("results",[])
               if row["name"].casefold()==fields[0] and row.get("feature_code","").startswith("PPL")
               and region <= {row.get(k,"").casefold() for k in ("country","country_code","admin1","admin2")}]
    matches.sort(key=lambda x:x.get("population",0),reverse=True)
    if not matches or len(matches)>1 and matches[0].get("population",0) <= 5*matches[1].get("population",0):
        raise ValueError("Ambiguous or missing city. Supply coordinates.")
    return matches[0]["latitude"], matches[0]["longitude"]
