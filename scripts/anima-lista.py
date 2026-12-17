"""Cartões que entram no ritmo da fala, por cima da especialista desfocada.
Uso: anima-lista.py config.json
{"paleta","base","ini","dur","saida","pequena":"dentro do","grande":"programa","y":560,"passo":190,
 "itens":[{"t":12.3,"num":"1","texto":"compressão correta","sub":"opcional","marca":"check|x","tm":13.0,"foco":[12,14],"valor":"R$ 350"}],
 "botao":{"t":..,"texto":".."}}  tempos em segundos da base; t<ini = já está na tela"""
import sys, math, subprocess, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from cores import paleta
c=json.load(open(sys.argv[1])); W,H=1080,1920; FF=os.path.expanduser('~/.local/bin/ffmpeg'); INI,DUR=c['ini'],c['dur']; N=int(round(DUR*30))
FT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','fontes','')
def anton(s): return ImageFont.truetype(FT+'Anton-Regular.ttf',s)
def marker(s): return ImageFont.truetype(FT+'PermanentMarker-Regular.ttf',s)
def inter(s,w=800):
    f=ImageFont.truetype(FT+'Inter.ttf',s)
    try:
        ax=f.get_variation_axes(); f.set_variation_by_axes([w if 'eight' in str(a.get('name')) else a['default'] for a in ax])
    except Exception: pass
    return f
globals().update(paleta(c.get('paleta')))
def mola(t): return 0 if t<=0 else 1 if t>=1.2 else 1-math.exp(-6.5*t)*math.cos(6.5*t)
def cabe(fn,txt,s,larg):
    f=fn(s)
    while f.getlength(txt)>larg and s>20: s-=2; f=fn(s)
    return f
CW=c.get('larg',900); CH=c.get('alt',158); PAD=40
def cartao(it,ativo,m,risco):
    im=Image.new('RGBA',(CW+2*PAD,CH+2*PAD),(0,0,0,0)); so=Image.new('L',im.size,0); ImageDraw.Draw(so).rounded_rectangle([PAD,PAD+12,PAD+CW,PAD+CH+12],radius=38,fill=170); so=so.filter(ImageFilter.GaussianBlur(14)); im.paste(SOMBRA+(255,),(0,0),so)
    d=ImageDraw.Draw(im); fundo=CREME if ativo else APAGADO; tx=INK if ativo else CLARO
    d.rounded_rectangle([PAD,PAD,PAD+CW,PAD+CH],radius=38,fill=fundo+(255,),outline=(OURO if ativo else BORDA)+(255,),width=6 if ativo else 3)
    x=PAD+34; cy=PAD+CH//2; R=50
    if it.get('num'):
        d.ellipse([x,cy-R,x+2*R,cy+R],fill=(PINK if ativo else VIO)+(255,))
        if it['num']=='+': [d.rounded_rectangle(b,radius=6,fill=(255,255,255)) for b in ([x+R-26,cy-6,x+R+26,cy+6],[x+R-6,cy-26,x+R+6,cy+26])]
        else: d.text((x+R,cy-2),it['num'],font=anton(64),fill=(255,255,255),anchor='mm')
        x+=2*R+30
    dir_=PAD+CW-34
    if it.get('marca'): dir_-=104
    if it.get('valor'):
        f=cabe(anton,it['valor'],62,360); d.text((dir_,cy),it['valor'],font=f,fill=(PINK if ativo else OURO),anchor='rm'); vx=dir_-f.getlength(it['valor']); dir_=vx-24
        if risco>0: d.line([(vx-10,cy+10),(vx-10+(f.getlength(it['valor'])+20)*risco,cy-12)],fill=XIS,width=11)
    if it.get('sub'):
        f=cabe(inter,it['texto'],TB,dir_-x); d.text((x,cy-26),it['texto'],font=f,fill=tx,anchor='lm'); f=cabe(lambda s:inter(s,600),it['sub'],36,dir_-x); d.text((x,cy+34),it['sub'],font=f,fill=SUB if ativo else SUBCLARO,anchor='lm')
    else:
        f=cabe(inter,it['texto'],TB,dir_-x); d.text((x,cy),it['texto'],font=f,fill=tx,anchor='lm')
    if it.get('marca') and m>0:
        mx=PAD+CW-84; r=int(46*min(1.15,m)); col=PINK if it['marca']=='check' else XIS; d.ellipse([mx-r,cy-r,mx+r,cy+r],fill=col+(255,)); q=r/46
        if it['marca']=='check': d.line([(mx-20*q,cy+1*q),(mx-5*q,cy+17*q),(mx+22*q,cy-16*q)],fill=(255,255,255),width=int(12*q)+1,joint='curve')
        else:
            for a,b in ((1,1),(1,-1)): d.line([(mx-17*q,cy-17*q*b),(mx+17*q,cy+17*q*b)],fill=(255,255,255),width=int(12*q)+1)
    return im
def cab():
    im=Image.new('RGBA',(W,330),(0,0,0,0)); d=ImageDraw.Draw(im); g=c.get('grande'); p=c.get('pequena')
    if p: d.text((W//2,50),p,font=cabe(marker,p,62,900),fill=(255,255,255),anchor='mm',stroke_width=5,stroke_fill=INK)
    if g:
        f=cabe(anton,g,170,940); m=Image.new('L',im.size,0); md=ImageDraw.Draw(m); md.text((W//2,190),g,font=f,fill=255,anchor='mm'); d.text((W//2,190),g,font=f,fill=INK,anchor='mm',stroke_width=9,stroke_fill=INK)
        gr=np.zeros((330,W,3),'uint8'); y=np.clip((np.arange(330)-110)/160,0,1)[:,None]; gr[:]=(np.array(O0)*(1-y)+np.array(O1)*y)[:,None,:]; im.paste(Image.fromarray(gr),(0,0),m)
    return im
TB=min([54]+[cabe(inter,i['texto'],58,CW-(34+(130 if i.get('num') else 0)+34+(104 if i.get('marca') else 0)+((cabe(anton,i['valor'],62,360).getlength(i['valor'])+24) if i.get('valor') else 0))).size for i in c['itens']]); CAB=cab(); Y0=c.get('y',600); PS=c.get('passo',182)
def botao(txt,n):
    f=cabe(lambda s:inter(s,800),txt,56,820); w=int(f.getlength(txt))+130; h=150; im=Image.new('RGBA',(w+120,h+120),(0,0,0,0)); so=Image.new('L',im.size,0); ImageDraw.Draw(so).rounded_rectangle([60,72,60+w,72+h],radius=75,fill=190); im.paste(SOMBRA+(255,),(0,0),so.filter(ImageFilter.GaussianBlur(16))); d=ImageDraw.Draw(im)
    d.rounded_rectangle([60,60,60+w,60+h],radius=75,fill=PINK+(255,),outline=(255,255,255,255),width=5); d.text((60+w//2,60+h//2),txt,font=f,fill=(255,255,255),anchor='mm'); return im
rd=subprocess.Popen([FF,'-v','error','-ss',str(INI),'-t',str(DUR+.3),'-i',c['base'],'-an','-vf','fps=30,scale=540:960,gblur=sigma=9,scale=1080:1920','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
wr=subprocess.Popen([FF,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-crf','15','-pix_fmt','yuv420p',c['saida']],stdin=subprocess.PIPE); ult=None; BT=botao(c['botao']['texto'],0) if c.get('botao') else None
for n in range(N):
    b=rd.stdout.read(W*H*3); ult=b if len(b)==W*H*3 else ult; t=INI+n/30
    im=Image.fromarray((np.frombuffer(ult,'uint8').reshape(H,W,3).astype(float)*.36+np.array(INK)*.42).clip(0,255).astype('uint8'))
    im.paste(CAB,(0,Y0-CH//2-340+c.get('dy',0)),CAB)
    for i,it in enumerate(c['itens']):
        e=mola((t-it['t'])/.5) if it['t']>INI-.01 else 1
        if e<=0: continue
        fo=it.get('foco'); at=fo[0]<=t<fo[1] if fo else it.get('ativo',True); tm=it.get('tm'); m=0 if tm is None else (1 if tm<INI else mola((t-tm)/.4)); tr=it.get('tr'); ri=0 if tr is None else min(1,max(0,(t-tr)/.3))
        ca=cartao(it,at,m,ri); s=(1.045 if at and fo else 1)*(.82+.18*e); ca=ca.resize((int(ca.width*s),int(ca.height*s)),Image.LANCZOS)
        if e<1: ca.putalpha(ca.split()[3].point(lambda v:int(v*min(1,max(0,e*1.4)))))
        im.paste(ca,((W-ca.width)//2,int(Y0+i*PS-ca.height/2+(1-e)*70)),ca)
    if BT is not None:
        e=mola((t-c['botao']['t'])/.5)
        if e>0:
            s=(.7+.3*e)*(1+.03*math.sin((t-c['botao']['t'])*7)); bb=BT.resize((int(BT.width*s),int(BT.height*s)),Image.LANCZOS); by=c['botao'].get('y',1000); im.paste(bb,((W-bb.width)//2,int(by-bb.height/2)),bb)
            d=ImageDraw.Draw(im); ay=by+150+16*math.sin((t-c['botao']['t'])*9); k=.9
            for q in (0,62): d.line([(W/2-54,ay+q),(W/2,ay+q+48),(W/2+54,ay+q)],fill=OURO,width=20,joint='curve')
    wr.stdin.write(im.tobytes())
wr.stdin.close(); wr.wait(); rd.kill()
