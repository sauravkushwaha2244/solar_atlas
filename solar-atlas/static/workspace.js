'use strict';
if(route==='app'){
 const sections=[
  ['site','Site & terrain','terrain','M12 22S4 14 4 9a8 8 0 1 1 16 0c0 5-8 13-8 13M15 9a3 3 0 1 1-6 0 3 3 0 1 1 6 0','Site setup'],
  ['assumptions','Assumptions',null,'M3 7h5m4 0h9M3 17h10m4 0h4M8 4h4v6H8zM13 14h4v6h-4z'],
  ['analysis','Scenario analysis','analysisChart','M3 3v18h18M6 15l5-6 4 3 6-8'],
  ['weather','Site weather','weatherTitle','M6 19a4 4 0 0 1 0-8 6 6 0 1 1 12 0a4 4 0 0 1 0 8z'],
  ['finance','Project finance','financeTitle','M3 8l9-5 9 5zM6 11v7m6-7v7m6-7v7M3 21h18','Investment'],
  ['sensitivity','NPV sensitivity','tornadoTitle','M12 3v18M3 6h18M5 10h14M8 14h8M10 18h4'],
  ['risk','NPV risk','riskPanel','M3 20v-5m4 5V9m5 11V4m5 16V8m4 12v-6'],
  ['compare','Compare scenarios','cases','M3 5h7v14H3zM14 5h7v14h-7z'],
  ['budget','Budget optimiser','budgetTitle','M5 2h14v20H5zM8 6h8M9 11h1m4 0h1M9 15h1m4 0h1M9 19h1m4 0h1'],
  ['news','Solar news','newsTitle','M5 4h16v16H5a2 2 0 0 1-2-2V8h2zM9 8h8M9 12h8M9 16h5','Research'],
  ['study','Study review','importStudy','M6 3h12v18H6zM9 8h6M9 14l2 2 4-5'],
  ['ask','Ask the atlas','assistant','M3 4h18v13H9l-6 4zM8 10h.1m4 0h.1m4 0h.1']
 ];
 const select=$('workspaceSelect'), rail=$('railLinks');
 const articles=new Map(),links=new Map();
 $('workErrors').append($('error'));
 for(const [key,label,id,path,group] of sections){
  if(group)rail.append(text('div',group));
  const link=document.createElement('a');
  link.href='#view-'+key;
  link.addEventListener('click',event=>{
   if(event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
   event.preventDefault();
   if(location.hash!==link.hash)history.pushState(null,'',link.hash);
   display(key);
  });
  link.innerHTML='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+path+'"/></svg>';
  link.append(label);
  rail.append(link);links.set(key,link);
  select.add(new Option(label,key));
  if(id)articles.set(key,$(id).closest('article'));
 }
 const fields=[...$('inputs').querySelectorAll('fieldset')];
 const tabs=fields.map((field,i)=>{
  const tab=text('button',['Energy','Capital costs','Operations','Tax & financing'][i]);
  tab.type='button';
  tab.onclick=()=>showGroup(i);
  $('inputTabs').append(tab);
  return tab;
 });
 function showGroup(index){
  fields.forEach((field,i)=>{
   field.classList.toggle('offscreenPanel',index!==i);
   tabs[i].setAttribute('aria-pressed',index===i);
  });
 }
 showGroup(0);
 const dialog=$('mapDialog');
 $('centerMap').onclick=()=>map?.setView(marker.getLatLng(),Math.max(map.getZoom(),7),{animate:false});
 $('expandMap').onclick=()=>{
  dialog.append($('mapFrame'));
  dialog.showModal();
  resizeVisuals();
 };
 $('closeMap').onclick=()=>dialog.close();
 dialog.addEventListener('close',()=>{
  $('mapDock').append($('mapFrame'));
  resizeVisuals();
  $('expandMap').focus({preventScroll:true});
 });
 function updateSite(){
  const name=Object.keys(sites).find(k=>sites[k][0]===scenario.lat&&sites[k][1]===scenario.lon);
  msg('mapSite',name||'Selected site');
  marker?.setTooltipContent(name?name.split(',')[0]:'Selected site');
  msg('activeSite',(name||scenario.lat+'\u00b0 N, '+scenario.lon+'\u00b0 E')+' \u00b7 '+scenario.mw+' MW');
 }
 new MutationObserver(updateSite).observe($('siteDetails'),{childList:true});
 updateSite();
 function resizeVisuals(){
  if($('map').offsetWidth)map?.invalidateSize({animate:false});
  if($('analysisChart').offsetWidth)chart?.resize();
  if($('tornadoChart').offsetWidth)tornadoChart?.resize();
 }
 function display(key){
  if(dialog.open)dialog.close();
  if(!links.has(key))key='site';
  for(const [name,link] of links){
   if(name===key)link.setAttribute('aria-current','page');
   else link.removeAttribute('aria-current');
  }
  select.value=key;
  msg('workTitle',links.get(key).textContent);
  for(const [name,panel] of articles)panel.classList.toggle('offscreenPanel',name!==key);
  $('settingsPanel').classList.toggle('offscreenPanel',!['site','assumptions'].includes(key));
  $('locationGroup').classList.toggle('offscreenPanel',key!=='site');
  $('inputGroup').classList.toggle('offscreenPanel',key!=='assumptions');
  window.scrollTo({top:0,behavior:'instant'});
  resizeVisuals();
 }
 select.onchange=()=>location.hash='view-'+select.value;
 window.addEventListener('hashchange',()=>display(location.hash.replace(/^#view-/,'')));
 $('siteform').addEventListener('invalid',event=>{
  if($('siteform').querySelector('input:invalid, select:invalid')!==event.target)return;
  const i=fields.indexOf(event.target.closest('fieldset'));
  const key=i===-1?'site':'assumptions';
  history.replaceState(null,'','#view-'+key);
  display(key);
  if(i!==-1)showGroup(i);
 },true);
 new ResizeObserver(resizeVisuals).observe($('workspaceBody'));
 window.addEventListener('beforeprint',resizeVisuals);
 window.addEventListener('afterprint',resizeVisuals);
 display(location.hash.replace(/^#view-/,''));
}
