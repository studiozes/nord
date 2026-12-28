import json, pathlib, datetime as dt, urllib.request, sys
from zoneinfo import ZoneInfo
ROOT=pathlib.Path(__file__).resolve().parents[1]
PLAN=ROOT/'assets/plan-v7.js'
URL='https://api.polarsteps.com/trips/30116417?s=e6642c35-5f46-44f5-a69d-7ce40c2046b3'
def convert(data):
    if data.get('id')!=30116417 or not data.get('planned_steps_visible'): raise ValueError('Unexpected trip or hidden plan')
    steps=sorted(data['planned_steps'],key=lambda x:x['order'])
    if len(steps)<2 or len({s['order'] for s in steps})!=len(steps): raise ValueError('Invalid steps')
    def day(s): return dt.datetime.fromisoformat(s['start_time']).astimezone(ZoneInfo(s.get('timezone_id') or data['timezone_id'])).date()
    def name(s): return {'Gothenburg':'Göteborg','North Cape':'Noordkaap'}.get(s['name'],s['name'])
    def country(s): return s['location']['country_code'].lower()
    groups={}
    for s in steps:
        loc=s['location']
        if not isinstance(loc['lat'],(int,float)) or not isinstance(loc['lon'],(int,float)) or not -90<=loc['lat']<=90 or not -180<=loc['lon']<=180 or not s['name'].strip() or not isinstance(s['night_count'],int) or not 0<=s['night_count']<=30: raise ValueError('Invalid step')
        for offset in range(max(1,s['night_count'])):
            groups.setdefault(day(s)+dt.timedelta(days=offset),[]).append(s)
    dates=sorted(groups)
    if len(dates)<2: raise ValueError('Too few travel dates')
    # Keep every travel day accessible without inventing a destination.
    # A missing date uses the last known point as an explicitly labelled reference.
    first,last=dates[0],dates[-1]
    if (last-first).days>120: raise ValueError('Unexpected trip duration')
    dates=[first+dt.timedelta(days=i) for i in range((last-first).days+1)]
    sail={(s['start_object_uuid'],s['end_object_uuid']) for s in data.get('route_segments',[]) if s.get('transport_mode') in ('sail','ferry')}
    result=[]; prev=None; previous_unplanned=False
    for date in dates:
        items=groups.get(date)
        if not items:
            result.append(dict(date=date.isoformat(),fromCountry=country(prev),place=name(prev),country=country(prev),lat=prev['location']['lat'],lon=prev['location']['lon'],steps=[],roadEstimateKm=None,unplanned=True,**{'from':name(prev)}))
            previous_unplanned=True
            continue
        end=items[-1]; start=prev or items[0]
        if prev and (prev['uuid'],items[0]['uuid']) in sail: start=items[0]
        names=list(dict.fromkeys([name(start)]+[name(s) for s in items]))
        row=dict(date=date.isoformat(),fromCountry=country(start),place=name(end),country=country(end),lat=end['location']['lat'],lon=end['location']['lon'],steps=names,roadEstimateKm=None)
        row['from']=name(start)
        row['fromLat']=start['location']['lat']; row['fromLon']=start['location']['lon']
        if previous_unplanned: row['fromUncertain']=True
        nxt=next((s for s in steps if s['order']>end['order']),None)
        if nxt and date==day(end)+dt.timedelta(days=max(1,end['night_count'])-1) and (end['uuid'],nxt['uuid']) in sail and {name(end),name(nxt)}=={'Kiel','Göteborg'}:
            row['ferry']='stena'; row['steps'].append('Nachtboot '+name(end)+' – '+name(nxt))
        if 'Bodø' in names and ('Å' in names or 'Reine' in names): row['ferry']='bodo-moskenes'
        result.append(row); prev=end; previous_unplanned=False
    return result
def main():
    if len(sys.argv)>1:
        data=json.loads(pathlib.Path(sys.argv[1]).read_text())
        meta={'source':'import','syncedAt':None,'modifiedAt':data.get('future_timeline_last_modified')}
    else:
        req=urllib.request.Request(URL,headers={'Polarsteps-Api-Version':'69','Accept':'application/json','User-Agent':'Nord trip planner'})
        with urllib.request.urlopen(req,timeout=30) as resp: data=json.load(resp)
        meta={'source':'api','syncedAt':dt.datetime.now(dt.timezone.utc).isoformat(),'modifiedAt':data.get('future_timeline_last_modified')}
    rows=convert(data)
    content='// Generated from Polarsteps. Do not edit manually.\nwindow.NORD_PLAN = '+json.dumps(rows,ensure_ascii=False,indent=2)+';\nwindow.NORD_RETURN = "";\nwindow.NORD_SYNC = '+json.dumps(meta)+';\n'
    tmp=PLAN.with_suffix('.tmp'); tmp.write_text(content,encoding='utf-8'); tmp.replace(PLAN)
    missing=[r['date'] for r in rows if r.get('unplanned')]
    print(f'Validated {len(rows)} travel days; {len(missing)} without a planned destination.')
    if missing: print('Unplanned dates: '+', '.join(missing))
if __name__=='__main__': main()
