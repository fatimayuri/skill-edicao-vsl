"""Cores das animações, lidas da paleta do cliente (o mesmo .json do plano)."""
import json, sys
def paleta(arq):
    if not arq: sys.exit('falta "paleta": o .json com as cores da marca do cliente')
    p=json.load(open(arq)); h=lambda x: tuple(int(x[i:i+2],16) for i in (1,3,5)); mis=lambda a,b,k: tuple(int(a[i]*(1-k)+b[i]*k) for i in range(3))
    g=[h(x) for x in p['cores']['forte']['grade']]; ink,vio=h(p['fundo'][1]),h(p['fundo'][0]); br=(255,255,255)
    return dict(INK=ink,VIO=vio,PLUM=mis(ink,vio,.5),PINK=h(p['sublinhado']),OURO=g[1],O0=g[0],O1=g[2],ROSA=h(p['marca']),XIS=h(p['x']),CREME=mis(br,g[1],.12),
                APAGADO=mis(vio,ink,.25),BORDA=mis(vio,br,.2),CLARO=mis(br,vio,.12),SUB=mis(vio,br,.15),SUBCLARO=mis(br,vio,.28),SOMBRA=mis(ink,(0,0,0),.75))
