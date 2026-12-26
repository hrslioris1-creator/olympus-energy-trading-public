pages.Battery=()=>replay(()=>{
 const b=testDays.map(d=>d.battery),net=b.map(d=>sum(d.net)),best=sum(b.map(d=>d.ceiling));
 panel.innerHTML='<h1>Titan · Battery dispatch</h1><p>100 MWh · 25 MW · 90% round trip · up to two cycles/day. Hourly schedule fixed using Ridge forecasts. Settled at actual hourly mean prices with €4 per discharged MWh for wear.</p>'+
 cards([['Simulated €',fmt(sum(net)),net.length+' days'],['Hindsight €',fmt(best),'perfect information'],['Gap €',fmt(best-sum(net)),'hindsight − simulated'],['Loss days',net.filter(x=>x<-.001).length,'below zero']])+
 '<section>'+selector('batteryDay',testDays)+'<div id="storage"></div></section><small>Empty at both day boundaries. Hindsight is an upper bound under identical constraints. No capex, fixed costs, grid charges or execution frictions.</small>';
 const show=()=>{
  const j=+el('batteryDay').value,d=b[j];
  el('storage').innerHTML='<p>Day result €'+fmt(net[j])+' · Hindsight €'+fmt(d.ceiling)+'</p><h2>Stored energy at hour end</h2>'+line([0,...d.schedule.map(r=>r[2])],'#00796b','MWh')+
  '<div class="flex"><small>00:00</small><small>24:00</small></div><p>Prices in €/MWh · energy in MWh</p>'+
  table(['Hour','Forecast','Actual','Charge','Discharge','Stored','Net €'],d.schedule.map((r,i)=>[i+':00',fmt(d.expected[i]),fmt(d.prices[i]),...r.map(fmt),signed(d.net[i])]));
 };el('batteryDay').onchange=show;show();
});
