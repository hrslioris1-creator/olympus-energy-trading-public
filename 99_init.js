const moduleNames={Forecast:'PROMETHEUS',Trading:'HERMES',Risk:'AEGIS',Battery:'TITAN'};
function pageLabel(name){
 return moduleNames[name] ? moduleNames[name]+' | '+name : name;
}
for(const name of ['Overview','Market','Daily','Statistics','Forecast','Backtest','Intraday','Trading','Risk','Battery']){
 const b=document.createElement('button');b.dataset.page=name;b.textContent=pageLabel(name);b.onclick=()=>navigate(name);el('nav').append(b);
}
navigate('Overview');
