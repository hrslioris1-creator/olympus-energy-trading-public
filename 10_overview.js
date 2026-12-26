pages.Overview=()=>{
 const prices=data.map(d=>d.mean),lo=Math.min(...prices),hi=Math.max(...prices);
 const points=prices.map((x,i)=>[i*900/Math.max(1,prices.length-1),140-125*(x-lo)/(hi-lo||1)]);
 const path=points.map(a=>a.join(',')).join(' ');
 const intraday=spreads.length?sum(spreads.map(d=>spreadDay(d,1))):null;
 const links=[
 ['Market','Explore hourly prices','Select a range and inspect delivery days.'],
 ['Backtest','Compare forecast errors',testDays.length?testDays.length+' days scored against the weekly baseline.':'Load a longer history to evaluate models.'],
 ['Intraday','Test transaction costs',intraday===null?'Import IDA1 data to match auctions.':spreads.length+' days · €'+fmt(intraday)+' after €1/MWh round trip.'],
 ['Battery','Review storage schedules','Compare a forecast schedule with perfect foresight.']];
 panel.innerHTML=`<section class="hero"><div class="flex"><span>PUBLIC EDITION &nbsp; / &nbsp; SYNTHETIC DATA</span><span>${data[0].day} — ${data.at(-1).day}</span></div>
 <h1>Power market research</h1><p>Daily mean clearing price · €/MWh</p>
 <svg role="img" aria-label="Daily mean DAM prices" viewBox="0 0 900 155"><defs><linearGradient id="tint" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#35e4bf" stop-opacity=".46"/><stop offset="1" stop-color="#35e4bf" stop-opacity="0"/></linearGradient></defs>
 <path d="M0 15H900M0 78H900M0 141H900" stroke="#ffffff30" stroke-dasharray="5 6"/>
 <polygon points="0,155 ${path} 900,155" fill="url(#tint)"/><polyline points="${path}" fill="none" stroke="#65e4c6" stroke-width="3" vector-effect="non-scaling-stroke"/></svg>
 <div class="flex"><span>Low ${fmt(lo)}</span><span>High ${fmt(hi)}</span></div></section>`+
 cards([['DAM days',data.length,'delivery dates'],['Intervals',sum(data.map(d=>d.rows.length)),'quarter hours'],['IDA1 days',paired.length,'matched auctions'],['Forecast MAE',testDays.length?fmt(errors('pred')[0]):'—','Ridge · €/MWh']])+
 '<div class="launch">'+links.map(([k,a,b])=>'<button data-go="'+k+'"><small>'+pageLabel(k).toUpperCase()+' ↗</small><h2>'+a+'</h2>'+b+'</button>').join('')+'</div>'+
 '<footer>Independent synthetic simulation · Public Edition v1.0 · Every value is generated, not HEnEx data. No live trading, quotes or executions.</footer>';
 for(const b of panel.querySelectorAll('[data-go]'))b.onclick=()=>navigate(b.dataset.go);
};
