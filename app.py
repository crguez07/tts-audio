import os, re, base64, tempfile, struct, io
from flask import Flask, request, jsonify
from gtts import gTTS

app = Flask(__name__)

PHON_ES = [
    ('lengua','lén-gua'),('mengua','mén-gua'),('vergüenza','ber-güén-za'),
    ('pingüino','pin-güí-no'),('lingüística','lin-güís-ti-ca'),
    ('antiguo','an-tí-guo'),('agua','á-gua'),('guerra','gué-rra'),
    ('guitarra','gi-tá-rra'),('águila','á-gi-la'),('ungüento','un-güén-to'),
    ('bilingüe','bi-lín-güe'),
]

def apply_phonetics(text):
    for orig, phon in PHON_ES:
        text = re.sub(r'\b' + re.escape(orig) + r'\b', phon, text, flags=re.IGNORECASE)
    return text

def prep_text(text, style, lang):
    if lang == 'es':
        text = apply_phonetics(text)
    if style == 'airport':
        text = re.sub(r'([.!?])\s+', r'\1 ', text)
        text = ('Atención. ' + text + '. Gracias.') if lang == 'es' else ('Attention please. ' + text + '. Thank you.')
    elif style == 'story':
        text = re.sub(r'([.!?])\s+', r'\1... ', text)
    return text

def make_silence_mp3(duration_ms=1200):
    # Silencio en MP3 válido usando frame nulo
    frame = b'\xff\xfb\x90\x00' + b'\x00' * 413
    frames_needed = int(duration_ms / 26)
    return frame * frames_needed

def concat_mp3s(mp3_paths, silence_ms=1200):
    parts = []
    silence = make_silence_mp3(silence_ms)
    for i, path in enumerate(mp3_paths):
        with open(path, 'rb') as f:
            data = f.read()
        # Quitar ID3 tag si existe
        if data[:3] == b'ID3':
            size = (data[6] & 0x7f) << 21 | (data[7] & 0x7f) << 14 | (data[8] & 0x7f) << 7 | (data[9] & 0x7f)
            data = data[10 + size:]
        parts.append(data)
        if i < len(mp3_paths) - 1:
            parts.append(silence)
    return b''.join(parts)

def generate_mp3(text_es, style, text_en=None):
    with tempfile.TemporaryDirectory() as tmp:
        es_text = prep_text(text_es, style, 'es')
        tts_es = gTTS(es_text, lang='es', tld='es', slow=(style=='airport'))
        es_mp3 = os.path.join(tmp, 'es.mp3')
        tts_es.save(es_mp3)

        if text_en:
            en_text = prep_text(text_en, style, 'en')
            tts_en = gTTS(en_text, lang='en', tld='co.uk', slow=(style=='airport'))
            en_mp3 = os.path.join(tmp, 'en.mp3')
            tts_en.save(en_mp3)
            combined = concat_mp3s([es_mp3, en_mp3], silence_ms=1200)
        else:
            with open(es_mp3, 'rb') as f:
                combined = f.read()

        return base64.b64encode(combined).decode()

HTML = """<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><title>Generador TTS</title>
<style>
*{box-sizing:border-box;margin:0;padding:0;}
body{font-family:system-ui,sans-serif;padding:2rem;max-width:700px;margin:0 auto;background:#fafafa;color:#111;}
h1{font-size:20px;font-weight:700;margin-bottom:4px;}
.sub{font-size:12px;color:#888;margin-bottom:20px;}
textarea{width:100%;min-height:110px;resize:vertical;font-size:14px;line-height:1.7;padding:12px;border:1px solid #ddd;border-radius:10px;font-family:inherit;background:#fff;}
textarea:focus{outline:none;border-color:#378ADD;}
.sec{margin-top:18px;}.lbl{font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#888;margin-bottom:8px;}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;}
.card{padding:12px;border-radius:10px;border:1.5px solid #e5e5e5;cursor:pointer;display:flex;flex-direction:column;gap:4px;background:#fff;transition:all .15s;}
.card:hover{border-color:#93C5FD;}.card.active{border-color:#378ADD;background:#EBF4FF;}
.card .ci{font-size:22px;}.card .cn{font-size:13px;font-weight:600;}.card .cd{font-size:11px;color:#888;}
.bi-box{margin-top:14px;display:flex;align-items:center;gap:12px;padding:12px 14px;border:1px solid #e5e5e5;border-radius:10px;background:#f8f8f8;}
.bi-box .bl{font-size:13px;font-weight:500;flex:1;}
.tog{position:relative;width:40px;height:22px;flex-shrink:0;}
.tog input{opacity:0;width:0;height:0;}
.tsl{position:absolute;inset:0;border-radius:22px;background:#ccc;cursor:pointer;transition:background .2s;}
.tsl:before{content:'';position:absolute;width:16px;height:16px;border-radius:50%;left:3px;top:3px;background:#fff;transition:transform .2s;box-shadow:0 1px 3px rgba(0,0,0,.2);}
.tog input:checked+.tsl{background:#378ADD;}.tog input:checked+.tsl:before{transform:translateX(18px);}
.en-box{display:none;margin-top:10px;padding:14px;border:1px solid #93C5FD55;border-radius:10px;background:#fff;}
.en-box.vis{display:block;}
.ts-hdr{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px;}
.ts-lbl{font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#888;}
.ts{font-size:11px;padding:2px 8px;border-radius:20px;}
.ts.loading{background:#EBF4FF;color:#1A6BC4;}.ts.ok{background:#DCFCE7;color:#166534;}.ts.err{background:#FEE2E2;color:#991B1B;}
.btn-row{display:flex;gap:10px;margin-top:20px;}
#btnG{font-size:14px;font-weight:700;padding:0 28px;height:44px;border-radius:10px;background:#378ADD;color:#fff;border:none;cursor:pointer;}
#btnG:hover:not(:disabled){opacity:.88;}#btnG:disabled{opacity:.45;cursor:not-allowed;}
.res{margin-top:20px;padding:20px;background:#fff;border:1px solid #e5e5e5;border-radius:12px;display:none;}
.res audio{width:100%;margin-bottom:14px;}
.dl-row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;}
.dl{display:inline-flex;align-items:center;gap:7px;font-size:14px;font-weight:700;padding:10px 22px;border-radius:9px;background:#378ADD;color:#fff;text-decoration:none;}
.dl:hover{opacity:.88;}.sz{font-size:11px;color:#888;font-family:monospace;}
.pb{height:4px;background:#e5e5e5;border-radius:2px;overflow:hidden;margin-top:14px;}
#bar{height:100%;width:0%;background:#378ADD;border-radius:2px;transition:width .25s;}
.st{font-size:12px;color:#888;margin-top:9px;display:flex;align-items:center;gap:7px;min-height:18px;font-family:monospace;}
#dot{width:7px;height:7px;border-radius:50%;background:transparent;flex-shrink:0;}
#dot.run{background:#639922;animation:blink .7s infinite;}#dot.ok{background:#378ADD;}#dot.err{background:#E24B4A;}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.2}}
</style></head><body>
<h1>🔊 Generador de Audio MP3</h1>
<p class="sub">Google TTS · ES + EN-GB · MP3 descargable</p>
<textarea id="txt" placeholder="Escribe tu texto en español…">Bienvenidos al vuelo de Madrid a Barcelona. Por favor, abróchense los cinturones de seguridad.</textarea>
<div class="sec"><div class="lbl">Estilo de voz</div>
<div class="cards">
  <div class="card active" data-s="airport" onclick="selCard(this)"><span class="ci">📢</span><span class="cn">Aeropuerto</span><span class="cd">Voz pausada</span></div>
  <div class="card" data-s="natural" onclick="selCard(this)"><span class="ci">🎙️</span><span class="cn">Natural</span><span class="cd">Velocidad normal</span></div>
  <div class="card" data-s="story" onclick="selCard(this)"><span class="ci">📖</span><span class="cn">Cuentos</span><span class="cd">Pausado · expresivo</span></div>
</div></div>
<div class="bi-box">
  <span style="font-size:16px">🇪🇸→🇬🇧</span>
  <span class="bl">Leer también en inglés británico</span>
  <label class="tog"><input type="checkbox" id="biCk" onchange="toggleBi()"><span class="tsl"></span></label>
</div>
<div class="en-box" id="enBox">
  <div class="ts-hdr"><span class="ts-lbl">🇬🇧 Traducción al inglés (editable)</span><span class="ts" id="tsSt"></span></div>
  <textarea id="transTxt" style="min-height:75px;font-size:13px;" placeholder="Traducción automática…"></textarea>
</div>
<div class="btn-row"><button id="btnG" onclick="generate()">▶ Generar MP3</button></div>
<div class="res" id="res">
  <audio id="player" controls></audio>
  <div class="dl-row">
    <a id="dlA" class="dl" download="audio.mp3">⬇ Descargar MP3</a>
    <span class="sz" id="szLbl"></span>
  </div>
  <div class="pb"><div id="bar"></div></div>
  <div class="st"><span id="dot"></span><span id="stTxt"></span></div>
</div>
<script>
let cs='airport',tt=null,bu=null;
function selCard(el){document.querySelectorAll('.card').forEach(c=>c.classList.remove('active'));el.classList.add('active');cs=el.dataset.s;}
function toggleBi(){const on=document.getElementById('biCk').checked;document.getElementById('enBox').classList.toggle('vis',on);if(on)doTrans();}
async function doTrans(){
  const t=document.getElementById('txt').value.trim();if(!t)return;
  const st=document.getElementById('tsSt'),ta=document.getElementById('transTxt');
  st.className='ts loading';st.textContent='⏳ Traduciendo…';
  try{const r=await fetch('https://api.mymemory.translated.net/get?q='+encodeURIComponent(t)+'&langpair=es|en-GB');
  const d=await r.json();if(d.responseStatus!==200)throw 0;ta.value=d.responseData.translatedText;st.className='ts ok';st.textContent='✓ Listo';}
  catch{st.className='ts err';st.textContent='✗ Error';}
}
document.getElementById('txt').addEventListener('input',()=>{if(!document.getElementById('biCk').checked)return;clearTimeout(tt);tt=setTimeout(doTrans,900);});
function setSt(m,s){document.getElementById('stTxt').textContent=m;document.getElementById('dot').className=s||'';}
function setPb(p){document.getElementById('bar').style.width=p+'%';}
async function generate(){
  const rawES=document.getElementById('txt').value.trim();
  if(!rawES){setSt('Escribe algo primero','err');return;}
  const isBi=document.getElementById('biCk').checked;
  const rawEN=isBi?document.getElementById('transTxt').value.trim():'';
  if(isBi&&!rawEN){setSt('Falta la traducción','err');return;}
  document.getElementById('res').style.display='block';
  document.getElementById('player').src='';
  setPb(0);setSt('Generando con Google TTS…','run');
  document.getElementById('btnG').disabled=true;
  try{
    const body={textES:rawES,style:cs};
    if(isBi&&rawEN) body.textEN=rawEN;
    setPb(20);
    const r=await fetch('/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    setPb(70);
    if(!r.ok){const e=await r.json().catch(()=>({error:'Error'}));throw new Error(e.error||'HTTP '+r.status);}
    const d=await r.json();
    setPb(88);
    const bytes=Uint8Array.from(atob(d.mp3),c=>c.charCodeAt(0));
    const blob=new Blob([bytes],{type:'audio/mpeg'});
    if(bu)URL.revokeObjectURL(bu);
    bu=URL.createObjectURL(blob);
    document.getElementById('player').src=bu;
    const dl=document.getElementById('dlA');dl.href=bu;dl.download='audio_'+Date.now()+'.mp3';
    document.getElementById('szLbl').textContent=(blob.size/1024).toFixed(0)+' KB';
    setPb(100);setSt(isBi?'✅ ES+EN listo':'✅ MP3 listo — escucha y descarga','ok');
  }catch(e){setSt('❌ '+(e.message||String(e)),'err');}
  finally{document.getElementById('btnG').disabled=false;}
}
</script></body></html>"""

@app.route('/')
def index():
    return HTML

@app.route('/generate', methods=['POST'])
def generate():
    try:
        body = request.get_json()
        mp3b64 = generate_mp3(body['textES'], body.get('style','natural'), body.get('textEN'))
        return jsonify({'mp3': mp3b64})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8765)))
