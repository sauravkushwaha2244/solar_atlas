'use strict';
if(route==='app'){
 const money=n=>'₹'+n.toFixed(3)+' Cr';
 const resetShock=()=>{msg('shockResult','');$('applyShock').disabled=!$('headline').value||!result||$('save').disabled};
 new MutationObserver(()=>{
   $('distribution').hidden=true;
   msg('riskStatus','Run trials for the calculated site.');
   resetShock();
 }).observe($('siteDetails'),{childList:true});
 $('siteform').addEventListener('input',resetShock);
 $('runRisk').onclick=guard(async()=>{
   const base=scenario;
   msg('riskStatus','Calculating…');
   $('runRisk').disabled=true;
   try{
     const d=await api('/api/risk',base);
     if(base!==scenario)return;
     msg('riskStatus','Probability of loss '+(100*d.loss_prob).toFixed(1)+'% · Median '+money(d.p50)+' · 10th–90th percentile '+money(d.p10)+' to '+money(d.p90));
     $('bars').replaceChildren(...d.counts.map((n,i)=>{
       const b=document.createElement('div');
       b.style.height=100*n/Math.max(...d.counts)+'%';
       b.style.background=d.edges[i+1]<=0?'#bc5833':d.edges[i]<0?'#aa862e':'#18725c';
       b.title=money(d.edges[i])+' to '+money(d.edges[i+1])+': '+n+' trials';
       return b;
     }));
     $('axis').replaceChildren(text('small',money(d.edges[0])),text('small','NPV · trials per interval'),text('small',money(d.edges.at(-1))));
     $('distribution').hidden=false;
   }catch(e){msg('riskStatus',e.message)}
   finally{$('runRisk').disabled=$('save').disabled}
 });
 const key='surya.comparison.v1';
 let cases=[];
 try{cases=JSON.parse(sessionStorage.getItem(key)||'[]')}catch{}
 function drawCases(){
   const table=$('caseTable');
   table.replaceChildren();
   if(!cases.length)return;
   for(const label of Object.keys(cases[0])){
     const row=table.insertRow();
     row.append(text('th',label));
     cases.forEach(c=>row.append(text('td',c[label])));
   }
   const row=table.insertRow();row.insertCell();
   cases.forEach((_,i)=>{
     const b=text('button','Remove');
     b.onclick=()=>{cases.splice(i,1);storeCases()};
     row.insertCell().append(b);
   });
 }
 function storeCases(){
   drawCases();
   msg('pinStatus',cases.length===4?'Remove a scenario to add another.':'Saved in this tab only.');
   try{sessionStorage.setItem(key,JSON.stringify(cases))}catch{msg('pinStatus','Available until page reload.')}
 }
 drawCases();
 $('pin').onclick=()=>{
   if(cases.length>=4)return;
   cases.push({Site:scenario.lat+'°, '+scenario.lon+'°',MW:scenario.mw,'Tariff ₹/kWh':scenario.price,
     'PR %':scenario.pr,'Curtailment %':scenario.curtailment,'Discount %':scenario.rate,
     'P50 MWh':result.mwh,'P90 MWh':result.p90_mwh,'P50 NPV':money(result.npv),'P90 NPV':money(result.p90_npv),
     'IRR':$('projectIrr').textContent,'LCOE':$('projectLcoe').textContent});
   storeCases();
 };
 $('printCase').onclick=()=>window.print();
 document.addEventListener('headlines',event=>{
   const select=$('headline');
   select.length=1;
   for(const {title} of event.detail){
     const region=title.match(/\b(Rajasthan|Gujarat|Tamil Nadu|Karnataka|Delhi|Maharashtra|Telangana|Kerala|Assam|Punjab|Madhya Pradesh|Andhra Pradesh|Uttar Pradesh|Bihar|Odisha|Haryana|Ladakh|India)\b/i);
     select.add(new Option('['+(region?.[0]||'Unspecified')+'] '+title,title));
   }
   resetShock();
 });
 $('headline').onchange=()=>{
   const t=$('headline').value;
   $('factor').value=/loan|interest|financ/i.test(t)?'rate':/delay|deadline|permit/i.test(t)?'delay':/grid|cost|transmission/i.test(t)?'connection':'price';
   $('change').value='';resetShock();
 };
 $('shock').oninput=resetShock;
 $('shock').onsubmit=guard(async e=>{
   e.preventDefault();
   if($('applyShock').disabled)return;
   const base=scenario, factor=$('factor').value, change=Number($('change').value);
   if(factor==='delay'&&!Number.isInteger(change))return msg('shockResult','Enter whole years.');
   const updated=base[factor]+change;
   const selection=[$('headline').value,factor,change].join('|');
   const trial=await api('/api/assess',{...base,[factor]:updated});
   if(base===scenario&&selection===[$('headline').value,$('factor').value,Number($('change').value)].join('|')&&!$('applyShock').disabled)
     msg('shockResult','Trial NPV '+money(trial.npv)+' · Change '+money(trial.npv-result.npv)+' · Original case unchanged.');
 });
}
