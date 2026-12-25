"""Daily photo-only additions to Astra. No API keys, no third party packages."""
import datetime as dt
import html
import json
import re
import time
import urllib.parse as url
import urllib.request as http
import xml.etree.ElementTree as xml
from pathlib import Path

ROOT = Path('index.html')
HK = dt.timezone(dt.timedelta(hours=8))
UA = 'AstraSkyGuide/1.0 (https://github.com/kingsleywang18-ops/astra-sky-guide)'
errors = []
feeds = {}


def read(uri, image=False):
    req = http.Request(uri, headers={'User-Agent': UA})
    with http.urlopen(req, timeout=18) as res:
        if res.url.split('/')[2] != uri.split('/')[2]:
            raise ValueError('redirect')
        if image:
            return res.read(3) == b'\xff\xd8\xff'
        return res.read(4_000_000)


def plain(value):
    return ' '.join(html.unescape(re.sub('<[^>]*>', ' ', value)).split())


def commons(query):
    params = dict(action='query', format='json', formatversion=2, prop='imageinfo',
                  iiprop='url|extmetadata|mime|size', iiurlwidth=1280,
                  iiextmetadatafilter='LicenseShortName|DateTimeOriginal|ImageDescription|Artist|Categories')
    if query.startswith('Category:'):
        params.update(generator='categorymembers', gcmtitle=query, gcmtype='file', gcmlimit=40)
    else:
        params.update(generator='search', gsrsearch=query, gsrnamespace=6, gsrlimit=12)
    uri='https://commons.wikimedia.org/w/api.php?'+url.urlencode(params)
    result=json.loads(read(uri))
    if result.get('error',{}).get('code')=='cirrussearch-too-busy-error':
        time.sleep(4)
        result=json.loads(read(uri))
    if 'error' in result:
        raise ValueError(result['error']['code'])
    for page in result.get('query', {}).get('pages', []):
        info = page.get('imageinfo', [{}])[0]
        if info.get('mime') != 'image/jpeg' or info.get('width', 0) < 600:
            continue
        meta = {k: plain(v['value']) for k,v in info.get('extmetadata',{}).items()}
        if re.search('disputed|deletion|unreviewed|failed|missing permission|copyvio|AI.generated',meta.get('Categories',''),re.I):
            continue
        lic = meta.get('LicenseShortName','').lower().replace('cc ','').replace(' ','/')
        title = page['title'][5:]
        yield (meta.get('DateTimeOriginal','')[:10], title, meta.get('ImageDescription',''),
               meta.get('Artist',''), 'zero/1.0' if lic=='cc0' else lic,
               'https://commons.wikimedia.org/wiki/'+url.quote(page['title'].replace(' ','_'),safe=':'),
               info.get('url') if info.get('size',0)<6_000_000 else info.get('thumburl'))


def flickr(tag):
    rss = xml.fromstring(read('https://www.flickr.com/services/feeds/photos_public.gne?tags='+tag+'&format=rss_200'))
    for item in rss.findall('./channel/item'):
        license_url = item.findtext('{*}license','')
        match = re.fullmatch(r'https?://creativecommons.org/(?:licenses|publicdomain)/((?:by|by-sa|zero)/\d\.\d)/(?:deed\.[\w-]+)?', license_url)
        media = item.find('{*}content')
        if not match or media is None:
            continue
        yield (item.findtext('{*}date.Taken','')[:10],item.findtext('title',''),
               plain(item.findtext('{http://search.yahoo.com/mrss/}description','')),
               item.findtext('{*}credit',''),match[1],item.findtext('link',''),media.get('url'))


def records(source, key):
    if (source,key) not in feeds:
        try:
            time.sleep(1)
            feeds[source,key] = list(source(key))
        except Exception as exc:
            errors.append((source.__name__,key,str(exc)[:90]))
            feeds[source,key] = []
    return feeds[source,key]


def parse(text):
    def table(prefix):
        return json.JSONDecoder().raw_decode(text.split(prefix,1)[1])[0]
    recent=table('const data=')
    historical=[]
    for d,i,clock,_ in table('const eclipseCatalog = '):
        if i not in (28,31):
            continue
        utc=(dt.datetime.fromisoformat(d+'T'+clock).replace(tzinfo=HK).astimezone(dt.timezone.utc).date().isoformat())
        historical.append(dict(date=d,title='月全食' if i==28 else '日全食',capture=utc))
    for block in ('cometDates','storms'):
        for line in text.split('const '+block+'=[',1)[1].split('\n]',1)[0].splitlines():
            fields=re.findall("'([^']+)'",line)
            if not fields:
                continue
            if block=='cometDates':
                historical.append(dict(date=fields[0],title=fields[1],code=fields[2].split(' NEOWISE')[0]))
            elif '流星暴' in fields[2]:
                historical.append(dict(date=fields[0],title=fields[1]+'流星雨',storm=True))
    return recent,historical


planets={'木星':'jupiter','土星':'saturn','火星':'mars','金星':'venus','水星':'mercury'}
showers={'天龙座':'draconid','象限仪座':'quadrantid','天琴座':'lyrid','宝瓶座η':'eta aquari',
         '英仙座':'perseid','猎户座':'orionid','狮子座':'leonid','双子座':'geminid','小熊座':'ursid'}


def subject(e):
    t=e['title']
    if t in ('日全食','月全食','半影月食'):
        mode={'日全食':'total solar','月全食':'total lunar','半影月食':'penumbral lunar'}[t]
        return mode+' eclipse',[mode+' eclipse' if t=='半影月食' else mode+' eclipse|totality'],True
    if 'code' in e:
        return e['code'],[re.escape(e['code']).replace(r'\ ',r'\s*')],False
    if t.endswith('流星雨') and t[:-3] in showers:
        name=showers[t[:-3]]
        return name+'s',[name,'meteor storm' if e.get('storm') else 'meteor'],False
    if t in ('满月','上弦月','下弦月','蓝月亮','年度最大满月'):
        name={'上弦月':'first quarter','下弦月':'last quarter','蓝月亮':'blue moon','年度最大满月':'supermoon'}.get(t,'full moon')
        return name,[name.replace(' ',r'\s*'),'moon'],False
    if t[:2] in planets:
        name=planets[t[:2]]
        suffix={'冲日':'opposition','伴月':'moon','东大距':'greatest eastern elongation','西大距':'greatest western elongation','近轩辕十四':'regulus'}.get(t[2:])
        if suffix:
            return name+' '+suffix,[name,suffix]+(['conjunction|close approach|occultation'] if e['kind']=='pair' else []),False
    return None

def find(e, used):
    match=subject(e)
    if not match:
        return
    name,required,eclipse=match
    date=e.get('capture',e['date'])
    day=dt.date.fromisoformat(date)
    query='"'+name+'" "'+date+'" filetype:bitmap'
    if eclipse:
        body='Solar' if e['title']=='日全食' else 'Lunar'
        query=f'Category:{body} eclipse of {day:%Y %B} {day.day}'
        required += [body.lower()+' eclipse']
        if e['title'] in ('月全食','日全食'):
            required += [r'\btotality\b|at (?:its |the )?(?:peak|maximum)\b|during the total phase']
    sources=[(commons,query)]
    if 'capture' not in e and not e.get('storm') and 'code' not in e:
        tag=name.replace(' ','')
        if e['kind']=='pair':tag='conjunction'
        if e['title'].endswith('冲日'):tag=planets[e['title'][:2]]
        if e['kind']=='eclipse':tag='lunareclipse'
        sources.append((flickr,tag))
    for source,q in sources:
        for taken,title,desc,author,lic,link,img in records(source,q):
            if taken not in (date,e["date"]) or not author or not title or not img or link in used:
                continue
            img=img.split('?',1)[0]
            if not re.fullmatch(r'zero/1\.0|by(?:-sa)?/(?:[234]\.0|2\.5)',lic):
                continue
            if not re.fullmatch(r'https://(?:upload\.wikimedia\.org/wikipedia/commons/|live\.staticflickr\.com/)[\w%./~()-]+\.jpg',img,re.I):
                continue
            if not re.fullmatch(r'https://(?:commons\.wikimedia\.org/wiki/File:|www\.flickr\.com/photos/)[\w%@./~()-]+',link):
                continue
            text=(title+' '+desc).lower().replace('_',' ')
            if re.search(r'\b(?:ai|illustration|map|graphic|collage|montage|sequence|partial|before|after|simulation|render|artwork|diagram|animation|poster|composite|visitors|observing event|crowd|timetable|invitation|artificial|prediction|drawing|painting|model|generated|timelapse|chart|fake|eclipse path|artist|mosaic|stacked|phases|archive|mockup|recreation|reenactment|missed|attempt|not|no)\b|合成|示意|模拟|拼接|偏食',text):
                continue
            if not eclipse and re.search('eclipse|月食|日食',text):
                continue
            if not all(re.search(p,text) for p in required):
                continue
            if not re.search(r'photo(?:graph|graphed|graphy)?\b|taken\b|captured\b|shot\b|exposure\b|canon\b|nikon\b|sony\b|telescope\b|camera\b|撮影|拍摄|拍攝',text):
                continue
            if any(y!=date[:4] for y in re.findall(r'\b((?:19|20)\d\d)[-/]\d\d[-/]\d\d\b',text)):
                continue
            try:
                if not read(img,True):
                    continue
            except Exception as exc:
                errors.append(('jpeg',date,str(exc)[:60]))
                continue
            return dict(tight=1,author=html.escape(author),desc=taken+' · '+html.escape(title),url=link,license=lic,remote=img)


MARKER='const eventPhotos='
HOOK='data.forEach((e,i)=>e.id=i)'
ARCHIVE=' if(e.archived)return archiveCard(e)'
CARD=""" if(e.archived){
   archiveCard(e)
   if(e.photo&&credits[e.photo]){
     const panel=$('#dlg .card')
     panel.classList.add('past')
     panel.insertAdjacentHTML('afterbegin','<div class="art realphoto tight"><button id="enlarge" aria-label="放大观测照片">'+verifiedPicture(e)+'</button></div>'+sourceText(e))
     $('#enlarge').onclick=()=>enlarge(e)
   }
   return
 }"""
BIND="""for(const e of data){
 const key=e.date+e.title, p=eventPhotos[key]
 if(p&&!e.photo){
   credits[key]=p
   pic[key]=p.remote
   e.photo=key
 }
}
"""


def render(text, photos):
    payload=MARKER+json.dumps(photos,ensure_ascii=False,separators=(',',':'),sort_keys=True).replace('<',r'\u003c')
    if MARKER in text:
        return text.replace(next(line for line in text.splitlines() if line.startswith(MARKER)),payload,1)
    assert text.count(HOOK)==text.count(ARCHIVE)==1
    return text.replace(HOOK,payload+'\n'+BIND+HOOK).replace(ARCHIVE,CARD)


def main():
    raw=ROOT.read_bytes()
    text=raw.decode()
    recent,history=parse(text)
    photos=json.JSONDecoder().raw_decode(text.split(MARKER,1)[1])[0] if MARKER in text else {}
    before=len(photos)
    used={p['url'] for p in photos.values()}
    now=dt.datetime.now(HK)
    def missing(e):
        return not e.get('photo') and e['date']+e['title'] not in photos
    def elapsed(e):
        times=re.findall(r'\d\d:\d\d',e['time'])
        if not times:
            return False
        end=dt.datetime.fromisoformat(e['date']+'T'+times[min(1,len(times)-1)]).replace(tzinfo=HK)
        return end+dt.timedelta(days=int('次日' in e['time']))<now
    due=[e for e in recent if missing(e) and elapsed(e)]
    due.reverse()
    today=now.date()
    fresh=[e for e in due if (today-dt.date.fromisoformat(e['date'])).days<=14]
    queue=[e for e in due if e not in fresh]+sorted(filter(missing,history),key=lambda e:e['date'],reverse=True)
    start=(today.toordinal()*5)%max(len(queue),1)
    batch=fresh+(queue[start:]+queue[:start])[:5]
    if not before:
        batch.extend(e for e in history if e['date'].startswith('2025-') and e not in batch)
    for e in batch:
        result=find(e,used)
        if result:
            photos[e['date']+e['title']]=result
            used.add(result['url'])
            print('Added',e['date'],e['title'],result['url'])
    print('Checked',len(batch),'added',len(photos)-before,'source errors',len(errors))
    for error in errors:
        print('Source unavailable:',*error)
    if len(photos)>before:
        ROOT.write_bytes(render(text,photos).encode())
    if feeds and len(errors)>=len(feeds) and not any(feeds.values()):
        raise RuntimeError('No successful photo source with results')


if __name__=='__main__':
    main()
