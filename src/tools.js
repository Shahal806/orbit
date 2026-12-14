function time(){
 let a=($('endTime').valueAsNumber-$('startTime').valueAsNumber)/60000,n=(a+1440)%1440
 $('elapsed').textContent=isFinite(n)?Math.floor(n/60)+' h '+n%60+' min'+(a<0?' · overnight':''):'Choose two times'
}
$('startTime').oninput=$('endTime').oninput=time
time()
let data={Length:{m:1,km:1000,cm:.01,mm:.001,mi:1609.344,ft:.3048,in:.0254},Mass:{kg:1,g:.001,lb:.45359237,oz:.028349523125},Temperature:{'°C':[1,0],'°F':[5/9,32],K:[1,273.15]},Volume:{L:1,mL:.001,'US gal':3.785411784},Area:{'m²':1,'ft²':.09290304,ha:10000,acre:4046.8564224},Speed:{'km/h':1,mph:1.609344,'m/s':3.6},Duration:{hours:3600,minutes:60,seconds:1,days:86400,weeks:604800}}
options('category',Object.keys(data))
function convert(){
 let u=data[$('category').value],a=u[$('src').value],b=u[$('dst').value],x=$('amount').valueAsNumber
 $('result').textContent=isNaN(x)?'Enter an amount':format(Array.isArray(a)?(x-a[1])*a[0]/b[0]+b[1]:x*a/b)+' '+$('dst').value
}
$('category').onchange=()=>{for(let id of ['src','dst'])options(id,Object.keys(data[$('category').value]));$('dst').selectedIndex=1;convert()}
$('category').onchange()
$('swap').onclick=()=>{let a=$('src'),b=$('dst');[a.value,b.value]=[b.value,a.value];convert()}
for(let id of ['amount','src','dst'])$(id).oninput=convert
let degrees=true,done=false
const ebox=$('expr')
function press(k){
 if(k==='='){
 try{let v=solve(ebox.value,degrees);$('historyLog').textContent=ebox.value+' = '+format(v);ebox.value=format(v);done=true}
 catch{$('historyLog').textContent='Check the expression or function range.'}
 return}
 if(k==='AC'){ebox.value=$('historyLog').textContent=''}
 else if(k==='⌫')ebox.value=ebox.value.slice(0,-1)
 else{if(done&&!'+−×÷^%'.includes(k))ebox.value='';ebox.value+=k+(/^[a-z]{2,}$/.test(k)?'(':'')}
 done=false
}
function keypad(sc){
 $('keys').replaceChildren()
 for(let k of ((sc?'sin cos tan '+(degrees?'DEG':'RAD')+' log ln sqrt ^ π e ( ) ':'')+'AC ⌫ % ÷ 7 8 9 × 4 5 6 − 1 2 3 + 0 . 00 =').split(' ')){
 let b=document.createElement('button');b.textContent=k;b.className=k==='='?'accent':isNaN(k)&&k!=='.'?'op':''
 b.onclick=()=>{if(['DEG','RAD'].includes(k)){degrees=!degrees;keypad(1)}else press(k)}
 $('keys').append(b)}
}
ebox.oninput=()=>done=false
ebox.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();press('=')}}
