function quantile(a,p){
 const s=[...a].sort((a,b)=>a-b),k=p*(s.length-1),i=Math.floor(k);
 return s[i]+(k-i)*((s[i+1]??s[i])-s[i]);
}
function corr(a,b){
 const ma=avg(a),mb=avg(b),den=sd(a)*sd(b);
 return den?fmt(avg(a.map((x,i)=>(x-ma)*(b[i]-mb)))/den):'—';
}
pages.Statistics=()=>period(ds=>{
 const p=ds.flatMap(d=>d.rows.map(r=>r[1])),a=ds.map(d=>d.mean),b=ds.map(res);
 const differences=ds.flatMap(d=>d.rows.slice(1).map((r,i)=>r[1]-d.rows[i][1]));
 const q=x=>fmt(quantile(p,x));
 const ordered=[...ds].sort((a,b)=>b.mean-a.mean);
 return '<h1>Price distribution</h1>'+cards([['Median',q(.5),'€/MWh'],['P05 / P95',q(.05)+' / '+q(.95),'€/MWh'],['Change σ',fmt(sd(differences)),'€/MWh · 15 min'],['Price × RES',corr(a,b),ds.length+' daily pairs']])+
 '<section><h2>Days ranked by mean price</h2><p>Price × RES is Pearson correlation between daily average price and daily RES share. A dash means no variation. Association alone does not identify a cause.</p>'+
 table(['Date','Mean','σ levels','P95','RES share','Negative slots'],ordered.map(d=>{
 const v=d.rows.map(r=>r[1]);return [d.day,fmt(d.mean),fmt(sd(v)),fmt(quantile(v,.95)),fmt(res(d))+'%',v.filter(x=>x<0).length]
 }))+'<p><small>Prices in €/MWh. Change σ uses within-day differences only. Percentiles use linear interpolation.</small></p></section>';
});
