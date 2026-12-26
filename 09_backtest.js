const paired=data.filter(d=>d.ida), spreads=paired.filter(d=>d.qty);
function score(days,key){
 const e=days.flatMap(d=>d[key].map((x,i)=>x-d.rows[i][1]));
 return [avg(e.map(Math.abs)),Math.sqrt(avg(e.map(x=>x*x))),avg(e)].map(fmt);
}
function comparison(days){
 return table(['Method','MAE','RMSE','Bias'],[['Weekly',...score(days,'naive')],['Ridge',...score(days,'pred')],['Extra Trees',...score(days,'trees')]]);
}
pages.Backtest=()=>replay(()=>{
 const n=Math.min(28,testDays.length),last=testDays.slice(-n),prior=testDays.slice(0,-n);
 const block=(ds,label)=>'<section><h2>'+label+'</h2><p>'+ds[0].day+' → '+ds.at(-1).day+' · '+ds.length+' days</p>'+comparison(ds)+'</section>';
 panel.innerHTML='<h1>Out-of-sample errors</h1><p>€/MWh · same slots for every model. Models refit daily using delivery history through D−2. Bias = forecast minus actual.</p>'+
 block(last,'Last '+n+' eligible days')+(prior.length?block(prior,'Earlier replay'):'')+
 '<section><h2>Weekly breakdown · MAE</h2><p>Consecutive groups of seven eligible days. A final short group is retained.</p>'+table(['First day','Days','Weekly','Ridge','Trees'],Array.from({length:Math.ceil(testDays.length/7)},(_,i)=>{
 const a=testDays.slice(7*i,7*i+7);return [a[0].day,a.length,...['naive','pred','trees'].map(k=>score(a,k)[0])];
 }))+'</section><small>The last period was previously explored in v0.8. This is a retrospective robustness check, not an untouched test set.</small>';
});
function spreadDay(d,fee){
 return sum(d.qty.map((q,i)=>q*(d.ida[i]-d.rows[i][1])-fee*Math.abs(q)));
}
pages.Intraday=()=>{
 if(!spreads.length){panel.innerHTML='<section>Load at least nine consecutive normal DAM and IDA1 days with --ida-from.</section>';return}
 panel.innerHTML='<h1>DAM → IDA1</h1><p>'+paired.length+' matched days · '+spreads.length+' replay days · '+spreads[0].day+' → '+spreads.at(-1).day+'</p>'+
 '<label>Round-trip cost in €/MWh <select id="fee"><option>0</option><option selected>1</option><option>2</option><option>5</option><option>10</option></select></label><div id="spreadView"></div>'+
 '<section><h2>Matched auction prices</h2><p>'+selector('pairDay',paired)+'</p><div id="pairs"></div></section>'+
 '<small>Synthetic IDA1-style auction only. Invented prices and hypothetical full execution on both legs. No quote, liquidity, collateral or imbalance simulation. The Trading and Risk tabs use a separate synthetic swap.</small>';
 function redraw(){
  const cost=+el('fee').value, p=spreads.map(d=>spreadDay(d,cost)),mwh=sum(spreads.flatMap(d=>d.qty.map(Math.abs)));
  el('spreadView').innerHTML=cards([['Net €',fmt(sum(p)),'simulated'],['Volume',fmt(mwh),'MWh · one leg'],['Positive days',p.filter(x=>x>0).length,'of '+p.length],['Drawdown €',fmt(risk(p)[2]),'daily closes']])+
  '<section><h2>Cumulative result</h2>'+line(equity(p),'#00796b','€')+'<p>For each slot, take the median IDA1 minus DAM spread on D−8 through D−2. Above +5 €/MWh buy 1 MW in DAM and sell in IDA1. Below −5 reverse both legs. Otherwise stay flat.</p>'+
  table(['Round trip','Total €','Worst day €'],[0,1,2,5,10].map(f=>{const x=spreads.map(d=>spreadDay(d,f));return [f+' €/MWh',fmt(sum(x)),fmt(Math.min(...x))]}))+'</section>';
  const d=paired[+el('pairDay').value];
  el('pairs').innerHTML='<p>'+(d.qty?'Day net €'+fmt(spreadDay(d,cost)):'Warm-up or missing history')+'</p>'+table(['Time','DAM','IDA1','Spread','Signal','MW ±'],d.rows.map((r,j)=>[r[0],fmt(r[1]),fmt(d.ida[j]),signed(d.ida[j]-r[1]),d.qty?fmt(d.signal[j]):'—',d.qty?d.qty[j]*4:'—']));
 }
 el('fee').onchange=el('pairDay').onchange=redraw;redraw();
};
