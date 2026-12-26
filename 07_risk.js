function risk(p){
 const loss=p.map(x=>-x),v=quantile(loss,.95),tail=loss.filter(x=>x>=v);
 let peak=0,dd=0;
 for(const x of equity(p)){peak=Math.max(peak,x);dd=Math.max(dd,peak-x)}
 return [v,avg(tail),dd,tail.length];
}
pages.Risk=()=>replay(()=>sizeControl('Aegis · Historical risk','One-day losses on the synthetic Hermes book. Descriptive sample statistics, not a forward risk limit. A negative loss quantile indicates a gain at that percentile.',mw=>{
 const p=pnlDays(mw),[v,c,dd,n]=risk(p);
 el('desk').innerHTML=cards([['VaR 95%',fmt(v),'€ · daily loss'],['Tail mean',fmt(c),'€ · '+n+' days'],['Max drawdown',fmt(dd),'€ · daily closes'],['Worst day',fmt(Math.min(...p)),'€ · net result']])+
 '<section><h2>Settlement stress</h2><p>Parallel shift in all settlement prices, holding simulated positions and strikes fixed.</p>'+table(['Shock €/MWh','Total €','Worst day €','Drawdown €'],[-100,-50,0,50,100].map(s=>{const a=pnlDays(mw,s);return [signed(s),fmt(sum(a)),fmt(Math.min(...a)),fmt(risk(a)[2])]}))+'</section>'+
 '<section><h2>Daily results · worst first</h2>'+table(['Day','Net €','Net MWh'],testDays.map((d,i)=>[d.day,p[i],sum(d.book.map(x=>x[0]))*mw]).sort((a,b)=>a[1]-b[1]).map(([d,x,q])=>[d,signed(x),signed(q)]))+'</section>';
}));
