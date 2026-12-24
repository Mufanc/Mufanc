from pathlib import Path
from xml.etree import ElementTree as E
from copy import deepcopy
import base64
import json
from codex_usage import panel
import commit_rhythm
from datetime import datetime, timezone
import argparse
import re
import time
from urllib.request import urlopen, Request
N='{http://www.w3.org/2000/svg}';E.register_namespace('',N[1:-1]);P=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--usage', type=Path, required=True, help='Daily aggregate JSON from the usage-data branch')
parser.add_argument('--assets',type=Path,help='Use local SVGs and commit-hours.json instead of fetching')
parser.add_argument('--output',type=Path,default=Path('dist'))
args=parser.parse_args()
args.output.mkdir(parents=True,exist_ok=True)
P=args.assets or args.output / 'inputs'
P.mkdir(parents=True,exist_ok=True)
URLS={
 'icons':'https://skillicons.dev/icons?i=py,ts,rust,linux,androidstudio&theme=light',
 'stats':'https://readme-stats.mufanc.xyz/api?username=Mufanc&show_icons=true&include_all_commits=true&hide_border=true',
}
if not args.assets:
 for name,url in URLS.items():
  for attempt in range(3):
   try:
    with urlopen(Request(url,headers={'User-Agent':'Mufanc-profile-generator'}),timeout=30) as response:
     data=response.read(2_000_001)
    if len(data)>2_000_000 or E.fromstring(data).tag!=N+'svg':
     raise ValueError(f'Invalid SVG response: {name}')
    (P/f'{name}.svg').write_bytes(data)
    break
   except Exception:
    if attempt==2:raise
    time.sleep(2 ** attempt)
 for name in ['github-snake.svg','github-snake-dark.svg']:
  data=(args.output/name).read_bytes()
  E.fromstring(data)
  (P/name.replace('github-','')).write_bytes(data)
 (P/'commit-hours.json').write_text(json.dumps(commit_rhythm.hourly_counts(datetime.now(timezone.utc))))

def read(name):return E.parse(P/f'{name}.svg').getroot()
def texts(root):return [''.join(e.itertext()).strip() for e in root.iter(N+'text')]
stats=read('stats');st=texts(stats)
hours=json.loads((P/'commit-hours.json').read_text())
icons=[e for e in stats.iter() if e.get('class')=='icon']
if len(st)!=12 or len(icons)!=5:
 raise ValueError('Unexpected stats response; refusing to publish incomplete profile')
rank_match=re.search(r'@keyframes rankAnimation.*?to\s*\{\s*stroke-dashoffset:\s*([\d.]+)', ''.join(stats.itertext()), re.S)
if not rank_match:raise ValueError('Missing rank percentage')
rank_fraction=1-float(rank_match[1])/251.32741228718345
for dark in [False,True]:
 theme='dark' if dark else 'light'
 ink,muted,accent,line,track=('#e6edf3','#919ba7','#69b5ff','#30363d','#212a35') if dark else ('#202932','#6b7785','#0969da','#e1e6ec','#edf1f5')
 r=E.Element(N+'svg',{'width':'900','height':'710','viewBox':'0 0 900 710','role':'img','aria-labelledby':'title desc'})
 E.SubElement(r,N+'title',{'id':'title'}).text='Mufanc — developer profile'
 E.SubElement(r,N+'desc',{'id':'desc'}).text='Skills, GitHub statistics, hourly commits, animated contributions and Codex usage.'
 def el(tag,**a):return E.SubElement(r,N+tag,{k.replace('_','-'):str(v) for k,v in a.items()})
 def text(x,y,s,size=13,color=None,weight='400',mono=False,**a):
  e=el('text',x=x,y=y,fill=color or ink,font_family='Menlo,Consolas,monospace' if mono else 'Arial,Helvetica,sans-serif',font_size=size,font_weight=weight,**a);e.text=s;return e
 def image(data,x,y,w,h):el('image',x=x,y=y,width=w,height=h,href='data:image/svg+xml;base64,'+base64.b64encode(data).decode())
 def label(x,y,s):text(x,y,s,11,accent,'500',True)
 label(28,27,'mufanc@github:~')
 text(26,93,'Mufanc',56,weight='700',letter_spacing='-2')
 text(29,122,'Code. Design. Explore.',16,muted)
 label(599,41,'$ ./toolchain')
 image((P/'icons.svg').read_bytes(),599,59,273,48)
 # A single compact GitHub summary with the five original Octicons.
 label(28,176,'$ gh stats')
 for i,(name,value) in enumerate(zip(['Stars earned','Commits','Pull requests','Issues','Repos contributed'],st[3::2])):
  x=28+i*141
  ic=deepcopy(icons[i]);ic.attrib.update(x=str(x),y='192',width='16',height='16',fill=accent);r.append(ic)
  text(x,246,value,34,weight='700',letter_spacing='-1')
  text(x,269,name,12,muted)
  if i==4:text(x,287,'last year',10,muted)
 cx,cy=810,228
 el('circle',cx=cx,cy=cy,r=35,fill='none',stroke=track,stroke_width=6)
 el('circle',cx=cx,cy=cy,r=35,fill='none',stroke=accent,stroke_width=6,stroke_dasharray=f'{219.9114857513*rank_fraction} 219.9114857513',stroke_linecap='round',transform=f'rotate(-90 {cx} {cy})')
 text(cx,237,st[1],25,weight='700',text_anchor='middle');text(cx,282,'GitHub rank',11,muted,text_anchor='middle')
 el('path',d='M28 308H872',stroke=line)
 r.append(commit_rhythm.panel(hours, dark))
 el('path',d='M28 548H872',stroke=line)
 label(28,580,'$ git log --graph')
 text(872,580,'CONTRIBUTION ACTIVITY',10,muted,mono=True,text_anchor='end')
 snake=(P/('snake-dark.svg' if dark else 'snake.svg')).read_bytes()
 # Crop only the original SVG's blank margins; keep every animation definition.
 sr=E.fromstring(snake);sr.set('viewBox','-16 -18 880 132');sr.set('height','132')
 sr.attrib.update(id='contribution-snake', x='10', y='582', width='880', height='132')
 # Inline the animated nodes: nested image resources can render only a static frame.
 for style in sr.iter(N+'style'):
  style.text=style.text.replace(':root', '#contribution-snake')
 r.append(sr)
 assert len(r.findall(N+'image'))==1 and b'@keyframes' in E.tostring(sr)
 el('path', d='M28 720H872', stroke=line)
 r.append(panel(json.loads(args.usage.read_text()), dark))
 r.set('height', '953'); r.set('viewBox', '0 0 900 953')
 target=args.output/f'profile-{theme}.svg'
 E.ElementTree(r).write(target,encoding='unicode')
 print(f'Generated {target}')
