'use strict';
(() => {
const files=window.SPF_FILES;
const $=id=>document.getElementById(id);
const list=s=>Array.from(document.querySelectorAll(s));
function read(name) {
  // The exporter checks that this closed set contains only unquoted scalars.
  const lines=files[name+'.csv'].trimEnd().split(/\r?\n/);
  const head=lines.shift().split(',');
  return lines.map(line=>{
    const fields=line.split(',');
    return Object.fromEntries(head.map((k,j)=>[k,fields[j]]));
  });
}
function download(name,content=files[name]) {
  const mime=name.endsWith('.csv')?'text/csv':name.endsWith('.svg')?'image/svg+xml':'text/plain';
  const url=URL.createObjectURL(new Blob([content],{type:mime+';charset=utf-8'}));
  const link=document.createElement('a');
  link.href=url;link.download=name;
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
}
const rows=read('transitions');
const common=read('common');
const periods=read('coverage');
const key=(...args)=>args.join('|');
const cell=(r)=>[r.t,+r.pi,+r.growth,r.rule,r.panel,+r.drop14];
const data=new Map(rows.map(r=>[key(...cell(r)),r]));
const lookup=(...args)=>data.get(key(...args));
const union=new Map(common.map(r=>[key(r.t,+r.pi,+r.growth),r]));
if(data.size!==17982||union.size!==999||periods.length!==111)throw Error('Unexpected inventory');
const piValues=[2.5,3,3.5],gValues=[0,.5,1];
const date=t=>t.replace('Q',' Q');
const span=r=>date(r.t)+' → '+date(r.u);
const number=new Intl.NumberFormat('en-US',{minimumFractionDigits:2,maximumFractionDigits:2,signDisplay:'exceptZero'});
const pp=x=>(Math.abs(x)>0&&Math.abs(x)<.005?(x<0?'−':'+' )+Math.abs(x).toPrecision(2):number.format(x)).replace('-','−');
const interval=(lo,hi)=>pp(lo)+' to '+pp(hi);
function track(lo,hi,max=100){
  return '<div class="track" aria-hidden="true"><i class="zero"></i><i class="bar" style="--x:'+
    (50+50*lo/max)+'%;--w:'+(50*(hi-lo)/max)+'%"></i></div>';
}
const axis=max=>'<div class="axis" aria-hidden="true"><span>−'+max+'</span><span>0</span><span>+'+max+'</span></div>';
const originalLead=$('lead').innerHTML;
let featureGrowth=1;
function hero(g) {
  featureGrowth=g;
  $('lead').innerHTML=g===1?originalLead:'If stagflation requires an outright contraction alongside inflation of at least 3%, <strong>the direction depends on the sample</strong>. Two of the 18 comparisons allow a small fall in perceived risk for 2023.';
  list('[data-growth]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.growth===g));
  const panels=[['exact',0,'Exact totals'],['reported',0,'Four reports'],['reported',1,'Excl. code 14']];
  $('heroRanges').innerHTML=panels.map(([panel,drop,label])=>{
    const r=lookup('2022Q3',3,g,'half',panel,drop);
    return '<div class="band"><div><span>'+label+' <small>n = '+r.N+'</small></span><strong>'+
      interval(r.free_lo,r.free_hi)+'</strong></div>'+track(r.free_lo,r.free_hi,80)+'</div>';
  }).join('')+axis(80);
  $('heroNote').textContent=g===1?
    'Even allowing any change for eight extra codes, the mean rise exceeds 15 pp.':
    'With a contraction required, the last range includes zero. A rise is no longer certain across all comparisons.';
}
list('[data-growth]').forEach(b=>b.onclick=()=>hero(Number(b.dataset.growth)));
hero(1);
let pi=3, growth=1, selected;
const period=$('period');
periods.forEach(r=>period.add(new Option(span(r),r.t)));
$('cells').innerHTML=piValues.map(p=>'<tr><th scope="row">≥ '+p+'%</th>'+gValues.map(g=>
  '<td><button data-p="'+p+'" data-g="'+g+'"></button></td>').join('')+'</tr>').join('');
list('[data-p]').forEach(b=>b.onclick=()=>{pi=+b.dataset.p;growth=+b.dataset.g;update()});
const signs={up:'A rise is required.',down:'A fall is required.',both:'Both a rise and a fall are possible.',
  flat:'The mean cannot change.',nonnegative:'A fall is ruled out. Zero is possible.',nonpositive:'A rise is ruled out. Zero is possible.'};
function history(block,r,s){
  const n=d=>block.filter(x=>x[s+'_sign']===d).length;
  const m=n('up'),k=n('down');
  $('frequency').textContent=m+' require a rise, '+k+' require a fall and '+(111-m-k)+' allow no change under these settings.';
  $('slider').value=period.selectedIndex;
  $('slider').setAttribute('aria-valuetext',span(r)+' · '+interval(r[s+'_lo'],r[s+'_hi'])+' pp');
  const y=v=>75-.71*v;
  const lines=block.map((x,i)=>{
    const l=x[s+'_lo'],h=x[s+'_hi'],now=x.t===r.t;
    return '<line x1="'+(10*i+5)+'" x2="'+(10*i+5)+'" y1="'+y(h)+'" y2="'+y(l)+
      '" stroke="'+(now?'#bc4316':'#418880')+'" stroke-width="'+(now?9:5)+'" stroke-linecap="round"><title>'+
      span(x)+' · '+interval(l,h)+' pp</title></line>';
  }).join('');
  $('timeline').innerHTML='<svg viewBox="0 0 1110 150" preserveAspectRatio="none" role="img" aria-label="All 111 intervals on a common scale from minus 100 to plus 100 percentage points. The centre line marks zero."><path d="M0 75h1110" stroke="#243e48" stroke-width="1"/>'+lines+'</svg>';
  let drift='A strict direction is already unresolved with fixed dependence.';
  if(r.status0==='robust')drift='The direction holds even with unrestricted dependence.';
  if(r.status0==='finite'){
    const [a,b=1]=r.delta0.split('/').map(Number);
    drift='The strict direction first becomes uncertain at '+Number((a/b).toPrecision(5))+' pp of permitted dependence drift ('+r.delta0+' pp exactly).';
  }
  $('drift').textContent=span(r)+' · '+interval(r[s+'_lo'],r[s+'_hi'])+' pp. '+drift;
}
function update(){
  const t=period.value,rule=$('rule').value,panel=$('panel').value,drop=+$('drop').checked,s=$('state').value;
  const get=(time,p,g)=>lookup(time,p,g,rule,panel,drop);
  const r=selected=get(t,pi,growth);
  const lo=r[s+'_lo'],hi=r[s+'_hi'];
  $('prev').disabled=period.selectedIndex===0;
  $('next').disabled=period.selectedIndex===periods.length-1;
  list('[data-t]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.t===t));
  $('target').textContent='Target '+r.year+'   /   '+r.N+' codes   /   Mean change';
  $('range').innerHTML=interval(lo,hi)+' <small>pp</small>';
  $('sample').textContent=r.n+' exact pairs'+(+r.extra?' and '+r.extra+' additional pairs with unrestricted revisions.':' form this panel.');
  $('plot').innerHTML=track(lo,hi)+axis(100);
  $('meaning').textContent='Inflation ≥ '+pi+'% and growth < '+growth+'%. '+signs[r[s+'_sign']];
  $('flags').innerHTML=[0,5,10].map(c=>{
    const yes=r[s+'_gt'+c]==='1';
    return '<span class="'+(yes?'pass':'')+'">&gt; '+c+' pp · '+(yes?'Yes':'No')+'</span>';
  }).join('');
  for(const b of list('[data-p]')){
    const p=+b.dataset.p,g=+b.dataset.g,w=get(t,p,g);
    b.textContent=pp(w[s+'_lo']);
    b.setAttribute('aria-label','Inflation at least '+p+'%, growth below '+g+'%, lower bound '+b.textContent+' pp');
    b.className=w[s+'_gt0']==='1'?'pos':'';
    b.setAttribute('aria-pressed',p===pi&&g===growth);
  }
  const q=union.get(key(t,pi,growth));
  $('common').textContent='Across all 18 comparisons with free dependence, the smallest lower bound is '+pp(q.min_lower)+' pp. '+
    (q.all_gt0==='1'?'All require a rise.':q.all_down==='1'?'All require a fall.':'No strict direction holds across all 18.');
  history(periods.map(x=>get(x.t,pi,growth)),r,s);
}
function reset(g=1){
  period.value='2022Q3';pi=3;growth=g;
  $('rule').value='half';$('panel').value='reported';$('drop').checked=true;$('state').value='free';update();
}
$('slider').oninput=()=>{period.selectedIndex=+$('slider').value;update()};
$('example').onclick=()=>{
  reset();period.value='2008Q2';$('rule').value='digits';$('panel').value='exact';$('drop').checked=false;$('state').value='fixed';update();
};
$('explore').onclick=()=>reset(featureGrowth);
$('reset').onclick=()=>reset();
$('prev').onclick=()=>{period.selectedIndex--;update()};
$('next').onclick=()=>{period.selectedIndex++;update()};
list('[data-t]').forEach(b=>b.onclick=()=>{period.value=b.dataset.t;update()});
list('.settings select, .settings input').forEach(b=>b.onchange=update);
$('row').onclick=()=>download('comparison-'+selected.t+'.csv',Object.keys(selected).join(',')+'\r\n'+Object.values(selected).join(',')+'\r\n');
reset();
const outputs=[
 ['Response matching','111 transitions · count four successive filters'],
 ['Strict directions','4,442 pairs · compare joint assumptions'],
 ['Dependence restrictions','111 transitions · average interval widths'],
 ['Five selected episodes','5 transitions · bounds and critical drift'],
 ['Revisions for 2023','3 transitions · count strict individual changes'],
 ['Panel sensitivity','3 panels · count threshold exceedances'],
 ['Nine definitions','2022 Q3 → Q4 · minimum over 18 settings'],
 ['Independence benchmark','3 transitions · intervals and benchmark'],
 ['Sensitivity to drift','2 transitions · lower endpoints and crossings']
];
function button(file,text){return '<button class="link" data-file="'+file+'">'+text+' ↓</button>'}
$('tableList').innerHTML=outputs.map(([title,desc],i)=>{
  const fig=i>=7,n=fig?i-6:i+1,name=(fig?'figure':'table')+'_0'+n;
  return '<div class="source"><strong>'+(fig?'Figure ':'Table ')+n+'</strong><b>'+title+'</b><span>'+desc+'</span><div>'+
    button(name+'.csv','CSV')+(fig?button(name+'.svg','SVG'):'')+'</div></div>';
}).join('');
list('[data-file]').forEach(b=>b.onclick=()=>download(b.dataset.file));
function active(){
  const here=['overview','explorer','methods','replication'].filter(id=>$(id).getBoundingClientRect().top<innerHeight*.33).pop();
  list('nav a').forEach(a=>a.hash==='#'+here?a.setAttribute('aria-current','location'):a.removeAttribute('aria-current'));
}
addEventListener('scroll',active,{passive:true});active();
})();
