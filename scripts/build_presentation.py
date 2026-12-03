from pathlib import Path
import json
import math
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Inches

work = Path(__file__).resolve().parents[1] / 'build'
out = Path(__file__).resolve().parents[1] / 'output'
stills = out/'stills'
clips = out/'chapters'
stills.mkdir(parents=True, exist_ok=True)
clips.mkdir(exist_ok=True)
W,H = 1440,810
lift = 130
p = json.loads((work/'projection.json').read_text())
ink, muted, teal, orange, gold = '#f2f6fc','#a4b5ca','#75f5d3','#ff9764','#f3bc74'
def font(size,bold=False):
    font_dir = Path(os.environ.get('DEJAVU_FONT_DIR', '/usr/share/fonts/truetype/dejavu'))
    filename = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    return ImageFont.truetype(str(font_dir / filename), size)

phases = [
 ('weld', 'Laser-welded diffusion couple', 'Pure yttrium and Zr–2.5Nb are joined end to end.', 120),
 ('charged', 'After hydrogen charging', 'Room temperature  ·  Charging follows laser welding',144),
 ('hold', 'Hydrogen moves toward yttrium', '400 °C  ·  Hydrogen is in solid solution in both metals',672),
 ('4h', 'After cooling  |  4 h hold', 'Hydrides remain on the alloy side, with fewer near the weld.',96),
 ('8h', 'After cooling  |  8 h hold', 'The measured profile shows a further reduction in hydrides.',96),
 ('16h', 'After cooling  |  16 h hold', 'Hydrides remain farther into the alloy at lower counts.',96),
 ('32h', 'After cooling  |  32 h hold', 'No hydrides were counted across the examined 0–6 mm range.',168),
]
bg=Image.new('RGB',(W,H))
bd=ImageDraw.Draw(bg)
for y in range(H):
    light=math.exp(-((y-425)/238)**2)
    bd.line((0,y,W,y),fill=(round(9+11*light),round(17+16*light),round(30+22*light)))
def offset(pair): return (pair[0],pair[1]+lift)

def compose(stage, title, subtitle):
    img=bg.copy()
    model=Image.open(work/(stage+'.png')).convert('RGBA')
    img.paste(model,(0,lift),model)
    d=ImageDraw.Draw(img)
    f=lambda x,y,t,s=24,c=ink,b=False,a='la':d.text((x,y),t,font=font(s,b),fill=c,anchor=a)
    d.line((68,47,1372,47),fill='#365269',width=2)
    f(68,65,'HYDROGEN GETTERING',20,teal,True)
    f(1372,65,'Zr–2.5Nb / Y',20,muted,True,'ra')
    f(68,110,title,47,ink,True)
    f(70,176,subtitle,25,muted)
    for point,label,col in zip(p['points'],['Yttrium','Laser weld','Zr–2.5Nb'],[teal,gold,ink]):
        x,y=offset(point)
        d.line((x,y-36,x,y-6),fill=col,width=2)
        f(x,y-48,label,23,col,True,'ms')
    if stage=='weld':
        for start,end,label in [(0,2,"10 mm"),(2,3,"6 mm")]:
            a,b=[offset(p['axis'][i]) for i in (start,end)]
            y=642
            for x,oy in [a,b]:
                d.line((x,oy+8,x,y+7),fill='#66819a',width=2)
            d.line((a[0],y,b[0],y),fill='#66819a',width=2)
            f((a[0]+b[0])/2,y+19,label,24,ink,True,'ma')
        f(720,691,'Approx. 5 mm wide × 1 mm thick',22,muted,False,'ma')
    elif stage=='hold':
        a,b=454,986
        d.line((a+13,628,b,628),fill=teal,width=4)
        d.polygon([(a,628),(a+18,618),(a+18,638)],fill=teal)
        f(720,650,'Net hydrogen transport across the weld',26,teal,True,'ma')
    elif stage!='charged':
        a,b=[offset(p['axis'][i]) for i in (2,3)]
        for (x,y) in (a,b):
            d.line((x,y+9,x,634),fill='#66819a',width=2)
            d.line((x,627,x,641),fill=teal,width=3)
        d.line((a[0],634,b[0],634),fill=teal,width=3)
        f((a[0]+b[0])/2,650,'0–6 mm examined from the weld',22,teal,True,'ma')
    d.line((68,717,1372,717),fill='#365269',width=2)
    if stage == 'charged' or stage in ('4h','8h','16h','32h'):
        d.line((70,753,91,753),fill=orange,width=5)
        f(105,753,'Hydride platelets',21,muted,False,'lm')
    if stage in ('charged','hold'):
        x=342 if stage=='charged' else 76
        d.ellipse((x-5,748,x+5,758),fill=teal)
        f(x+17,753,'Dissolved hydrogen',21,muted,False,'lm')
    note = {'weld':'Specimen geometry', 'charged':'Schematic microstructure', 'hold':'Schematic transport', '32h':'Observation limited to the examined interval'}.get(stage,'Schematic based on the measured trend')
    f(1372,753,note,19,muted,False,'rm')
    return img

def hold_frame(base,frame):
    layer=base.copy()
    d=ImageDraw.Draw(layer)
    for startxy,endxy,start,end in p['flows']:
        q=max(0,min(1,(frame-start)/(end-start)))
        q=q*q*(3-2*q)
        x,y=offset([a+(b-a)*q for a,b in zip(startxy,endxy)])
        d.ellipse((x-7,y-7,x+7,y+7), fill='#265e58')
        d.ellipse((x-4,y-4,x+4,y+4), fill=teal)
        d.ellipse((x-1,y-2,x+2,y+1), fill='#e1fff6')
    return layer

def encode(stage, img, duration, target, previous=None):
    options=['ffmpeg','-v','error','-y']
    if stage=='hold' or previous is not None:
        proc=subprocess.Popen(options+['-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','24','-i','-','-an','-c:v','libx264','-threads','4','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(target)],stdin=subprocess.PIPE)
        with proc.stdin as pipe:
            specimen = (0,307,W,619)
            for index in range(duration):
                if stage == 'hold':
                    frame = hold_frame(img,265+index)
                elif index < 25:
                    frame = img.copy()
                    alpha = (index+1)/25
                    frame.paste(Image.blend(previous.crop(specimen),img.crop(specimen),alpha),specimen[:2])
                else:
                    frame = img
                pipe.write(frame.tobytes())
        if proc.wait():
            raise RuntimeError('Transport video encoding failed')
    else:
        subprocess.run(options+['-loop','1','-framerate','24','-i',str(stills/(stage+'.png')),'-frames:v',str(duration),'-an','-c:v','libx264','-threads','4','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(target)],check=True)

previous = None
for stage,title,subtitle,duration in phases:
    img=compose(stage,title,subtitle)
    poster=hold_frame(img,610) if stage=='hold' else img
    poster.save(stills/(stage+'.png'))
    encode(stage,img,duration,clips/(stage+'.mp4'),previous if stage in ('8h','16h','32h') else None)
    previous = img

manifest=work/'concat.txt'
manifest.write_text(''.join(f"file '{clips/(stage+'.mp4')}'\n" for stage,*_ in phases))
video=out/'hydrogen-gettering.mp4'
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(manifest),'-c','copy','-movflags','+faststart',str(video)],check=True)
prs=Presentation()
prs.slide_width=Inches(13.333333)
prs.slide_height=Inches(7.5)
blank=prs.slide_layouts[6]
def movie(path, poster):
    slide=prs.slides.add_slide(blank)
    slide.shapes.add_movie(str(path),0,0,prs.slide_width,prs.slide_height,poster_frame_image=str(poster),mime_type='video/mp4')
    return slide
slide=movie(video,stills/'weld.png')
slide.notes_slide.notes_text_frame.text='Play the full 58-second sequence. The following slides provide individual chapters for discussion.'
notes=[
 'The yttrium coupon is 10 mm and the Zr–2.5Nb coupon is 6 mm along the diffusion direction. Both are approximately 5 mm wide and 1 mm thick. The rendered weld width is schematic.',
 'Hydrogen charging is performed after laser welding. At room temperature the illustration shows hydrides in Zr–2.5Nb and hydrogen in solid solution in yttrium.',
 'At 400 °C hydrogen is depicted in solid solution in both materials. Dot positions and speed illustrate net transport toward yttrium. They carry no quantitative concentration or rate.',
 'The 4 h label is the hold time at 400 °C. This image depicts the distribution after cooling. Platelet placements are schematic.',
 'The 8 h cooled specimen shows a further reduction in hydride counts overall. The illustration represents the spatial trend in the data.',
 'After the 16 h hold and cooling, hydrides remain farther from the weld at lower counts.',
 'At the sampled locations from 0 to 6 mm into Zr–2.5Nb, measured hydride counts were zero after a 32 h hold at 400 °C and cooling.',
]
for (stage,*_),note in zip(phases,notes):
    slide=movie(clips/(stage+'.mp4'),stills/(stage+'.png'))
    slide.notes_slide.notes_text_frame.text=note
prs.core_properties.title='Hydrogen gettering in a laser-welded Zr–2.5Nb / yttrium couple'
prs.save(out/'hydrogen-gettering.pptx')
