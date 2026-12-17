"""Junta as partes prontas num vídeo só, sem recomprimir a imagem e com o som contínuo.
Uso: juntar.py saida.mp4 parte-01.mp4 parte-02.mp4 ... [cartao.mp4]
Arquivo sem som (cartão final) ganha silêncio. Todas as partes têm de sair do `montar` com as mesmas opções; se uma for
diferente, ela é recomprimida nas mesmas opções antes. As partes nunca são alteradas. No fim confere duração e sincronia."""
import subprocess, sys, os, shutil, tempfile
B=os.path.expanduser('~/.local/bin/'); F,P=[(B+x if os.path.exists(B+x) else shutil.which(x)) for x in ('ffmpeg','ffprobe')]
if len(sys.argv)<4: sys.exit(__doc__)
saida,V=os.path.abspath(sys.argv[1]),[os.path.abspath(v) for v in sys.argv[2:]]
if saida in V: sys.exit('a saída não pode ser uma das partes')
def sonda(v,*a): return subprocess.check_output([P,'-v','error',*a,'-of','csv=p=0',v]).decode().strip().strip(',')
def cabeca(v): return subprocess.check_output([P,'-v','error','-select_streams','v','-show_entries','stream=extradata_hash','-show_data_hash','md5','-of','csv=p=0',v]).decode().strip()
with tempfile.TemporaryDirectory(dir=os.path.dirname(saida)) as T:
    ref=cabeca(V[0]); U=[]
    for i,v in enumerate(V):
        if cabeca(v)!=ref:
            n=f'{T}/r{i}.mp4'; print('recomprimindo',os.path.basename(v)); subprocess.run([F,'-v','error','-y','-i',v,'-an','-vf','fps=30,setsar=1,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','19','-video_track_timescale','15360',n],check=True)
            if cabeca(n)!=ref: sys.exit(f'{v}: formato diferente das outras partes mesmo recomprimida')
            U.append(n)
        else: U.append(v)
    q=[int(sonda(u,'-select_streams','v','-count_packets','-show_entries','stream=nb_read_packets')) for u in U]
    open(f'{T}/l.txt','w').write(''.join("file '"+u.replace("'","'\\''")+"'\n" for u in U))
    subprocess.run([F,'-v','error','-y','-f','concat','-safe','0','-i',f'{T}/l.txt','-map','0:v','-an','-c','copy','-video_track_timescale','15360',f'{T}/v.mp4'],check=True)
    a=[];fc=''
    for i,(v,n) in enumerate(zip(V,q)):
        d=n/30
        if not sonda(v,'-select_streams','a','-show_entries','stream=index'): fc+=f'anullsrc=r=48000:cl=stereo,atrim=0:{d:.6f}[a{i}];'; continue
        a+=['-i',v]; fc+=f'[{len(a)//2-1}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad,atrim=0:{d:.6f},asetpts=N/SR/TB,afade=in:d=0.005,afade=out:st={d-.005:.6f}:d=0.005[a{i}];'
    fc+=''.join(f'[a{i}]' for i in range(len(V)))+f'concat=n={len(V)}:v=0:a=1[s]'
    subprocess.run([F,'-v','error','-y',*a,'-filter_complex',fc,'-map','[s]','-c:a','aac','-b:a','192k',f'{T}/a.m4a'],check=True)
    subprocess.run([F,'-v','error','-y','-i',f'{T}/v.mp4','-i',f'{T}/a.m4a','-map','0:v','-map','1:a','-c','copy','-movflags','+faststart',f'{T}/f.mp4'],check=True); shutil.move(f'{T}/f.mp4',saida)
t=0
for v,n in zip(V,q): print(f'{int(t//60)}:{t%60:05.2f}  {os.path.basename(v)}'); t+=n/30
dv,da=(float(sonda(saida,'-select_streams',s,'-show_entries','stream=duration')) for s in 'va'); print(f'total {int(dv//60)}:{dv%60:05.2f} · imagem {dv:.2f} s, som {da:.2f} s', 'OK' if abs(dv-da)<.05 and abs(dv-sum(q)/30)<.05 else 'ERRO: duração não bate')
