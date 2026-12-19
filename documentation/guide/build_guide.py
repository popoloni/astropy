"""Generate the PDF using screen captures from a passing release test run."""
from pathlib import Path
import argparse
import json
from reportlab import rl_config
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit, ImageReader
from lessons import sections, related

# Embed binary Flate streams directly to keep the offline manual small.
rl_config.useA85 = False

parser=argparse.ArgumentParser()
parser.add_argument('evidence',type=Path)
parser.add_argument('output')
parser.add_argument('regular')
parser.add_argument('bold')
arg=parser.parse_args()
for name,path in [('R',arg.regular),('B',arg.bold)]:
    fm.registerFont(TTFont(name,path))
base=arg.evidence
summary=json.loads((base/'summary.json').read_text())
assert summary['passed'] and summary['observatories']=='pass'
# Numeric examples on the field pages should fail loudly if the linked
# captures change. Update the lesson text before re-issuing the guide.
obs=json.loads((base/'observing'/'observing.json').read_text())
exp=json.loads((base/'exposure'/'exposure.json').read_text())
assert exp['exposure-diagnostics']['frames']==55692
assert exp['exposure-custom']['frames']==480 and exp['exposure-custom']['logged']==720
assert obs['tonight']['counts']['best_imaging_window']==26
assert obs['tonight']['counts']['max_objects']==16
assert '49 frames' in obs['target-detail'] and '07:18:26 CET' in obs['target-detail']
assert '20 frames' in obs['mosaic'] and '2 panels' in obs['mosaic']
assert '0 s to go' in obs['logbook']
assert obs['booking']['slot'][2:4]==['20:12:35 CET','20:15:25 CET']
places=json.loads((base/'observatories'/'observatories.json').read_text())
assert places['legacy_opening'] and places['relaunch'] and places['rigs']==4
assert set(places['protected'])=={'milano','lozio','cavriglia'}
assert places['gps']=='simulated' and places['external_requests_sent']==0
assert all(row[0] in places['screens'] for _,rows in sections for row in rows
           if row[0].startswith('obs-'))
images={}
pref=json.loads((base/'preferences'/'preferences.json').read_text())
assert pref['starts']==4 and pref['fresh_origin'] and not pref['page_errors']
assert pref['auto_next_evening']=='2026-12-18' and pref['explicit_evening']=='2026-12-17'
assert '57 rows' in pref['screens']['launch-order'] and '19:45 CET' in pref['screens']['launch-sky']
assert '18:26 CET' in pref['screens']['sky-full'] and '57.2°' in pref['screens']['sky-full']
assert pref['wikipedia_urls']==['https://en.wikipedia.org/wiki/'+name for name in ('Pleiades','Triangulum_Galaxy')]
assert pref['external_requests_sent']==0
selection=json.loads((base/'selection'/'selection.json').read_text())
assert selection['rows']==57 and selection['members']==43
assert selection['selected_member']=='NGC 1435' and not selection['page_errors']
assert selection['after_restart']=='Milano · Vespera Passenger · Alt/Az'
assert selection['observatory_unchanged'] and selection['missing_wiki']
touch=json.loads((base/'sky_touch'/'touch.json').read_text())
assert all(touch[mode]['labels'] and touch[mode]['rings'] for mode in ('standard','full'))
for family in ('setup_sky_night','observing','balcony','exposure','preferences','observatories'):
    for path in (base/family).glob('*.png'):
        assert path.stem not in images
        images[path.stem]=str(path)

W,H=595,842
navy='#081928'
ink='#0d2539'
dim='#314e62'
muted='#526879'
mint='#61e4c4'
teal='#05675b'
pale='#def5ed'
amber='#ffbf76'
rust='#893933'
line='#cad8dd'
white='#ffffff'
c=Canvas(arg.output,pagesize=(W,H),pageCompression=1,invariant=1)
c.setTitle('AstroScope 1.4.2    /    The balcony observing guide')
c.setAuthor('AstroScope')
c.setSubject('An illustrated guide to framing, calibrating and scheduling a night from a balcony')
c.showOutline()
def box(x,y,w,h,fill,r=0):
    c.setFillColor(HexColor(fill))
    c.roundRect(x,H-y-h,w,h,r,fill=1,stroke=0)
def tx(x,y,txt,size=11,font='R',col=ink,w=None,right=False):
    if w:
        size=min(size,w*size/max(1,fm.stringWidth(txt,font,size)))
    assert size>=7.6 and 0<=y<=H and (right or x+fm.stringWidth(txt,font,size)<=W-17),(txt,size)
    c.setFillColor(HexColor(col))
    c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,H-y,txt)
def lines(t,width,size=11,font='R'):
    out=simpleSplit(t,font,size,width)
    assert all(fm.stringWidth(k,font,size)<width+.3 for k in out),t
    return out
def para(x,y,t,width,size=11,lead=16,col=dim,font='R'):
    for k in lines(t,width,size,font):
        tx(x,y,k,size,font,col)
        y+=lead
    return y
def link(x,y,w,h,idx):
    c.linkRect('',f'page{idx}',(x,H-y-h,x+w,H-y),relative=0,thickness=0)
def shot(k,x,top,w):
    file=images[k]
    iw,ih=ImageReader(file).getSize()
    assert iw==860 and 1664<=ih<=1740,(k,iw,ih)
    if k.startswith('exposure-'):
        old=w
        w=min(w,533*iw/ih)
        x+=(old-w)/2
    h=w*ih/iw
    c.saveState()
    clip=c.beginPath()
    clip.roundRect(x,H-top-h,w,h,12)
    c.clipPath(clip,stroke=0)
    c.drawImage(file,x,H-top-h,w,h,mask='auto')
    c.restoreState()
def bookmark(i,title,depth=0):
    c.bookmarkPage('page'+str(i))
    c.addOutlineEntry(title,'page'+str(i),level=depth,closed=True)
def heading(left,right):
    box(0,0,W,5,teal)
    tx(32,34,left.upper(),9.2,'B',teal)
    tx(563,34,right.upper(),9.2,'B',muted,right=True)
    box(32,47,531,.6,line)
def footer(i,category='Mobile guide'):
    box(32,793,531,.65,line)
    tx(32,815,'AstroScope   /   1.4.2',9,'B',teal)
    tx(172,815,'Contents',9,'B',teal)
    link(162,798,66,33,2)
    tx(267,815,category,9,'R',muted)
    tx(563,815,str(i).zfill(2)+'   /   '+str(total),9,'B',ink,right=True)
    link(522,799,44,28,i+1 if i<total else 2)
allpages=[(number,topic,*row) for number,(topic,rows) in enumerate(sections,1) for row in rows]
page_for={row[2]:i for i,row in enumerate(allpages,3)}
assert len(page_for)==len(allpages)==59 and page_for.keys()<=images.keys()
total=len(allpages)+3
bookmark(1,'AstroScope 1.4.2')
box(0,0,W,H,navy)
box(0,0,W,6,mint)
tx(33,50,'BALCONY EDITION     /     1.4.2',10.5,'B',mint)
tx(562,50,'19 DEC 2026',10,'B','#b5cada',right=True)
box(33,72,529,.7,'#355063')
tx(31,144,'AstroScope',48,'B',white)
tx(34,182,'The balcony observing guide',24,'R',mint)
box(298,224,266,514,'#304d61',16)
shot('sky-full',301,227,260)
tx(34,257,'PLAN A NIGHT',10,'B',amber)
end=para(33,302,'What can I photograph from here, and for how long?',229,22,29,white,'B')
para(34,end+17,'Measure your opening, check the full frame and choose a continuous exposure window before the target reaches a wall.',222,12.6,19,'#c7dce5')
box(34,538,218,1,'#36586b')
for i,(a,b) in enumerate([('01','Choose your telescope'),('02','Add an observatory'),('03','Measure the balcony'),('04','Estimate exposures')]):
    tx(34,569+i*27,a,10,'B',mint)
    tx(67,569+i*27,b,11,'R',white)
    link(34,551+i*27,222,25,page_for[['setup','obs-manager','angles','exposure-mini'][i]])
box(33,687,147,39,mint,8)
tx(48,712,'Open contents    →',12,'B',navy)
link(33,687,147,39,2)
box(33,773,529,.7,'#355063')
tx(33,800,'Pythonista   /   Juno 5',10.5,'B',white)
tx(563,800,'Vespera Passenger    +    DWARF Mini',10.5,'R','#c2d7e2',right=True)
c.showPage()
bookmark(2,'Contents')
heading('AstroScope    /    Field guide','Quick navigation')
tx(31,86,'Contents',29,'B')
para(32,113,'Tap a topic or page title. Use Contents at the foot of any page to come back.',530,11.3,15)
# The left column includes the exposure walkthrough. The right
# column starts with scheduling and field calibration.
p=3
for i,(topic,rows) in enumerate(sections,1):
    if i in (1,6):
        x=32 if i==1 else 306
        y=146
    tx(x,y,str(i).zfill(2)+'    '+topic.upper(),10,'B',teal)
    link(x,y-15,254,19,p)
    y+=18
    for key,title,*_ in rows:
        tx(x,y,title,9.8,'R',ink,227)
        tx(x+252,y,str(p).zfill(2),9.2,'B',teal,right=True)
        link(x,y-11,254,14.8,p)
        y+=15.1
        p+=1
    y+=9
    assert y<735,y
box(32,735,531,42,pale,6)
tx(44,761,'How the guide was checked    /    Device checklist',10.2,'B',teal)
tx(551,761,str(total),10.2,'B',teal,right=True)
link(32,735,531,42,total)
footer(2,'Clickable page index')
c.showPage()
prev=None
for i,(number,topic,key,title,intro,steps,check) in enumerate(allpages,3):
    if number!=prev:
        c.bookmarkPage('sec'+str(number))
        c.addOutlineEntry(topic,'sec'+str(number),level=0,closed=True)
        prev=number
    bookmark(i,title,1)
    heading(f'{number:02}    /    {topic}','AstroScope     •     Balcony edition')
    tx(31,87,title,26,'B',ink,532)
    assert para(32,116,intro,528,11.8,16.2)<=160,title
    box(286,160,277,536,navy,12)
    shot(key,287,161,275)
    size=11.15
    while True:
        lead=size*1.41
        blocks=[len(lines(desc,236,size))*lead+29 for label,desc in steps]
        if sum(blocks)<505:break
        size-=.1
    assert size>=10,title
    y=179
    gap=min(26,(511-sum(blocks))/2)
    for n,(label,desc) in enumerate(steps,1):
        tx(32,y,'0'+str(n),10,'B',teal)
        tx(55,y,label,12.25,'B',ink,213)
        y=para(32,y+22,desc,236,size,lead)
        if n<3:
            box(32,y+gap*.42-2,234,.6,line)
            y+=gap+7
    assert y<701,(i,title,y)
    if key in related:
        assert y<653,(i,title,y)
        target=page_for[related[key]]
        box(32,656,232,36,'#eff5f7',6)
        tx(42,678,allpages[target-3][3],10,'B',teal,176)
        tx(254,678,str(target)+' →',10,'B',teal,right=True)
        link(32,656,232,36,target)
    box(32,709,531,68,pale,8)
    tx(44,727,'CHECKED IN THE APP',8.4,'B',teal)
    assert para(44,744,check,506,10.2,13.3,ink)<=786,title
    footer(i,topic)
    c.showPage()
bookmark(total,'Verification and device checklist')
heading('Verification','Release 1.4.2')
tx(31,87,'How the guide was checked',26,'B')
para(32,115,'Each illustrated task uses the packaged interface in a touch-enabled Chromium browser, 430 pixels wide in portrait. The tests use temporary profiles.',529,11.7,16.5)
results=[
('First launch and restart','Tests covered the initial sky, saved preferences, Auto dates and recovery after an upgrade.'),
('Observatories','The test checked protected sites, simulated GPS, different tripod positions and a location transfer.'),
('Refresh and recovery','Rapid site and scope changes, seven simulated disconnects, retries and both Italian clock changes.'),
('Sky and night mode','Touches checked labels and rings in both views. Red pixel checks covered Setup and all six tabs.'),
('Scrolling and navigation','Tests checked scrolling, hit areas and fixed controls in views from 320 to 1024 pixels wide.'),
('Targets, charts and plans','Tests opened 57 target rows and 43 mosaic members and checked the six Alt/Az and seven EQ strategies.'),
('Exposure and panels','Tests checked saved settings and recalculation. Real results depend on sky and camera calibration.'),
('Balcony calibration','17 screens covered geometry, saving, restoring, a synthetic Orion image and a simulated M42 crossing.')]
y=164
for n,(label,s) in enumerate(results,1):
    tx(32,y,'0'+str(n),10,'B',teal)
    tx(58,y,label,12.7,'B',ink)
    y=para(58,y+18,s,496,10.5,13.8)+15
assert y<580,y
box(32,577,531,199,navy,11)
tx(49,603,'Confirm on your own iPhone',14,'B',mint)
y=628
for item in ['Open Observatories. Review the current location and time zone. Change position and telescope. Restart and confirm that the choices return.',
             'Inspect a target in Full screen. Rotate, tap Exit and check the sky. Open Wikipedia for an object and a mosaic, then return to the app.',
             'Capture short telephoto frames near both edges. Confirm any photo import, clipboard access and mechanical clearance on your own hardware.']:
    tx(49,y,'•',12,'B',mint)
    y=para(64,y,item,480,10.5,14.2,white)+9
tx(49,760,'Actual iOS permissions, GPS accuracy and telescope hardware require a check on your device.',9.8,'B',amber,497)
footer(total,'Validation')
c.showPage()
c.save()
print(total,'pages with',len(allpages),'illustrated lessons')
