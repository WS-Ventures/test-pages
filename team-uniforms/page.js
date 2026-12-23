const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const COL={Navy:'#12264f',Red:'#d8232f',White:'#ffffff',Royal:'#1f55c4',Sky:'#7cc4ee',Teal:'#0d8f8a',Green:'#1b5e3f',Gold:'#ffc83d',Orange:'#f0692a',Maroon:'#741c2e',Purple:'#532b8c',Black:'#17191c',Gray:'#9ba3ad',Cream:'#f6f3ea'};
const LOOKS={panels:'Side panels',raglan:'Color sleeves',fade:'Diamond fade',sweep:'Three stripes',pin:'Pinstripe'},FONT={panels:'Block',raglan:'Bold',fade:'Bold',sweep:'Script',pin:'Script'};
const SIZES=['Youth S','Youth M','Youth L','Adult S','Adult M','Adult L','Adult XL'],PRICE=50,BACK=Math.PI-.16,FRONT=-.28;
let team=[['RIVERA','12',1,1],['CHEN','3',1,1],['OKAFOR','7',2,1],['BROOKS','21',2,0],['PATEL','5',1,1],['NGUYEN','9',0,0],['HAYES','14',2,0],['LOPEZ','10',1,1],['KIM','2',0,0],['WARD','18',3,0],['DIAZ','24',2,1],['FOSTER','11',1,0]].map(([name,num,z,ok])=>({name,num,size:SIZES[z],ok:!!ok}));
const S={team:'TANAGERS',one:'Navy',two:'Red',look:'sweep',font:null,over:[{},{}],kit:0,back:0,set:2,logo:null,logoBig:false};
const upper=v=>v.toUpperCase().replace(/[^A-Z .'-]/g,''),digits=v=>v.replace(/\D/g,'').slice(0,2),canvas=n=>{const c=document.createElement('canvas');c.width=c.height=n;return c},contrast=(a,b)=>Jersey.contrast(COL[a],COL[b]);

// Drawing queue. A job with a key replaces an older job with the same key.
let jobs=[],busy=false;
function later(key,fn){jobs=jobs.filter(j=>j.key!==key);jobs.push({key,fn});delete document.body.dataset.ready;if(!busy){busy=true;requestAnimationFrame(run)}}
function run(){const t=performance.now();while(jobs.length&&performance.now()-t<24)jobs.shift().fn();if(jobs.length)requestAnimationFrame(run);else{busy=false;document.body.dataset.ready=1}}

// Home is the white one. Away wears the first color. Letters and collars always stand out.
function plan(look){
  const light=n=>contrast(n,'White')<2;let base=light(S.one)?S.two:S.one;if(light(base))base='Black';
  const other=S.two===base?S.one:S.two,ink=contrast(base,'White')>=3?'White':'Black',pin=look==='pin';
  const outline=(letters,shirt)=>pin||contrast(other,letters)<1.6?shirt:other;
  return [{a:'White',c:base,l:other,t:light(other)?base:other,ink:base,edge:'White'},
          {a:base,c:other,l:ink,t:contrast(other,base)>=1.6?other:ink,ink,edge:outline(ink,base)}];
}
function kits(look=S.look){return plan(look).map((k,i)=>{k={...k,...S.over[i]};const d={style:look,font:S.font||FONT[look],team:S.team,logo:S.logo,logoBig:S.logoBig};for(const x of ['a','c','l','t','ink','edge'])d[x]=COL[k[x]];return d})}
const first=()=>team[0]||{name:'',num:''};
let wall=[];const cards={};
function drawWall(){const box=$('#squad');if(wall.length!==team.length){wall=team.map(()=>canvas(420));box.replaceChildren(...wall)}team.forEach((p,i)=>later('w'+i,()=>wall[i]&&team[i]&&Jersey.render(wall[i],kits()[S.kit],team[i],S.back?BACK:FRONT)))}
function drawPair(){[0,1].forEach(i=>later('c'+i,()=>Jersey.render($('#c'+i),kits()[i],first(),FRONT)))}
function drawLooks(){for(const k in cards)cards[k].forEach((c,i)=>later('l'+k+i,()=>Jersey.render(c,kits(k)[i],first(),FRONT)))}
function drawPlayer(p){p.cv&&p.cv.forEach((c,i)=>later(c,()=>Jersey.render(c,kits()[i],p,BACK)));p.mini&&later(p.mini,()=>Jersey.render(p.mini,kits()[0],p,BACK))}
let slow;function change(){ui();drawPair();drawWall();clearTimeout(slow);slow=setTimeout(()=>{drawLooks();team.forEach(drawPlayer)},150)}

function ui(){
  const press=(sel,fn)=>$$(sel).forEach(b=>b.setAttribute('aria-pressed',!!fn(b)));
  press('[data-kit]',b=>+b.dataset.kit===S.kit);press('[data-side]',b=>+b.dataset.side===S.back);press('#pick button',b=>b.dataset.v===S.look);press('#fonts button',b=>b.dataset.v===(S.font||FONT[S.look]));press('[data-big]',b=>!!+b.dataset.big===S.logoBig);press('[data-set]',b=>+b.dataset.set===S.set);
  $$('.sws').forEach(b=>b.sync());
  const k={...plan(S.look)[S.kit],...S.over[S.kit]},faint=contrast(k.ink,k.a)<2.5;$('#faint').hidden=!faint;if(faint)$('#faint').textContent=`${k.ink} letters are hard to read on ${k.a.toLowerCase()}.`;
}
function swatches(el,get,set){const box=$(el),label=box.parentNode.querySelector('legend span');box.className='sws';for(const n in COL){const b=document.createElement('button');b.type='button';b.className='sw';b.style.setProperty('--c',COL[n]);b.title=n;b.setAttribute('aria-label',n);b.dataset.n=n;b.onclick=()=>{set(n);change()};box.append(b)}box.sync=()=>{label.textContent=get();box.querySelectorAll('.sw').forEach(b=>b.setAttribute('aria-pressed',b.dataset.n===get()))}}

// The team sheet
function sheet(){const box=$('#sheet');box.replaceChildren();team.forEach((p,i)=>{const d=document.createElement('div');d.className='card';
  d.innerHTML=`<button type="button" class="top" aria-expanded="false"><canvas width="110" height="110"></canvas><span><b></b><small></small></span><em></em></button><div class="rest"><div class="pair"></div><div class="f"><input aria-label="Name on player ${i+1}" maxlength="12"><input aria-label="Number, player ${i+1}" inputmode="numeric" maxlength="2"><select aria-label="Size, player ${i+1}">${SIZES.map(s=>`<option>${s}</option>`).join('')}</select></div><button type="button" class="link" data-chart>Size chart</button><div class="st"><span></span><button type="button" class="rm">Remove</button></div></div>`;
  p.el=d;p.cv=[canvas(280),canvas(280)];d.querySelector('.pair').append(...p.cv);p.mini=d.querySelector('.top canvas');
  const [n,m,z]=d.querySelectorAll('input,select'),top=d.querySelector('.top'),rm=d.querySelector('.rm');
  p.mark=()=>{n.value=p.name;m.value=p.num;z.value=p.size;d.classList.toggle('ok',p.ok);d.querySelector('.top b').textContent=`${p.name||'No name'} ${p.num?'#'+p.num:''}`;d.querySelector('.top small').textContent=p.size;for(const s of [d.querySelector('.st span'),d.querySelector('.top em')])s.className=p.ok?'yes':'';d.querySelector('.st span').textContent=p.ok?'✓ Parent checked it':'Waiting on parent';d.querySelector('.top em').textContent=p.ok?'✓ Checked':'Waiting'};
  const edit=()=>{p.ok=false;p.mark();check();drawPlayer(p);drawWall();if(!i){drawPair();drawLooks()}};
  n.oninput=()=>{p.name=upper(n.value);edit()};m.oninput=()=>{p.num=digits(m.value);edit()};z.onchange=()=>{p.size=z.value;edit()};
  top.onclick=()=>top.setAttribute('aria-expanded',d.classList.toggle('open'));
  rm.setAttribute('aria-label','Remove '+p.name);rm.onclick=()=>{if(rm.dataset.sure){if(team.length>1){team.splice(team.indexOf(p),1);all()}}else{rm.dataset.sure=1;rm.textContent=team.length>1?'Tap again to remove':'A team needs one player';setTimeout(()=>{delete rm.dataset.sure;rm.textContent='Remove'},4000)}};
  box.append(d);p.mark();drawPlayer(p)});check()}
function all(){sheet();drawWall();drawPair();drawLooks()}
const list=a=>a.length<2?a.join(''):a.slice(0,-1).join(', ')+' and '+a.at(-1),nice=n=>n.toLowerCase().replace(/(^|[ '-])\w/g,c=>c.toUpperCase());
function doubles(){const by={};team.forEach(p=>p.num&&(by[p.num]=by[p.num]||[]).push(p));return Object.entries(by).filter(([,v])=>v.length>1)}
function check(){const ok=team.filter(p=>p.ok).length,dd=doubles(),bad=new Set(dd.flatMap(([,v])=>v));
  $('#count').textContent=`${ok} of ${team.length} parents have checked their player.`;team.forEach(p=>p.el.classList.toggle('bad',bad.has(p)||!p.name||!p.num));
  $('#dupe').hidden=!dd.length;$('#dupe').textContent=dd.map(([n,v])=>`${list(v.map(p=>nice(p.name)||'A player'))} ${v.length>2?'all':'both'} have number ${n}.`).join(' ');deal()}
const money=n=>'$'+n.toLocaleString('en-US');
function deal(){const q=team.length*(S.set===2?2:1),ship=q<6?30:q<12?20:q<24?15:0,day=n=>new Date(Date.now()+n*864e5).toLocaleDateString('en-US',{month:'long',day:'numeric'});
  $('#deal').innerHTML=`<dt>${team.length} ${team.length===1?'player':'players'}, ${['home only','away only','home and away'][S.set]}</dt><dd>${q} ${q===1?'jersey':'jerseys'}</dd><dt>${money(PRICE)} each</dt><dd>${money(q*PRICE)}</dd><dt>Shipping</dt><dd>${ship?money(ship):'Free'}</dd><dt>Approve today, arrives about</dt><dd>${day(14)} to ${day(21)}</dd>`;$('#sum').textContent=money(q*PRICE+ship);$('#done').hidden=true;$('#gate').hidden=true;$('#gate-ok').checked=false}
function pay(){const done=$('#done'),say=h=>{done.innerHTML=h;done.hidden=false},gaps=team.filter(p=>!p.name||!p.num),dd=doubles(),wait=team.filter(p=>!p.ok);done.hidden=true;
  if(gaps.length)return say(`<b>Not yet.</b> ${gaps.length===1?'One player is':gaps.length+' players are'} missing a name or number.`);
  if(dd.length)return say(`<b>Not yet.</b> Two players share number ${list(dd.map(d=>d[0]))}.`);
  if(wait.length&&!$('#gate-ok').checked){$('#gate-t').innerHTML=`<b>${wait.length===1?'One parent has':wait.length+' parents have'} not checked yet:</b> ${list(wait.map(p=>nice(p.name)))}.`;$('#gate').hidden=false;return}
  say('<b>Payment would open here.</b> This is a preview, so nothing was sent.')}

// Reads "Maya Rivera #12 youth M", "Rivera, Maya 12 YM" and the like.
function read(text){const word={ys:0,ym:1,yl:2,as:3,s:3,am:4,m:4,al:5,l:5,axl:6,xl:6},out=[];
  for(const line of text.split(/\n/)){let t=line.trim(),size='';if(!t)continue;const z=t.match(/\b(youth|adult|y|a)?[ -]?(xl|small|medium|large|s|m|l)\.?$/i);
    if(z){const v=z[2].toLowerCase(),i=word[((z[1]||'')[0]||'').toLowerCase()+(v==='xl'?v:v[0])];if(i!==undefined){size=SIZES[i];t=t.slice(0,z.index)}}
    t=t.replace(/^([^,\d]+),\s*[A-Za-z .'-]+/,'$1 ');const n=t.match(/\d{1,2}/),name=upper(t.replace(/[\d#,]+/g,' ').replace(/\s+/g,' ').trim()).split(' ').pop().slice(0,12);
    if(name)out.push({name,num:n?n[0]:'',size:size||SIZES[1],ok:false,noNum:!n,noSize:!size})}return out}
function found(){const r=read($('#paste').value);if(!r.length)return 'Paste your list and we will count it for you.';const a=r.filter(p=>p.noNum),b=r.filter(p=>p.noSize);return `Found ${r.length} ${r.length===1?'player':'players'}.`+(a.length?` No number for ${list(a.map(p=>nice(p.name)))}.`:'')+(b.length?` No size for ${list(b.map(p=>nice(p.name)))}, so we put ${SIZES[1]}.`:'')}
function take(add){const r=read($('#paste').value);if(!r.length){$('#said').textContent='Type at least one name first.';return}const said=found();team=add?[...team,...r]:r;all();$('#paste').value='';$('#said').textContent=said+' They are in jerseys now.'}

// What a parent sees from the link
let kid,side=1;
function parentList(){$('#k-h').textContent='Which player is yours?';$('#k-one').hidden=true;const box=$('#k-list');box.hidden=false;box.replaceChildren(...team.map(p=>{const b=document.createElement('button');b.type='button';b.innerHTML='<span></span><span></span>';b.firstChild.textContent=`${nice(p.name)} ${p.num?'#'+p.num:''}`;b.lastChild.textContent=p.ok?'✓ Checked':'';b.lastChild.className='yes';b.onclick=()=>parentOne(p);return b}))}
function parentOne(p){kid=p;side=1;$('#k-h').textContent='Is this right?';$('#k-list').hidden=true;$('#k-one').hidden=false;$('#k-msg').hidden=true;$('#k-name').value=p.name;$('#k-num').value=p.num;$('#k-num').readOnly=!$('#nums').checked;$('#k-lock').hidden=$('#nums').checked;$('#k-size').value=p.size;$('#parent').scrollTop=0;kidDraw()}
function kidDraw(){$$('[data-k]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.k===side));[0,1].forEach(i=>{const c=$('#k'+i);c.hidden=S.set!==2&&S.set!==i;later('k'+i,()=>Jersey.render(c,kits()[i],{name:$('#k-name').value,num:$('#k-num').value},side?BACK:FRONT))});$('#parent .pair').style.gridTemplateColumns=S.set===2?'':'1fr'}
function kidOk(){const name=$('#k-name').value.trim(),num=$('#k-num').value,twin=team.find(p=>p!==kid&&p.num===num),m=$('#k-msg');const say=t=>{m.textContent=t;m.hidden=false};
  if(!name)return say('Add the name for the back.');if(!num)return say('This player needs a number.');if(twin&&num!==kid.num)return say(`Number ${num} is taken.`);
  Object.assign(kid,{name,num,size:$('#k-size').value,ok:true});$('#parent').close();kid.mark();check();drawPlayer(kid);drawWall();if(kid===team[0]){drawPair();drawLooks()}}

function begin(){
  swatches('#s-one',()=>S.one,n=>{S.one=n});swatches('#s-two',()=>S.two,n=>{S.two=n});
  for(const k of ['ink','edge','t'])swatches('#s-'+k,()=>({...plan(S.look)[S.kit],...S.over[S.kit]})[k],n=>{S.over[S.kit][k]=n});
  $('#pick').innerHTML=Object.entries(LOOKS).map(([k,v])=>`<button type="button" data-v="${k}"><div></div>${v}</button>`).join('');$$('#pick button').forEach(b=>{cards[b.dataset.v]=[canvas(280),canvas(280)];b.firstChild.append(...cards[b.dataset.v]);b.onclick=()=>{S.look=b.dataset.v;change()}});
  $('#fonts').innerHTML=Object.entries(Jersey.FONTS).map(([k,f])=>`<button type="button" data-v="${k}" style="font-family:${f};font-weight:400">${k}</button>`).join('');$$('#fonts button').forEach(b=>b.onclick=()=>{S.font=b.dataset.v;change()});
  $('#reset').onclick=()=>{S.font=null;S.over=[{},{}];change()};
  $('#team').value=S.team;$('#team').oninput=e=>{S.team=e.target.value=upper(e.target.value);S.back=0;change()};
  $$('[data-kit]').forEach(b=>b.onclick=()=>{S.kit=+b.dataset.kit;ui();drawWall()});$$('[data-side]').forEach(b=>b.onclick=()=>{S.back=+b.dataset.side;ui();drawWall()});$$('[data-set]').forEach(b=>b.onclick=()=>{S.set=+b.dataset.set;ui();deal()});
  $('#logo').onchange=e=>{const f=e.target.files[0];if(!f)return;const img=new Image();img.onload=()=>{S.logo=Jersey.cleanLogo(img);S.back=0;$('#logo-big').hidden=false;URL.revokeObjectURL(img.src);change()};img.onerror=()=>{e.target.value='';$('#logo-msg').textContent='That file did not open. Try a PNG or JPG.'};img.src=URL.createObjectURL(f)};
  $('#logo-off').onclick=()=>{S.logo=null;S.logoBig=false;$('#logo').value='';$('#logo-big').hidden=true;change()};$$('[data-big]').forEach(b=>b.onclick=()=>{S.logoBig=!!+b.dataset.big;change()});
  $('#paste').oninput=()=>{$('#said').textContent=found()};$('#paste').oninput();$('#swap').onclick=()=>take(false);$('#more').onclick=()=>take(true);
  $('#add').onclick=()=>{team.push({name:'',num:'',size:SIZES[1],ok:false});all();const el=team.at(-1).el;el.querySelector('.top').click();el.scrollIntoView({block:'center'});el.querySelector('input').focus({preventScroll:true})};
  $('#copy').onclick=()=>{$('#copied').textContent='When the shop opens, this copies one link for the team chat. This preview has no link to send.'};
  $('#only').onclick=e=>{const on=$('#sheet').classList.toggle('only');e.currentTarget.setAttribute('aria-pressed',on)};
  $('#k-size').innerHTML=SIZES.map(s=>`<option>${s}</option>`).join('');$('#see').onclick=()=>{parentList();$('#parent').showModal()};$('#k-no').onclick=()=>$('#parent').close();$('#k-ok').onclick=kidOk;
  $('#k-name').oninput=e=>{e.target.value=upper(e.target.value);kidDraw()};$('#k-num').oninput=e=>{e.target.value=digits(e.target.value);kidDraw()};$$('[data-k]').forEach(b=>b.onclick=()=>{side=+b.dataset.k;kidDraw()});
  document.addEventListener('click',e=>{if(e.target.closest('[data-chart]'))$('#chart').showModal()});$('#ch-no').onclick=()=>$('#chart').close();
  $('#pay').onclick=pay;$('#gate-ok').onchange=()=>{$('#done').hidden=true};sheet();change();
}
Promise.all(['Graduate','Anton','Yellowtail'].map(f=>document.fonts.load('80px '+f))).then(()=>{try{Jersey.init()}catch(e){$('#fail').hidden=false;return}begin()});
