const storageKey='orbit.formulas.v1'
const examples=[
 {name:'Paint needed (litres)',expression:'width * height * coats / coverage',values:[5,3,2,10]},
 {name:'Split a bill',expression:'bill * (1 + tip / 100) / people',values:[120,15,4]}
]
let library=examples
try{library=JSON.parse(localStorage.getItem(storageKey))??examples}catch{}
const list=$('library'),formula=$('formula'),titleInput=$('titleInput')
const words=/[A-Za-z][A-Za-z0-9_]*/g
const inputs=()=>[...$('variables').querySelectorAll('input')]
function calculate(){
 try{
 const values=new Map(inputs().map(i=>[i.name,i.valueAsNumber]))
 const s=formula.value.replace(words,w=>values.has(w)?'('+values.get(w)+')':w)
 $('answer').textContent='= '+format(solve(s))
 return true
 }catch{$('answer').textContent='Check the expression and inputs.';return false}
}
function fields(values){
 const prior=new Map(inputs().map(i=>[i.name,i.value]))
 const names=[...new Set(formula.value.match(words)||[])].filter(w=>!['sin','cos','tan','sqrt','ln','log','e'].includes(w))
 $('variables').replaceChildren()
 names.forEach((w,j)=>{
 const l=document.createElement('label'),i=document.createElement('input')
 l.textContent=w.replaceAll('_',' ')
 i.type='number';i.step='any';i.required=true;i.name=w
 i.value=values?.[j]??prior.get(w)??1
 i.oninput=calculate;l.append(i);$('variables').append(l)
 })
 calculate()
}
function openFormula(i){
 options('library',[...library.map(x=>x.name),'+ New formula'])
 list.selectedIndex=i
 titleInput.value=library[i]?.name??''
 formula.value=library[i]?.expression??''
 $('remove').disabled=!library[i]
 $('notice').textContent=''
 fields(library[i]?.values)
}
function record(){
 return {name:titleInput.value.trim(),expression:formula.value,values:inputs().map(i=>i.valueAsNumber)}
}
function persist(i){
 openFormula(i)
 try{localStorage.setItem(storageKey,JSON.stringify(library));$('notice').textContent='Library saved on this device.'}
 catch{$('notice').textContent='Session only. Export to keep a copy.'}
}
$('editor').onsubmit=e=>{
 e.preventDefault()
 if(!calculate()||!record().name)return
 const i=list.selectedIndex
 library[i]=record()
 persist(i)
}
$('remove').onclick=()=>{
 if(library[list.selectedIndex]&&confirm('Delete this saved formula?')){
 library.splice(list.selectedIndex,1);persist(0)
 }
}
$('share').onclick=()=>{
 if($('editor').reportValidity()&&calculate())download('formula.json',JSON.stringify({version:1,...record()},null,2))
}
$('load').onclick=()=>$('file').click()
$('file').onchange=async e=>{
 const f=e.target.files[0]
 if(!f)return
 try{
 if(f.size>16000)throw Error()
 const {version,name,expression,values}=JSON.parse(await f.text())
 if(version!==1||typeof name!=='string'||!name.trim()||name.length>45||typeof expression!=='string'||expression.length>256||!Array.isArray(values)||!values.every(Number.isFinite))throw Error()
 openFormula(library.length)
 titleInput.value=name;formula.value=expression;fields(values)
 $('notice').textContent='Imported for review. Save to add to your library.'
 }catch{$('notice').textContent='Select an Orbit v1 formula file.'}
 e.target.value=''
}
formula.oninput=()=>fields()
list.onchange=()=>openFormula(list.selectedIndex)
openFormula(0)
