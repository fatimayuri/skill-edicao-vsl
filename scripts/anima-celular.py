"""Celular com uma aula real tocando, por cima da especialista desfocada.
Uso: anima-celular.py paleta.json base ini dur saida video ini_video   (tempos em segundos)"""
import sys, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from cores import paleta
globals().update(paleta(sys.argv[1]))
base,INI,DUR,out,vid,VI=sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),sys.argv[5],sys.argv[6],float(sys.argv[7])
W,H=1080,1920; FF=os.path.expanduser('~/.local/bin/ffmpeg'); N=int(round(DUR*30))
TW,TH=600,1200; B=22; PW,PH=TW+2*B,TH+2*B; S=2
def rr(sz,r): m=Image.new('L',(sz[0]*S,sz[1]*S),0); ImageDraw.Draw(m).rounded_rectangle([0,0,sz[0]*S-1,sz[1]*S-1],radius=r*S,fill=255); return m.resize(sz,Image.LANCZOS)
mt=rr((TW,TH),62); mp=rr((PW,PH),84)
corpo=Image.new('RGB',(PW,PH),SOMBRA); d=ImageDraw.Draw(corpo); d.rounded_rectangle([3,3,PW-4,PH-4],radius=81,outline=ROSA,width=3)
def lê(a,f): return subprocess.Popen([FF,'-v','error',*a,'-an','-vf',f,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
r1=lê(['-ss',str(INI),'-t',str(DUR+.3),'-i',base],'fps=30,scale=540:960,gblur=sigma=9,scale=1080:1920')
r2=lê(['-ss',str(VI),'-t',str(DUR+.3),'-i',vid],f'fps=30,scale={TW}:{TH}:force_original_aspect_ratio=increase,crop={TW}:{TH}')
wr=subprocess.Popen([FF,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-crf','15','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
g=np.linspace(0,1,260)[:,None]**1.4*.72
a=b=None
for n in range(N):
    x=r1.stdout.read(W*H*3); a=x if len(x)==W*H*3 else a
    x=r2.stdout.read(TW*TH*3); b=x if len(x)==TW*TH*3 else b
    im=Image.fromarray((np.frombuffer(a,'uint8').reshape(H,W,3).astype(float)*.42+np.array(INK)*.38).clip(0,255).astype('uint8'))
    t=np.frombuffer(b,'uint8').reshape(TH,TW,3).astype(float).copy(); t[-260:]=t[-260:]*(1-g[:,:,None])+np.array(SOMBRA)*g[:,:,None]
    tela=Image.fromarray(t.astype('uint8')); dd=ImageDraw.Draw(tela); y=TH-74; p=.22+.5*n/max(1,N)
    dd.rounded_rectangle([46,y-4,TW-46,y+4],radius=4,fill=SUBCLARO); dd.rounded_rectangle([46,y-4,46+(TW-92)*p,y+4],radius=4,fill=OURO); cx=46+(TW-92)*p; dd.ellipse([cx-13,y-13,cx+13,y+13],fill=OURO)
    dd.rounded_rectangle([TW/2-70,20,TW/2+70,52],radius=16,fill=SOMBRA)
    c=corpo.copy(); c.paste(tela,(B,B),mt)
    k=min(1,n/13); e=1-(1-k)**3; s=(.90+.10*e)*(1+.03*n/N); w,h=int(PW*s),int(PH*s); ang=-3.2*(1-e)-1.2+1.6*n/N
    ca=Image.new('RGBA',(PW+60,PH+60),(0,0,0,0)); ca.paste(c,(30,30),mp); ca=ca.resize((int((PW+60)*s),int((PH+60)*s)),Image.LANCZOS).rotate(ang,Image.BICUBIC)
    X,Y=(W-ca.width)//2,int(850-ca.height/2+(1-e)*520)
    so=Image.new('L',(W,H),0); so.paste(ca.split()[3],(X+8,Y+34)); so=so.resize((270,480)).filter(ImageFilter.GaussianBlur(9)).resize((W,H)); im.paste(SOMBRA,(0,0),so.point(lambda v:int(v*.65)))
    im.paste(ca,(X,Y),ca); wr.stdin.write(im.tobytes())
wr.stdin.close(); wr.wait(); r1.kill(); r2.kill()
