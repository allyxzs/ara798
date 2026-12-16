"""Página web do ARA 798: jardim podado com canteiros por arquivo."""

_TESOURA = """<svg viewBox="0 0 120 120" class="tesoura" aria-label="tesoura de poda">
<path d="M28 18 L88 78" stroke="#9aa3a8" stroke-width="9" stroke-linecap="round"/>
<path d="M92 18 L34 76" stroke="#c3ccd1" stroke-width="9" stroke-linecap="round"/>
<path d="M28 18 L40 34" stroke="#6e7a80" stroke-width="4" stroke-linecap="round"/>
<circle cx="61" cy="49" r="6" fill="#4c565c"/><circle cx="61" cy="49" r="2.5" fill="#d8dee1"/>
<ellipse cx="30" cy="94" rx="17" ry="12" fill="none" stroke="#b3392e" stroke-width="8" transform="rotate(-38 30 94)"/>
<ellipse cx="92" cy="94" rx="17" ry="12" fill="none" stroke="#b3392e" stroke-width="8" transform="rotate(38 92 94)"/>
</svg>"""


def pagina_html():
    return """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 798 — Dead Code Hunter · jardim podado</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f3ecd7;color:#2f4423;font-family:Georgia,'Times New Roman',serif}
header{display:flex;gap:20px;align-items:center;padding:22px 30px 6px}
.tesoura{width:96px;height:96px;flex:none;filter:drop-shadow(3px 4px 0 rgba(93,64,48,.25))}
h1{margin:0;font-size:34px;letter-spacing:.5px}
.slogan{font-style:italic;color:#6b5a43;margin:4px 0 0;font-size:17px}
main{display:grid;grid-template-columns:1fr 340px;gap:22px;padding:16px 30px 34px;align-items:start}
@media(max-width:900px){main{grid-template-columns:1fr}}
.canteiro{margin:0 0 26px}
.etiqueta{display:inline-block;background:#e8d9ae;border:2px solid #a98d55;border-bottom:none;
 border-radius:8px 8px 0 0;padding:4px 16px 2px;font-family:ui-monospace,monospace;
 font-size:14px;color:#5d4a26;transform:rotate(-1.2deg);box-shadow:2px -2px 0 rgba(93,64,48,.15)}
.terra{background:repeating-linear-gradient(0deg,#5d4030 0 14px,#54382a 14px 28px);
 border:6px solid #8a6a48;border-radius:10px;padding:16px 14px 10px;
 box-shadow:inset 0 0 0 3px #6e5138, 4px 6px 0 rgba(93,64,48,.2)}
.plantas{display:flex;flex-wrap:wrap;gap:8px 18px}
.planta{width:118px;text-align:center;color:#f3ecd7}
.planta svg{width:64px;height:74px}
.planta .nome{font-family:ui-monospace,monospace;font-size:11.5px;word-break:break-all;line-height:1.25}
.planta .meta{font-size:11px;color:#d9c9a3}
.planta.morta .nome{color:#e0b48c}
.planta.revisar .nome{color:#f0cf6b}
.legenda{font-size:14px;color:#6b5a43;padding:0 30px}
.legenda b.v{color:#3e7d32}.legenda b.m{color:#8a5a33}.legenda b.r{color:#a87e00}
aside{background:#fdf8ea;border:2px solid #cbbd93;border-radius:10px;padding:16px 18px;
 box-shadow:4px 6px 0 rgba(93,64,48,.15)}
aside h2{margin:0 0 8px;font-size:20px}
aside h3{margin:16px 0 6px;font-size:16px}
.placar{font-family:ui-monospace,monospace;font-size:13.5px;line-height:1.7}
.placar .grande{font-size:26px;color:#b3392e;font-weight:bold}
ol.poda{margin:4px 0;padding-left:22px;font-family:ui-monospace,monospace;font-size:12.5px;line-height:1.65}
textarea{width:100%;height:150px;font-family:ui-monospace,monospace;font-size:11.5px;
 border:2px solid #a98d55;border-radius:8px;background:#fffdf4;padding:8px;color:#3c3222}
button{background:#3e7d32;color:#fdf8ea;border:none;border-radius:8px;padding:10px 18px;
 font-family:Georgia,serif;font-size:16px;cursor:pointer;box-shadow:0 3px 0 #2c5a24}
button:hover{background:#35702b}
.ressalva{font-size:13px;color:#7a3b32;font-style:italic}
#erro{color:#b3392e;font-family:ui-monospace,monospace;font-size:12.5px;white-space:pre-wrap}
footer{padding:0 30px 26px;color:#6b5a43;font-size:13.5px}
</style></head><body>
<header>""" + _TESOURA + """
<div><h1>ARA 798 — Dead Code Hunter</h1>
<p class="slogan">O jardim podado: galho seco sai, planta viva fica — com ordem segura de corte.</p></div>
</header>
<p class="legenda"><b class="v">● verde</b> vivo, alcançável das entradas ·
<b class="m">galho marrom</b> morto, marcado para poda (linha tracejada = onde cortar) ·
<b class="r">âmbar tracejado</b> exportado sem uso interno: revisar, pode ter uso externo.</p>
<main>
<section id="jardim" aria-label="canteiros por arquivo"></section>
<aside>
<h2>Placar da poda</h2>
<div class="placar" id="placar">carregando o jardim de exemplo…</div>
<h3>Ordem segura de poda</h3>
<ol class="poda" id="ordem"></ol>
<div id="ciclos"></div>
<h3>Analisar seu mapa de símbolos</h3>
<p style="font-size:13.5px;margin:0 0 8px">Cole o JSON
<code>{"simbolos":[…],"entradas":[…]}</code> e pode o seu jardim:</p>
<textarea id="entrada" spellcheck="false"></textarea>
<p><button id="podar">✂ Podar (analisar)</button></p>
<div id="erro"></div>
<p class="ressalva">Ressalva: análise estática não vê reflexão, despacho dinâmico
nem uso externo de API pública. Revise antes de remover.</p>
</aside>
</main>
<footer>Local e privado: roda só em 127.0.0.1:7980, sem rede externa, sem telemetria.
API: <code>GET /api/health</code> · <code>GET /api/demo</code> · <code>POST /api/analisar</code></footer>
<script>
const ROT={vivo:'vivo',morto_certo:'morto certo',so_por_mortos:'só por mortos',revisar_exportado:'revisar'};
function plantaSVG(d){
  const r=10+Math.min(16,d.linhas/5);
  if(d.classe==='vivo')return `<svg viewBox="0 0 64 74"><path d="M32 72 V38" stroke="#2c5a24" stroke-width="5" stroke-linecap="round"/>
    <circle cx="${32-r/1.6}" cy="30" r="${r/1.7}" fill="#3e7d32"/><circle cx="${32+r/1.6}" cy="30" r="${r/1.7}" fill="#57a047"/>
    <circle cx="32" cy="${30-r/1.5}" r="${r/1.8}" fill="#478c3a"/></svg>`;
  if(d.classe==='revisar_exportado')return `<svg viewBox="0 0 64 74"><path d="M32 72 V40" stroke="#a87e00" stroke-width="5" stroke-linecap="round"/>
    <circle cx="32" cy="26" r="${r/1.4}" fill="none" stroke="#e0b62e" stroke-width="4" stroke-dasharray="6 5"/>
    <text x="32" y="32" text-anchor="middle" font-size="17" fill="#f0cf6b" font-family="Georgia">?</text></svg>`;
  return `<svg viewBox="0 0 64 74"><path d="M32 72 V34 M32 48 L14 30 M32 42 L50 22 M32 34 L24 14 M50 22 L56 12 M14 30 L8 20"
    stroke="#a9744a" stroke-width="5" fill="none" stroke-linecap="round"/>
    <line x1="14" y1="64" x2="50" y2="64" stroke="#e2574c" stroke-width="3" stroke-dasharray="6 5"/></svg>`;
}
function desenhar(rel){
  const porArq={};
  rel.simbolos.forEach(d=>{(porArq[d.arquivo]=porArq[d.arquivo]||[]).push(d)});
  document.getElementById('jardim').innerHTML=Object.keys(porArq).sort().map(arq=>
   `<div class="canteiro"><span class="etiqueta">${arq}</span><div class="terra"><div class="plantas">`+
   porArq[arq].map(d=>`<div class="planta ${d.classe==='vivo'?'':(d.classe==='revisar_exportado'?'revisar':'morta')}" title="${d.motivo}">
     ${plantaSVG(d)}<div class="nome">${d.nome}</div>
     <div class="meta">${ROT[d.classe]} · ${d.linhas} linhas${d.classe!=='vivo'?' · conf. '+d.confianca_remocao+'%':''}</div></div>`).join('')+
   `</div></div></div>`).join('');
  const r=rel.resumo;
  document.getElementById('placar').innerHTML=
   `<span class="grande">${r.linhas_economizaveis} linhas</span> economizáveis `+
   `(${r.percentual_economizavel}% de ${r.linhas_total})<br>`+
   `${r.total_simbolos} símbolos · ${r.vivo} vivos · ${r.morto_certo} mortos certos · `+
   `${r.so_por_mortos} só por mortos · ${r.revisar_exportado} p/ revisar (${r.linhas_revisar} linhas)`;
  const porNome={}; rel.simbolos.forEach(d=>porNome[d.nome]=d);
  document.getElementById('ordem').innerHTML=rel.ordem_remocao.map(n=>
   `<li>${n} <span style="color:#6b5a43">(${porNome[n].arquivo}:${porNome[n].linha})</span></li>`).join('')
   ||'<li>nada para podar</li>';
  document.getElementById('ciclos').innerHTML=rel.ciclos_mortos.length?
   `<h3>Ciclos entre mortos</h3><p style="font-family:ui-monospace,monospace;font-size:12.5px">`+
   rel.ciclos_mortos.map(c=>c.join(' ↔ ')+' (remover em bloco)').join('<br>')+'</p>':'';
}
fetch('/api/demo').then(r=>r.json()).then(desenhar);
document.getElementById('podar').onclick=async()=>{
  const erro=document.getElementById('erro'); erro.textContent='';
  try{
    const dados=JSON.parse(document.getElementById('entrada').value);
    const resp=await fetch('/api/analisar',{method:'POST',
      headers:{'Content-Type':'application/json'},body:JSON.stringify(dados)});
    const rel=await resp.json();
    if(!resp.ok)throw new Error(rel.erro||resp.status);
    desenhar(rel);
  }catch(e){erro.textContent='Não deu para podar: '+e.message}
};
</script></body></html>
"""
