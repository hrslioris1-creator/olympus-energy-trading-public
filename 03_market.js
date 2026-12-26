const pages={}, panel=el('panel');
const avg=a=>sum(a)/a.length,sd=a=>{const m=avg(a);return Math.sqrt(avg(a.map(x=>(x-m)**2)))};
const res=d=>share(d.totals);
const cards=rows=>'<div class="grid">'+rows.map(([t,v,u])=>'<article><small>'+t+'</small><strong>'+v+'</strong><small>'+u+'</small></article>').join('')+'</div>';
function table(labels,rows){
 return '<div class="scroll"><table><thead><tr>'+labels.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
}
function selector(id,days,idx=days.length-1){
 return '<select aria-label="'+id+'" id="'+id+'">'+days.map((d,i)=>'<option value="'+i+'" '+(i===idx?'selected':'')+'>'+d.day+'</option>').join('')+'</select>';
}
function line(values,color='#00796b',unit='€/MWh'){
 const lo=Math.min(...values), hi=Math.max(...values);
 return '<small>'+fmt(lo)+' – '+fmt(hi)+' '+unit+'</small><svg viewBox="0 0 640 96" role="img" aria-label="Series in '+unit+'"><path stroke="#d7e3e5" d="M5 89 H635"/><polyline fill="none" stroke="'+color+'" stroke-width="2.8" points="'+values.map((v,i)=>(5+i*630/Math.max(1,values.length-1))+','+(89-82*(v-lo)/(hi-lo||1))).join(' ')+'"/></svg>';
}
function period(render){
 panel.innerHTML='<div class="flex"><label>From '+selector('from',data,Math.max(0,data.length-28))+'</label><label>To '+selector('to',data)+'</label></div><div id="result"></div>';
 const update=()=>{const a=+el('from').value,b=+el('to').value;el('result').innerHTML=a>b?'<p>Choose an earlier start.</p>':render(data.slice(a,b+1))};
 el('from').onchange=el('to').onchange=update;update();
}
pages.Market=()=>period(ds=>{
 const p=ds.flatMap(d=>d.rows.map(r=>r[1])),mu=avg(p),sigma=Math.sqrt(avg(p.map(x=>(x-mu)**2)));
 const hourly=ds.map(d=>Array.from({length:24},(_,h)=>{
  const v=d.rows.filter(r=>parseInt(r[0])===h).map(r=>r[1]);return v.length?avg(v):null;
 }));
 const v=hourly.flat().filter(x=>x!==null),lo=Math.min(...v),hi=Math.max(...v);
 const heat=hourly.map((row,i)=>'<button onclick="openDay('+data.indexOf(ds[i])+')">'+ds[i].day+'</button>'+row.map((x,h)=>{
  if(x===null)return '<span></span>';
  const f=(x-lo)/(hi-lo||1),c=f<.5?'rgba(0,125,124,'+(1-2*f)+')':'rgba(225,109,32,'+(2*f-1)+')';
  return '<button aria-label="'+ds[i].day+' '+h+'h '+fmt(x)+'" style="background:'+c+'" onclick="el(\'hint\').textContent=this.getAttribute(\'aria-label\')+\' €/MWh\'"></button>';
 }).join('')).join('');
 return '<h1>Greek day-ahead market</h1>'+cards([['Mean price',fmt(mu),'€/MWh'],['Price dispersion',fmt(sigma),'σ · €/MWh'],['Negative prices',p.filter(x=>x<0).length,'15-min intervals'],['Coverage',ds.length,p.length+' intervals']])+
 '<section><h2>Hourly clearing prices</h2><div class="hint" id="hint">Tap a cell for price or a date for the daily report.</div><div class="scroll"><div class="heat"><small>Hour</small>'+hourly[0].map((_,h)=>'<small>'+h+'</small>').join('')+heat+'</div></div><p><i style="background:teal"></i>'+fmt(lo)+' &nbsp; → &nbsp; <i style="background:#e16d20"></i>'+fmt(hi)+' €/MWh · hourly means</p></section>'+
 '<section><h2>Daily mean price</h2>'+line(ds.map(d=>d.mean))+'<h2>Daily RES share</h2>'+line(ds.map(res),'#4367b1','%')+'<div class="flex"><small>'+ds[0].day+'</small><small>'+ds.at(-1).day+'</small></div></section>';
});
pages.Daily=()=>{el('daily').hidden=false;choose(pick.selectedIndex)};
function openDay(i){navigate('Daily');choose(i)}
function navigate(name){
 el('daily').hidden=true;panel.innerHTML='';
 for(const b of el('nav').children)b.classList.toggle('active',b.dataset.page===name);
 pages[name]();
}
