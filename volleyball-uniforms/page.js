// Volleyball order page, draft. The form checks itself and sends nothing: there is no send code here yet.
// Sending waits for a saved order record with fields for look, colors, counts, roster and logo, and for John's yes.
{
const $=i=>document.getElementById(i),money=n=>'$'+n.toFixed(2);
const LOOKS=['Side stripe','Sleeve fade','Split'];
const ITEMS=[['j','Jersey','Short sleeve',30,12],['s','Compression short','Same design',32.5,12],['l','Libero jersey','In her color',30,1],['h','Hoodie','Warm-up',65,0],['p','Quarter-zip polo','Coaches',47,0],['t','Tee','Families',27,0]];
const COL={Navy:'#12264f',Royal:'#1f55c4',Sky:'#7cc4ee',Teal:'#0d8f8a',Green:'#1b5e3f',Gold:'#ffc83d',Orange:'#f0692a',Red:'#d8232f',Maroon:'#741c2e',Purple:'#532b8c',Pink:'#f08cb4',Black:'#17191c',Gray:'#9ba3ad',White:'#ffffff'};
const S={look:LOOKS[0],c1:'Navy',c2:'Orange',c3:'White',lib:'Orange'};
const lum=h=>{const c=[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);return .2126*c[0]+.7152*c[1]+.0722*c[2]};
const contrast=(a,b)=>{const x=lum(a),y=lum(b);return(Math.max(x,y)+.05)/(Math.min(x,y)+.05)};

$('lk').innerHTML=LOOKS.map(l=>`<button type="button" class="look" data-look="${l}"><span class="ph">Finished ${l.toLowerCase()} look<br>goes here</span><b>${l}</b>Jersey and short from $62.50</button>`).join('');
$('lk').onclick=e=>{const b=e.target.closest('.look');if(b){S.look=b.dataset.look;draw()}};
$('qty').innerHTML=ITEMS.map(p=>`<div class="row"><label for="q-${p[0]}">${p[1]}, ${money(p[3])}<small>${p[2]}</small></label><input type="number" min="0" max="500" inputmode="numeric" id="q-${p[0]}" value="${p[4]}"></div>`).join('');
for(const box of document.querySelectorAll('[data-c]')){
 box.innerHTML=Object.keys(COL).map(n=>`<button type="button" class="sw" style="--c:${COL[n]}" aria-label="${n}" title="${n}" data-n="${n}"></button>`).join('');
 box.onclick=e=>{const b=e.target.closest('.sw');if(b){S[box.dataset.c]=b.dataset.n;draw()}};
}
const count=id=>Math.min(500,Math.max(0,Math.floor(+$('q-'+id).value||0)));

// Reads "Rivera 7 M", "Maya Rivera, #7, youth M" and "7 Rivera M".
function roster(){
 return $('ros').value.split('\n').map(s=>s.trim()).filter(Boolean).map(s=>{
  const num=(s.match(/\d+/)||[''])[0];
  const z=s.match(/(?:^|[\s,])((?:youth|adult|y|a)?[ -]?(?:\d?xs|\d?xl|xxl|small|medium|large|s|m|l))\.?$/i);
  const name=(z?s.slice(0,z.index):s).replace(num,'').replace(/[#,]/g,' ').replace(/\s+/g,' ').trim();
  return{name,num,size:z?z[1].trim():''};
 });
}
function rosterNote(r){
 if(!r.length)return 'You can send names, numbers and sizes later.';
 const n=r.map(p=>p.num).filter(Boolean).map(Number),dup=[...new Set(n.filter((x,i)=>n.indexOf(x)!==i))],miss=r.filter(p=>!p.name||!p.num||!p.size).length;
 return [r.length+(r.length===1?' player.':' players.'),dup.length?`Number ${dup.join(' and ')} is used twice.`:'',n.some(x=>x<1||x>99)?'Numbers run from 1 to 99.':'',miss?`${miss} still ${miss===1?'needs':'need'} a name, number or size.`:''].filter(Boolean).join(' ');
}
function draw(){
 const c=COL[S.c1],r=document.documentElement.style;
 r.setProperty('--team',c);r.setProperty('--on',contrast(c,'#ffffff')>=4.5?'#fff':'#111');
 for(const b of $('lk').children)b.setAttribute('aria-pressed',b.dataset.look===S.look);
 for(const box of document.querySelectorAll('[data-c]')){const k=box.dataset.c;$('n-'+k).textContent=S[k];for(const b of box.children)b.setAttribute('aria-pressed',b.dataset.n===S[k])}
 const low=contrast(c,COL[S.lib])<2;$('con').hidden=!low;$('con').textContent=low?"The libero's color is close to the team's. The rules ask for a clear contrast, so pick another.":'';
 $('tot').textContent=money(ITEMS.reduce((a,p)=>a+p[3]*count(p[0]),0));
 $('rmsg').textContent=rosterNote(roster());
}
const say=t=>{$('sent').hidden=false;$('sent').textContent=t};
$('f').addEventListener('input',draw);
$('f').addEventListener('submit',e=>{
 e.preventDefault();
 const need=[['team','your team name'],['nm','your name'],['em','your email']].filter(([i])=>i==='em'?!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test($(i).value.trim()):!$(i).value.trim());
 for(const i of ['team','nm','em'])$(i).classList.toggle('err',need.some(n=>n[0]===i));
 if(need.length){say('Please add '+need.map(n=>n[1]).join(', ').replace(/, ([^,]*)$/,' and $1')+'.');$(need[0][0]).focus();return}
 if(!ITEMS.some(p=>count(p[0]))){say('Please add at least one piece.');$('q-j').focus();return}
 say('This is a draft, so nothing was sent.');
});
draw();
}
