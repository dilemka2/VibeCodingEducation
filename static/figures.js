'use strict';
// All output formats use the same aggregate snapshot as the visible page.
function saveFigure(blob,name){
 const url=URL.createObjectURL(blob),a=document.createElement('a');
 a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function figurePNG(f){
 const c=document.createElement('canvas');c.width=2000;c.height=3000;
 const ctx=c.getContext('2d');ctx.scale(2,2);
 ctx.fillStyle='#ffffff';ctx.fillRect(0,0,1000,1500);
 let y=48;
 function paragraph(value,size,bold=false,color='#193d30'){
  ctx.fillStyle=color;ctx.font=(bold?'600 ':'400 ')+size+'px Arial';
  let line='';
  for(const word of value.split(' ')){
   if(ctx.measureText(line+word).width>904){ctx.fillText(line,48,y);y+=size*1.4;line=''}
   line+=word+' ';
  }
  ctx.fillText(line,48,y);y+=size*1.4;
 }
 paragraph('VibeCoding Education    /    Житомирська політехніка',17);
 y+=15;paragraph(f.title,29,true);paragraph(f.sub,19);
 for(const row of f.rows){
  y+=20;paragraph(row.label,20,true);
  for(const b of row.bars){
   ctx.fillStyle='#e8eeeb';ctx.fillRect(48,y-14,670,17);
   ctx.fillStyle=b.before?'#557193':'#247157';ctx.fillRect(48,y-14,b.p*6.7,17);
   ctx.font='bold 18px Arial';ctx.fillText(b.text,735,y);y+=33;
  }
 }
 y+=16;paragraph(f.note,17,false,'#4d6259');
 const out=document.createElement('canvas');out.width=c.width;out.height=Math.ceil((y+24)*2);
 out.getContext('2d').drawImage(c,0,0);out.toBlob(blob=>saveFigure(blob,f.id+'.png'));
}
function mountFigure(anchor,figures,details){
 if(!anchor||!figures.length)return;
 const el=document.createElement('section');el.className='panel fig6';
 anchor.before(el);
 el.innerHTML=`<div class="fig-tools"><div class="actions"><button data-png>PNG ↓</button><button class="secondary" data-report>${t('Звіт','Report')} ↓ TXT</button></div></div><div aria-live="polite"></div>`;
 const body=el.lastElementChild;
 function draw(i){
  const f=figures[i];
  body.innerHTML=`<h2>${esc(f.title)}</h2><p>${esc(f.sub)}</p>`+f.rows.map(r=>`<div class="fig-row"><b>${esc(r.label)}</b>${r.bars.map(b=>`<div class="fig-bar"><div><i class="${b.before?'before':''}" style="width:${b.p}%"></i></div><span>${esc(b.text)}</span></div>`).join('')}</div>`).join('')+`<small>${esc(f.note)}</small>`;
  el.querySelector('[data-png]').onclick=()=>figurePNG(f);
 }
 if(figures.length>1){
  const select=document.createElement('select');select.setAttribute('aria-label',t('Обрати питання','Choose question'));
  figures.forEach((f,i)=>select.add(new Option(f.title,i)));
  select.onchange=()=>draw(+select.value);el.firstElementChild.prepend(select);
 }
 el.querySelector('[data-report]').onclick=()=>{
  const report=['VibeCoding Education · Житомирська політехніка',t('Звіт сформовано','Report generated')+' (UTC) '+new Date().toISOString(),details];
  for(const f of figures){
   report.push('',f.title,f.sub);
   for(const r of f.rows)report.push(r.label+' — '+r.bars.map(b=>b.text).join(' / '));
   report.push(f.note);
  }
  saveFigure(new Blob(['\uFEFF'+report.join('\r\n')],{type:'text/plain;charset=utf-8'}),'VibeCoding-'+figures[0].id.split('-')[0]+'.txt');
 };
 draw(0);
}
function surveyFigure(s,qs,group){
 if(!s.n)return;
 const label=group==='students'?t('Студенти','Students'):t('Усі учасники','All participants');
 const period=s.period, dates=[period.first&&('UTC '+period.first+' — '+period.last),period.undated?t('Без дати: ','Undated: ')+period.undated:''].filter(Boolean).join(' · ');
 const figures=qs.map(q=>({
  title:q.question,id:'survey-'+group+'-'+q.id,sub:label+' · n = '+s.n+' · '+dates,
  rows:q.options.map((label,j)=>{
   const n=s.distributions[q.id][j],p=100*n/s.n;
   return {label,bars:[{p,text:n+' / '+s.n+'   ·   '+p.toFixed(1)+'%'}]};
  }),note:t('Частки від усіх анкет вибраної групи. Добровільна вибірка не представляє весь потік.','Shares of all responses in the selected group. The volunteer sample does not represent the entire cohort.')
 }));
 const first=figures.splice(qs.findIndex(q=>q.id==='identity'),1)[0];
 mountFigure(main.querySelector('.ring-grid'),[first,...figures],t('Опитування про практики програмування','Programming habits survey'));
}
function pilotFigure(s){
 const groups=Object.entries(s);
 let details=groups.map(([k,v])=>cohortName(k)+' · '+t('зареєстровано / вхідних форм / пар / підтвердили дотримання інструкції','enrolled / pre / pairs / reported adherence')+' — '+[v.enrolled,v.pre_n,v.paired_n,v.protocol_n].join(' / ')).join('\n');
 const visible=groups.filter(([,v])=>v.paired_n>=3);
 if(!visible.length)return;
 for(const [key,v] of visible)details+='\n'+cohortName(key)+' · '+t('медіана часу уроку з перервами, с','median lesson time incl. pauses, s')+' — '+v.median_seconds;
 if(visible.length===2){
  const diff=s.experimental.measures.total.delta-s.control.measures.total.delta;
  const summary=t('Різниця змін загального бала (експериментальна мінус контрольна)','Difference in overall changes (experimental minus control)')+' · '+(diff>0?'+':'')+diff.toFixed(2)+t(' в.п.',' pp');
  details+='\n'+summary;
  const info=document.createElement('p');info.className='notice';info.textContent=summary;
  main.querySelector('.grid.two').before(info);
 }
 const figures=Object.entries(criterionNames()).reverse().map(([key,name])=>({
  id:'pilot-'+key,title:name+' · '+t('до та після','before and after'),
  sub:t('Середній бал у відсотках від максимуму. Лише завершені пари.','Mean score as a percentage of maximum. Completed pairs only.'),
  rows:visible.map(([k,v])=>{
   const m=v.measures[key];
   return {label:cohortName(k)+' · n = '+v.paired_n+' · Δ '+(m.delta>0?'+':'')+m.delta+t(' в.п.',' pp'),
    bars:['pre','post'].map((phase,i)=>({p:m[phase],before:!i,text:(i?t('Після','After'):t('До','Before'))+'   '+m[phase]+'%'}))};
  }),note:t('Показано групи з ≥3 парами. Зміна балів сама по собі не доводить впливу навчання.','Only groups with ≥3 pairs are shown. Score changes alone do not establish a learning effect.')
 }));
 mountFigure(main.querySelector('.grid.two'),figures,details);
}
