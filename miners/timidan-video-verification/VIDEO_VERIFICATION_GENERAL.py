"""Match a specific NASA archive rendition to a publisher-declared animation."""
import re
from urllib.parse import urlsplit,unquote,quote
from archive_records import path_at,public_record

EXAMPLE = {"video_url":"https://images-assets.nasa.gov/video/GSFC_20130531_GPM_m11288_Raindrop_Only/GSFC_20130531_GPM_m11288_Raindrop_Only~orig.mp4"}


def solve(*,video_url):
    cdn = "images-assets.nasa.gov"
    path = path_at(video_url,cdn)
    match = re.fullmatch(r"/video/([A-Za-z0-9][A-Za-z0-9_. -]{1,170})/\1~(?:orig|large|medium|small|mobile|preview)\.mp4",path)
    if not match:
        raise ValueError("Use an original or listed MP4 rendition in NASA's video archive.")
    key = match[1]
    host = "images-api.nasa.gov"
    docs = public_record(host,"/search",nasa_id=key).get("collection",{}).get("items",[])
    items = [r for file in docs for r in file.get("data",[]) if r.get("nasa_id")==key and r.get("media_type")=="video"]
    if len(items)!=1:
        raise ValueError("Missing or ambiguous video identifier.")
    title = items[0].get("title","")
    description = items[0].get("description","").strip()
    if (not re.search(r"\banimations?\b",title.replace("_"," "),re.I) or
        not re.match(r"(?:(?:this|an) )?(?:conceptual |computer-generated )?animations?\b",description,re.I)
        or re.search(r"\b(?:live action|live footage|actual footage|interview|documentary|discusses)\b",description,re.I)):
        raise ValueError("The catalog does not explicitly identify an animation in both title and description.")
    manifest = "/asset/"+quote(key,safe="")
    assets = public_record(host,manifest).get("collection",{}).get("items",[])
    urls = [urlsplit(x.get("href","")) for x in assets]
    if not any(u.scheme in ("https","http") and u.netloc==cdn and unquote(u.path)==path for u in urls):
        raise ValueError("NASA's manifest does not list this exact file.")
    return dict(verdict="Synthetic",evidence=["https://images.nasa.gov/details/"+quote(key,safe=""),"https://"+host+manifest],
                summary="NASA lists this file as an animation in the title and description. Synthetic here means animated, with no inference about AI.")
