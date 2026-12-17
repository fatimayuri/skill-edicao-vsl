"""Balão de mensagem real com marca-texto no ritmo da fala, por cima da especialista desfocada.
Uso: anima-balao.py config.json   {"paleta","img","caixa":[x0,y0,x1,y1],"raio","escuro":bool,"linhas":[[x0,x1,y0,y1,t0,t1]],"base","ini","dur","saida","escala","y"}
linhas em pixels da imagem; tempos em segundos da base; "apaga":[[x0,y0,x1,y1]] cobre nome ou telefone com a cor do balão"""
import sys, math, subprocess, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from cores import paleta
c=json.load(open(sys.argv[1])); W,H=1080,1920; FF=os.path.expanduser('~/.local/bin/ffmpeg'); INI,DUR=c['ini'],c['dur']; N=int(round(DUR*30))
X0,Y0,X1,Y1=c['caixa']; b0=Image.open(c['img']).convert('RGB')
for a in c.get('apaga',[]): ImageDraw.Draw(b0).rectangle(a,fill=b0.getpixel((a[0]-3 if a[0]>3 else a[2]+3,a[1])))
b0=b0.crop((X0,Y0,X1,Y1)); esc=1400/b0.width; b0=b0.resize((1400,int(b0.height*esc)),Image.LANCZOS); m=Image.new('L',b0.size,0); ImageDraw.Draw(m).rounded_rectangle([1,1,b0.width-2,b0.height-2],radius=int(c.get('raio',60)*esc),fill=255); m=m.filter(ImageFilter.GaussianBlur(1.2))
L=[((a-X0)*esc,(b-X0)*esc,(p-Y0)*esc,(q-Y0)*esc,t0,t1) for a,b,p,q,t0,t1 in c['linhas']]; A=np.asarray(b0).astype(float); lum=A.mean(2,keepdims=True)/255
PAL=paleta(c.get('paleta')); OURO=np.array(PAL['O1'],float)*.5+np.array(PAL['OURO'],float)*.5; ROXO=np.array(PAL['INK'],float)*.8
if c.get('escuro'): k=np.clip((lum-.17)/.75,0,1); cor=OURO*(1-k)+ROXO*k   # letra clara em balão escuro: vira letra escura sobre dourado
else: cor=A*OURO/255
def mola(t): return 1 if t>=1 else 1-math.exp(-7*t)*math.cos(6.5*t)
rd=subprocess.Popen([FF,'-v','error','-ss',str(INI),'-t',str(DUR+.2),'-i',c['base'],'-an','-vf','fps=30,scale=540:960,gblur=sigma=9,scale=1080:1920','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
wr=subprocess.Popen([FF,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-crf','15','-pix_fmt','yuv420p',c['saida']],stdin=subprocess.PIPE); ult=None
CI=[((a-X0)*esc,(b-X0)*esc,(p-Y0)*esc,(q-Y0)*esc,t0) for a,b,p,q,t0 in c.get('circulos',[])]
for n in range(N):
    b=rd.stdout.read(W*H*3); ult=b if len(b)==W*H*3 else ult
    im=Image.fromarray((np.frombuffer(ult,'uint8').reshape(H,W,3).astype(float)*.34+np.array(PAL['INK'])*.42).clip(0,255).astype('uint8')); t=INI+n/30; mk=Image.new('L',b0.size,0); md=ImageDraw.Draw(mk)
    for i,(x0,x1,y0,y1,t0,t1) in enumerate(L):
        e=(t-t0)/(t1-t0); xf=x0+(x1-x0)*min(1,max(0,e)); xs=np.arange(x0,xf+1,14)
        if e<=0 or len(xs)<2: continue
        md.polygon([(x,y0+4*math.sin(x/90+i*2)) for x in xs]+[(xf+10,(y0+y1)/2)]+[(x,y1+4*math.sin(x/110+i*3)) for x in xs[::-1]]+[(x0-10,(y0+y1)/2)],fill=255)
    k=np.asarray(mk.filter(ImageFilter.GaussianBlur(2))).astype(float)[...,None]/255; card=Image.fromarray((A*(1-k)+cor*k).clip(0,255).astype('uint8')); cd=ImageDraw.Draw(card)
    for a,b_,p,q,t0 in CI:   # círculo à mão em volta de uma palavra
        e=min(1,max(0,(t-t0)/.35))
        if e>0:
            pts=[((a+b_)/2+((b_-a)/2+26)*(1+.05*u)*math.cos(-2.2+6.9*u),(p+q)/2+((q-p)/2+20)*(1+.05*u)*math.sin(-2.2+6.9*u)) for u in np.linspace(0,e,60)]
            cd.line(pts,fill=PAL['PINK'],width=11,joint='curve')
    s=mola((n/30)/.45)*(c.get('escala',.70)+.022*n/N); w,h=max(2,int(b0.width*s)),max(2,int(b0.height*s)); ci=card.resize((w,h),Image.LANCZOS); mi=m.resize((w,h),Image.LANCZOS); x,y=(W-w)//2,int(c.get('y',900)-h/2)
    so=Image.new('L',(W,H),0); so.paste(mi,(x+6,y+26)); so=so.resize((270,480)).filter(ImageFilter.GaussianBlur(8)).resize((W,H)); im.paste(PAL['SOMBRA'],(0,0),so.point(lambda v:int(v*.6))); im.paste(ci,(x,y),mi); wr.stdin.write(im.tobytes())
wr.stdin.close(); wr.wait(); rd.kill()
