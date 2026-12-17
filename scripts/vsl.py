#!/usr/bin/env python3
"""Editor de VSL vertical (1080x1920) no padrão medido na VSL de referência. Um arquivo, oito comandos:

  vsl.py conferir                                   o que falta neste computador
  vsl.py transcrever bruto.mp4 [--modelo small]     bruto.palavras.json + bruto.roteiro.md (frases com tempo)
  vsl.py regua bruto.mp4 [--ini 0 --fim 60]         folha com grade, para medir onde ficam o rosto e o queixo
  vsl.py decupar takes.json base.mp4                junta os takes escolhidos e tira as pausas
  vsl.py planejar base.mp4 plano.json               rascunho do plano, com destaques sugeridos
  vsl.py montar plano.json [--ate 120] [--de 0]     renderiza (só refaz os pedaços que mudaram)
  vsl.py medir video.mp4 [--ate 120]                ritmo, pausas e volume contra a referência + folha de quadros

  vsl.py revisar plano.json [video.mp4]             folha com um quadro de cada efeito + legendas escritas

Formato de takes.json e plano.json: references/plano.md
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, unicodedata, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
FONTES, SFX = AQUI / "assets/fontes", AQUI / "assets/sfx"
W, H, FPS, SR = 1080, 1920, 30, 48000
LEGENDA_Y = 1095
os.environ["PATH"] = str(Path.home() / ".local/bin") + os.pathsep + os.environ["PATH"]

PALETAS = AQUI / "assets/paletas"
APELIDOS = {"laranja": "forte", "amarelo": "forte", "vermelho": "negativo", "verde": "positivo", "rosa": "alerta"}  # nomes antigos
TEMA = {}
NIVEIS = {"medio": 1.0, "perto": 1.18, "fechado": 1.42, "muito-fechado": 1.65}
CICLO = ["medio", "fechado", "perto", "muito-fechado", "medio", "perto", "fechado"]
IMAGENS = (".png", ".jpg", ".jpeg", ".webp", ".heic", ".heif", ".bmp")
CLIMAS = ("pb", "escuro", "roxo", "camera")


def morre(m):
    sys.exit("ERRO: " + m)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def usa_paleta(nome, raiz="."):
    """Cores da marca: nome em assets/paletas ou caminho de um .json ao lado do plano."""
    op = [PALETAS / f"{nome}.json", caminho(raiz, nome)]
    arq = next((p for p in op if p.is_file()), None)
    if not arq:
        morre(f"paleta “{nome}” não existe (tem: {', '.join(sorted(p.stem for p in PALETAS.glob('*.json')))})")
    TEMA.clear(); TEMA.update(le(arq)); TEMA["nome_curto"] = nome


def cor_de(nome):
    nome = APELIDOS.get(nome, nome)
    if nome not in TEMA["cores"]:
        morre(f"cor desconhecida: {nome} (use {', '.join(TEMA['cores'])})")
    c = TEMA["cores"][nome]
    return [rgb(x) for x in c["grade"]], rgb(c["contorno"]) if c.get("contorno") else None


def roda(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True)
    if r.returncode:
        morre(f"{cmd[0]} falhou: " + r.stderr.decode(errors="replace")[-1500:])
    return r


def le(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        morre(f"não achei {p}")
    except json.JSONDecodeError as e:
        morre(f"{p} não é JSON válido: linha {e.lineno}, {e.msg}")


def grava(p, d):
    Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def caminho(raiz, p):
    p = Path(os.path.expanduser(str(p)))
    return p if p.is_absolute() else Path(raiz) / p


def sonda(p):
    if not Path(p).exists():
        morre(f"não achei o arquivo {p}")
    d = json.loads(roda(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p]).stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    out = {"dur": float(d["format"].get("duration", 0) or 0), "audio": any(s["codec_type"] == "audio" for s in d["streams"])}
    if v:
        rot = next((abs(int(float(x["rotation"]))) for x in v.get("side_data_list", []) if "rotation" in x), 0)
        w, h = v["width"], v["height"]
        if rot in (90, 270):
            w, h = h, w
        out.update(w=w, h=h, transfer=v.get("color_transfer", ""),
                   imagem=v["codec_name"] in ("png", "mjpeg", "webp", "bmp") and out["dur"] < 0.1)
    return out


def tempo(x):
    if isinstance(x, (int, float)):
        return float(x)
    t = 0.0
    for p in str(x).split(":"):
        t = t * 60 + float(p)
    return t


def mmss(t):
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9%$]+", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def grava_wav(p, y):
    import numpy as np
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())


def pcm(src, ini=0.0, dur=None, sr=SR, vel=1.0):
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{ini:.4f}"] + (["-t", f"{dur:.4f}"] if dur else [])
    cmd += ["-i", src, "-vn", *(["-af", f"atempo={vel}"] if vel != 1 else []), "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]  # atempo não afina a voz
    return np.frombuffer(roda(cmd).stdout, np.int16).astype(np.float32) / 32768


# ------------------------------------------------------------ transcrever
def frases(pal):
    out, cur = [], []
    for i, w in enumerate(pal):
        cur.append(w)
        prox = pal[i + 1] if i + 1 < len(pal) else None
        if not prox or w["w"][-1:] in ".?!" or prox["ini"] - w["fim"] > 0.9 or len(cur) > 40:
            out.append({"ini": cur[0]["ini"], "fim": cur[-1]["fim"], "texto": " ".join(x["w"] for x in cur)})
            cur = []
    return out


def roteiro_md(pal, destino, titulo):
    ls = [f"# {titulo}", ""] + [f"- `{mmss(f['ini'])} → {mmss(f['fim'])}` {f['texto']}" for f in frases(pal)]
    Path(destino).write_text("\n".join(ls) + "\n", encoding="utf-8")


def transcrever(a):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        morre("falta o faster-whisper neste Python. Rode: vsl.py conferir")
    src = Path(a.video)
    au = pcm(src, sr=16000)
    if not len(au):
        morre("o vídeo não tem áudio")
    m = WhisperModel(a.modelo, device="cpu", compute_type="int8", cpu_threads=max(2, (os.cpu_count() or 4) - 1))
    segs, _ = m.transcribe(au, language=a.idioma, beam_size=a.feixe, vad_filter=True, word_timestamps=True)
    pal = []
    for s in segs:
        for w in s.words or []:
            if pal and w.word[:1] not in (" ", "") and w.word.strip():  # sem espaço antes: continua a palavra ("pós" + "-parto")
                pal[-1]["w"] += w.word.strip(); pal[-1]["fim"] = round(float(w.end), 3)
            elif w.word.strip():
                pal.append({"w": w.word.strip(), "ini": round(float(w.start), 3), "fim": round(float(w.end), 3)})
        print(f"  {mmss(s.end)} de {mmss(len(au) / 16000)}", file=sys.stderr, flush=True)
    base = a.saida or src.with_suffix("")
    grava(f"{base}.palavras.json", {"palavras": pal, "modelo": a.modelo})
    roteiro_md(pal, f"{base}.roteiro.md", src.name)
    print(f"{len(pal)} palavras -> {base}.palavras.json e {base}.roteiro.md")


def regua(a):
    """8 quadros do take com uma grade de 0 a 1: é só ler onde fica o rosto e o queixo."""
    from PIL import Image, ImageDraw
    import io
    ft = fonte("Inter.ttf", 15, "Bold")

    def grade(im):
        w, h = im.size; d = ImageDraw.Draw(im)
        for k in range(1, 10):
            d.line([(k * w / 10, 0), (k * w / 10, h)], fill=(255, 170, 0), width=1); d.line([(0, k * h / 10), (w, k * h / 10)], fill=(0, 170, 255), width=1)
            d.text((k * w / 10 + 2, 2), f".{k}", font=ft, fill=(255, 170, 0)); d.text((2, k * h / 10 + 1), f".{k}", font=ft, fill=(0, 170, 255))
        return im
    out = a.saida or str(Path(a.video).with_suffix("")) + ".regua.jpg"
    if Path(a.video).suffix.lower() in IMAGENS:
        abre_imagem(a.video, 1000, 1400).convert("RGB").save(out); grade(Image.open(out)).save(out, quality=90); print(f"régua: {out} (laranja = x, azul = y)"); return
    inf = sonda(a.video); ini = tempo(a.ini); fim = min(tempo(a.fim), inf["dur"]) if a.fim else inf["dur"]; w = 340; h = int(w * inf["h"] / inf["w"])
    folha = Image.new("RGB", (w * 4 + 30, (h + 10) * 2))
    for i in range(8):
        t = ini + (fim - ini) * (i + 0.5) / 8
        im = Image.open(io.BytesIO(roda(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", a.video, "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "image2pipe", "-c:v", "png", "-"]).stdout)).convert("RGB")
        folha.paste(grade(im), ((i % 4) * (w + 10), (i // 4) * (h + 10)))
    folha.save(out, quality=88); print(f"régua: {out} (laranja = x, azul = y)")


# ------------------------------------------------------------ decupar
def fala_mask(x):
    """True = fala, em janelas de 10 ms. O limiar se adapta ao take, porque o ruído do lugar muda."""
    import numpy as np
    hop = SR // 100; n = len(x) // hop
    db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-10))
    sp = float(np.median(db[db > np.percentile(db, 40)])); nf = float(np.percentile(db, 10))
    fala = np.convolve((db > nf + 0.33 * (sp - nf)).astype(float), np.ones(3), "same") > 0
    i = 0
    while i < n:
        if not fala[i]:
            i += 1; continue
        j = i
        while j < n and fala[j]:
            j += 1
        if j - i < 45 and db[i:j].max() < sp - 5:  # respiro: curto e fraco
            fala[i:j] = False
        i = j
    return fala


def pedacos(x, words, pausa_max, resto, resto_frase):
    """Trechos (em quadros) que ficam, sem as pausas. words com tempo relativo ao take."""
    import numpy as np
    fala = fala_mask(x); on = np.where(fala)[0]; total = int(len(x) / SR * FPS)
    if not len(on):
        return [(0, total)]
    a, b = on[0] / 100, (on[-1] + 1) / 100
    sil, s = [], None
    for i in range(on[0], on[-1] + 1):
        if not fala[i] and s is None:
            s = i
        elif fala[i] and s is not None:
            sil.append((s / 100, i / 100)); s = None
    out, cur = [], max(0, a - 0.07)
    for g0, g1 in sil:
        if g1 - g0 <= pausa_max:
            continue
        # palavra fraca que o limiar não viu: não corta em cima dela
        if any(g0 + 0.15 < w["ini"] < g1 - 0.15 and w["fim"] - w["ini"] < 1.2 for w in words):
            continue
        prev = [w for w in words if w["fim"] <= g0 + 0.15]
        r = resto_frase if prev and prev[-1]["w"][-1:] in ".?!" else resto
        out.append((cur, g0 + r * 0.55)); cur = g1 - r * 0.45
    out.append((cur, min(len(x) / SR, b + 0.12)))
    q = [(round(i * FPS), min(round(f * FPS), total)) for i, f in out]
    return [(i, f) for i, f in q if f - i >= 2]


def filtro_cor(info):
    """Vídeo HDR do iPhone vira cor normal; sem isso sai lavado."""
    if info.get("transfer") in ("arib-std-b67", "smpte2084"):
        return "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,"
    return ""


def acha_rostos(video, por_s=2.0, ini=0.0, dur=None):
    """No Mac, o próprio sistema acha rosto e queixo. Devolve [[t, x, y, queixo, largura], ...]; vazio fora do Mac."""
    if sys.platform != "darwin" or not shutil.which("swiftc"):
        return []
    fonte_sw = Path(__file__).with_name("rosto.swift"); cache = Path.home() / ".cache/edicao-vsl"; cache.mkdir(parents=True, exist_ok=True)
    prog = cache / f"rosto-{hashlib.sha1(fonte_sw.read_bytes()).hexdigest()[:12]}"
    if not prog.exists() and subprocess.run(["swiftc", "-O", str(fonte_sw), "-o", str(prog)], capture_output=True).returncode:
        return []
    with tempfile.TemporaryDirectory() as d:
        roda(["ffmpeg", "-v", "error", "-hwaccel", "videotoolbox", "-ss", f"{ini:.3f}", *(["-t", f"{dur:.3f}"] if dur else []), "-i", video, "-an",
              "-vf", f"fps={por_s}:start_time=0,scale=540:-2", "-q:v", "3", f"{d}/%06d.jpg"])
        r = subprocess.run([str(prog), d], capture_output=True, text=True)
    out = []
    for l in r.stdout.splitlines():
        n, *v = l.split()
        if len(v) == 4:
            out.append([round((int(n[:6]) - 0.5) / por_s, 3)] + [float(x) for x in v])
    return out


def mediana(l):
    l = sorted(l); return l[len(l) // 2]


def arruma_tempos(x, ws):
    """A transcrição às vezes põe a palavra no meio do silêncio. Aqui ela volta para a fala a que pertence."""
    import numpy as np
    fala = fala_mask(x); n = len(fala); hop = SR // 100
    db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-10)); piso = float(np.percentile(db, 10))
    sil, s = [], None
    for i in range(n + 1):
        v = i < n and not fala[i]
        if v and s is None:
            s = i
        elif not v and s is not None:
            if i - s >= 18 and np.percentile(db[s:i], 80) < piso + 9:  # silêncio de verdade, não palavra dita baixinho
                sil.append((s / 100, i / 100))
            s = None
    for k, w in enumerate(ws):
        for g0, g1 in sil:
            if g0 - 0.06 <= w["ini"] < g1 - 0.02:
                livre = ws[k - 1]["fim"] if k else 0.0
                if g0 - livre > 0.22:  # tem fala sem dono antes do silêncio: é desta palavra
                    w["ini"] = livre + 0.02; w["fim"] = g0 + 0.04
                elif g0 + 0.02 <= w["ini"] or w["fim"] > g1:
                    w["ini"] = g1; w["fim"] = max(w["fim"], g1 + 0.12)
            elif w["ini"] < g0 < w["fim"]:
                w["fim"] = max(w["ini"] + 0.05, g0 + 0.04)
    for a, b in zip(ws, ws[1:]):
        b["ini"] = max(b["ini"], a["ini"] + 0.03); b["fim"] = max(b["fim"], b["ini"] + 0.05)
    return ws


def aceleracao():
    """No Mac o chip de vídeo faz a base umas 4 vezes mais rápido; fora dele, vai pelo processador."""
    if sys.platform == "darwin" and "h264_videotoolbox" in roda(["ffmpeg", "-hide_banner", "-encoders"]).stdout.decode():
        return ["-hwaccel", "videotoolbox"], ["-c:v", "h264_videotoolbox", "-q:v", "78"]
    return [], ["-c:v", "libx264", "-preset", "veryfast", "-crf", "15"]


def decupar(a):
    import numpy as np
    dec, enc = aceleracao()
    takes = le(a.takes); raiz = Path(a.takes).resolve().parent; saida = Path(a.base).resolve()
    if isinstance(takes, dict):
        takes = takes["takes"]
    if not takes:
        morre("a lista de takes está vazia")
    tmp = saida.parent / (saida.stem + "-pedacos"); tmp.mkdir(parents=True, exist_ok=True)
    arqs = [caminho(raiz, t["arquivo"]) for t in takes]; infos = [sonda(p) for p in arqs]
    for p, i in zip(arqs, infos):
        if not i["audio"] or "w" not in i:
            morre(f"{p} precisa ter imagem e áudio")
    # a base guarda a sobra de resolução da gravação (até 1620 de largura): é dela que sai o rosto fechado nítido
    bw = min(1620, max(1080, min(int(min(i["w"], i["h"] * 9 / 16)) for i in infos)))
    bw = bw // 18 * 18; bh = bw * 16 // 9
    print(f"base em {bw}x{bh}" + ("" if bw >= 1500 else "  (gravação sem sobra de resolução: o zoom fica limitado para não borrar)"))
    partes, audio, pal, emendas, blocos, n = [], [], [], [], [], 0
    for k, (t, p, inf) in enumerate(zip(takes, arqs, infos)):
        ini = tempo(t.get("ini", 0)); fim = min(tempo(t.get("fim", inf["dur"])), inf["dur"])
        if fim - ini < 0.3:
            morre(f"take {k + 1}: o fim ({fim}) precisa vir depois do começo ({ini})")
        vel = float(t.get("velocidade", a.velocidade)); x = pcm(p, ini, fim - ini, vel=vel)  # daqui em diante tudo é no tempo já acelerado
        pj = caminho(raiz, t["palavras"]) if t.get("palavras") else p.with_suffix(".palavras.json")
        if not pj.exists():
            morre(f"falta a transcrição de {p.name}: rode vsl.py transcrever antes")
        ws = [{"w": w["w"], "ini": (w["ini"] - ini) / vel, "fim": (w["fim"] - ini) / vel} for w in le(pj)["palavras"]
              if w["ini"] >= ini - 0.05 and w["fim"] <= fim + 0.15]
        ws = arruma_tempos(x, ws)
        fica = [(0, int((fim - ini) / vel * FPS))] if t.get("manter_pausas") else pedacos(x, ws, a.pausa_max, a.pausa, a.pausa_frase)
        rosto = t.get("rosto"); n0 = n
        if not rosto:  # mede sozinho numa amostra do take
            am = acha_rostos(p, min(2.0, 24 / (fim - ini)), ini, fim - ini); rosto = [mediana([r[c] for r in am]) for c in (1, 2, 3)] if am else [0.5, 0.38]
            if not am:
                print(f"  AVISO: não achei o rosto no take {k + 1}: meça com 'regua' e ponha o campo rosto no takes.json")
        for j, (f0, f1) in enumerate(fica):
            alvo = (f1 - f0) * SR // FPS; seg = x[f0 * SR // FPS:f1 * SR // FPS].copy()
            if len(seg) < alvo:
                seg = np.pad(seg, (0, alvo - len(seg)))
            r1, r2 = int(.008 * SR), int(.015 * SR)
            if len(seg) > r1 + r2:
                seg[:r1] *= np.linspace(0, 1, r1); seg[-r2:] *= np.linspace(1, 0, r2)
            audio.append(seg)
            prox = fica[j + 1][0] if j + 1 < len(fica) else 10 ** 9
            for w in ws:
                c = (w["ini"] + w["fim"]) / 2 * FPS
                if f0 <= c < f1 or f1 <= c < prox or (j == 0 and c < f0):
                    i_ = min(max(w["ini"] * FPS, f0), f1 - 1) - f0 + n; f_ = min(max(w["fim"] * FPS, f0), f1) - f0 + n
                    pal.append({"w": w["w"], "ini": round(i_ / FPS, 3), "fim": round(max(f_, i_ + 1.5) / FPS, 3)})
            n += f1 - f0; emendas.append(round(n / FPS, 4))
        blocos.append({"nome": t.get("bloco", f"take {k + 1}"), "ini": round(n0 / FPS, 4), "fim": round(n / FPS, 4), "rosto": rosto,
                       "zoom_max": t.get("zoom_max", round(min(1.65, max(1.2, bw / 1080 * 1.1)), 2))})
        corte = (f"crop='min(iw,ih*9/16)':'min(ih,iw*16/9)':'clip({rosto[0]}*iw-ow/2,0,iw-ow)':'(ih-oh)/2',"
                 f"scale={bw}:{bh}:flags=lanczos,setsar=1")
        # depois do recorte, o x do rosto muda quando a gravação é deitada
        larg = min(1.0, inf["h"] * 9 / 16 / inf["w"])
        esq = min(max(rosto[0] - larg / 2, 0), 1 - larg); blocos[-1]["rosto"] = [round((rosto[0] - esq) / larg, 4), rosto[1]]
        if len(rosto) > 2:
            blocos[-1]["queixo"] = rosto[2]
        for g in range(0, len(fica), 60):
            grupo = fica[g:g + 60]; a0, a1 = grupo[0][0], grupo[-1][1]; qtd = sum(f - i for i, f in grupo)
            sel = "+".join(f"between(n,{i - a0},{f - a0 - 1})" for i, f in grupo)
            alvo = tmp / f"t{k:03d}_{g:04d}.mp4"; marca = alvo.with_suffix(".chave")
            chave = hashlib.sha1(json.dumps([str(p), p.stat().st_mtime, ini, a0, sel, corte, enc, vel]).encode()).hexdigest()
            if not (alvo.exists() and marca.exists() and marca.read_text() == chave):
                vf = (f"setpts=(PTS-STARTPTS)/{vel},fps={FPS}:start_time=0,tpad=stop_mode=clone:stop_duration=1,select='{sel}',setpts=N/{FPS}/TB,"
                      f"{corte},{filtro_cor(inf)}format=yuv420p")
                roda(["ffmpeg", "-v", "error", "-y", *dec, "-ss", f"{ini + a0 / FPS * vel:.4f}", "-t", f"{(a1 - a0) / FPS * vel + 0.3:.4f}", "-i", p, "-an",
                      "-vf", vf, "-frames:v", qtd, "-r", FPS, *enc, "-g", "30",
                      "-video_track_timescale", "15360", alvo])
                marca.write_text(chave)
            partes.append(alvo)
        print(f"  {k + 1}/{len(takes)} {blocos[-1]['nome']}: {mmss(fim - ini)} -> {mmss((n - n0) / FPS)}", flush=True)
    grava_wav(tmp / "voz.wav", np.concatenate(audio))
    (tmp / "lista.txt").write_text("".join(f"file '{x.name}'\n" for x in partes))
    roda(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", tmp / "lista.txt", "-i", tmp / "voz.wav", "-map", "0:v", "-map", "1:a",
          "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", saida])
    grava(saida.with_suffix(".palavras.json"), {"palavras": pal})
    grava(saida.with_suffix(".base.json"), {"blocos": blocos, "emendas": emendas[:-1], "quadros": n, "largura": bw, "altura": bh, "velocidade": a.velocidade})
    roteiro_md(pal, saida.with_suffix(".roteiro.md"), saida.name)
    rostos = acha_rostos(saida); fixos = [(b["ini"], b["fim"]) for b, t in zip(blocos, takes) if t.get("rosto_fixo")]
    rostos = [r for r in rostos if not any(i <= r[0] < f for i, f in fixos)]
    d_ = le(saida.with_suffix(".base.json")); d_["rostos"] = rostos; grava(saida.with_suffix(".base.json"), d_)
    print(f"rosto achado em {len(rostos)} pontos (2 por segundo)" if rostos else "AVISO: rosto automático indisponível; vale o campo rosto de cada take")
    d = sonda(saida)["dur"]
    if abs(d - n / FPS) > 0.15:
        morre(f"a base saiu com {d:.2f} s e devia ter {n / FPS:.2f} s")
    print(f"base pronta: {saida} ({mmss(n / FPS)}, {len(emendas) - 1} emendas). Leia {saida.with_suffix('.roteiro.md').name}")


# ------------------------------------------------------------ planejar
ALERTA = {"nunca", "nada", "nenhum", "nenhuma", "cuidado", "atencao", "pare", "errado", "perigo"}
NUM = re.compile(r"^(r?\$?\d[\d.,]*%?|\d+x)$", re.I)


def planejar(a):
    base = Path(a.base); pal = le(base.with_suffix(".palavras.json"))["palavras"]; b = le(base.with_suffix(".base.json"))
    if Path(a.plano).exists() and not a.sobrescrever:
        morre(f"{a.plano} já existe (use --sobrescrever para refazer do zero)")
    dest, ult = [], -9.0
    for i, w in enumerate(pal[:-1]):
        limpo = w["w"].strip(".,!?;:")
        if w["ini"] - ult < 5:
            continue
        if NUM.match(limpo) and w["w"][-1:] not in ".!?":
            q, cor = f"{limpo} {pal[i + 1]['w'].strip('.,!?;:')}", "forte"
        elif norm(limpo) in ALERTA:
            q, cor = limpo, "negativo"
        else:
            continue
        dest.append({"quando": q, "perto_de": round(w["ini"], 1), "grande": q.upper(), "cor": cor, "sugestao": True}); ult = w["ini"]
    grava(a.plano, {"paleta": a.paleta, "base": os.path.relpath(base.resolve(), Path(a.plano).resolve().parent), "saida": base.stem.replace("-base", "") + "-editada.mp4",
                    "cadencia": 2.3, "som": True, "correcoes": {}, "destaques": dest, "apoio": [], "telas": [], "climas": [], "segurar": []})
    print(f"{a.plano}: {len(dest)} destaques sugeridos (só números e alertas: revise um por um, o resto é decisão sua)")
    print("blocos: " + "; ".join(f"{x['nome']} {mmss(x['ini'])}-{mmss(x['fim'])}" for x in b["blocos"]))


# ------------------------------------------------------------ desenho
def fonte(nome, tam, peso=None):
    from PIL import ImageFont
    f = ImageFont.truetype(str(FONTES / nome), tam)
    if peso:
        f.set_variation_by_name(peso)
    return f


def texto_img(txt, ft, grad=None, sombra=10, contorno=None, grosso=0):
    """Uma linha de texto (degradê horizontal, sombra). Devolve a imagem e a margem em volta da letra."""
    from PIL import Image, ImageDraw, ImageFilter
    x0, y0, x1, y1 = ft.getbbox(txt); m = sombra * 3 + 4 + grosso; w, h = x1 - x0 + 2 * m, y1 - y0 + 2 * m
    mask = Image.new("L", (w, h)); ImageDraw.Draw(mask).text((m - x0, m - y0), txt, font=ft, fill=255); letra = mask
    if contorno and grosso:
        mask = Image.new("L", (w, h)); ImageDraw.Draw(mask).text((m - x0, m - y0), txt, font=ft, fill=255, stroke_width=grosso)
    if grad:
        faixa = Image.new("RGB", (3, 1)); faixa.putdata(grad); cor = faixa.resize((w, h), Image.BILINEAR).convert("RGBA")
    else:
        cor = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    out = Image.new("RGBA", (w, h)); s = Image.new("RGBA", (w, h), rgb(TEMA.get("sombra", "#000000")) + (0,))
    s.putalpha(mask.filter(ImageFilter.GaussianBlur(sombra)).point(lambda v: int(v * 0.75))); out.alpha_composite(s)
    s.putalpha(mask.point(lambda v: int(v * 0.5))); d = max(2, sombra // 3); out.alpha_composite(s, (d, d))
    if contorno and grosso:
        b = Image.new("RGBA", (w, h), contorno + (255,)); b.putalpha(mask); out.alpha_composite(b)
    cor.putalpha(letra); out.alpha_composite(cor)
    return out, m


def cabe(txt, nome, tam, larg, peso=None):
    while tam > 24:
        f = fonte(nome, tam, peso); b = f.getbbox(txt)
        if b[2] - b[0] <= larg:
            return f
        tam = int(tam * 0.95)
    return fonte(nome, 24, peso)


def em_linhas(txt):
    if "\n" in txt:
        return txt.split("\n")
    ps = txt.split()
    if len(txt) <= 13 or len(ps) < 2:
        return [txt]
    k = min(range(1, len(ps)), key=lambda i: abs(len(" ".join(ps[:i])) - len(" ".join(ps[i:]))))
    return [" ".join(ps[:k]), " ".join(ps[k:])]


def desenha_destaque(d):
    """Palavra forte em degradê + linha pequena à mão, coladas uma na outra."""
    from PIL import Image
    grad, cont = cor_de(d.get("cor", "forte")); tam = int(d.get("tamanho", 190)); grosso = max(3, tam // 26) if cont else 0
    itens = [texto_img(l, cabe(l, "Anton-Regular.ttf", tam, 900), grad, 11, cont, grosso) for l in em_linhas(d["grande"].upper())]
    if d.get("pequena"):
        p = texto_img(d["pequena"], cabe(d["pequena"], "PermanentMarker-Regular.ttf", int(tam * 0.36), 820), None, 8, rgb(TEMA["sombra"]), 4)
        itens = [p] + itens if d.get("pequena_pos", "cima") == "cima" else itens + [p]
    alt = [i.height - 2 * m for i, m in itens]; gap = 14 + grosso; M = max(m for _, m in itens)
    w = max(i.width - 2 * m for i, m in itens) + 2 * M; h = sum(alt) + gap * (len(itens) - 1) + 2 * M
    out = Image.new("RGBA", (w, h)); y = M
    for (im, m), a in zip(itens, alt):
        out.alpha_composite(im, ((w - im.width) // 2, y - m)); y += a + gap
    return out, M


def anima_entrada(im, pasta, quadros=7):
    """Sai do desfoque encolhendo até o tamanho final (0,23 s)."""
    from PIL import Image, ImageFilter
    pasta.mkdir(parents=True, exist_ok=True); cw, ch = (int(im.width * 1.3) + 1) & ~1, (int(im.height * 1.3) + 1) & ~1
    for q in range(quadros):
        e = 1 - (1 - (q + 1) / quadros) ** 3; f = im
        if q < quadros - 1:
            s = 1 + 0.28 * (1 - e)
            f = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(14 * (1 - e)))
            f.putalpha(f.getchannel("A").point(lambda v, e=e: int(v * min(1, 0.25 + e))))
        c = Image.new("RGBA", (cw, ch)); c.alpha_composite(f, ((cw - f.width) // 2, (ch - f.height) // 2))
        c.save(pasta / f"{q:03d}.png", compress_level=1)
    return cw, ch


def fundo_tela():
    import numpy as np
    from PIL import Image
    y, x = np.mgrid[0:H, 0:W]; r = np.clip(np.hypot((x - W / 2) / (W * 0.85), (y - H / 2) / (H * 0.62)), 0, 1)[..., None]
    return Image.fromarray((np.array(rgb(TEMA["fundo"][0])) * (1 - r) + np.array(rgb(TEMA["fundo"][1])) * r).astype("uint8")).convert("RGBA")


def legivel(p):
    """Foto HEIC do iPhone vira PNG numa cópia à parte; o original não muda."""
    p = Path(p)
    if p.suffix.lower() not in (".heic", ".heif"):
        return p
    cache = Path.home() / ".cache/edicao-vsl"; cache.mkdir(parents=True, exist_ok=True)
    out = cache / f"{p.stem}-{hashlib.sha1(f'{p.resolve()}{p.stat().st_mtime}'.encode()).hexdigest()[:10]}.png"
    if not out.exists():
        if not shutil.which("sips"):
            morre(f"{p.name} é foto HEIC: converta para JPG antes")
        roda(["sips", "-s", "format", "png", p, "--out", out])
    return out


def abre_imagem(p, lw, lh):
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(legivel(p))).convert("RGBA"); e = min(lw / im.width, lh / im.height)
    return im.resize((int(im.width * e), int(im.height * e)), Image.LANCZOS)


def quadros_tela(t, raiz, pasta, dur):
    """Tela cheia no fundo da marca: prova, pilar ou contador. O último quadro congela até o fim da tela."""
    from PIL import ImageDraw
    pasta.mkdir(parents=True, exist_ok=True); fundo = fundo_tela(); VERM = rgb(TEMA["sublinhado"])

    def salva(im, i):
        im.convert("RGB").save(pasta / f"{i:03d}.png", compress_level=1)

    if t["tipo"] == "prova":
        im = abre_imagem(caminho(raiz, t["arquivo"]), 940, 1250); ox, oy = (W - im.width) // 2, (H - im.height) // 2; tit = None
        if t.get("grande"):
            tit, M = desenha_destaque({"tamanho": 120, **t}); oy = max(oy, 250 + tit.height - 2 * M + 40)
        marcas = t.get("sublinhar", []); n = 8 + 8 * len(marcas) + (4 if t.get("seta") else 0)
        for q in range(n):
            c = fundo.copy(); c.alpha_composite(im, (ox, oy + int(60 * (1 - min(1, (q + 1) / 8)) ** 3)))
            if tit:
                c.alpha_composite(tit, ((W - tit.width) // 2, 250 - M))
            dr = ImageDraw.Draw(c)
            for k, (x0, y, x1) in enumerate(marcas):
                p = min(1, max(0, (q - 7 - 8 * k) / 8))
                if p:
                    yy = oy + y * im.height; dr.line([(ox + x0 * im.width, yy), (ox + (x0 + (x1 - x0) * p) * im.width, yy)], fill=VERM, width=7)
            if t.get("seta") and q >= n - 3:
                x, y = ox + t["seta"][0] * im.width, oy + t["seta"][1] * im.height
                dr.line([(min(W - 30, x + 190), y - 90), (x + 10, y - 5)], fill=VERM, width=13)
                dr.line([(x + 66, y + 12), (x, y), (x + 40, y - 56)], fill=VERM, width=13, joint="curve")
            salva(c, q)
    elif t["tipo"] == "pilar":
        d, M = desenha_destaque({"tamanho": 170, **t}); ic = abre_imagem(caminho(raiz, t["arquivo"]), 760, 820) if t.get("arquivo") else None
        y = 560 if ic else (H - d.height) // 2 + M
        for q in range(9):
            c = fundo.copy(); p = 1 - (1 - (q + 1) / 9) ** 3; c.alpha_composite(d, ((W - d.width) // 2, int(y - M + 70 * (1 - p))))
            if ic:
                c.alpha_composite(ic, ((W - ic.width) // 2, int(min(H - 120, y + d.height - 2 * M + 60 + 160 * (1 - p)))))
            salva(c, q)
    else:  # contador
        de, ate = float(t.get("de", 0)), float(t["ate_numero"]); n = max(8, int(min(1.2, dur * 0.6) * FPS))
        txt = lambda v: t.get("prefixo", "") + f"{round(v):,}".replace(",", ".") + t.get("sufixo", "")
        f = cabe(txt(max(de, ate)), "Anton-Regular.ttf", 300, 900); grad, cont = cor_de(t.get("cor", "forte"))
        pq = texto_img(t["pequena"], cabe(t["pequena"], "PermanentMarker-Regular.ttf", 84, 860), None, 8) if t.get("pequena") else None
        for q in range(n):
            i, m = texto_img(txt(de + (ate - de) * (1 - (1 - (q + 1) / n) ** 3)), f, grad, 12, cont, 9 if cont else 0)
            c = fundo.copy(); c.alpha_composite(i, ((W - i.width) // 2, 900 - i.height // 2))
            if pq:
                c.alpha_composite(pq[0], ((W - pq[0].width) // 2, 900 + i.height // 2 - m - pq[1] + 34))
            salva(c, q)


def png_x(p):
    from PIL import Image, ImageDraw
    c = Image.new("RGBA", (760, 760)); d = ImageDraw.Draw(c)
    for a, b in (((62, 62), (698, 698)), ((698, 62), (62, 698))):
        d.line([a, b], fill=rgb(TEMA["x"]) + (235,), width=112)
    c.save(p)


def png_camera(p):
    from PIL import Image, ImageDraw
    c = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(c); b = (255, 255, 255, 225)
    for x, y, sx, sy in ((60, 190, 1, 1), (W - 60, 190, -1, 1), (60, H - 190, 1, -1), (W - 60, H - 190, -1, -1)):
        d.line([(x + 110 * sx, y), (x, y), (x, y + 110 * sy)], fill=b, width=7)
    d.ellipse((90, 232, 122, 264), fill=(235, 30, 40, 255)); d.text((140, 222), "REC", font=fonte("Inter.ttf", 42, "Bold"), fill=b)
    d.ellipse((W // 2 - 85, H - 350, W // 2 + 85, H - 180), outline=b, width=8)
    d.ellipse((W // 2 - 66, H - 331, W // 2 + 66, H - 199), fill=(240, 90, 110, 235))
    c.save(p)


def png_legenda(txt, p, alt):
    """Todas as legendas com a mesma linha de base, para o texto não pular de uma para a outra."""
    from PIL import Image
    ft = cabe(txt, "Inter.ttf", 52, 900, "Bold"); im, m = texto_img(txt, ft, None, 7); ag = ft.getbbox("Ag")
    topo = alt // 2 - (ag[1] + ag[3]) // 2 + ft.getbbox(txt)[1] - m
    c = Image.new("RGBA", (W, alt + 200)); c.alpha_composite(im, ((W - im.width) // 2, max(0, topo + 100)))
    c.crop((0, 100, W, 100 + alt)).save(p, compress_level=1)


# ------------------------------------------------------------ plano
class Linha:
    """Acha a frase na fala e devolve o instante: o efeito entra na palavra, não num segundo chutado."""

    def __init__(self, pal):
        self.pal = pal
        self.seq = [(norm(w["w"]), i) for i, w in enumerate(pal) if norm(w["w"])]

    def acha(self, frase, perto=None, depois=-1.0):
        alvo = [norm(x) for x in frase.split() if norm(x)]; casos = []
        for k in range(len(self.seq) - len(alvo) + 1 if alvo else 0):
            i, f = self.seq[k][1], self.seq[k + len(alvo) - 1][1]
            if [x for x, _ in self.seq[k:k + len(alvo)]] == alvo and self.pal[i]["ini"] >= depois:
                casos.append((self.pal[i]["ini"], self.pal[f]["fim"]))
        if not casos:
            return None
        return min(casos, key=lambda c: abs(c[0] - tempo(perto))) if perto is not None else casos[0]

    def janela(self, ev, nome, folga, total):
        if "quando" in ev:
            c = self.acha(ev["quando"], ev.get("perto_de"))
            if not c:
                raise LookupError(f"{nome}: a fala “{ev['quando']}” não está na transcrição")
            t0, t1 = c
        elif "t" in ev:
            t0 = t1 = tempo(ev["t"])
        else:
            raise LookupError(f"{nome}: falta “quando” (a fala) ou “t” (o segundo)")
        tf = t1
        if "ate" in ev:
            c = self.acha(ev["ate"], depois=t0)
            if not c:
                raise LookupError(f"{nome}: o fim “{ev['ate']}” não aparece depois de {mmss(t0)}")
            t1 = c[1]
        elif "dur" in ev:
            t1 = t0 + float(ev["dur"])
        else:
            t1 += folga
        if t0 >= total:
            raise LookupError(f"{nome}: {mmss(t0)} passa do fim do vídeo")
        return max(0, t0 - 0.03), min(total, t1), min(total, tf)


def enquadrar(pal, base, plano, segura, total, grandes=()):
    """Troca o enquadramento perto da cadência, de preferência em emenda ou fim de frase (disfarça o corte)."""
    viradas = [b["ini"] for b in base["blocos"][1:]]; cand = {t: 0.0 for t in base["emendas"]}
    for w, p in zip(pal, pal[1:]):
        cand.setdefault(round(p["ini"] - 0.03, 3), 0.1 if w["w"][-1:] in ".?!" else 0.35 if w["w"][-1:] in ",;:" else 0.9)
    ts = sorted(cand); cortes, t, k = [(0.0, CICLO[0])], 0.0, 0
    while t < total - 0.8:
        bloco = next((b for b in base["blocos"] if b["ini"] <= t + 0.01 < b["fim"]), base["blocos"][-1])
        c = float(plano.get("cadencia_por_bloco", {}).get(bloco["nome"], plano.get("cadencia", 2.3)))
        vira = min((v for v in viradas if v > t + 0.02), default=None); lim = vira if vira is not None else total
        ops = [x for x in ts if t + c * 0.55 <= x <= min(t + c * 1.5, lim - 0.6)]
        if vira is not None and (vira <= t + c * 1.2 or not ops):
            t, k = vira, 0
        elif ops:
            t, k = min(ops, key=lambda x: abs(x - t - c) / c + cand[x] * 0.6), k + 1
        else:
            t, k = t + c, k + 1
        if t >= total - 0.3:
            break
        cortes.append((t, CICLO[k % len(CICLO)]))
    for s0, s1, nv in sorted(segura):  # enquanto ela mostra algo, ninguém mexe no quadro
        dentro = [c for c in cortes if s0 <= c[0] <= s1]; antes = [c for c in cortes if c[0] < s0]
        ult = (dentro or antes)[-1][1]; cortes = [c for c in cortes if c not in dentro] + [(s0, nv)]
        if s1 < total - 0.3:
            cortes.append((s1, ult if ult != nv else "perto"))
        cortes.sort()
    q = []
    for t, nv in cortes:
        f = round(t * FPS)
        if q and f <= q[-1][0] + 5:
            q[-1] = (q[-1][0], nv)
        elif not q or q[-1][1] != nv or any(abs(t - v) < 0.02 for v in viradas):
            q.append((f, nv))
    out = []
    for i, (f, nv) in enumerate(q):  # com texto grande na tela o rosto não fecha, senão a letra cai na boca
        fim = q[i + 1][0] if i + 1 < len(q) else total * FPS
        if nv in ("fechado", "muito-fechado") and any(a * FPS < fim - 2 and b * FPS > f + 2 for a, b in grandes):
            nv = "perto"
        vira = any(abs(f / FPS - v) < 0.03 for v in viradas)
        if out and out[-1][1] == nv and not vira and not any(abs(f / FPS - x) < 0.03 for s in segura for x in s[:2]):
            nv = "medio" if nv != "medio" else "perto"  # dois iguais seguidos não são troca
        out.append((f, nv))
    return out


def legendas(pal, grandes, total, viradas=()):
    """1 a 3 palavras por vez, quebrando na pontuação e na pausa. Nenhuma palavra some: ou está no texto grande, ou na legenda."""
    def junta(ws):
        out, cur = [], []
        for i, w in enumerate(ws):
            cur.append(w); prox = ws[i + 1] if i + 1 < len(ws) else None; txt = " ".join(x["w"] for x in cur)
            vira = next((v for v in viradas if cur[0]["ini"] < v <= (prox["ini"] + 0.06 if prox else 1e9)), None)  # entrou ou saiu tela cheia
            if not prox or vira is not None or len(cur) == 3 or w["w"][-1:] in ".?!,;:" or prox["ini"] - w["fim"] > 0.3 or len(txt) + len(prox["w"]) > 18:
                fim = cur[-1]["fim"] + 0.3; out.append([cur[0]["ini"], max(cur[0]["ini"] + 0.1, min(fim, vira)) if vira else fim, txt]); cur = []
        return out
    # trechos livres entre um texto grande e outro. O texto grande segura a tela só até 0,45 s depois da fala dele
    trechos, t = [], 0.0
    for a, b, f in grandes:
        trechos.append((t, a)); t = max(t, min(b, f + 0.45))
    trechos.append((t, total)); out = []
    for k, (a, b) in enumerate(trechos):
        corte = grandes[k - 1][2] if k else -1.0; ws = [w for w in pal if corte < (w["ini"] + w["fim"]) / 2 <= b + 0.02]
        g = junta(ws); r = []
        if k and b - a < 0.35 * len(g):  # sem espaço depois do texto grande: a legenda entra no pé da tela com ele ainda no ar
            a = min(a, corte)
        for i, l in enumerate(g):  # quem atrasou por causa do texto grande alcança a fala em seguida
            ini = max(l[0], a, r[-1][1] if r else a); prox = g[i + 1][0] if i + 1 < len(g) else b
            r.append([ini, min(b, max(ini + 0.3, min(l[1], prox))), l[2]])
        i = len(r) - 1
        while i >= 0:  # curta demais para ler: cola na vizinha
            if r[i][1] - r[i][0] < 0.28 and len(r) > 1:
                o = i - 1 if i else 1; x, y = r[min(i, o)], r[max(i, o)]
                r[min(i, o)] = [min(x[0], y[0]), max(x[1], y[1]), f"{x[2]} {y[2]}"]; del r[max(i, o)]; i = min(i, len(r))
            i -= 1
        out += [l for l in r if l[1] - l[0] > 0.02]
    return out


def sem_mostrar(P):
    """Palavras ditas que não estão nem na legenda nem no texto grande."""
    falta = []
    for w in P["pal"]:
        m = (w["ini"] + w["fim"]) / 2; n = norm(w["w"])
        if n and not any(a <= m < b for a, b in P.get("mudo", [])) and not any(l[0] - 1.2 <= m <= l[1] + 0.6 and n in [norm(x) for x in l[2].split()] for l in P["LG"]) and \
           not any(d["t0"] - 0.6 <= m <= d["t1"] + 0.3 and n in [norm(x) for x in (d["grande"] + " " + d.get("pequena", "")).split()] for d in P["D"]):
            falta.append(f"{w['w']} ({mmss(w['ini'])})")
    return falta


def corrige(pal, correcoes):
    """Troca palavra ou frase inteira mantendo a pontuação do fim. Texto vazio apaga."""
    regras = [([norm(x) for x in k.split() if norm(x)], v) for k, v in correcoes.items()]; out, i = [], 0
    while i < len(pal):
        for alvo, v in sorted(regras, key=lambda r: -len(r[0])):
            if alvo and [norm(w["w"]) for w in pal[i:i + len(alvo)]] == alvo:
                fim = re.search(r"[.,!?;:]+$", pal[i + len(alvo) - 1]["w"]); novo = v.split(); a, b = pal[i]["ini"], pal[i + len(alvo) - 1]["fim"]
                for q, x in enumerate(novo):
                    out.append({"w": x + (fim.group(0) if fim and q == len(novo) - 1 else ""), "ini": round(a + (b - a) * q / len(novo), 3), "fim": round(a + (b - a) * (q + 1) / len(novo), 3)})
                i += len(alvo); break
        else:
            out.append(dict(pal[i])); i += 1
    return out


def ler_plano(pp):
    raiz = pp.parent; plano = le(pp)
    if not plano.get("paleta"):
        morre("o plano precisa do campo “paleta” (as cores da marca do cliente): um .json no formato de assets/paletas/referencia.json")
    usa_paleta(plano["paleta"], raiz); bp = caminho(raiz, plano["base"])
    base = le(bp.with_suffix(".base.json")); pal = le(bp.with_suffix(".palavras.json"))["palavras"]
    total = base["quadros"] / FPS; erros, av = [], []; corr = corrige(pal, plano.get("correcoes", {})); L, L2 = Linha(pal), Linha(corr)

    def lista(chave, nome, folga=0.0):
        r = []
        for i, ev in enumerate(plano.get(chave, [])):
            try:
                try:
                    t0, t1, tf = L.janela(ev, f"{nome} {i + 1}", folga, total)
                except LookupError:
                    t0, t1, tf = L2.janela(ev, f"{nome} {i + 1}", folga, total)  # também vale citar a fala já corrigida
                r.append({**ev, "t0": t0, "t1": t1, "tf": tf})
            except LookupError as e:
                erros.append(str(e))
        r.sort(key=lambda e: e["t0"])
        for x, y in zip(r, r[1:]):  # dois do mesmo tipo não se atropelam
            if y["t0"] < x["t1"]:
                x["t1"] = max(x["t0"] + 0.2, y["t0"])
        return r

    pal = corr
    D, A, T = lista("destaques", "destaque", 0.45), lista("apoio", "apoio", 0.6), lista("telas", "tela", 0.8)
    C, S = lista("climas", "clima"), lista("segurar", "segurar")
    for e in A:
        p = caminho(raiz, e.get("arquivo", "")); e["p"] = str(p)
        if not p.is_file():
            erros.append(f"apoio “{e.get('quando', e.get('t'))}”: não achei o arquivo {p}")
        else:
            e["p"] = str(legivel(p)); e["info"] = sonda(e["p"])
    for e in T:
        if e.get("tipo") not in ("prova", "pilar", "contador"):
            erros.append(f"tela em {mmss(e['t0'])}: tipo “{e.get('tipo')}” não existe (use prova, pilar ou contador)"); continue
        falta = [c for c in {"prova": ["arquivo"], "pilar": ["grande"], "contador": ["ate_numero"]}[e["tipo"]] if c not in e]
        if falta:
            erros.append(f"tela {e['tipo']} em {mmss(e['t0'])}: falta {', '.join(falta)}")
        if e.get("arquivo") and not caminho(raiz, e["arquivo"]).is_file():
            erros.append(f"tela em {mmss(e['t0'])}: não achei o arquivo {e['arquivo']}")
        if e["tipo"] == "prova" and e["t1"] - e["t0"] < 3:
            av.append(f"prova em {mmss(e['t0'])} fica só {e['t1'] - e['t0']:.1f} s: não dá tempo de ler (uns 4 s)")
    for e in C:
        if e.get("tipo") not in CLIMAS:
            erros.append(f"clima em {mmss(e['t0'])}: tipo “{e.get('tipo')}” não existe (use {', '.join(CLIMAS)})")
    for d in D:
        d["t1"] = min(total, max(d["t1"], d["t0"] + 0.6))
        dito = {norm(w["w"]) for w in pal if d["t0"] - 1.5 < w["ini"] < d["t1"] + 1.0}
        fora = [x for x in (d.get("grande", "") + " " + d.get("pequena", "")).split() if norm(x) and norm(x) not in dito]
        if not d.get("grande"):
            erros.append(f"destaque em {mmss(d['t0'])}: falta “grande”")
        if APELIDOS.get(d.get("cor", "forte"), d.get("cor", "forte")) not in TEMA["cores"]:
            erros.append(f"destaque em {mmss(d['t0'])}: cor “{d['cor']}” não existe (use {', '.join(TEMA['cores'])})")
        if fora and d.get("grande") and not d.get("livre"):
            av.append(f"destaque em {mmss(d['t0'])} escreve o que não foi dito ali: {' '.join(fora)}")
    if erros:
        morre("corrija o plano:\n  - " + "\n  - ".join(erros))
    seg = [(e["t0"], e["t1"], e.get("nivel", "medio")) for e in S]
    seg += [(d["t0"], d["t1"], "medio") for d in D if d.get("pos") == "topo" and not any(a <= d["t0"] < b for a, b, _ in seg)]
    if any(nv not in NIVEIS for _, _, nv in seg):
        morre(f"nível de “segurar” desconhecido (use {', '.join(NIVEIS)})")
    grandes = [(d["t0"], d["t1"], d["tf"]) for d in D]
    P = dict(raiz=raiz, plano=plano, bp=bp, base=base, total=total, D=D, A=A, T=T, C=C, S=S, av=av, pal=pal,
                Q=enquadrar(pal, base, plano, seg, total, [(d["t0"], d["t1"]) for d in D if d.get("pos") != "topo"]), LG=legendas(pal, grandes, total, sorted(x for e in T for x in (e["t0"], e["t1"]))))
    # o vídeo de apoio que já traz a fala escrita (depoimento animado) dispensa a legenda: "sem_legenda": true
    P["mudo"] = [(e["t0"], e["t1"]) for e in A if e.get("sem_legenda")]
    P["LG"] = [l for l in P["LG"] if not any(a <= (l[0] + l[1]) / 2 < b for a, b in P["mudo"])]
    falta = sem_mostrar(P)
    if falta:
        av.append("palavra dita que não aparece escrita: " + ", ".join(falta[:15]))
    return P


# ------------------------------------------------------------ montar
def zoom_expr(q, base, a, b):
    """zoom, x e y por quadro para o zoompan. Troca seca, sem deslizar."""
    z, x, y = [], [], []
    for i, (f, nv) in enumerate(q):
        g = q[i + 1][0] if i + 1 < len(q) else base["quadros"]
        if f >= b or g <= a:
            continue
        zm, px, py, _ = quadro_em(base, f, g, nv); f = max(f, a)
        z.append((f - a, f"{zm:.4f}")); x.append((f - a, f"{px:.5f}*iw")); y.append((f - a, f"{py:.5f}*ih"))

    def junta(l):
        s = l[-1][1]
        for i in range(len(l) - 2, -1, -1):
            s = f"if(lt(in,{l[i + 1][0]}),{l[i][1]},{s})"
        return s
    return junta(z), junta(x), junta(y)


def rosto_em(base, t0, t1):
    """Rosto no intervalo: [x, y, queixo, largura, quanto se mexe]. Automático; sem detecção, o medido no take."""
    v = [r for r in base.get("rostos", []) if t0 - 0.3 <= r[0] <= t1 + 0.3]
    if v:
        x = mediana([r[1] for r in v]); return [x, mediana([r[2] for r in v]), mediana([r[3] for r in v]), mediana([r[4] for r in v]), max(abs(r[1] - x) for r in v)]
    bl = next((k for k in base["blocos"] if k["ini"] <= t0 + 0.01 < k["fim"]), base["blocos"][-1])
    return [bl["rosto"][0], bl["rosto"][1], bl.get("queixo", bl["rosto"][1] + 0.14), 0.0, 0.0]


def quadro_em(base, f0, f1, nv):
    """(zoom, x, y, altura do queixo na tela em pixels) de um trecho com o mesmo enquadramento."""
    tt = f0 / FPS + 0.01; bl = next((k for k in base["blocos"] if k["ini"] <= tt < k["fim"]), base["blocos"][-1])
    fx, fy, q, larg, mexe = rosto_em(base, f0 / FPS, f1 / FPS); z = min(NIVEIS[nv], bl["zoom_max"])
    if larg:  # rosto já grande ou que anda no quadro: fecha menos, para não cortar
        z = max(1.0, min(z, 0.82 / larg, 0.5 / (mexe + larg * 0.5)))
    x, y = (min(max(c, 0), 1 - 1 / z) for c in (fx - 0.5 / z, fy - 0.40 / z))
    return z, x, y, (q - y) * z * H


def queixo_px(P, t0, t1):
    """Ponto mais baixo do queixo na tela entre t0 e t1. Zero se uma imagem de apoio cobre o rosto nesse trecho."""
    if any(e["t0"] - 0.1 <= t0 and e["t1"] >= t0 + 0.7 * (t1 - t0) for e in P["A"]) and t1 - t0 > 0.1:
        return 0
    Q, fim = P["Q"], P["base"]["quadros"]; r = []
    for i, (f, nv) in enumerate(Q):
        g = Q[i + 1][0] if i + 1 < len(Q) else fim
        if f < t1 * FPS and g > t0 * FPS:
            z, _, y, q = quadro_em(P["base"], f, g, nv); r.append(q)
            # quem abaixa a cabeça no meio da frase: vale o ponto mais baixo, não o do meio
            r += [(v[3] - y) * z * H for v in P["base"].get("rostos", []) if max(t0, f / FPS) - 0.25 <= v[0] <= min(t1, g / FPS) + 0.25]
    return max(r) if r else 0


def altura_legenda(P, t):
    """Centro da legenda: no pé da tela quando há tela cheia ou texto grande; senão, logo abaixo do queixo, igual no bloco todo."""
    if any(e["t0"] - 0.02 <= t < e["t1"] for e in P["T"]) or any(d["t0"] <= t < d["t1"] - 0.02 for d in P["D"] if d.get("pos") != "topo"):
        return 1660
    baixa = [e["legenda_y"] for e in P["S"] if "legenda_y" in e and e["t0"] - 0.02 <= t < e["t1"]]  # quem mostra algo na altura do peito: a legenda desce só ali
    if baixa and not any(e["t0"] - 0.02 <= t < e["t1"] for e in P["A"]):
        return int(baixa[0])
    if "legenda_y" in P["plano"]:
        return int(P["plano"]["legenda_y"])
    cache = P.setdefault("_ly", {}); bl = next((k for k in P["base"]["blocos"] if k["ini"] <= t + 0.01 < k["fim"]), P["base"]["blocos"][-1])
    if bl["ini"] not in cache:
        qs = sorted(queixo_px(P, f / FPS + 0.01, f / FPS + 0.02) for f, _ in P["Q"] if bl["ini"] - 0.02 <= f / FPS < bl["fim"])
        cache[bl["ini"]] = int(min(1420, max(LEGENDA_Y, (qs[int(len(qs) * 0.9)] if qs else 0) + 70)))
    return cache[bl["ini"]]


def escurece(forca):
    """Apaga a luz mantendo a cor da cena (luz e cor caem juntas)."""
    k = 1 - forca; return f"lutyuv=y='16+(val-16)*{k:.3f}':u='128+(val-128)*{k:.3f}':v='128+(val-128)*{k:.3f}'"


def entre(f0, f1):
    """Janela de um efeito, em quadros [f0, f1). Vai por tempo: o contador 'n' do ffmpeg adianta quando a fila enche e o efeito pisca."""
    return f"between(t,{(f0 - 0.5) / FPS:.5f},{(f1 - 0.5) / FPS:.5f})"


def pedaco(P, pasta, k, a, b, crf, preset):
    """Renderiza os quadros [a, b) com tudo por cima. Tempos locais = quadro - a."""
    from PIL import Image
    raiz, bp, ta, tb = P["raiz"], P["bp"], a / FPS, b / FPS
    D, A, T, C = ([e for e in P[c] if e["t0"] < tb - 0.02 and e["t1"] > ta + 0.02] for c in "DATC")
    lg = [l for l in P["LG"] if l[0] < tb - 0.01 and l[1] > ta + 0.01]; z, x, y = zoom_expr(P["Q"], P["base"], a, b)
    mt = lambda p: os.path.getmtime(p)
    ly = [[0, altura_legenda(P, max(ta, lg[0][0]) + 0.01)]] if lg else [[0, LEGENDA_Y]]
    for l in lg[1:]:  # só muda de altura na entrada de uma legenda nova
        h = altura_legenda(P, l[0] + 0.01)
        if h != ly[-1][1]:
            ly.append([round(l[0] * FPS) - a, h])
    chave = hashlib.sha1(json.dumps([a, b, TEMA, D, A, T, C, lg, z, x, y, crf, preset, ly, [queixo_px(P, d["t0"], d["t1"]) for d in D], mt(bp), mt(__file__), [mt(e["p"]) for e in A],
                                     [mt(caminho(raiz, t["arquivo"])) for t in T if t.get("arquivo")]], sort_keys=True).encode()).hexdigest()[:16]
    alvo = pasta / f"p{k:04d}_{chave}.mp4"
    if alvo.exists():
        return alvo, False
    for velho in pasta.glob(f"p{k:04d}_*.mp4"):
        velho.unlink()
    tmp = pasta / f"tmp{k:04d}"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()  # sobra de montagem interrompida atrapalha
    ent = ["-ss", f"{max(0, (a - 0.4) / FPS):.5f}", "-t", f"{(b - a) / FPS + 0.5:.4f}", "-i", bp]; st = {"cur": "v0", "ni": 1, "nv": 0}
    fc = [f"[0:v]setpts=N/{FPS}/TB,zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS},setsar=1,format=yuv420p[v0]"]

    def quadros(e):
        return max(0, round(e["t0"] * FPS) - a), min(b, round(e["t1"] * FPS)) - a

    def passo(f):
        st["nv"] += 1; fc.append(f"[{st['cur']}]{f}[v{st['nv']}]"); st["cur"] = f"v{st['nv']}"

    def entra(args, filtro):
        ent.extend(args); i = st["ni"]; st["ni"] += 1; fc.append(f"[{i}:v]{filtro}[s{i}]"); return f"s{i}"

    def sobre(lab, xy, f0, f1):
        st["nv"] += 1
        fc.append(f"[{st['cur']}][{lab}]overlay={xy}:enable='{entre(f0, f1)}':eof_action=repeat:format=auto[v{st['nv']}]")
        st["cur"] = f"v{st['nv']}"

    def sequencia(d, e, f0):
        n = len(list(d.glob("*.png"))); ini = min(max(0, a - round(e["t0"] * FPS)), n - 1)  # continua de onde o pedaço anterior parou
        return entra(["-framerate", FPS, "-start_number", ini, "-i", d / "%03d.png"], f"setpts=PTS-STARTPTS+{f0}/{FPS}/TB")

    def parado(p, f0):
        return entra(["-i", p], f"setpts=PTS-STARTPTS+{f0}/{FPS}/TB")

    for e in A:
        f0, f1 = quadros(e); pulo = max(0, ta - e["t0"]); inf = e["info"]; fx = e.get("foco", [0.5, 0.5]); d = (f1 - f0) / FPS
        zz = max(1.0, float(e.get("zoom", 1)))
        cob = f"crop='min(iw,ih*9/16)/{zz}':'min(ih,iw*16/9)/{zz}':'clip({fx[0]}*iw-ow/2,0,iw-ow)':'clip({fx[1]}*ih-oh/2,0,ih-oh)'"
        if inf.get("imagem"):  # foto: aproximação lenta, para não parecer parada
            nt = max(1, round((e["t1"] - e["t0"]) * FPS))
            lab = entra(["-i", e["p"]], f"{cob},scale=2160:3840:flags=lanczos,zoompan=z='1.02+{float(e.get('aproxima', 0.10))}*(on+{round(pulo * FPS)})/{nt}':x='(iw-iw/zoom)/2':"
                        f"y='(ih-ih/zoom)/2':d={f1 - f0 + 2}:s={W}x{H}:fps={FPS},setsar=1,format=yuv420p,setpts=PTS-STARTPTS+{f0}/{FPS}/TB")
        else:
            i0 = tempo(e.get("ini", 0)) + pulo; i0 = i0 if i0 < inf["dur"] - 0.2 else i0 % max(0.5, inf["dur"] - 0.2)
            volta = ["-stream_loop", "-1"] if inf["dur"] - i0 < d + 0.1 else []
            lab = entra([*volta, "-ss", f"{i0:.3f}", "-t", f"{d + 0.3:.3f}", "-i", e["p"]],
                        f"fps={FPS},{cob},scale={W}:{H}:flags=lanczos,{filtro_cor(inf)}setsar=1,format=yuv420p,setpts=PTS-STARTPTS+{f0}/{FPS}/TB")
        sobre(lab, "0:0", f0, f1)
    for e in C:
        f0, f1 = quadros(e); q = f":enable='{entre(f0, f1)}'"
        if e["tipo"] in ("pb", "camera"):
            passo("hue=s=0" + q)
        elif e["tipo"] == "escuro":
            passo(escurece(float(e.get("forca", 0.6))) + q)
        else:
            passo("lutyuv=y='val*0.82+12':u='val*0.78+42':v='val*0.78+35'" + q)
        if e["tipo"] == "camera":
            png_camera(tmp / "cam.png"); sobre(parado(tmp / "cam.png", f0), "0:0", f0, f1)
    for i, e in enumerate(T):
        f0, f1 = quadros(e); p = tmp / f"tela{i}"; quadros_tela(e, raiz, p, e["t1"] - e["t0"]); sobre(sequencia(p, e, f0), "0:0", f0, f1)
    for i, e in enumerate(D):
        f0, f1 = quadros(e); cy = {"topo": 330, "centro": 1010, "baixo": 1390}.get(e.get("pos", "baixo"), e.get("pos"))
        if not isinstance(cy, (int, float)):
            morre(f"posição desconhecida: {cy} (use topo, centro, baixo ou a altura em pixels)")
        if e.get("escurecer"):
            passo(f"{escurece(0.6)}:enable='{entre(f0, f1)}'")
        p = tmp / f"d{i}"; im, M = desenha_destaque(e); meia = im.height / 2 - M; cw, ch = anima_entrada(im, p)
        if e.get("pos", "baixo") in ("baixo", "centro"):  # nunca em cima da boca
            qx = queixo_px(P, e["t0"], e["t1"]); sobra = 1600 - (qx + 30)
            if 2 * meia > sobra > 0:  # não cabe embaixo do queixo: diminui a letra em vez de tapar a boca
                im, M = desenha_destaque({**e, "tamanho": int(e.get("tamanho", 190) * max(0.55, sobra / (2 * meia)))}); meia = im.height / 2 - M
                shutil.rmtree(p); cw, ch = anima_entrada(im, p)
            cy = int(min(1600 - meia, max(cy, qx + 30 + meia)))
            if e.get("x"):
                lado = int(min(700, max(2 * meia + 130, 2 * (cy - qx) - 10)))
        else:
            lado = 560
        if e.get("x"):
            png_x(tmp / "x.png"); fx = min(f1 - 1, f0 + 5)
            sobre(entra(["-i", tmp / "x.png"], f"scale={int(lado * 1.15)}:{lado},setpts=PTS-STARTPTS+{fx}/{FPS}/TB"), f"(W-w)/2:{cy}-h/2", fx, f1)
        sobre(sequencia(p, e, f0), f"(W-w)/2:{int(cy) - ch // 2}", f0, f1)
    if lg:  # a legenda do pedaço inteiro é uma sequência só, um arquivo por quadro
        fx, alt = tmp / "leg", 130; fx.mkdir(exist_ok=True); Image.new("RGBA", (W, alt)).save(tmp / "vazio.png"); mapa = [tmp / "vazio.png"] * (b - a)
        for i, (t0, t1, txt) in enumerate(lg):
            f0, f1 = max(0, round(t0 * FPS) - a), min(b - a, round(t1 * FPS) - a); png_legenda(txt, tmp / f"l{i}.png", alt)
            mapa[f0:f1] = [tmp / f"l{i}.png"] * max(0, f1 - f0)
        for q, arq in enumerate(mapa):
            try:
                os.link(arq, fx / f"{q:05d}.png")
            except OSError:
                shutil.copy(arq, fx / f"{q:05d}.png")
        yy = str(ly[-1][1] - alt // 2)
        for i in range(len(ly) - 2, -1, -1):
            yy = f"if(lt(t,{(ly[i + 1][0] - 0.5) / FPS:.5f}),{ly[i][1] - alt // 2},{yy})"
        sobre(entra(["-framerate", FPS, "-i", fx / "%05d.png"], "format=rgba"), f"x=0:y='{yy}'", 0, b - a + 1)
    fc.append(f"[{st['cur']}]format=yuv420p[fim]"); (tmp / "fc.txt").write_text(";\n".join(fc))
    roda(["ffmpeg", "-v", "error", "-y", *ent, "-filter_complex_script", tmp / "fc.txt", "-map", "[fim]", "-an", "-frames:v", b - a, "-r", FPS,
          "-c:v", "libx264", "-preset", preset, "-crf", crf, "-pix_fmt", "yuv420p", "-video_track_timescale", "15360", tmp / "saida.mp4"])
    (tmp / "saida.mp4").replace(alvo); shutil.rmtree(tmp)
    return alvo, True


def montar(a):
    import numpy as np
    pp = Path(a.plano).resolve(); P = ler_plano(pp); raiz, plano, base, Q = P["raiz"], P["plano"], P["base"], P["Q"]
    for x in P["av"]:
        print("AVISO:", x)
    f_ini = round(tempo(a.de) * FPS); f_fim = min(base["quadros"], round(tempo(a.ate) * FPS)) if a.ate else base["quadros"]
    if f_fim - f_ini < FPS:
        morre("o trecho pedido tem menos de 1 segundo")
    saida = caminho(raiz, plano.get("saida", "vsl-editada.mp4"))
    if f_ini or f_fim < base["quadros"]:
        saida = saida.with_name(f"{saida.stem}-amostra-{f_ini // FPS}s-{f_fim // FPS}s.mp4")
    pasta = raiz / f".montagem-{pp.stem}"; pasta.mkdir(exist_ok=True)
    ev = [(e["t0"] * FPS, e["t1"] * FPS) for e in P["D"] + P["T"] + P["A"] + P["C"]]; pts = [0]
    for f, _ in Q:  # pedaços de uns 12 s, cortados onde nada está passando por cima
        livre = not any(i - 2 < f < j + 2 for i, j in ev)
        if (f - pts[-1] >= 12 * FPS and livre) or f - pts[-1] >= 30 * FPS:
            pts.append(f)
    pts.append(base["quadros"])
    ps = [(k, max(i, f_ini), min(j, f_fim)) for k, (i, j) in enumerate(zip(pts, pts[1:])) if min(j, f_fim) > max(i, f_ini)]
    feitos, novos = [], 0
    with ThreadPoolExecutor(a.paralelo) as ex:
        for n, r in enumerate(ex.map(lambda p: pedaco(P, pasta, *p, a.crf, a.preset), ps)):
            feitos.append(r[0]); novos += r[1]; print(f"  pedaço {n + 1}/{len(ps)}{'' if r[1] else ' (já estava pronto)'}", flush=True)
    (pasta / "lista.txt").write_text("".join(f"file '{p.name}'\n" for p in feitos)); mudo = pasta / "mudo.mp4"
    roda(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", pasta / "lista.txt", "-c", "copy", mudo])
    # som: voz, efeitos baixinhos e trilha (se houver), no volume da referência
    esp = (f_fim - f_ini) / FPS; alvo_n = round(esp * SR); y = pcm(P["bp"], f_ini / FPS, esp); y = np.pad(y, (0, max(0, alvo_n - len(y))))[:alvo_n].copy()
    rms = float(np.sqrt((y ** 2).mean())) or 0.05
    if plano.get("som", True):
        sons = [("impact" if d.get("x") else "pop", d["t0"]) for d in P["D"]] + [("whoosh", max(0, t["t0"] - 0.08)) for t in P["T"]]
        prontos = {}
        for nome, t in sons:
            if nome not in prontos:
                s = pcm(SFX / f"{nome}.wav"); prontos[nome] = s / (np.abs(s).max() or 1) * rms * 0.9
            s = prontos[nome]; i = round((t - f_ini / FPS) * SR)
            if 0 <= i < len(y):
                e = min(len(y), i + len(s)); y[i:e] += s[:e - i]
    som = pasta / "mix.wav"; grava_wav(som, y * min(1, 0.95 / (np.abs(y).max() or 1)))
    if plano.get("trilha"):
        tr = caminho(raiz, plano["trilha"])
        if not tr.is_file():
            morre(f"não achei a trilha {tr}")
        roda(["ffmpeg", "-v", "error", "-y", "-i", som, "-stream_loop", "-1", "-i", tr, "-filter_complex",
              f"[0:a]asplit[v][k];[1:a]aresample={SR},volume={plano.get('trilha_db', -24)}dB[m];"
              "[m][k]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[d];[v][d]amix=inputs=2:duration=first:normalize=0[a]",
              "-map", "[a]", "-ar", SR, pasta / "mix-trilha.wav"]); som = pasta / "mix-trilha.wav"
    comp = "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120"; ganho = 0.0
    for _ in range(4):  # chega em -14 LUFS medindo o resultado, sem bombear a voz
        cad = f"{comp},volume={ganho:.2f}dB,alimiter=limit=0.82:attack=3:release=60:level=false"
        r = roda(["ffmpeg", "-hide_banner", "-nostats", "-i", som, "-af", f"{cad},ebur128", "-f", "null", "-"]).stderr.decode(errors="replace")
        erro = -14.0 - float(re.search(r"I:\s+(-?[\d.]+) LUFS", r[r.rindex("Summary:"):]).group(1))
        if abs(erro) < 0.2:
            break
        ganho += erro
    roda(["ffmpeg", "-v", "error", "-y", "-i", mudo, "-i", som, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"{cad},aresample={SR}",
          "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-movflags", "+faststart", saida])
    d = sonda(saida)["dur"]
    if abs(d - esp) > 0.2:
        morre(f"saiu com {d:.2f} s e devia ter {esp:.2f} s")
    print(f"pronto: {saida} ({mmss(d)}; {novos} pedaços novos de {len(ps)})")
    marcos = [f_ini] + sorted(f for f in {f for f, _ in Q} | {round(e["t0"] * FPS) for e in P["D"] + P["T"] + P["A"]} if f_ini < f < f_fim) + [f_fim]
    secos = [f"{mmss(i / FPS)}-{mmss(j / FPS)}" for i, j in zip(marcos, marcos[1:])
             if j - i > 5 * FPS and not any(e["t0"] * FPS < j - 5 and e["t1"] * FPS > i + 5 for e in P["S"])]
    if secos:
        print("AVISO: mais de 5 s sem nada mudar em " + ", ".join(secos[:12]))
    cob = np.zeros(f_fim - f_ini, bool)
    for e in P["A"] + P["T"]:
        cob[max(0, round(e["t0"] * FPS) - f_ini):max(0, round(e["t1"] * FPS) - f_ini)] = True
    print(f"imagem de apoio e telas cobrem {cob.mean() * 100:.0f}% do trecho; {len([1 for e in P['D'] if f_ini <= e['t0'] * FPS < f_fim])} destaques")


# ------------------------------------------------------------ medir
def medir(a):
    v = Path(a.video); inf = sonda(v); dur = min(inf["dur"], tempo(a.ate)) if a.ate else inf["dur"]; lim = ["-t", f"{dur:.2f}"]; ff = ["ffmpeg", "-hide_banner", "-nostats"]
    r = roda([*ff, *lim, "-i", v, "-an", "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"]).stderr.decode(errors="replace")
    tr = len(re.findall(r"Parsed_showinfo.*pts_time:", r))
    r = roda([*ff, *lim, "-i", v, "-vn", "-af", "silencedetect=n=-35dB:d=0.3,ebur128", "-f", "null", "-"]).stderr.decode(errors="replace")
    onde = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]; onde = [x for x in onde if x < dur - 0.6]; sil = len(onde); res = r[r.rindex("Summary:"):]
    vol = float(re.search(r"I:\s+(-?[\d.]+) LUFS", res).group(1)); lra = float(re.search(r"LRA:\s+(-?[\d.]+) LU", res).group(1))
    L = [("trocas fortes de imagem por minuto", tr / dur * 60, "33 no começo, 20 na oferta", tr / dur * 60 >= 20),
         ("pausas acima de 0,3 s por 10 min", sil / dur * 600, "quase zero", sil / dur * 600 <= 5),
         ("volume (LUFS)", vol, "-13,9", -15.2 <= vol <= -12.8), ("variação de volume (LU)", lra, "2,3", lra <= 5)]
    print(f"{v.name}: {inf['w']}x{inf['h']}, {mmss(dur)}")
    for n, x, ref, ok in L:
        print(f"  {'OK ' if ok else 'VER'} {n}: {x:.1f}   (referência: {ref})")
    if onde:
        print("      pausas em " + ", ".join(mmss(x) for x in onde[:15]))
    passo = max(1.0, dur / 40); folha = v.with_suffix(".folha.jpg")
    roda(["ffmpeg", "-v", "error", "-y", *lim, "-i", v, "-vf", f"fps=1/{passo:.3f},scale=240:-2,tile=8x5:padding=4", "-frames:v", "1", "-q:v", "3", folha])
    print(f"  folha de quadros (1 a cada {passo:.1f} s): {folha}\n  Abra a folha e olhe: número certo não prova que ficou bonito.")
    sys.exit(0 if all(x[3] for x in L) else 3)


def revisar(a):
    """Um quadro no meio de cada efeito + as legendas escritas, para conferir sem assistir tudo."""
    from PIL import Image, ImageDraw
    import io
    P = ler_plano(Path(a.plano).resolve()); v = Path(a.video) if a.video else caminho(P["raiz"], P["plano"].get("saida", "vsl-editada.mp4")); dur = sonda(v)["dur"]; de = tempo(a.de)
    ev = sorted([(e["t0"], e["t1"], f"{n} {e.get('grande') or e.get('tipo') or Path(e.get('arquivo', '')).name}") for c, n in (("D", "texto"), ("A", "apoio"), ("T", "tela"), ("C", "clima")) for e in P[c]])
    ev = [e for e in ev if e[0] >= de and (e[0] + e[1]) / 2 < de + dur]; ft = fonte("Inter.ttf", 17, "Bold"); w, h, col = 250, 444, 8
    for n in range(0, len(ev), 32):
        parte = ev[n:n + 32]; folha = Image.new("RGB", (col * (w + 6), -(-len(parte) // col) * (h + 34)), (20, 20, 20)); d = ImageDraw.Draw(folha)
        for i, (t0, t1, nome) in enumerate(parte):
            t = t0 + (t1 - t0) * 0.6 - de; q = roda(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", v, "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "image2pipe", "-c:v", "png", "-"]).stdout
            x, y = i % col * (w + 6), i // col * (h + 34); folha.paste(Image.open(io.BytesIO(q)), (x, y + 28)); d.text((x + 3, y + 5), f"{mmss(t0)} {nome}"[:27], font=ft, fill=(255, 210, 0))
        out = v.with_suffix(f".revisao{n // 32 + 1}.jpg"); folha.save(out, quality=88); print(f"folha dos efeitos: {out}")
    leg = v.with_suffix(".legendas.txt"); leg.write_text("\n".join(f"{mmss(l[0])}  {l[2]}" for l in P["LG"] if de <= l[0] < de + dur) + "\n", encoding="utf-8")
    curtas = [f"{mmss(l[0])} {l[2]}" for l in P["LG"] if l[1] - l[0] < 0.25]; print(f"legendas escritas: {leg}")
    print("palavras ditas que não aparecem: " + (", ".join(sem_mostrar(P)) or "nenhuma")); print("legendas rápidas demais: " + (", ".join(curtas) or "nenhuma"))


def conferir(_):
    ok = True
    for b in ("ffmpeg", "ffprobe"):
        p = shutil.which(b); ok &= bool(p); print(f"{'ok   ' if p else 'FALTA'} {b} {p or '-> brew install ffmpeg'}")
    for m, pk in (("PIL", "Pillow"), ("numpy", "numpy"), ("faster_whisper", "faster-whisper")):
        try:
            __import__(m); print("ok    " + pk)
        except ImportError:
            ok = False; print(f"FALTA {pk} -> {sys.executable} -m pip install --user {pk}")
    for p in [FONTES / x for x in ("Anton-Regular.ttf", "PermanentMarker-Regular.ttf", "Inter.ttf")] + [SFX / x for x in ("pop.wav", "whoosh.wav", "impact.wav")]:
        ok &= p.exists(); print(f"{'ok   ' if p.exists() else 'FALTA'} {p.name}")
    auto = sys.platform == "darwin" and bool(shutil.which("swiftc")); print("ok    rosto automático" if auto else "aviso rosto automático indisponível: meça com 'regua' e use o campo rosto")
    g = shutil.disk_usage(Path.home()).free / 1e9
    print(f"{'ok   ' if g > 15 else 'POUCO'} disco livre: {g:.0f} GB")
    sys.exit(0 if ok else 2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True); s.add_parser("conferir").set_defaults(f=conferir)
    p = s.add_parser("transcrever"); p.add_argument("video"); p.add_argument("--modelo", default="small"); p.add_argument("--idioma", default="pt")
    p.add_argument("--feixe", type=int, default=2); p.add_argument("--saida", help="caminho sem extensão"); p.set_defaults(f=transcrever)
    p = s.add_parser("regua"); p.add_argument("video"); p.add_argument("--ini", default="0"); p.add_argument("--fim"); p.add_argument("--saida"); p.set_defaults(f=regua)
    p = s.add_parser("decupar"); p.add_argument("takes"); p.add_argument("base"); p.add_argument("--pausa-max", type=float, default=0.18)
    p.add_argument("--velocidade", type=float, default=1.3, help="acelera a fala sem afinar a voz (1 = original)"); p.add_argument("--pausa", type=float, default=0.13); p.add_argument("--pausa-frase", type=float, default=0.18); p.set_defaults(f=decupar)
    p = s.add_parser("planejar"); p.add_argument("base"); p.add_argument("plano"); p.add_argument("--paleta", default="paleta.json"); p.add_argument("--sobrescrever", action="store_true"); p.set_defaults(f=planejar)
    p = s.add_parser("montar"); p.add_argument("plano"); p.add_argument("--de", default="0"); p.add_argument("--ate"); p.add_argument("--paralelo", type=int, default=2)
    p.add_argument("--crf", type=int, default=19); p.add_argument("--preset", default="veryfast"); p.set_defaults(f=montar)
    p = s.add_parser("revisar"); p.add_argument("plano"); p.add_argument("video", nargs="?"); p.add_argument("--de", default="0"); p.set_defaults(f=revisar)
    p = s.add_parser("medir"); p.add_argument("video"); p.add_argument("--ate"); p.set_defaults(f=medir)
    a = ap.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
