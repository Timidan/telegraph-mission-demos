"""Published US rates and selected UK and Canadian benchmarks, in percent."""
from datetime import datetime, timezone
from html import unescape
import re
import json
from public_data import fetch
from rates_sources import read

EXAMPLE={'rate':'US 30-year fixed mortgage rate'}


def _text(blob):
    return ' '.join(unescape(re.sub('<[^>]*>',' ',blob)).split())


def _mortgage(years):
    text=_text(read('mortgage'))
    m=re.search(r'U\.S\. weekly mortgage rate averages as of (\d+/\d+/\d{4}) '
                r'30-year Fixed-Rate Mortgage ([\d.]+)% 15-year Fixed-Rate Mortgage ([\d.]+)%',text,re.I)
    if not m:
        raise OSError('Freddie Mac PMMS summary missing')
    return datetime.strptime(m[1],'%m/%d/%Y').date(),float(m[2 if years=='30' else 3])


def _prime():
    html=read('prime')
    summary=_text(html)
    dates=re.search(r'Yields in percent per annum Instruments (.*?) Federal funds',summary,re.I)
    if not dates:
        raise OSError('Missing H.15 date header')
    days=[datetime.strptime(day,'%Y %b %d').date() for day in re.findall(r'\d{4} [A-Za-z]{3} \d{1,2}',dates[1])]
    rows=[r for r in re.findall(r'<tr\b[^>]*>(.*?)</tr>',html,re.I|re.S) if _text(r).startswith('Bank prime loan ')]
    if not days or days!=sorted(days) or len(rows)!=1:
        raise OSError('Expected one bank prime loan series in H.15')
    rates=[_text(c) for c in re.findall(r'<td\b[^>]*>(.*?)</td>',rows[0],re.I|re.S)]
    if len(days)!=len(rates):
        raise OSError('Dates and observations in H.15 do not align')
    for day,value in reversed(list(zip(days,rates))):
        if re.fullmatch(r'\d+(?:\.\d+)?',value):
            return day,float(value)
        if value.lower() not in ('n.a.','','n/a'):
            raise OSError('Unexpected value in the H.15 observation table')
    raise ValueError('No current prime rate is available.')


_SONIA_NOTICE = 'SONIA and/or SONIA Compounded Index data licensed under the Open Government Licence v3.0 and copyright the Governor and Company of the Bank of England. The trade marks “Bank of England” and “SONIA” are registered trade marks of the Bank of England.'


def _benchmark(name):
    """Choose one unambiguous published series. Unknown modifiers change the product."""
    name=re.sub(r"\b(?:uk|england|canada|boe|boc)['’]s\b",lambda m:m[0][:-2],name)
    period=re.findall(r'\b([a-z]+) (20[0-9]{2})\b',name)
    if period:
        if len(period)!=1 or not re.search(r'\b(?:latest|current(?:ly)?|most recent(?:ly)?|now|to date|last (?:announced|reported|published))\b',name):
            return None
        month=" ".join(period[0])
        name=name.replace(month,'')
    else:
        month=None
    name=re.sub(r"\b(?:bank of england|boe|united kingdom)\b","uk",name)
    name=re.sub(r"\b(?:bank of canada|boc|canadian central bank)\b","canada",name)
    name=re.sub(r"\b(?:ten|10)\s*(?:years?|yrs?|y)\b","10y",name)
    name=re.sub(r"\b(?:tell me|look up|find out|as at|last reported|last announced|last published|per cent)\b"," ",name)
    if re.search(r"\b(?:term|tomorrow|future|forecast|forward|historical|previous|last (?:week|month|year)|not|except|minus|plus|compounded|projected)\b",name):
        return None
    tokens=set(re.findall(r"\w+|[^\w\s,;.:()?'’–—]",name))
    # Only presentation, publication and timing terms can be discarded. Product,
    # tenor and country qualifiers must agree with one series below.
    noise=set(("a an the what which s is was please can i get give tell show me you could would like to "
               "current now as of latest published available most recent so far quote set by in on has "
               "pull for from date observation value percent series rate % display retrieve find up "
               "according data figure currently effect with right today recently announced announcement "
               "source reported daily reading at moment last business day benchmark number code "
               "request need want provide return list give print database statistical look using").split())
    words=tokens-noise
    if words<={"uk","official","base","bank","iudbedr","interest","mpc","policy"} and (
        "iudbedr" in words or ("rate" in tokens and words & {"base","bank"} and words & {"uk","official"})):
        return 'IUDBEDR',month
    if words<={"uk","sonia","overnight","sterling","index","average","fixing","iudsoia"} and (
        words & {"sonia","iudsoia"} or {"sterling","overnight","index","average"} <= words):
        return 'IUDSOIA',month
    if words<={"uk","british","10y","nominal","par","government","gilt","gilts","yield","maturity","iudmnpy","curve","securities","security","bond","bonds"} and (
        'iudmnpy' in words or ({"10y","par","yield"}<=words and words & {"uk","british","gilt","gilts"})):
        return 'IUDMNPY',month
    if words<={"canada","canadian","overnight","policy","interest","target","v39079"} and (
        "v39079" in words or (words & {"canada","canadian"} and (('policy' in words and 'rate' in tokens) or {'overnight','target'}<=words))):
        return 'V39079',month
    return None


def _published(key,month):
    import csv
    from datetime import timedelta
    today = datetime.now(timezone.utc).date()
    if month and today.strftime('%B %Y').lower()!=month:
        raise ValueError('Only current observations are served.')
    if key=='V39079':
        data=json.loads(fetch('www.bankofcanada.ca','/valet/observations/V39079/json',recent=8))
        if not data.get('seriesDetail',{}).get(key,{}).get('label','').startswith('Target for the overnight rate'):
            raise OSError('Unexpected Canadian policy series.')
        pairs=[(datetime.fromisoformat(r['d']).date(),r[key]['v']) for r in data['observations'] if key in r]
        note='Bank of Canada, unchanged policy rate. Available free from https://www.bankofcanada.ca/valet/observations/V39079/json?recent=8'
    else:
        path='/boeapps/database/_iadb-fromshowcolumns.asp?csv.x=yes&Datefrom='+(today-timedelta(days=14)).strftime('%d/%b/%Y')
        path+='&Dateto='+today.strftime('%d/%b/%Y')+'&SeriesCodes='+key+'&CSVF=TN&UsingCodes=Y&VPD=Y&VFD=N'
        rows=csv.reader(fetch('www.bankofengland.co.uk',path).decode('utf-8-sig').splitlines(),strict=True)
        if next(rows,[])!=['DATE',key]:
            raise OSError('Unexpected Bank of England series.')
        pairs=[(datetime.strptime(d,'%d %b %Y').date(),v) for d,v in rows if v]
        note='Bank of England statistical database. '+(_SONIA_NOTICE if key=='IUDSOIA' else 'Contains public sector information licensed under the Open Government Licence v3.0.')
    if not pairs or len(dict(pairs))!=len(pairs):
        raise OSError('Missing or conflicting observations.')
    day,text=max(pairs)
    if not 0<=(today-day).days<=7 or (month and day.strftime('%B %Y').lower()!=month):
        raise ValueError('No fresh observation for the requested period.')
    if not re.fullmatch(r'\d+(?:\.\d+)?',text) or not 0<=float(text)<=100:
        raise OSError('Invalid published percentage.')
    return dict(rate_pct=float(text),series=key,as_of=day.isoformat(),source=note)


def solve(rate):
    if not isinstance(rate,str):raise ValueError("Supply a published rate name.")
    name=' '.join(rate.lower().strip().replace('u.s.','us').replace('-',' ').split())
    if query:=_benchmark(name):
        return _published(*query)
    name=re.sub(r'^(?:current |latest )?(?:us |united states )?', '',name)
    m=re.fullmatch(r'(?:freddie mac )?(15|30) ?(?:yr|year) fixed(?: rate)? mortgage(?: average| rate)?',name)
    benchmarks = {
        'obfr':'OBFR', 'overnight bank funding rate':'OBFR',
        'effr':'EFFR', 'effective federal funds rate':'EFFR',
        'federal funds effective rate':'EFFR', 'effective fed funds rate':'EFFR',
        'sofr':'SOFR', 'secured overnight financing rate':'SOFR',
        'secured overnight financing rate (sofr)':'SOFR',
        'effective federal funds rate (effr)':'EFFR',
    }
    # Only backward-looking published averages, never a forward term rate.
    average=re.fullmatch(r'(30|90|180) day (?:compounded )?sofr average',name)
    if name in benchmarks or average:
        symbol='SOFRAI' if average else benchmarks[name]
        field='average'+average[1]+'day' if average else 'percentRate'
        category='secured/' if symbol in ('SOFR','SOFRAI') else 'unsecured/'
        path=category+symbol.lower()
        rows=json.loads(fetch('markets.newyorkfed.org','/api/rates/'+path+'/last/1.json')).get('refRates')
        if not rows or len(rows)!=1 or rows[0].get('type')!=symbol or type(rows[0].get(field)) not in (float,int):
            raise ValueError('Missing or mismatched New York Fed reference rate.')
        day=datetime.strptime(rows[0]['effectiveDate'],'%Y-%m-%d').date()
        value=rows[0][field]
        max_age=7
    elif m or name in ('mortgage30us','mortgage15us'):
        day,value=_mortgage(m[1] if m else name[8:10])
        max_age=10
    elif name in ('dprime','prime','prime rate','bank prime loan','bank prime loan rate','prime lending rate'):
        day,value=_prime()
        max_age=7
    else:
        raise ValueError('Use a US mortgage average, prime, EFFR, OBFR, overnight SOFR or 30/90/180-day SOFR average.')
    if not 0<=(datetime.now(timezone.utc).date()-day).days<=max_age or not 0<=value<=100:
        raise ValueError('Observation too old or outside range.')
    return {'rate_pct':value}
