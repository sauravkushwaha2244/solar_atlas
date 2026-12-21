'use strict';
const $=id=>document.getElementById(id);
const sites={'Bhadla, Rajasthan':[27.5,71.93],'Pavagada, Karnataka':[14.28,77.45],'Rewa, Madhya Pradesh':[24.49,81.57],'Kutch, Gujarat':[23.73,69.84],'Kamuthi, Tamil Nadu':[9.35,78.39],'Guwahati, Assam':[26.14,91.74],'Pune, Maharashtra':[18.52,73.86],'Port Blair, Andaman Islands':[11.62,92.73],'Leh, Ladakh':[34.15,77.58]};
const defaults={
 lat:27.5,lon:71.93,mw:1,price:3.2,modules:1.35,inverters:.35,bos:1.20,epc:.60,land:0,connection:.25,
 opex:5,rate:8,life:25,delay:1,pr:78,tilt:null,availability:100,curtailment:0,
 initial_degradation:1,annual_degradation:.4,replacement_cost:.25,replacement_year:11,
 tax:0,depreciation_years:20,debt_share:0,debt_rate:8,debt_years:12,degradation_mode:'linear'
};
const fieldGroups=[
 ['Energy',[
  ['mw','DC capacity (MW)',.001,50000],['tilt','South-facing tilt (°)',0,90],
  ['pr','PR before temperature (%)',1,100],['availability','Availability (%)',0,100],
  ['curtailment','Curtailment (%)',0,100],['initial_degradation','First-year degradation (%)',0,25],
  ['annual_degradation','Later annual degradation (%)',0,10]
 ]],
 ['Upfront capital cost',[
  ['modules','Modules (₹ crore/MW)',0,100],['inverters','Inverters (₹ crore/MW)',0,100],
  ['bos','Balance of system (₹ crore/MW)',0,100],['epc','EPC (₹ crore/MW)',0,100],
  ['land','Land (₹ crore total)',0,100000],['connection','Grid evacuation (₹ crore total)',0,100000]
 ]],
 ['Operating assumptions',[
  ['price','Sale tariff (₹/kWh)',0,100],['opex','Annual O&M (₹ lakh/MW)',0,1000],
  ['replacement_cost','Inverter replacement (₹ crore/MW)',0,100],['replacement_year','Replacement operating year',1,60,1],
  ['life','Operating life (years)',1,60,1],['delay','Construction delay (years)',0,15,1],
  ['rate','Real discount rate (%)',0,50]
 ]],
 ['Tax and financing',[
  ['tax','Effective income tax (%)',0,60],['depreciation_years','Depreciation life (years)',1,60,1],
  ['debt_share','Debt share of capex (%)',0,95],['debt_rate','Real loan interest (%)',0,50],
  ['debt_years','Loan tenor (years)',1,60,1]
 ]]
];
let scenario={...defaults},result,chart,homeChart,tornadoChart,marker,map,serial=0;
const path=location.pathname;
const route=({'/':'home','/login':'auth','/app':'app','/methods':'methods'})[path]||'home';
$(route).hidden=false;
document.querySelectorAll('nav a').forEach(a=>{if(a.pathname===path)a.setAttribute('aria-current','page')});
const SURL=location.origin+'/gateway',SKEY='sb_publishable_u8Rx_mnKYfCj8-w4W7s2AQ_GhJH9Fdj';
const sb=supabase.createClient(SURL,SKEY,{auth:{storageKey:'sb-pougdeuqsjagudgnclea-auth-token'}});
const month='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
const colors=['#b2c7af','#89aa9a','#c9a86e','#e47d43','#2e6457','#142e29'];
function msg(id,value){$(id).textContent=value}
function text(tag,content){const el=document.createElement(tag);el.textContent=content;return el}
async function api(url,body){
 const options=body===undefined?undefined:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)};
 const response=await fetch(url,options);
 const data=await response.json();if(!response.ok)throw Error(data.error||'Request failed');return data
}
function fillCities(el){for(const name of Object.keys(sites))el.add(new Option(name,name))}
function chartBase(){return {color:colors,animation:false,tooltip:{trigger:'axis',confine:true},grid:{left:45,right:20,top:42,bottom:33},legend:{type:'scroll',left:10,textStyle:{fontSize:11}},xAxis:{type:'category',data:month,boundaryGap:false,axisTick:{show:false},axisLine:{lineStyle:{color:'#bccbbf'}},axisLabel:{color:'#566b61'}},yAxis:{type:'value',splitLine:{lineStyle:{color:'#e9ede7'}},axisLabel:{color:'#566b61'}}}}
function line(name,data,i){return {name,type:'line',smooth:.18,data,symbolSize:4,showSymbol:false,lineStyle:{width:i===4?2.6:1.7},emphasis:{focus:'series'}}}
function plot(c,r,mode){
 let opt=chartBase();
 if(mode==='Irradiation history'||mode==='Temperature history'){
  const isTemperature=mode==='Temperature history';
  const measurements=isTemperature?r.temperature:r.history;
  const unit=isTemperature?'°C':'kWh/m²/day';
  const rows=measurements.flatMap((arr,y)=>arr.map((v,m)=>[m,y,v]));
  opt={tooltip:{formatter:p=>r.years[p.value[1]]+' · '+month[p.value[0]]+'<br>'+p.value[2]+' '+unit},grid:{left:48,right:10,top:10,bottom:70},xAxis:{type:'category',data:month},yAxis:{type:'category',data:r.years.map(String)},visualMap:{min:isTemperature?Math.floor(Math.min(...measurements.flat())):0,max:isTemperature?Math.ceil(Math.max(...measurements.flat())):9,orient:'horizontal',left:'center',bottom:0,inRange:{color:['#f4f3d8','#a6c4a4','#245f4d']}},series:[{type:'heatmap',data:rows}]}
 }else if(mode==='Discounted cash flow'){
  opt.xAxis.data=r.flows.map((_,i)=>'Year '+i);opt.yAxis.name='₹ crore';
  opt.series=[{...line('Cumulative discounted cash flow',r.flows,4),areaStyle:{opacity:.14},markLine:{symbol:'none',data:[{yAxis:0}]}}];opt.dataZoom=[{type:'inside'}]
 }else if(mode==='Annual generation history'){
  opt.xAxis.data=r.years.map(String);opt.yAxis.name='MWh';
  opt.series=[{...line('Historical weather replay',r.history_mwh,4),markLine:{symbol:'none',data:[{name:'P50',yAxis:r.mwh},{name:'P90',yAxis:r.p90_mwh}]}}];
 }else if(mode==='Temperature adjustment'){
  opt.yAxis.name='Effective PR (%)';
  opt.series=[line('Monthly effective PR',r.temperature_factor.map(factor=>Number((scenario.pr*factor).toFixed(2))),4)];
 }else{
  opt.yAxis.name='kWh/m²/day';
  opt.series=[line('Horizontal',r.prediction,0),line('Fixed tilt',r.tilted,4)];
 }
 c.setOption(opt,true)
}
async function home(){
 const name=$('homeCity').value;const [lat,lon]=sites[name];const r=await api('/api/assess',{...defaults,lat,lon});
 if(name!==$('homeCity').value)return;
 msg('homeName',name.split(',')[0]);msg('homeEnergy',Math.round(r.mwh).toLocaleString('en-IN')+' MWh');
 $('homeOpen').href='/app?lat='+lat+'&lon='+lon;plot(homeChart,r,'overview')
}
function readForm(){
 return Object.fromEntries([...new FormData($('siteform'))].map(([key,value])=>{
  if(key==='degradation_mode')return [key,value];
  return [key,key==='tilt'&&value===''?null:Number(value)];
 }));
}
function fillForm(v){Object.entries(v).forEach(([k,n])=>{if($('siteform').elements[k])$('siteform').elements[k].value=n})}
function restoreScenario(inputs){
 if(!('cost' in inputs)||'modules' in inputs)return {...defaults,...inputs};
 const cost=Number(inputs.cost);
 return {...defaults,initial_degradation:0,annual_degradation:.5,degradation_mode:'compound',
  replacement_cost:0,modules:cost*1.35/3.5,inverters:cost*.35/3.5,bos:cost*1.2/3.5,epc:cost*.6/3.5,...inputs};
}
const numberFormat=(value,digits=2)=>value.toLocaleString('en-IN',{maximumFractionDigits:digits});
const metricValue=(value,unit,digits=2)=>value===null?'Unavailable':numberFormat(value,digits)+unit;
const capexLabels={modules:'Modules',inverters:'Inverters',bos:'Balance of system',epc:'EPC',land:'Land',connection:'Grid evacuation'};
function renderFinance(r){
 msg('financeCapex','₹'+numberFormat(r.capex,3)+' Cr');
 msg('projectIrr',metricValue(r.irr,'%'));
 msg('projectLcoe',r.lcoe===null?'Unavailable':'₹'+numberFormat(r.lcoe,3)+'/kWh');
 msg('breakEven',r.breakeven_tariff===null?'Unavailable':'₹'+numberFormat(r.breakeven_tariff,3)+'/kWh');
 const rows=Object.entries(r.capex_breakdown).map(([key,value])=>{
  const row=document.createElement('tr'),label=text('th',capexLabels[key]);
  label.scope='row';row.append(label,text('td',numberFormat(value,3)));return row;
 });
 $('capexRows').replaceChildren(...rows);
 msg('replacementSummary',r.replacement_year===null?'':('Inverter replacement carries ₹'+numberFormat(r.replacement_cost,3)+' Cr in operating year '+r.replacement_year+'.'));
 $('debtMetrics').hidden=!r.debt;
 if(r.debt){
  msg('debtAmount','₹'+numberFormat(r.debt.amount,3)+' Cr');
  msg('equityAmount','₹'+numberFormat(r.debt.equity,3)+' Cr');
  msg('equityIrr',metricValue(r.debt.equity_irr,'%'));
  msg('minimumDscr',metricValue(r.debt.dscr_min,'×')+' · year '+r.debt.dscr_year);
  msg('averageDscr',metricValue(r.debt.dscr_avg,'×'));
 }
 msg('tornadoBaseline','P50 project NPV ₹'+numberFormat(r.npv,3)+' Cr. Bars show changes from this value.');
 msg('tornadoPrNote',r.pr_high<1.1*scenario.pr-1e-8?'The upper PR case is capped at 100%.':'');
 const caseLabel=(name,index)=>name==='Weather yield'?(index===1?'P90':'P50'):(index===1?'−10%':'+10%');
 $('sensitivityRows').replaceChildren(...r.sensitivity.map(([name,low,high])=>{
  const row=document.createElement('tr'),label=text('th',name);
  label.scope='row';
  row.append(label,text('td',caseLabel(name,1)+' · '+numberFormat(low,3)),text('td',caseLabel(name,2)+' · '+numberFormat(high,3)));
  return row;
 }));
 tornadoChart.setOption({
  color:['#c07843','#2c6d58'],animation:false,
  grid:{left:111,right:16,top:42,bottom:40},
  legend:{data:['Lower input / P90','Higher input / P50'],textStyle:{fontSize:10}},
  tooltip:{trigger:'axis',confine:true,formatter:items=>{
   const [name,low,high]=r.sensitivity[items[0].dataIndex];
   return name+'<br>'+caseLabel(name,1)+' NPV ₹'+numberFormat(low,3)+' Cr<br>'+caseLabel(name,2)+' NPV ₹'+numberFormat(high,3)+' Cr';
  }},
  xAxis:{type:'value',name:'NPV change (₹ Cr)',nameLocation:'middle',nameGap:25},
  yAxis:{type:'category',inverse:true,data:r.sensitivity.map(row=>row[0]),axisLabel:{fontSize:11}},
  series:[
   {type:'bar',name:'Lower input / P90',data:r.sensitivity.map(row=>row[1]-r.npv)},
   {type:'bar',name:'Higher input / P50',data:r.sensitivity.map(row=>row[2]-r.npv)}
  ]
 },true);
}
async function calculate(){
 const token=++serial;const v=readForm();const r=await api('/api/assess',v);
 if(token!==serial)return;
 scenario=v;result=r;$('matched').checked=false;msg('impact','');msg('answer','');msg('saveMsg','');msg('error','');msg('terrainText','Sample local elevation and slope around the assessed coordinates.');
 msg('output',Math.round(r.mwh).toLocaleString('en-IN')+' MWh');msg('npv','₹'+r.npv.toFixed(2)+' Cr');msg('pay',r.payback===null?'Beyond horizon':r.payback+' years');
 msg('p90Output','P90 '+Math.round(r.p90_mwh).toLocaleString('en-IN')+' MWh');
 msg('p90Npv','P90 ₹'+r.p90_npv.toFixed(2)+' Cr');
 msg('budgetResult','');
 msg('siteDetails','Solar grid centre '+r.cell[1]+'° N, '+r.cell[0]+'° E · South-facing tilt '+r.tilt+'° · P50 and P90 from '+r.years.length+' weather years.');
 plot(chart,r,$('view').value);if(marker){
  const moved=!marker.getLatLng().equals([v.lat,v.lon]);
  marker.setLatLng([v.lat,v.lon]);
  if(moved)map.setView(marker.getLatLng(),Math.max(7,map.getZoom()),{animate:false});
 }
 renderFinance(r);
 updateWeather();
}
let weatherRequest=0;
function weatherValue(value,unit,maximumFractionDigits=1){
 return value===null?'Unavailable':value.toLocaleString('en-IN',{maximumFractionDigits})+' '+unit;
}
function weatherEnergy(mwh){
 if(mwh===null)return 'Unavailable';
 return mwh<1?weatherValue(mwh*1000,'kWh'):weatherValue(mwh,'MWh',2);
}
async function updateWeather(){
 const request=++weatherRequest;
 const {lat,lon,mw,pr,tilt,availability,curtailment,initial_degradation}=scenario;
 $('weatherDetails').hidden=true;
 $('weatherRefresh').disabled=true;
 msg('weatherStatus','Loading weather for the assessed site…');
 try{
  const params=new URLSearchParams({lat,lon,mw,pr,availability,curtailment,initial_degradation});
  if(tilt!==null)params.set('tilt',tilt);
  const data=await api('/api/weather?'+params);
  if(request!==weatherRequest)return;
  msg('weatherTemperature',weatherValue(data.temperature_c,'°C'));
  msg('weatherCloud',weatherValue(data.cloud_percent,'%'));
  msg('weatherWind',weatherValue(data.wind_kmh,'km/h'));
  msg('weatherSun',weatherValue(data.irradiance_wm2,'W/m²'));
  msg('weatherForecast',weatherEnergy(data.forecast_mwh));
  msg('weatherTypical',weatherEnergy(data.typical_mwh));
  const change=data.change_percent;
  msg('weatherChange',change===null?'Daily comparison unavailable.':
   change.toLocaleString('en-IN',{maximumFractionDigits:0,signDisplay:'exceptZero'})+'% versus a typical day this month.');
  msg('weatherStatus','Conditions at '+data.time.replace('T',' · ')+' IST');
  $('weatherDetails').hidden=false;
 }catch(error){
  if(request===weatherRequest)msg('weatherStatus',error.message);
 }finally{
  if(request===weatherRequest)$('weatherRefresh').disabled=false;
 }
}
function showHeadlines(articles){
 document.dispatchEvent(new CustomEvent('headlines',{detail:articles}));
 $('newsHeadlines').replaceChildren(...articles.map(article=>{
  const entry=document.createElement('li');
  const link=text('a',article.title);
  link.href=article.url;link.target='_blank';link.rel='noopener noreferrer';
  const date=text('time',article.date);date.dateTime=article.date;
  entry.append(link,date);
  return entry;
 }));
}
async function loadNews(){
 try{
  const data=await api('/api/news');
  showHeadlines(data.articles);
  $('newsSummarize').disabled=!data.summary_available;
  msg('newsStatus',data.summary_available?'':'Set GEMINI_API_KEY on the server to enable Gemini summaries.');
 }catch(error){msg('newsStatus',error.message)}
}
$('weatherRefresh').onclick=updateWeather;
$('newsSummarize').onclick=async()=>{
 $('newsSummarize').disabled=true;
 msg('newsStatus','Gemini is summarizing the headlines…');
 try{
  const data=await api('/api/news/summary',{});
  showHeadlines(data.articles);
  msg('newsSummary',data.summary);
  $('newsSummary').hidden=false;
  msg('newsStatus','');
 }catch(error){msg('newsStatus',error.message)}
 finally{$('newsSummarize').disabled=false}
};
function guard(fn){return async e=>{try{await fn(e)}catch(err){msg('error',err.message||'Unable to complete request')}}}
async function workspace(){
 loadNews();
 const box=$('inputs');
 for(const [title,group] of fieldGroups){
  const fieldset=document.createElement('fieldset'), grid=document.createElement('div');
  grid.className='assumption-grid';
  for(const [key,name,min,max,step='any'] of group){
   const label=text('label',name),input=document.createElement('input');
   Object.assign(input,{name:key,type:'number',min,max,step,required:key!=='tilt'});
   if(key==='tilt')input.placeholder='Site latitude';
   label.append(input);grid.append(label);
  }
  if(title==='Energy'){
   const label=text('label','Later degradation method'),select=document.createElement('select');
   select.name='degradation_mode';
   select.add(new Option('Linear','linear'));select.add(new Option('Compounded','compound'));
   label.append(select);grid.append(label);
  }
  fieldset.append(text('legend',title),grid);box.append(fieldset);
 }
 fillCities($('siteCity'));$('siteCity').add(new Option('Custom location','custom'));
 const params=new URLSearchParams(location.search);
 if(params.has('lat')&&params.has('lon')){scenario.lat=Number(params.get('lat'));scenario.lon=Number(params.get('lon'))}
 if(params.has('saved')){
  const {data,error}=await sb.from('solar_assessments').select('scenario').eq('id',params.get('saved')).single();if(error)throw error;
  scenario=restoreScenario(data.scenario.inputs);$('memo').value=data.scenario.memo||'';$('limit').value=data.scenario.limit||'';$('revised').value=data.scenario.revised||''
 }
 fillForm(scenario);$('siteCity').value=Object.keys(sites).find(k=>sites[k][0]===scenario.lat&&sites[k][1]===scenario.lon)||'custom';
 chart=echarts.init($('analysisChart'));
 tornadoChart=echarts.init($('tornadoChart'));
 map=L.map('map',{scrollWheelZoom:false,attributionControl:false})
  .setView([scenario.lat,scenario.lon],7);
 L.control.attribution({prefix:false}).addTo(map);

 // Keep the bundled outline visible beneath any missing map tiles.
 map.createPane('indiaOutline').style.zIndex=190;
 fetch('/india.json').then(response=>{
  if(!response.ok)throw Error('The bundled India outline is unavailable');
  return response.json();
 }).then(geo=>{
  L.geoJSON(geo,{
   pane:'indiaOutline',interactive:false,attribution:'Natural Earth',
   style:{color:'#708d74',fillColor:'#b7ceb4',fillOpacity:.65,weight:1}
  }).addTo(map);
 }).catch(error=>console.warn(error.message));

 L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
  maxZoom:19,
  attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
 }).addTo(map);
 marker=L.marker([scenario.lat,scenario.lon],{
  icon:L.divIcon({className:'selectedPin',iconSize:[30,38],iconAnchor:[15,38]}),
  interactive:false,keyboard:false
 }).addTo(map);
 marker.bindTooltip('Selected site',{permanent:true,direction:'bottom',offset:[0,5],className:'siteTag'});
 map.on('click',guard(async e=>{const {lat,lng}=e.latlng;if(lat<6||lat>38||lng<67||lng>98)return;fillForm({lat:lat.toFixed(4),lon:lng.toFixed(4)});$('siteCity').value='custom';if($('siteform').reportValidity())await calculate()}));
 $('siteCity').onchange=guard(async()=>{const coords=sites[$('siteCity').value];if(coords){fillForm({lat:coords[0],lon:coords[1]});await calculate()}});
 $('siteform').onsubmit=guard(async e=>{e.preventDefault();await calculate()});$('view').onchange=()=>result&&plot(chart,result,$('view').value);
 await calculate()
}
$('terrain').onclick=guard(async()=>{
 const {lat,lon}=scenario, button=$('terrain');
 const current=()=>scenario.lat===lat && scenario.lon===lon;
 button.disabled=true;
 msg('terrainText','Sampling elevations…');
 try{
  const response=await fetch('/api/terrain?'+new URLSearchParams({lat,lon}));
  const r=await response.json();
  if(current())msg('terrainText',r.error||('Mean elevation '+r.elevation+' m · Approximate local slope '+r.slope+'°. Four nearby samples from '+r.source+'. A parcel survey is needed for buildable area.'));
 }catch{
  if(current())msg('terrainText','Could not reach the terrain service. Check your connection and try again.');
 }finally{button.disabled=false}
});
$('compare').onclick=guard(async()=>{
 const rv=$('revised').value,lv=$('limit').value;
 if(!rv||!lv||!$('matched').checked||!$('memo').value.trim()||Number(rv)<0||Number(lv)<0){msg('impact','Add the source excerpts, non-negative values and confirm that the allocations are comparable.');return}
 const limit=Number(lv),revised=Number(rv),assessed=scenario;
 const updated=await api('/api/assess',{...assessed,connection:revised});
 if(scenario!==assessed||$('revised').value!==rv||$('limit').value!==lv||!$('matched').checked)return;
 msg('impact','Original allocation ₹'+assessed.connection+' Cr → revised ₹'+revised+' Cr. '+(revised>limit?'Above the entered limit by ₹'+(revised-limit).toFixed(2)+' Cr.':'Within the entered ceiling (inclusive).')+' Revised NPV ₹'+updated.npv.toFixed(2)+' Cr. Based on analyst-confirmed values.');});
$('budgetForm').onsubmit=guard(async event=>{
 event.preventDefault();
 const assessed=scenario,budget=Number($('budgetCeiling').value);
 const sized=await api('/api/budget',{scenario:assessed,budget});
 if(scenario!==assessed||Number($('budgetCeiling').value)!==budget)return;
 if(!sized.mw)msg('budgetResult','The ceiling cannot fund a 1 kW system with these assumptions. Fixed costs are ₹'+numberFormat(sized.fixed,3)+' Cr.');
 else msg('budgetResult','Maximum '+numberFormat(sized.mw,3)+' MW · upfront capex ₹'+numberFormat(sized.capex,5)+' Cr.');
});
$('budgetCeiling').oninput=()=>msg('budgetResult','');
$('qa').onsubmit=guard(async e=>{e.preventDefault();const button=e.target.querySelector('button');button.disabled=true;msg('answer','Retrieving evidence…');
 try{const d=await api('/api/ask',{question:$('question').value,scenario,memo:$('memo').value+'\n'+$('impact').textContent});
 msg('answer',d.answer);const sources=document.createElement('div');d.sources.forEach((s,i)=>{const detail=document.createElement('details');detail.append(text('summary','['+(i+1)+'] '+s.title),text('p',s.passage));if(s.url.startsWith('https://')){const a=text('a','Open source ↗');a.href=s.url;detail.append(a)}sources.append(detail)});$('answer').append(sources)}
 finally{button.disabled=false}});
$('save').onclick=guard(async()=>{const {data}=await sb.auth.getUser();if(!data.user){msg('saveMsg','Sign in to save this scenario.');return}
 const title=($('siteCity').value==='custom'?scenario.lat+'°, '+scenario.lon+'°':$('siteCity').value)+' · '+scenario.mw+' MW';
 const {error}=await sb.from('solar_assessments').insert({title,scenario:{inputs:scenario,memo:$('memo').value,limit:$('limit').value,revised:$('revised').value}});msg('saveMsg',error?error.message:'Saved to your account.')});
async function auth(){
 const {data}=await sb.auth.getUser();
 if(data.user){$('signedOut').hidden=true;$('signedIn').hidden=false;msg('authTitle','Your account');msg('authIntro',data.user.email);
 const {data:rows,error}=await sb.from('solar_assessments').select('id,title,created_at').order('created_at',{ascending:false});if(error)throw error;
 msg('saved',rows.length?'':'Your saved sites will appear here.');for(const row of rows){const a=text('a',row.title+' · '+row.created_at.slice(0,10));a.href='/app?saved='+row.id;$('saved').append(a,document.createElement('br'))}return}
 const settings=await fetch(SURL+'/auth/v1/settings',{headers:{apikey:SKEY}}).then(r=>r.json());
 if(settings.external?.google===false){$('google').disabled=true;msg('googleState','Google sign-in awaits provider activation. Email sign-in is available.')}
}
$('google').onclick=guard(async()=>{const {error}=await sb.auth.signInWithOAuth({provider:'google',options:{redirectTo:location.origin+'/login'}});if(error)throw error});
$('emailform').onsubmit=guard(async e=>{e.preventDefault();const {error}=await sb.auth.signInWithOtp({email:$('email').value,options:{emailRedirectTo:location.origin+'/login'}});msg('authMsg',error?error.message:'Check your email for your sign-in link.')});
$('logout').onclick=guard(async()=>{const {error}=await sb.auth.signOut();if(error)throw error;location.assign('/login')});
window.addEventListener('resize',()=>{chart?.resize();homeChart?.resize();tornadoChart?.resize()});
(async()=>{if(route==='home'){fillCities($('homeCity'));homeChart=echarts.init($('homeChart'));$('homeCity').onchange=guard(home);await home()}
 if(route==='app')await workspace();if(route==='auth')await auth();
 if(route==='methods'){
  const {metrics:m}=await api('/api/assess',defaults);
  if(m.temporal){
   const report=(name,value)=>name+' MAE '+value.ml_mae+' vs '+value.baseline_mae+' kWh/m²/day. Skill '+(100*value.skill).toFixed(1)+'%.';
   msg('metric',report('Rolling-origin Ridge',m.temporal));
   msg('spatialMetric',report('Spatial-block gradient boosting',m.spatial));
   msg('plantMetric','Charanka held-out annual MAE was '+m.plant.holdout_mae_mwh+' MWh before calibration and '+m.plant.calibrated_mae_mwh+' MWh after calibration. The fitted factor was excluded from project estimates.');
  }
 }
 const {data}=await sb.auth.getSession();if(data.session)msg('userlink','Account ↗')
})().catch(err=>msg('error',err.message));
$('passwordform').onsubmit=guard(async e=>{
 e.preventDefault();const email=$('accountEmail').value,password=$('accountPass').value;
 const signup=e.submitter?.value==='signup';
 const {data,error}=signup?await sb.auth.signUp({email,password,options:{emailRedirectTo:location.origin+'/login'}}):await sb.auth.signInWithPassword({email,password});
 if(error){msg('authMsg',error.message);return}if(data.session)location.assign('/login');else msg('authMsg','Check your email to confirm your account before signing in.')
});
$('importStudy').onclick=guard(async()=>{
 const old=$('oldFile').files[0],fresh=$('newFile').files[0];
 if(!old||!fresh||old.size+fresh.size>75000){msg('importState','Select two study CSVs under 75 KB combined.');return}
 try{
 const d=await api('/api/review',{original:await old.text(),revision:await fresh.text(),project:$('projectId').value});
 fillForm({connection:d.old});await calculate();$('revised').value=d.new;$('matched').checked=false;
 $('memo').value+=($('memo').value?'\n':'')+old.name+' / '+fresh.name+' — '+d.source;
 msg('importState','Matched original and revised rows. Review the source excerpt and enter the approved ceiling.')
 }catch(e){msg('importState','Unresolved: '+e.message)}
});
if(route==='app'){
 fetch('/cities.json').then(r=>r.json()).then(cities=>{
 const choices=new Map();
 $('place').oninput=()=>{const q=$('place').value.toLowerCase().trim();
 if(choices.has(q)){const c=choices.get(q);fillForm({lat:c[2],lon:c[3]});$('siteCity').value='custom';map?.setView([c[2],c[3]],7);guard(calculate)();return}
 choices.clear();$('places').replaceChildren();if(q.length<2)return;
 for(const c of cities.filter(c=>c[0].toLowerCase().includes(q)||c[1].toLowerCase().includes(q)).slice(0,16)){const name=c[0]+' ('+c[2]+', '+c[3]+')';choices.set(name.toLowerCase(),c);$('places').append(new Option(name,name))}
 };
 }).catch(()=>msg('error','Place search is unavailable. Select the site by coordinates.'))
}
if(route==='app'){
 const controls=[$('pin'),$('printCase'),$('runRisk'),$('save'),$('compare'),$('terrain'),$('qa').querySelector('button'),$('budgetSubmit')];
 function syncInputs(){const values=readForm();const dirty=Object.keys(values).some(k=>values[k]!==scenario[k]);controls.forEach(el=>el.disabled=dirty);
 const reminder='Calculate the edited inputs to update this assessment.';
 if(dirty||$('saveMsg').textContent===reminder)msg('saveMsg',dirty?reminder:'')}
 $('siteform').addEventListener('input',syncInputs);
 new MutationObserver(syncInputs).observe($('siteDetails'),{childList:true});
}
