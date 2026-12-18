"""Fetch public source responses; failures are recorded, never replaced by synthetic data."""
import json, hashlib, datetime, pathlib, requests
out=pathlib.Path(__file__).parent/'raw'; out.mkdir(exist_ok=True)
query='[out:json][timeout:60][bbox:29.8534,77.8845,29.8731,77.9112];(nwr["building"];way["highway"];nwr["waterway"];nwr["man_made"~"^(drain|manhole|pipeline)$"];nwr["landuse"];nwr["landcover"];nwr["natural"~"^(water|wood|scrub|grassland)$"];nwr["leisure"~"^(park|garden|pitch)$"];nwr["amenity"];node["entrance"];);out body geom;'
sources={'R03':('https://archive-api.open-meteo.com/v1/archive',dict(latitude=29.863266,longitude=77.897820,start_date='2026-07-08',end_date='2026-07-11',hourly='precipitation',models='era5',timezone='GMT')),'M02':('https://overpass-api.de/api/interpreter',{'data':query})}
manifest={}
for key,(url,params) in sources.items():
    entry={'url':url,'params':params,'attempt_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    try:
        r=requests.get(url,params=params,timeout=120);r.raise_for_status(); data=r.json()
        if key=='R03': assert len(data['hourly']['time'])==len(data['hourly']['precipitation'])>0
        else: assert 'elements' in data and not data.get('remark')
        (out/f'{key}.json').write_bytes(r.content);entry.update(status='downloaded_unreviewed',sha256=hashlib.sha256(r.content).hexdigest())
    except Exception as e: entry.update(status='failed',error=str(e))
    manifest[key]=entry
    (out/'acquisition_manifest.json').write_text(json.dumps(manifest,indent=2))
