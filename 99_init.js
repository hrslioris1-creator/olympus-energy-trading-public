for(const name of ['Overview','Market','Daily','Statistics','Forecast','Backtest','Intraday','Trading','Risk','Battery']){
 const b=document.createElement('button');b.textContent=name;b.onclick=()=>navigate(name);el('nav').append(b);
}
navigate('Overview');
