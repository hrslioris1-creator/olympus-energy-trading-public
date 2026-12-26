function pnlDays(mw,shock=0){
 return testDays.map(d=>sum(d.book.map(([q,p])=>mw*(p+shock*q))));
}
function equity(p){
 let e=0;return [0,...p.map(x=>e+=x)];
}
function sizeControl(title,body,render){
 panel.innerHTML='<h1>'+title+'</h1><label>Position cap <select id="size">'+[1,5,10,25].map(x=>'<option>'+x+'</option>').join('')+'</select> MW</label><p>'+body+'</p><div id="desk"></div>';
 const update=()=>render(+el('size').value);el('size').onchange=update;update();
}
pages.Trading=()=>replay(()=>sizeControl('Hermes · Paper trading','Synthetic swaps only. Each slot settles against the previous week’s price as a hypothetical strike. Go long above a €10/MWh forecast premium, short below −€10/MWh, otherwise stay flat. Cost €1/MWh. No observed executable quotes.',mw=>{
 const p=pnlDays(mw),a=testDays.flatMap(d=>d.book).filter(r=>r[0]);
 el('desk').innerHTML=cards([['Net €',fmt(sum(p)),'synthetic'],['Active slots',a.length,'15 min'],['Gross MWh',fmt(a.length*mw/4),'absolute volume'],['Positive days',p.filter(x=>x>0).length,'of '+p.length]])+
 '<section><h2>Cumulative result</h2>'+line(equity(p),'#00796b','€')+'<div class="flex"><small>'+testDays[0].day+'</small><small>'+testDays.at(-1).day+'</small></div></section><section>'+selector('orderDay',testDays)+'<div id="ledger"></div></section>';
 const show=()=>{
  const d=testDays[+el('orderDay').value];
  el('ledger').innerHTML=table(['Time','MWh ±','Strike','Forecast','Actual','Net €'],d.book.map(([q,v],j)=>[d.rows[j][0],signed(q*mw),fmt(d.naive[j]),fmt(d.pred[j]),fmt(d.rows[j][1]),signed(v*mw)]));
 };el('orderDay').onchange=show;show();
}));
