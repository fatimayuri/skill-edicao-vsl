"""Cria os três efeitos sonoros da skill do zero (sem gravação de terceiros). Uso: sons.py [pasta]"""
import sys, os, wave, numpy as np
R=48000; D=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','sfx'); g=np.random.default_rng(7)
def t(s): return np.arange(int(R*s))/R
def faixa(x,lo,hi):
    f=np.fft.rfft(x); h=np.fft.rfftfreq(len(x),1/R); f*=1/(1+(lo/np.maximum(h,1))**4)/(1+(h/hi)**4); return np.fft.irfft(f,len(x))
def grava(n,x,pico):
    k=int(.004*R); x=x.copy(); x[:k]*=np.linspace(0,1,k); x[-k:]*=np.linspace(1,0,k); x=x/np.abs(x).max()*pico
    w=wave.open(os.path.join(D,n+'.wav'),'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((x*32767).astype('<i2').tobytes()); w.close()
a=t(.18); f=320+520*np.exp(-a*45); grava('pop',np.sin(2*np.pi*np.cumsum(f)/R)*np.exp(-a*32)+.12*faixa(g.normal(size=len(a)),1500,6000)*np.exp(-a*120),.7)
a=t(.5); u=a/.5; n=g.normal(size=len(a)); p=np.sin(np.pi*u**.8)**2; grava('whoosh',(faixa(n,250,1100)*(1-u)+faixa(n,700,3800)*u*.9)*p,.55)
a=t(.9); f=48+95*np.exp(-a*22); grava('impact',np.tanh(2.2*np.sin(2*np.pi*np.cumsum(f)/R)*np.exp(-a*5.5))+.35*faixa(g.normal(size=len(a)),80,900)*np.exp(-a*26),.5)
