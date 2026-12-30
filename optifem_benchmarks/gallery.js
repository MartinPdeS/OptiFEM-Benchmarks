const studies=JSON.parse(document.getElementById("data").textContent);
const cards=[...document.querySelectorAll("main details")];
const search=document.querySelector("input");
let filter="All";
function refresh(){
  let count=0;
  for(const card of cards){
    const entry=studies[card.id];
    const hit=filter==="All"||entry.category===filter||filter==="Issues"&&entry.status!=="PASS";
    card.hidden=!hit||![card.id,entry.title,entry.method].join(" ").toLowerCase().includes(search.value.trim().toLowerCase());
    document.getElementById("check-"+card.id).hidden=card.hidden;
    if(!card.hidden)count++;
  }
  document.querySelector("#count").textContent=count+" matching studies";
  document.getElementById("validation").hidden=count===0;
}
search.oninput=refresh;
for(const button of document.querySelectorAll("nav button"))button.onclick=()=>{
  filter=button.textContent;
  for(const option of document.querySelectorAll("nav button"))option.setAttribute("aria-pressed",option===button);
  refresh();
};
function plot(entry,metric,small){
  const values=entry.rows.map(r=>{
    if(!r.samples)return null;
    const times=r.samples.map(s=>s.seconds*1000).sort((a,b)=>a-b);
    const mid=Math.floor(times.length/2);
    return metric==="Error (%)"?100*r.error:metric==="Time (ms)"?(times[mid]+times[times.length-1-mid])/2:r.peak_bytes?r.peak_bytes/1048576:null;
  });
  const clean=values.filter(v=>v!==null);
  if(!clean.length)return "<small>No measurements available</small>";
  const levels=entry.rows.map(row=>row.level);
  const first=levels[0], span=levels.at(-1)-first;
  const top=Math.max(...clean)||1, height=small?96:180, bottom=height-(small?12:35);
  const left=small?18:72, right=342;
  const x=i=>span?left+(levels[i]-first)*(right-left)/span:(left+right)/2;
  const y=v=>bottom-(bottom-20)*v/top;
  let marks="";
  for(const fraction of [0,.5,1]){
    const value=top*fraction, row=y(value);
    marks+='<path d="M'+left+' '+row+'H'+right+'" stroke="#27374b" stroke-dasharray="4 4"/>';
    if(!small)marks+='<text x="62" y="'+(row+4)+'" text-anchor="end">'+Number(value.toPrecision(3))+'</text>';
  }
  for(let i=0;i<values.length;i++){
    const v=values[i];
    if(!small)marks+='<text x="'+x(i)+'" y="168">'+levels[i]+'</text>';
    if(v===null)continue;
    if(i>0&&values[i-1]!==null)marks+='<line x1="'+x(i-1)+'" y1="'+y(values[i-1])+'" x2="'+x(i)+'" y2="'+y(v)+'" stroke="#65e5cb" stroke-width="2.5"/>';
    const label="Level "+levels[i]+" · "+metric+" · "+v.toPrecision(4);
    marks+='<circle cx="'+x(i)+'" cy="'+y(v)+'" r="4" fill="#65e5cb"><title>'+label+'</title></circle>';
  }
  return '<svg viewBox="0 0 360 '+height+'" role="img" aria-label="'+metric+' by level" text-anchor="middle" fill="#b9c9dc" font-size="12">'+marks+'</svg>';
}
function profile(data){
  const left=data.x[0],right=data.x.at(-1),top=Math.max(...data.y);
  const points=data.x.map((x,i)=>[48+290*(x-left)/(right-left),148-124*data.y[i]/top].join(",")).join(" ");
  return `<svg viewBox="0 0 360 180" role="img" aria-label="Finest level profile" font-size="11" fill="#b9c9dc">
  <path d="M48 24H338 M48 86H338 M48 148H338" stroke="#30455b" stroke-dasharray="4 4"/>
  <polygon points="48,148 ${points} 338,148" fill="#65e5cb" opacity=".1"/>
  <polyline points="${points}" stroke="#65e5cb" stroke-width="2" fill="none"/>
  <text x="42" y="28" text-anchor="end">${top.toPrecision(3)}</text><text x="42" y="152" text-anchor="end">0</text>
  <text x="48" y="169">${left.toPrecision(3)}</text><text x="338" y="169" text-anchor="end">${right.toPrecision(3)}</text></svg>`;
}
function draw(canvas,data,mode){
  const ctx=canvas.getContext("2d");
  canvas.width=canvas.height=600;
  const max=Math.max(...data.points.flat());
  const values=mode==="Error"?data.field.map((v,i)=>Math.abs(v-data.exact[i])):mode==="Reference"?data.exact:data.field;
  const lo=values?Math.min(...values):0,hi=values?Math.max(...values):0;
  data.cells.forEach((ids,i)=>{
    ctx.beginPath();
    for(const id of ids){
      const [x,y]=data.points[id];ctx.lineTo(12+576*x/max,588-576*y/max);
    }
    ctx.closePath();
    const t=values?(values[i]-lo)/(hi-lo||1):0;
    ctx.fillStyle=mode==="Mesh"?"#152d45":("hsl("+(248-211*t)+" 80% "+(32+t*32)+"%)");
    ctx.strokeStyle=mode==="Mesh"?"#77cbdf":ctx.fillStyle;
    ctx.fill();ctx.stroke();
  });
  if(canvas.closest("figure"))canvas.nextElementSibling.textContent=mode==="Mesh"?data.cells.length+" triangles · coordinates in "+(data.field?"m":"mm"):"Violet "+lo.toPrecision(5)+" → amber "+hi.toPrecision(5)+" "+data.unit+" · cell centroids";
}
for(const card of cards){
  const entry=studies[card.id];
  const mini=card.querySelector(".mini");
  mini.innerHTML=plot(entry,"Error (%)",true);
  const surface=entry.rows.at(-1).spatial;
  if(surface?.x){
    mini.innerHTML=profile(surface);
    card.querySelector(".profile").innerHTML=profile(surface);
  }
  if(surface?.cells){
    const preview=document.createElement("canvas");
    mini.prepend(preview);
    draw(preview,surface,surface.field?"Field":"Mesh");

  }
  document.querySelector("#check-"+card.id+" a").onclick=()=>{
    card.open=true;
    card.querySelector("summary").focus({preventScroll:true});
  };
  card.ontoggle=()=>{
    card.querySelector("summary .row:last-child b").textContent=card.open?"Close −":"Details ＋";
    if(!card.open)return;
    const chooser=card.querySelector(".metric");
    chooser.onchange=()=>card.querySelector(".chart").innerHTML=plot(entry,chooser.value,false);
    chooser.onchange();
    const data=entry.rows.at(-1).spatial;
    const view=card.querySelector(".view");
    if(view){
      view.onchange=()=>draw(card.querySelector("figure canvas"),data,view.value);
      view.onchange();
    }
  };
  card.querySelector(".save").onclick=()=>{
    const link=document.createElement("a");
    link.href=URL.createObjectURL(new Blob([JSON.stringify(entry,null,2)],{type:"application/json"}));
    link.download=card.id+".json";link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  };
}
refresh();
const target=cards.find(card=>card.id===location.hash.slice(1));
if(target){target.open=true;target.scrollIntoView()}
