"""Adnan's network loft. Python 3.11+, standard library only."""
import os, json, random, sys, re
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.request import Request,urlopen
from collections import Counter

USER='adnandeva'
ZONE=timezone(timedelta(hours=5,minutes=30))
NOW=datetime.now(ZONE)
BIO='Final-year CS student exploring networking, Linux, security and cloud.'
QUERY="""query($login:String!,$after:String){
 user(login:$login){
 id followers{totalCount} following{totalCount}
 contributionsCollection{totalCommitContributions totalPullRequestContributions
 contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
 repositories(first:50,after:$after,privacy:PUBLIC,ownerAffiliations:[OWNER],isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){
 pageInfo{hasNextPage endCursor}
 nodes{name description stargazerCount isArchived primaryLanguage{name}
 languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
 }}"""
def api(q,**variables):
    req=Request('https://api.github.com/graphql',json.dumps(dict(query=q,variables=variables)).encode(),
                {'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json'})
    with urlopen(req,timeout=35) as response: result=json.load(response)
    if result.get('errors'): raise RuntimeError(result['errors'][0]['message'])
    return result['data']
def fetch():
    after=None
    repos=[]
    while True:
        user=api(QUERY,login=USER,after=after)['user']
        info=user['repositories']
        repos.extend(info['nodes'])
        if not info['pageInfo']['hasNextPage']: break
        after=info['pageInfo']['endCursor']
    c=user['contributionsCollection']
    cal=c['contributionCalendar']
    days=[d for w in cal['weeks'] for d in w['contributionDays']]
    streak=best=0
    for d in days:
        streak=streak+1 if d['contributionCount'] else 0
        best=max(best,streak)
    langs=Counter()
    colors={}
    for r in repos:
        for e in r['languages']['edges']:
            name=e['node']['name']
            colors[name]=e['node']['color'] or '#ef9772'
            langs[name]+=e['size']
    active=[r for r in repos if not r['isArchived'] and r['name'].lower()!=USER]
    logs=[]
    for r in (active+[r for r in repos if r['name'].lower()==USER])[:10]:
        data=api("""query($name:String!,$login:String!,$author:ID!){
        repository(owner:$login,name:$name){defaultBranchRef{target{... on Commit{
        history(first:6,author:{id:$author}){nodes{committedDate messageHeadline}}}}}}}""",
        name=r['name'],login=USER,author=user['id'])
        ref=(data['repository'] or {}).get('defaultBranchRef')
        if ref:
            logs.extend((m['committedDate'],m['messageHeadline']) for m in ref['target']['history']['nodes'])
    return dict(logs=[m for _,m in sorted(logs,reverse=True)[:6]],
        languages=[(n,colors[n]) for n,_ in langs.most_common(7)],
        projects=[(r['name'],r['description'],(r['primaryLanguage'] or {}).get('name')) for r in active[:4]],
        stats=[c['totalCommitContributions'],c['totalPullRequestContributions'],sum(r['stargazerCount'] for r in repos),best],
        followers=user['followers']['totalCount'],following=user['following']['totalCount'],
        days=days[-182:],year=cal['totalContributions'])
def weather():
    try:
        with urlopen('https://api.open-meteo.com/v1/forecast?latitude=12.97&longitude=77.59&current=temperature_2m,weather_code,is_day',timeout=12) as f:
            d=json.load(f)['current']
        code=d['weather_code']
        return d['is_day'],('rain' if code>=51 else 'clouds' if code>=2 else 'clear'),str(round(d['temperature_2m']))+'°C'
    except Exception:
        print('Weather unavailable. Using local day/night only.')
        return 6<=NOW.hour<18,'',''
def clean(s,n):
    s=' '.join(str(s).split())
    return escape(s if len(s)<=n else s[:n-1]+'…')
ink='#100e20'
red='#ff5065'
ivory='#ffebc7'
mint='#78f7d7'
wood='#9e4a45'
def render(data,sky,preview=False):
    day,condition,temp=sky
    rng=random.Random(102)
    out=[]
    put=out.append
    def box(x,y,w,h,c,attr=''):
        put(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" {attr}/>')
    # Each byte stores one column of seven lit pixels, top bit first in reading order.
    chars='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
    glyph=dict(zip(chars,'''7e0909097e 7f49494936 3e41414122 7f4141221c 7f49494941 7f09090901 3e4141497a 7f0808087f 41417f4141 2040413f01 7f08142241 7f40404040 7f020c027f 7f0408107f 3e4141413e 7f09090906 3e4151215e 7f09192946 4649494931 01017f0101 3f4040403f 1f2040201f 7f2018207f 6314081463 0304780403 6151494543
3e5149453e 00427f4000 6251494946 2241494936 1814127f10 2745454539 3e49494932 0171090503 3649494936 264949493e'''.split()))
    glyph.update(dict(zip('abcdefghijklmnopqrstuvwxyz','''2054545478 7f48444438 3844444420 384444487f 3854545418 087e090102 0c5252523e 7f08040478 00447d4000 2040443d00 7f10284400 00417f4000 7c04180478 7c08040478 3844444438 7c14141408 081414187c 7c08040408 4854545420 043f444020 3c4040207c 1c2040201c 3c4030403c 4428102844 0c5050503c 4464544c44'''.split())))
    glyph.update({' ':'00','-':'0808080808','/':'6010080403',':':'00363600','@':'3e415d551e','#':'147f147f14','~':'0804081008','.':'00606000',',':'004030','°':'06090906','+':'08083e0808','>':'0041221408','<':'0814224100','&':'3649552250','?':'0201510906','_':'4040404040','!':'00005f','…':'4000400040','(':'001c2241',')':'0041221c','–':'0808080808',"'":'000003','|':'00007f'})
    def label(x,y,s,size,c=ivory,attr=''):
        from html import unescape
        s=unescape(str(s))
        scale=size/10
        if 'middle' in attr:x-=(6*len(s)-1)*scale/2
        if 'end' in attr:x-=(6*len(s)-1)*scale
        path=[]
        for i,ch in enumerate(s):
            for j,column in enumerate(bytes.fromhex(glyph.get(ch,glyph['?']))):
                k=0
                while k<7:
                    if column>>k&1:
                        a=k
                        while column>>k&1:k+=1
                        path.append(f'M{i*6+j} {a}h1v{k-a}h-1Z')
                    k+=1
        put(f'<path fill="{c}" transform="translate({x} {y-size*.7}) scale({scale})" d="{"".join(path)}"/>')
    def start(h):
        out.clear()
        put(f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="{h}" viewBox="0 0 1080 {h}" font-family="ui-monospace,DejaVu Sans Mono,monospace">')
        box(0,0,1080,h,ink)
    def save(path):
        Path(path).write_text(''.join(out)+'</svg>',encoding='utf8')
    start(480)
    put("""<style>
    @keyframes blink{50%{opacity:.2}}@keyframes up{to{transform:translateY(-24px);opacity:0}}
    @keyframes rain{to{transform:translate(-8px,36px)}}
    @keyframes breathe{50%{transform:translateY(-3px)}}
    @keyframes slide{to{transform:translateY(var(--scroll))}}
    .led{animation:blink 1.6s steps(2) infinite}.steam{animation:up 3s steps(8) infinite}
    .cat{animation:breathe 3s steps(3) infinite}.rain{animation:rain .65s steps(6) infinite}
    @media(prefers-reduced-motion:reduce){*{animation:none!important}}
    </style><clipPath id="sky"><rect x="36" y="35" width="386" height="257"/></clipPath>
    <clipPath id="log"><rect x="489" y="187" width="361" height="105"/></clipPath>""")
    box(0,0,1080,420,'#261b31')
    for i in range(0,1080,32): box(i,0,3,420,'#2e2036')
    box(0,0,1080,10,ink)
    box(22,20,414,292,ink)
    put('<g clip-path="url(#sky)">')
    palette=['#4283ac','#6bb4c5','#a4d6cd','#ffda9c','#ffae80'] if day else ['#181d4b','#312c66','#563676','#a44770','#ef665a']
    for i,c in enumerate(palette): box(36,35+41*i,386,96,c)
    if not day:
        for _ in range(32):box(rng.randrange(40,420),rng.randrange(40,184),3,3,ivory,'class="led"' if _%3==0 else '')
    for i,w in enumerate([22,38,48,56,56,56,48,38,22]):
        box(322-w//2,65+i*6,w,6,'#ffefb1')
    if not day and not condition=='rain':
        for i,w in enumerate([18,32,42,46,46,42,32,18]):box(333-w//2,61+i*6,w,6,palette[(61+i*6-35)//41])
    for x,y in [(52,85),(212,133),(329,112)]:
        for dx,dy,w in [(0,0,83),(15,-6,55),(33,-12,28)]:
            box(x+dx,y+dy,w,6,'#f3ebda' if day else '#a279ae', 'opacity=".65"')
    for layer,col in enumerate(['#663d65','#38294e','#171b35']):
        for x in range(20,435,40):
            y=rng.randrange(144,221)+layer*29
            box(x,y,42,160,col)
            box(x+6,y-8,19,8,col)
            if x%120==20:box(x+12,y-32,3,30,col);box(x+11,y-35,5,5,red,'class="led"')
            for yy in range(y+7,290,12):
                for xx in range(x+6,x+36,10):
                    if rng.random()<.4:box(xx,yy,5,5,rng.choice([ivory,'#ff9264','#708ec2']))
    if condition=='rain':
        put('<g class="rain" opacity=".6">')
        for _ in range(118):box(rng.randrange(36,440),rng.randrange(-5,290),2,12,'#b0def6')
        put('</g>')
    put('</g>')
    for x in [153,293]:box(x,35,9,258,ink)
    box(36,154,386,8,ink)
    box(13,294,431,9,'#db7852')
    box(13,303,431,11,wood)
    box(458,29,410,65,ink)
    box(464,35,398,53,ivory)
    label(501,79,'ADNAN RIYAZ',50,ink,'font-weight="bold" letter-spacing="5"')
    box(888,29,165,65,ink)
    label(970,70,('BLR' if preview else NOW.strftime('%H:%M'))+' IST',23,ivory,'text-anchor="middle"')
    # The wall-mounted network rack
    for i in range(4):
        y=123+46*i
        box(896,y,150,46,ink)
        box(901,y+4,140,36,'#51425e')
        box(910,y+11,88,22,'#19172b')
        for j in range(6):
            box(915+j*14,y+16,9,9,'#443952')
            box(915+j*14,y+27,6,3,mint if j%2 else '#ff9a52',f'class="led" style="animation-delay:-{rng.random():.2f}s"')
        box(1017,y+14,10,10,red if i==3 else mint,'class="led"')
    for j,c in enumerate([red,'#ffb860',mint]):
        put(f'<path d="M{917+14*j} 146v{32+4*j}h{86-19*j}v{60-4*j}h-12" stroke="{c}" fill="none" stroke-width="5"/>')
    box(0,410,1080,70,'#382035')
    for y in range(416,480,17):box(0,y,1080,3,'#211525')
    for x in [374,1015]: box(x,363,20,103,ink);box(x,363,6,99,wood)
    box(634,310,52,36,ink)
    box(599,339,122,9,'#71607a')
    box(464,114,405,208,ink)
    box(470,120,393,196,'#675676')
    box(478,128,377,178,'#0c1825')
    label(490,155,'root@adnan:~#',19,red)
    label(651,155,'git log --oneline',18)
    box(490,170,350,2,'#375058')
    logs=data['logs']
    if logs:
        put(f'<g clip-path="url(#log)"><g style="--scroll:-{28*len(logs)}px;animation:slide {len(logs)*3}s linear infinite">')
        for i in range(len(logs)+5):label(490,205+28*i,clean(logs[i%len(logs)],33),17,mint)
        put('</g></g>')
    else:
        label(491,215,'networking / infrastructure',18,mint)
        label(491,249,'linux / security / cloud',18,mint)
        box(491,271,10,18,red,'class="led"')
    box(351,348,711,10,'#ffb777')
    box(351,358,711,17,wood)
    box(351,375,711,6,ink)
    box(545,341,205,8,'#baa2a6')
    for x in range(550,749,13):box(x,340,10,4,'#46374f')
    box(796,319,35,29,'#ff9963');box(831,324,10,17,ivory);box(831,328,6,9,ink)
    for i in range(3):box(801+i*10,305,4,10,ivory,f'class="steam" style="animation-delay:-{i}s"')
    # Book spines and leaves
    for i,(name,color) in enumerate(data['languages']):
        h=46+sum(map(ord,name))%28
        x=195+21*i
        box(x,408-h,19,h,color);box(x,415-h,19,4,ivory);box(x+2,399,15,3,ink)
    box(162,408,188,11,wood)
    for x,y,w,h in [(87,237,7,111),(54,255,41,8),(43,242,29,16),(91,276,35,8),(113,262,23,17),(72,221,19,25),(95,238,18,17),(61,300,34,8),(45,284,26,18)]:
        box(x,y,w,h,'#46ad8f');box(x,y,w,4,mint)
    box(58,345,66,64,wood);box(50,338,82,16,'#f27b5b');box(64,356,11,46,'#c15b49')
    # Sleeping ginger cat under the desk
    box(666,457,250,9,ink)
    put('<g class="cat">')
    for x,y,w,h in [(716,422,106,34),(731,411,78,12),(805,414,49,42),(805,402,10,14),(844,402,10,14),(685,444,63,12),(678,434,12,16)]:
        box(x,y,w,h,'#ff9854')
    for x in [744,765,786]:box(x,412,9,16,'#cf573d')
    box(797,446,57,10,ivory)
    for x in [812,837]:box(x,431,10,4,ink)
    box(827,437,5,4,wood)
    put('</g><g class="steam">');label(869,421,'z',18);label(886,404,'Z',21);put('</g>')
    box(124,254,295,34,ink)
    label(134,277,('BENGALURU  '+condition.upper()+'  '+temp).strip(),17)
    save('room.svg')
    # Full-width tiles remain readable on the profile and link independently.
    def panel(h):
        start(h)
        box(0,8,1080,h-8,'#121523')
        box(0,8,1080,3,'#2f3047')
    def center(x,y,s,size,c=ivory):label(x,y,s,size,c,'middle')
    def heading(y,s):
        label(36,y,'> '+s,28,mint)
        left=62+len(s)*17
        box(left+22,y-11,1010-left,3,'#34364e')
    panel(226)
    heading(53,'WHOAMI')
    label(36,102,'Adnan Riyaz',40)
    label(339,100,'@adnandeva',26,red)
    label(36,147,'Final-year CS student in Bengaluru. I use Packet Tracer',24)
    label(36,177,'to build networks and troubleshoot routing problems.',24)
    label(36,209,'NETWORKING  /  LINUX  /  SECURITY  /  CLOUD',21,mint)
    # Pixel rack switch with two uplinks
    for yy in [91,133]:
        box(933,yy,110,36,'#454761')
        box(937,yy+4,102,27,'#25273e')
        for xx in range(945,1030,15):box(xx,yy+12,9,9,mint if xx%2 else red)
    for xx in [952,1015]:
        box(xx,115,6,35,'#ffc277')
    save('about.svg')
    panel(155)
    for i,(n,title) in enumerate(zip(data['stats'],['COMMITS','PULL REQUESTS','STARS','BEST STREAK'])):
        x=135+i*270
        if i:box(x-135,36,3,93,'#34364e')
        center(x,81,str(n)+('D' if i==3 else ''),48,ivory)
        center(x,122,title,24,red)
    save('stats.svg')
    panel(306)
    heading(56,'LAB NOTES')
    for i,(tag,title,desc) in enumerate([
        ('NOW','CCNA / Packet Tracer','VLANs, OSPF, DHCP and inter-VLAN routing'),
        ('NEXT','Linux / RHCSA','Users, permissions, services and storage'),
        ('LATER','Cloud security','AWS networking and identity management')]):
        y=104+76*i
        if i<2:box(53,y,4,77,'#505066')
        box(46,y-12,18,18,[red,mint,'#ffc277'][i])
        label(90,y+4,tag,25,[red,mint,'#ffc277'][i])
        label(222,y+4,title,29)
        label(222,y+34,desc,22,'#bcbfda')
    save('labs.svg')
    panel(300)
    heading(54,'CONTRIBUTIONS')
    label(1040,54,str(data['year'])+' / 12 MO',24,ivory,'end')
    days=data['days']
    last=''
    for i,d in enumerate(days):
        x=37+39*(i//7)
        if i%7==0:
            month=datetime.fromisoformat(d['date']).strftime('%b').upper()
            if month!=last and 0<i//7<25:label(x,97,month,20,'#bcbfda')
            last=month
        n=d['contributionCount']
        box(x,113+19*(i%7),33,15,['#292c42','#20585c','#258e83','#45cbb0',mint][min(4,n)])
    label(37,280,'26 WEEKS',20,mint)
    label(1040,280,f"{data['followers']} FOLLOWERS   {data['following']} FOLLOWING",20,ivory,'end')
    save('activity.svg')
    def img(name,alt):
        return f'![{alt}]({name}.svg)'
    md=[img('room','Adnan Riyaz | Bengaluru network lab'),img('about','Final-year CS student exploring networking, Linux, security and cloud'),img('stats','Commit contributions, pull requests, stars and best streak'),img('labs','CCNA labs now, Linux and RHCSA next, then cloud security')]
    for i,(name,desc,lang) in enumerate(data['projects']):
        panel(119)
        label(36,56,'> '+clean(name,44),30,mint)
        label(1040,55,clean(lang or 'REPO',14),21,red,'end')
        label(36,94,clean(desc or 'github.com/'+USER+'/'+name,69),23)
        save(f'project{i}.svg')
        md.append(f'[{img("project"+str(i),name)}](https://github.com/{USER}/{name})')
    md.append(img('activity','26 weeks of GitHub contributions'))
    panel(56)
    center(540,40,'BENGALURU WEATHER / OPEN-METEO',18,'#959ab8')
    save('credit.svg')
    md.append('[![Weather by Open-Meteo](credit.svg)](https://open-meteo.com/)')
    Path('README.md').write_text('\n\n'.join(md)+'\n',encoding='utf8')

if __name__=='__main__':
    if '--initial' in sys.argv:
        render(dict(logs=[],languages=[],projects=[],stats=['–']*4,followers='–',following='–',days=[],year='–'),(False,'',''),True)
        Path('README.md').write_text('![Adnan Riyaz](room.svg)\n\n![About Adnan](about.svg)\n\n![CCNA and Linux plans](labs.svg)\n')
    elif '--demo' in sys.argv:
        render(dict(logs=['add inter-vlan routing lab','document ospf neighbors','fix native vlan mismatch','test dhcp relay','update linux notes'],languages=list(zip(['Python','Shell','Go','C','HTML'],[red,mint,'#6a87ff','#f4bc53','#db77ae'])),projects=[('ccna-labbook','Packet Tracer topologies and troubleshooting notes','')],stats=[47,3,6,8],followers=5,following=2,days=[dict(date=(NOW-timedelta(days=181-_)).date().isoformat(),contributionCount=random.choice([0,0,0,1,2,3,4])) for _ in range(182)],year=92),(False,'rain','21°C'))
    else:render(fetch(),weather())
