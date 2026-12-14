const $=id=>document.getElementById(id)
function options(id,list){$(id).replaceChildren(...list.map(v=>new Option(v,v)))}
const tabs=[...document.querySelectorAll('nav button')]
const names=['cal','math','math','units','clock','custom','markets','notes']
const glyphs=[
 'M4 5h16v16H4zM4 10h16M8 3v4m8-4v4M8 14h2m4 0h2m-8 3h2',
 'M5 3h14v18H5zM8 7h8M9 12h.1m6 0h.1M9 16h.1m6 0h.1',
 'M3 12h18M12 3v18M3 18Q7 3 12 12T21 6',
 'M2 9l7-7 13 13-7 7zM6 6l3 3m1 1 2-2m1 5 3-3m0 6 2-2',
 'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 6v6l4 2',
 'M3 20q4 2 5-4l2-10q1-4 5-3M5 10h8m1 3 7 7m-7 0 7-7',
 'M3 4v16h18M6 15l5-6 4 3 6-7',
 'M5 3h14v13l-5 5H5zM14 21v-5h5M8 8h8M8 12h5'
]
const tools=$('tools')
tabs.forEach((b,i)=>{
 b.dataset.name=b.textContent
 b.innerHTML='<svg width="21" height="21" viewBox="0 0 24 24" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.7" fill="none"><path d="'+glyphs[i]+'"/></svg>'+b.dataset.name+'<kbd aria-hidden="true">Alt '+(i+1)+'</kbd>'
})
function placeTools(){
 const rect=$('switcher').getBoundingClientRect()
 tools.style.left=rect.left+'px'
 tools.style.top=rect.bottom+6+'px'
}
tools.addEventListener('beforetoggle',placeTools)
tools.addEventListener('toggle',()=>{if(tools.matches(':popover-open'))tools.querySelector('.on').focus()})
window.addEventListener('resize',placeTools)
tools.onkeydown=e=>{
 if(!['ArrowDown','ArrowUp'].includes(e.key))return
 e.preventDefault()
 tabs[(tabs.indexOf(document.activeElement)+(e.key==='ArrowDown'?1:7))%8].focus()
}
document.addEventListener('keydown',e=>{
 if(e.altKey&&!e.ctrlKey&&/^[1-8]$/.test(e.key)){
  e.preventDefault()
  tabs[Number(e.key)-1].click()
 }
})
tabs.forEach((b,i)=>b.onclick=()=>{
 $('currentTool').textContent=b.dataset.name
 $('switcher').setAttribute('aria-label','Switch tool, '+b.dataset.name)
 if(tools.matches(':popover-open'))tools.hidePopover()
 window.scrollTo(0,0)
 tabs.forEach(t=>t.classList.toggle('on',t===b))
 names.forEach(n=>$(n).hidden=n!==names[i])
 if(i===1||i===2) keypad(i===2)
 $('status').textContent=['Gregorian calendar','Standard','Scientific','Conversion','24-hour clock','Local library','Personal data','Local notes'][i]
})
tabs[0].click()
function download(name,data){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([data],{type:'application/octet-stream'}))
 a.download=name
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
const months='January February March April May June July August September October November December'.split(' ')
options('month',months)
let year=new Date().getFullYear(),month=new Date().getMonth(),day=new Date().getDate()
function draw(){
 const angle=i=>'transform="rotate('+i*6+')"'
 let svg=''
 for(let i=-30;i<30;i++){
 const major=(year+i)%5===0
 svg+='<g '+angle(i)+'><path stroke="'+(i?'#c6c6bc':'var(--orange)')+'" stroke-width="'+(major?2:1)+'" d="M0 -190v'+(major?17:8)+'"/>'
 if(major)svg+='<text y="-151" text-anchor="middle" font-family="monospace" font-size="14" fill="'+(i?'#dddcd2':'var(--lightAccent)')+'">'+(year+i)+'</text>'
 svg+='</g>'
 }
 $('scale').innerHTML=svg+'<path fill="var(--orange)" d="M-6 -196H6L0 -181Z"/>'
}
function render(){
 $('yr').value=year
 $('month').selectedIndex=month
 const n=new Date(Date.UTC(year,month+1,0)).getUTCDate()
 day=Math.min(day,n)
 const date=new Date(Date.UTC(year,month,day))
 $('weekday').textContent=date.toLocaleString('en',{weekday:'long',timeZone:'UTC'})
 $('stamp').textContent=months[month]+' '+day
 $('leap').textContent=new Date(Date.UTC(year,2,0)).getUTCDate()===29?'Leap year':'Common year'
 const delta=Math.abs(+date-$('other').valueAsNumber)/86400000
 $('diff').textContent=isFinite(delta)?delta.toLocaleString('en')+(delta===1?' day':' days'):'Choose date'
 const offset=(new Date(Date.UTC(year,month,1)).getUTCDay()+6)%7
 const grid=$('days')
 grid.innerHTML='Mo Tu We Th Fr Sa Su'.split(' ').map(s=>'<small>'+s+'</small>').join('')+'<span></span>'.repeat(offset)
 for(let i=1;i<=n;i++){
 const b=document.createElement('button')
 b.textContent=i
 b.setAttribute('aria-pressed',i===day)
 b.onclick=()=>{day=i;render();grid.querySelector('[aria-pressed=true]').focus({preventScroll:true})}
 grid.append(b)
 }
 draw()
 window.markNotes?.()
}
function changeYear(y){
 if(Number.isInteger(y))year=Math.min(2400,Math.max(1600,y))
 render()
}
$('yr').onchange=()=>changeYear($('yr').valueAsNumber)
$('yr').onkeydown=e=>{if(e.key==='Enter')e.target.blur()}
$('prev').onclick=()=>changeYear(year-1)
$('next').onclick=()=>changeYear(year+1)
$('month').onchange=()=>{month=$('month').selectedIndex;render()}
$('other').onchange=render
$('today').onclick=()=>{
 const now=new Date()
 year=now.getFullYear();month=now.getMonth();day=now.getDate();render()
}
function step(m){
 const date=new Date(Date.UTC(year,month+m,1)),y=date.getUTCFullYear()
 if(y<1600||y>2400)return
 year=y;month=date.getUTCMonth();render()
}
$('back').onclick=()=>step(-1)
$('forward').onclick=()=>step(1)
const dial=$('dial')
function angle(e){
 const box=dial.getBoundingClientRect()
 return Math.atan2(e.clientY-box.top-box.height/2,e.clientX-box.left-box.width/2)
}
dial.onpointerdown=e=>{
 if(e.target!==dial)return
 dial.setPointerCapture(e.pointerId)
 let last=angle(e),carry=0
 dial.onpointermove=ev=>{
 if(!dial.hasPointerCapture(ev.pointerId))return
 const a=angle(ev),d=a-last
 last=a
 if(!matchMedia("(prefers-reduced-motion: reduce)").matches) $("scale").style.transform="rotate("+Math.atan2(Math.sin(d),Math.cos(d))*30+"deg)"
 carry+=Math.atan2(Math.sin(d),Math.cos(d))*30/Math.PI
 const steps=Math.trunc(carry)
 if(steps){carry-=steps;changeYear(year+steps)}
 }
}
dial.onlostpointercapture=()=>{dial.onpointermove=null;$("scale").style.transform=""}
render()
