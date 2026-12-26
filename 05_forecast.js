const testDays=data.filter(d=>d.pred);
function errors(key){
 const e=testDays.flatMap(d=>d.pred.map((_,j)=>d[key][j]-d.rows[j][1]));
 return [avg(e.map(Math.abs)),Math.sqrt(avg(e.map(v=>v*v))),avg(e)];
}
function replay(render){
 if(!testDays.length){panel.innerHTML='<section>Insufficient eligible v01 data. Load the full example window.</section>';return}
 render();
}
pages.Forecast=()=>replay(()=>{
 const m=errors('pred'),n=errors('naive');
 panel.innerHTML='<h1>Prometheus · Price forecast</h1><p>Synthetic walk-forward evaluation · '+testDays[0].day+' to '+testDays.at(-1).day+' · '+testDays.length+' eligible days. Prices and errors in €/MWh.</p>'+
 '<section>'+table(['Model','MAE','RMSE','Bias'],[['Ridge',...m.map(fmt)],['Extra Trees',...errors('trees').map(fmt)],['Same slot last week',...n.map(fmt)]])+
 '<p>Lower MAE wins on average absolute error. Bias = forecast minus actual. Only delivery history through D−2 enters the model.</p></section>'+
 '<section>'+selector('forecastDay',testDays)+'<div id="predview"></div></section>';
 const show=()=>{
  const d=testDays[+el('forecastDay').value];
  el('predview').innerHTML='<p>Quarter-hourly prices · €/MWh</p>'+table(['Start','Actual','Ridge','Trees','Week lag','Ridge error'],d.rows.map((r,j)=>[r[0],fmt(r[1]),fmt(d.pred[j]),fmt(d.trees[j]),fmt(d.naive[j]),signed(d.pred[j]-r[1])]));
 };el('forecastDay').onchange=show;show();
});
