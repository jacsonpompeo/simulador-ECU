#pragma once
// Painel web (interface secundaria). Servido em http://192.168.4.1
static const char INDEX_HTML[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Simulador ECU</title>
<style>
body{font-family:system-ui,sans-serif;background:#111;color:#eee;margin:0;padding:12px;max-width:720px;margin:auto}
h1{font-size:20px;margin:4px 0 12px}h2{font-size:15px;color:#fa0;margin:0 0 8px}
.card{background:#1c1c1c;border:1px solid #333;border-radius:10px;padding:12px;margin-bottom:12px}
.row{display:flex;align-items:center;gap:10px;margin:8px 0;flex-wrap:wrap}
.row label{min-width:110px}input[type=range]{flex:1;min-width:150px}
.val{min-width:110px;text-align:right;font-variant-numeric:tabular-nums}
.big{font-size:44px;color:#fa0;font-variant-numeric:tabular-nums}
button{background:#333;color:#eee;border:1px solid #555;border-radius:8px;padding:10px 14px;font-size:15px}
button.on{background:#0a6}button.stop{background:#a00}
input[type=number]{width:80px;background:#222;color:#eee;border:1px solid #555;border-radius:6px;padding:6px}
small{color:#999}
</style></head><body>
<h1>Simulador de ECU</h1>
<div class="card"><h2>Motor</h2>
 <div class="row"><span class="big" id="rpmv">0</span> rpm
  <button id="run" onclick="set('running',!st.running?1:0)">LIGAR</button></div>
 <div class="row"><label>Rotacao</label><input type="range" id="rpm" min="0" max="9000" step="50" oninput="set('rpm',this.value)"></div>
 <div class="row"><label>Roda fonica</label><select id="wheel" onchange="set('wheel',this.value)"></select>
  <button id="sweep" onclick="set('sweep',!st.sweep?1:0)">Varredura</button>
  <input type="number" id="sweepMin" onchange="set('sweepMin',this.value)"> a
  <input type="number" id="sweepMax" onchange="set('sweepMax',this.value)"> rpm</div>
 <div class="row"><button id="camOn" onclick="set('camOn',!st.camOn?1:0)">Fase (CMP)</button>
  posicao <input type="number" id="camPos" onchange="set('camPos',this.value)"> graus
  <button id="invertCkp" onclick="set('invertCkp',!st.invertCkp?1:0)">Inverter CKP</button>
  <button id="invertCmp" onclick="set('invertCmp',!st.invertCmp?1:0)">Inverter CMP</button></div>
</div>
<div class="card"><h2>Sensores</h2>
 <div class="row"><label>TPS</label><input type="range" id="tpsPct" min="0" max="100" step="1" oninput="set('tpsPct',this.value)"><span class="val" id="tpsv"></span></div>
 <div class="row"><label>MAP</label><input type="range" id="mapKpa" min="10" max="250" step="1" oninput="set('mapKpa',this.value)"><span class="val" id="mapv"></span></div>
 <div class="row"><label>Temperatura</label><input type="range" id="cltC" min="-40" max="130" step="1" oninput="set('cltC',this.value)"><span class="val" id="cltv"></span></div>
 <div class="row"><label>Sonda lambda</label><input type="range" id="o2mV" min="0" max="1000" step="10" oninput="set('o2mV',this.value)"><span class="val" id="o2v"></span></div>
 <div class="row"><button id="o2Osc" onclick="set('o2Osc',!st.o2Osc?1:0)">Oscilar sonda</button>
  <input type="number" id="o2Hz" step="0.1" onchange="set('o2Hz',this.value)"> Hz</div>
</div>
<div class="card" id="cancard"><h2>OBD-II (lido na ECU)</h2>
 <div class="row"><button id="obdOn" onclick="set('obdOn',!st.obd.on?1:0)">Leitura</button>
  <select id="obdBus" onchange="set('obdBus',this.value)"></select>
  <select id="canKbps" onchange="set('canKbps',this.value)"><option value="500">500 kbps</option><option value="250">250 kbps</option></select>
  <select id="kProto" onchange="set('kProto',this.value)"><option value="0">Automatico</option><option value="1">ISO 9141-2</option><option value="2">KWP2000 (init 5 baud)</option><option value="3">KWP2000 (init rapido)</option></select>
  <span id="canst"></span></div>
 <div class="row" id="pids"></div>
</div>
<div class="card" id="iocard"><h2>Reles e potenciometros</h2>
 <div class="row"><button id="relay15" onclick="set('relay15',!st.relay15?1:0)">Pos-chave 15</button>
  <button id="relayAux" onclick="set('relayAux',!st.relayAux?1:0)">Rele auxiliar</button></div>
 <div class="row"><button id="pots" onclick="set('pots',!st.pots?1:0)">Potenciometros</button>
  <span id="potv"></span></div>
</div>
<small>A tela touch do simulador e este painel controlam os mesmos valores. Com os potenciometros ligados, RPM, TPS e MAP vem deles.</small>
<script>
let st={},busy=false,q=null,editing=null;
const $=id=>document.getElementById(id);
document.addEventListener('pointerdown',e=>{if(e.target.type=='range')editing=e.target.id});
document.addEventListener('pointerup',()=>setTimeout(()=>editing=null,300));
function set(k,v){q=k+'='+encodeURIComponent(v);flush()}
function flush(){if(busy||!q)return;busy=true;const u='/api/set?'+q;q=null;
 fetch(u).then(r=>r.json()).then(show).finally(()=>{busy=false;flush()})}
function tog(id,on){$(id).classList.toggle('on',on)}
function show(s){st=s;
 if(!$('wheel').options.length)s.wheels.forEach((n,i)=>$('wheel').add(new Option(n,i)));
 $('rpmv').textContent=s.rpm;$('run').textContent=s.running?'PARAR':'LIGAR';$('run').className=s.running?'stop':'on';
 for(const k of['rpm','tpsPct','mapKpa','cltC','o2mV'])if(editing!=k)$(k).value=s[k];
 for(const k of['sweepMin','sweepMax','camPos','o2Hz'])if(document.activeElement!=$(k))$(k).value=s[k];
 $('wheel').value=s.wheel;
 for(const k of['sweep','camOn','invertCkp','invertCmp','o2Osc'])tog(k,s[k]);
 $('tpsv').textContent=s.tpsPct+' % ('+s.vTps+' V)';$('mapv').textContent=s.mapKpa+' kPa ('+s.vMap+' V)';
 if(s.obd){const o=s.obd;tog('obdOn',o.on);
  if(!$('obdBus').options.length)o.buses.forEach(b=>$('obdBus').add(new Option(b=='K'?'Linha K':'CAN',b)));
  if(document.activeElement!=$('obdBus'))$('obdBus').value=o.bus;
  $('canKbps').style.display=o.bus=='CAN'?'':'none';$('kProto').style.display=o.bus=='K'?'':'none';
  if(o.kbps&&document.activeElement!=$('canKbps'))$('canKbps').value=o.kbps;
  if(o.kproto!==undefined&&document.activeElement!=$('kProto'))$('kProto').value=o.kproto;
  $('canst').textContent=o.status+(o.bus=='K'&&o.on?' - '+o.kprotoName:'')+' (tx '+o.tx+' / rx '+o.rx+')';
  $('pids').innerHTML=Object.entries(o.pids).map(([k,v])=>'<span class="val">'+k+': <b>'+(v===null?'--':(+v).toFixed(k=='BAT'?2:0))+'</b></span>').join('');}
 else $('cancard').style.display='none';
 if(s.relay15!==undefined){tog('relay15',s.relay15);tog('relayAux',s.relayAux);}else{$('relay15').style.display=$('relayAux').style.display='none';}
 if(s.pots!==undefined){tog('pots',s.pots);$('potv').textContent='RPM '+s.potRpm+' | TPS '+s.potTps+' % | MAP '+s.potMap+' kPa';}else{$('pots').style.display='none';}
 if(s.relay15===undefined&&s.pots===undefined)$('iocard').style.display='none';
 $('cltv').textContent=s.cltC+' C ('+s.vClt+' V)';$('o2v').textContent=Math.round(s.vO2*1000)+' mV';}
function poll(){if(!busy)fetch('/api/state').then(r=>r.json()).then(show).catch(()=>{})}
poll();setInterval(poll,700);
</script></body></html>)HTML";
