(() => {
  'use strict';
  const canvas = document.getElementById('scene');
  const ctx = canvas.getContext('2d', { alpha: false });
  const W = canvas.width, H = canvas.height;
  const $ = (id) => document.getElementById(id);
  const controls = {
    density: $('density'), speed: $('speed'), glow: $('glow'),
    snow: $('snow-toggle'), ornaments: $('ornament-toggle'), lights: $('lights-toggle')
  };
  const state = { playing: true, elapsed: 0, last: 0, recording: false, recorder: null, chunks: [] };
  const rand = (seed) => { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; };
  const random = rand(20261206);
  const foliage = [], lamps = [], baubles = [], flakes = [], stars = [], pines = [];
  const palette = ['#bd1d31','#e4b44f','#dfe4ed','#d42f42','#e9cb7d'];
  for (let tier = 0; tier < 7; tier++) {
    const amount = 900;
    for (let i = 0; i < amount; i++) {
      const y = .22 + tier * .49 + random() * 1.04;
      const a = random() * Math.PI * 2;
      const taper = Math.max(.04, 1 - y / 4.35);
      const lobes = .78 + .22 * Math.cos(a * 13 + tier * .63);
      const radius = 1.54 * taper * lobes * (.18 + .82 * Math.sqrt(random()));
      foliage.push({x:Math.cos(a)*radius,y,z:Math.sin(a)*radius*.78,char:'. ,:;*+x'[Math.floor(random()*7)],color:random()>.82?'#4da05d':random()>.48?'#237b43':'#145531',tier});
    }
  }
  for (let i=0;i<190;i++) { const p=i/189,y=.28+p*3.95,a=p*Math.PI*2*5.6-.6,r=1.53*(1-y/4.35)*.97; lamps.push({x:Math.cos(a)*r,y,z:Math.sin(a)*r*.82,p}); }
  for(let i=0;i<36;i++){const y=.55+(i%6)*.57+(random()-.5)*.22,a=(random()-.5)*2.5,r=1.48*(1-y/4.35)*(.82+random()*.2);baubles.push({x:Math.sin(a)*r,y,z:Math.cos(a)*r*.78,color:palette[Math.floor(random()*palette.length)],r:.045+random()*.03});}
  for(let i=0;i<180;i++)flakes.push({x:(random()*5.4-2.7),y:random()*5.7-.2,z:random()*4.4-2.2,speed:.18+random()*.44,drift:(random()-.5)*.36,phase:random()*6.28,r:.6+random()*1.1});
  for(let i=0;i<125;i++)stars.push({x:random()*W,y:random()*H*.66,a:.35+random()*.65,p:random()*6.28});
  for(let i=0;i<28;i++)pines.push({x:(random()*7.6-3.8),h:.45+random()*.8,w:.18+random()*.38,z:.2+random()*.45,p:random()*6.28});
  const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
  const smooth=(x)=>{x=clamp(x);return x*x*(3-2*x);};
  function project(x,y,z){const p=6.8/Math.max(4.2,7-z);return {x:W*.5+x*W*.235*p,y:H*.805-y*H*.158*p-z*H*.010,p};}
  function glow(x,y,r,color,alpha=1){ctx.save();ctx.globalAlpha=alpha;ctx.shadowBlur=r*2.8*Number(controls.glow.value)/80;ctx.shadowColor=color;ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();ctx.restore();}
  function background(t){
    const g=ctx.createLinearGradient(0,0,0,H);g.addColorStop(0,'#040716');g.addColorStop(.55,'#101a36');g.addColorStop(1,'#192744');ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
    const mx=W*.79,my=H*.185,mr=W*.052;const mg=ctx.createRadialGradient(mx,my,2,mx,my,mr*2.7);mg.addColorStop(0,'rgba(221,231,255,.23)');mg.addColorStop(1,'rgba(221,231,255,0)');ctx.fillStyle=mg;ctx.beginPath();ctx.arc(mx,my,mr*2.7,0,Math.PI*2);ctx.fill();ctx.fillStyle='#f6efd9';ctx.beginPath();ctx.arc(mx,my,mr,0,Math.PI*2);ctx.fill();
    for(const s of stars){const pulse=.5+.5*Math.sin(t*1.6+s.p);ctx.globalAlpha=s.a*(.45+.5*pulse);ctx.fillStyle='#cad8ff';ctx.fillRect(s.x,s.y,2,2);}ctx.globalAlpha=1;
    for(const p of pines){const x=W*.5+p.x*W*.19+Math.sin(t*.25+p.p)*2,base=H*(.81-p.z*.035),th=H*(.10+p.h*.1),tw=W*(.018+p.w*.022);ctx.fillStyle='#050c1d';ctx.beginPath();ctx.moveTo(x,base-th);ctx.lineTo(x-tw*.22,base-th*.62);ctx.lineTo(x-tw*.72,base-th*.62);ctx.lineTo(x-tw*.35,base-th*.35);ctx.lineTo(x-tw,base-th*.35);ctx.lineTo(x,base);ctx.lineTo(x+tw,base-th*.35);ctx.lineTo(x+tw*.35,base-th*.35);ctx.lineTo(x+tw*.72,base-th*.62);ctx.lineTo(x+tw*.22,base-th*.62);ctx.closePath();ctx.fill();}
    ctx.fillStyle='#1b2a49';ctx.fillRect(0,H*.81,W,H*.19);const snow=ctx.createRadialGradient(W*.5,H*.88,8,W*.5,H*.92,W*.8);snow.addColorStop(0,'rgba(122,145,191,.45)');snow.addColorStop(1,'rgba(20,31,55,.15)');ctx.fillStyle=snow;ctx.fillRect(0,H*.81,W,H*.19);
  }
  function tree(t){
    const progress=smooth((t-.42)/3.55),limit=progress*4.35,density=Number(controls.density.value)/100;
    ctx.textAlign='center';ctx.textBaseline='middle';
    const sorted=foliage.filter((p,i)=>p.y<=limit && (i%100<100*density)).sort((a,b)=>a.z-b.z);
    for(const leaf of sorted){const q=project(leaf.x,leaf.y,leaf.z);let c=leaf.color;if(leaf.y>limit-.13&&progress<.995)c='#c5edb0';ctx.globalAlpha=.93;ctx.font=`${Math.max(7,10*q.p)}px monospace`;ctx.fillStyle=c;ctx.fillText(leaf.char,q.x,q.y);}
    ctx.globalAlpha=1;
    if(progress>.01){const q=project(0,.18,-.04);ctx.fillStyle='#65452f';ctx.fillRect(q.x-W*.017,q.y-H*.002,W*.034,H*.13*Math.min(1,progress*7));}
    if(progress>.02&&progress<.995){for(let i=0;i<16;i++){const a=i*Math.PI*2/16+t*.35,r=1.52*(1-limit/4.35),q=project(Math.cos(a)*r,limit,Math.sin(a)*r*.8);glow(q.x,q.y,4,'#bde7a9',.38);}}
  }
  function lights(t){if(!controls.lights.checked)return;const progress=smooth((t-2.05)/2.25);if(progress<=0)return;for(const l of lamps){if(l.p>progress)continue;const q=project(l.x,l.y,l.z),pulse=.75+.25*Math.sin(t*3.2+l.p*12);glow(q.x,q.y,2.5*pulse,'#ffd879',.75);ctx.fillStyle='#fff0c4';ctx.beginPath();ctx.arc(q.x,q.y,1.75,0,Math.PI*2);ctx.fill();}}
  function ornaments(t){if(!controls.ornaments.checked)return;const p=smooth((t-3.05)/1.35);const count=Math.floor(baubles.length*p);for(let i=0;i<count;i++){const b=baubles[i],q=project(b.x,b.y,b.z),r=Math.max(3,b.r*W*.21*q.p);glow(q.x,q.y,r*1.5,b.color,.55);const g=ctx.createRadialGradient(q.x-r*.35,q.y-r*.4,1,q.x,q.y,r);g.addColorStop(0,'#fff5db');g.addColorStop(.25,b.color);g.addColorStop(1,'#4a1524');ctx.fillStyle=g;ctx.beginPath();ctx.arc(q.x,q.y,r,0,Math.PI*2);ctx.fill();}}
  function topper(t){const p=smooth((t-4.05)/.85);if(p<=0)return;const q=project(0,4.47,-.015),r=W*.026*(.35+.65*p)*(.95+.08*Math.sin(t*4.5));glow(q.x,q.y,r*1.8,'#ffd56f',.8);ctx.fillStyle='#ffe39b';ctx.beginPath();for(let i=0;i<10;i++){const a=-Math.PI/2+i*Math.PI/5,rr=i%2===0?r:r*.43;const x=q.x+Math.cos(a)*rr,y=q.y+Math.sin(a)*rr;i?ctx.lineTo(x,y):ctx.moveTo(x,y);}ctx.closePath();ctx.fill();}
  function gifts(t){const p=smooth((t-4.45)/.65);if(p<=0)return;const specs=[[-.88,.31,.42,.42,'#bd192c','#f4cd72'],[.76,.22,.38,.51,'#d8a947','#bd2537'],[.02,.08,.43,.32,'#e7e9f0','#c3273c'],[1.12,.34,.32,.3,'#27764b','#f1cd75'],[-1.26,.39,.3,.27,'#e4e7ef','#318354']];specs.forEach((s,i)=>{if(p<(i+1)/specs.length*.95)return;const q=project(s[0],.06,s[1]),bw=W*s[2],bh=H*s[3]/6,sk=bw*.2,x0=q.x-bw/2,x1=q.x+bw/2,y0=q.y-bh,y1=q.y;ctx.fillStyle=s[4];ctx.beginPath();ctx.moveTo(x0,y0+sk);ctx.lineTo(q.x,y0);ctx.lineTo(x1,y0+sk);ctx.lineTo(q.x,y0+sk*2);ctx.closePath();ctx.fill();ctx.fillStyle=s[4];ctx.fillRect(x0,y0+sk,bw/2,bh);ctx.fillStyle=s[5];ctx.fillRect(q.x-bw*.035,y0+sk,bw*.07,bh);ctx.fillRect(x0+bw*.1,y0+sk,bw*.8,bh*.06);ctx.strokeStyle=s[5];ctx.lineWidth=Math.max(2,bw*.05);ctx.beginPath();ctx.ellipse(q.x-bw*.09,y0,bw*.1,bh*.09,0,Math.PI,Math.PI*2);ctx.ellipse(q.x+bw*.09,y0,bw*.1,bh*.09,0,Math.PI,Math.PI*2);ctx.stroke();});}
  function snowfall(t){if(!controls.snow.checked)return;for(const f of flakes){let y=(f.y-t*f.speed*2)%5.7;if(y<-.25)y+=5.7;const x=f.x+Math.sin(t*.8+f.phase)*f.drift,q=project(x,y,f.z),r=Math.max(.8,f.r);ctx.globalAlpha=.45+.45*(.5+.5*Math.sin(t*2+f.phase));ctx.fillStyle='#e7f1ff';ctx.beginPath();ctx.arc(q.x,q.y,r,0,Math.PI*2);ctx.fill();}ctx.globalAlpha=1;}
  function title(t){const a=smooth((t-5.2)/.7);if(!a)return;ctx.save();ctx.textAlign='center';ctx.fillStyle=`rgba(255,235,190,${a*.78})`;ctx.font='600 26px Georgia,serif';ctx.fillText('MERRY CHRISTMAS',W/2,H*.91);ctx.fillStyle=`rgba(187,203,233,${a*.65})`;ctx.font='11px monospace';ctx.fillText('A WINTER GLYPH EXPERIENCE',W/2,H*.935);ctx.restore();}
  function draw(t){background(t);tree(t);lights(t);ornaments(t);topper(t);gifts(t);snowfall(t);title(t);}
  function loop(now){if(!state.last)state.last=now;const delta=Math.min(.05,(now-state.last)/1000);state.last=now;if(state.playing)state.elapsed+=delta*Number(controls.speed.value)/100;const t=state.elapsed%8.2;draw(t);$('timecode').textContent=`00:${String(Math.floor(t)).padStart(2,'0')}.${Math.floor((t%1)*10)}`;requestAnimationFrame(loop);}
  function updateLabels(){ $('density-value').textContent=`${controls.density.value}%`; $('speed-value').textContent=`${(Number(controls.speed.value)/100).toFixed(1)}×`; $('glow-value').textContent=`${controls.glow.value}%`; }
  Object.values(controls).forEach(c=>{c.addEventListener('input',updateLabels);c.addEventListener('change',updateLabels);});
  $('play-button').addEventListener('click',()=>{state.playing=!state.playing;$('play-icon').textContent=state.playing?'Ⅱ':'▶';$('play-label').textContent=state.playing?'Pausar animação':'Continuar animação';$('render-status').textContent=state.playing?'RENDERIZAÇÃO ATIVA':'ANIMAÇÃO PAUSADA';});
  $('restart-button').addEventListener('click',()=>{state.elapsed=0;state.playing=true;$('play-icon').textContent='Ⅱ';$('play-label').textContent='Pausar animação';$('render-status').textContent='RENDERIZAÇÃO ATIVA';});
  $('png-button').addEventListener('click',()=>{const a=document.createElement('a');a.download='natal-glyph-studio.png';a.href=canvas.toDataURL('image/png');a.click();});
  $('record-button').addEventListener('click',()=>{
    if(state.recording){state.recorder?.stop();return;}
    if(!canvas.captureStream||!window.MediaRecorder){$('record-hint').textContent='Gravação não suportada neste navegador';return;}
    const stream=canvas.captureStream(30);const mime=['video/webm;codecs=vp9','video/webm;codecs=vp8','video/webm'].find(type=>MediaRecorder.isTypeSupported(type));
    if(!mime){$('record-hint').textContent='Codec de gravação não disponível';return;}
    state.chunks=[];state.recorder=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:8000000});state.recorder.ondataavailable=e=>{if(e.data.size)state.chunks.push(e.data);};state.recorder.onstop=()=>{const blob=new Blob(state.chunks,{type:mime}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='natal-glyph-studio.webm';a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);state.recording=false;$('record-button').querySelector('b').textContent='Gravar animação';$('record-hint').textContent='Vídeo WebM pelo navegador';stream.getTracks().forEach(track=>track.stop());};state.recorder.start(250);state.recording=true;$('record-button').querySelector('b').textContent='Parar e salvar vídeo';$('record-hint').textContent='Gravando… clique novamente para finalizar';
  });
  updateLabels();draw(0);requestAnimationFrame(loop);
})();
