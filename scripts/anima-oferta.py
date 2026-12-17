"""Telas da oferta nas cores do cliente. Uso: anima-oferta.py preco|selo|final config.json
comum: {"paleta","base","ini","dur","saida"}, tempos em segundos da base
preco: "topo","vezes","valor","vista","avisos":[...],"tempos":[entra vezes, entra valor, entra à vista]
selo:  "linhas":["GARANTIA","7 DIAS","INCONDICIONAL"],"tempos":[entra]
final: "nome","linhas":[preço, garantia],"botao","avisos":[registro profissional, aviso de resultado, ...]"""
import sys, math, subprocess, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from cores import paleta
modo,c=sys.argv[1],json.load(open(sys.argv[2])); base,INI,DUR,out=c['base'],c['ini'],c['dur'],c['saida']; T=c.get('tempos',[]); globals().update(paleta(c.get('paleta')))
W,H=1080,1920; FF=os.path.expanduser('~/.local/bin/ffmpeg'); N=int(round(DUR*30)); FT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','fontes','')
A=lambda s:ImageFont.truetype(FT+'Anton-Regular.ttf',s); M=lambda s:ImageFont.truetype(FT+'PermanentMarker-Regular.ttf',s)
def I(s,w=700):
    f=ImageFont.truetype(FT+'Inter.ttf',s)
    try: f.set_variation_by_axes([w if 'eight' in str(a.get('name')) else a['default'] for a in f.get_variation_axes()])
    except Exception: pass
    return f
def mola(t): return 0 if t<=0 else 1 if t>=1.2 else 1-math.exp(-6.5*t)*math.cos(6.5*t)
def grad(txt,f,c0,c1,st=9,stc=INK):
    b=f.getbbox(txt,anchor='lt'); w,h=b[2]+60,b[3]+60; im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im); d.text((30,30),txt,font=f,fill=stc,anchor='lt',stroke_width=st,stroke_fill=stc); m=Image.new('L',(w,h),0); ImageDraw.Draw(m).text((30,30),txt,font=f,fill=255,anchor='lt')
    y=np.clip((np.arange(h)-30)/max(1,h-60),0,1)[:,None]; g=np.zeros((h,w,3),'uint8'); g[:]=(np.array(c0)*(1-y)+np.array(c1)*y)[:,None,:]; im.paste(Image.fromarray(g),(0,0),m); return im
def simples(txt,f,cor=(255,255,255),st=0):
    w=int(f.getlength(txt))+40; im=Image.new('RGBA',(w,int(f.size*1.6)),(0,0,0,0)); ImageDraw.Draw(im).text((w//2,im.height//2),txt,font=f,fill=cor,anchor='mm',stroke_width=st,stroke_fill=INK); return im
def cola(im,o,cx,cy,s,al=1):
    if s<=.02 or al<=0: return
    q=o.resize((max(2,int(o.width*s)),max(2,int(o.height*s))),Image.LANCZOS)
    if al<1: q.putalpha(q.split()[3].point(lambda v:int(v*al)))
    im.paste(q,(int(cx-q.width/2),int(cy-q.height/2)),q)
def pilula(txt,f,fundo,cor,px=60,py=34,borda=None):
    w,h=int(f.getlength(txt))+2*px,int(f.size*1.15)+2*py; im=Image.new('RGBA',(w+80,h+80),(0,0,0,0)); so=Image.new('L',im.size,0); ImageDraw.Draw(so).rounded_rectangle([40,52,40+w,52+h],radius=h//2,fill=180); im.paste(SOMBRA+(255,),(0,0),so.filter(ImageFilter.GaussianBlur(14)))
    d=ImageDraw.Draw(im); d.rounded_rectangle([40,40,40+w,40+h],radius=h//2,fill=fundo+(255,),outline=borda,width=5 if borda else 0); d.text((40+w/2,40+h/2),txt,font=f,fill=cor,anchor='mm'); return im
def enc(t,s,larg):
    f=A(s)
    while f.getlength(t)>larg and s>20: s-=4; f=A(s)
    return f
c_=c
def selo():
    S=2; R=400*S; im=Image.new('RGBA',(2*R+80,2*R+80),(0,0,0,0)); d=ImageDraw.Draw(im); c=R+40
    pts=[(c+(R-16*S+14*S*math.cos(28*a))*math.cos(a),c+(R-16*S+14*S*math.cos(28*a))*math.sin(a)) for a in np.linspace(0,2*math.pi,900)]; d.polygon(pts,fill=O1); r=R-52*S; d.ellipse([c-r,c-r,c+r,c+r],fill=PLUM); r-=14*S; d.ellipse([c-r,c-r,c+r,c+r],outline=OURO,width=4*S)
    d.text((c,c-185*S),c_['linhas'][0],font=enc(c_['linhas'][0],96*S,560*S),fill=OURO,anchor='mm'); d.text((c,c+12*S),c_['linhas'][1],font=enc(c_['linhas'][1],236*S,600*S),fill=(255,255,255),anchor='mm'); d.text((c,c+200*S),c_['linhas'][2],font=enc(c_['linhas'][2],70*S,480*S),fill=ROSA,anchor='mm'); return im.resize((im.width//S,im.height//S),Image.LANCZOS)
rd=subprocess.Popen([FF,'-v','error','-ss',str(INI),'-t',str(DUR+.3),'-i',base,'-an','-vf','fps=30,scale=540:960,gblur=sigma=9,scale=1080:1920','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
wr=subprocess.Popen([FF,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-crf','15','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE); ult=None
AV=[simples(t,(I(37 if modo=='preco' else 38 if k==0 else 34,600)),SUBCLARO if k or modo=='preco' else CLARO) for k,t in enumerate(c.get('avisos',[]))]
if modo=='preco':
    a=simples(c['topo'],M(64),st=6); b=grad(c['vezes'],enc(c['vezes'],170,800),(255,255,255),(255,240,246)); v=grad(c['valor'],enc(c['valor'],300,980),O0,O1,12); e=pilula(c['vista'],I(74,800),CREME,INK,borda=PINK)
elif modo=='selo': s0=selo()
else:
    a=grad(c['nome'],enc(c['nome'],122,940),O0,O1,10); b=simples(c['linhas'][0],I(54,800)); g=simples(c['linhas'][1],I(44,700),OURO); bt=pilula(c['botao'],I(52,800),PINK,(255,255,255),borda=(255,255,255))
for n in range(N):
    x=rd.stdout.read(W*H*3); ult=x if len(x)==W*H*3 else ult; t=INI+n/30
    im=Image.fromarray((np.frombuffer(ult,'uint8').reshape(H,W,3).astype(float)*.32+np.array(INK)*.5).clip(0,255).astype('uint8'))
    if modo=='preco':
        cola(im,a,540,330,1,min(1,max(0,(t-INI)/.2))); e1=mola((t-T[0])/.5); cola(im,b,540,505,.6+.4*e1 if e1>0 else 0,min(1,e1*1.5)); e2=mola((t-T[1])/.5); cola(im,v,540,760,(.6+.4*e2)*(1+.012*math.sin(t*4)) if e2>0 else 0,min(1,e2*1.5)); [cola(im,x_,540,965+45*k,1,min(1,max(0,(t-T[1]-.2)/.3))) for k,x_ in enumerate(AV)]
        e3=mola((t-T[2])/.5); cola(im,e,540,1135,.6+.4*e3 if e3>0 else 0,min(1,e3*1.5))
    elif modo=='selo':
        e1=mola((t-T[0])/.55); q=s0.rotate(-18*(1-e1),Image.BICUBIC) if 0<e1<1 else s0; cola(im,q,540,700,(.4+.6*e1)*(1+.015*math.sin(t*3)) if e1>0 else 0,min(1,e1*1.6))
    else:
        cola(im,a,540,420,1); cola(im,b,540,600,1); cola(im,g,540,690,1); cola(im,bt,540,880,1+.03*math.sin(n/30*6)); d=ImageDraw.Draw(im); ay=1020+16*math.sin(n/30*8)
        for q in (0,66): d.line([(484,ay+q),(540,ay+q+50),(596,ay+q)],fill=OURO,width=20,joint='curve')
        [cola(im,x_,540,1300+(65+45*(k-1) if k else 0),1) for k,x_ in enumerate(AV)]
    wr.stdin.write(im.tobytes())
wr.stdin.close(); wr.wait(); rd.kill()
