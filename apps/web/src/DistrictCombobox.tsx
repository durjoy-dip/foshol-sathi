import {X} from 'lucide-react';
import {useEffect,useRef,useState} from 'react';

type District={id:string;label_bn:string};
// Canonical IDs and Bengali labels come from the existing location registry.
// Historical English spellings are explicit aliases; Bengali orthographic forms
// are normalized for matching only, never used to change location coordinates.
const aliases:Record<string,string[]>={chattogram:['chittagong'],cumilla:['comilla'],barishal:['barisal'],jashore:['jessore'],bogura:['bogra'],jhalokati:['jhalakhati'],chapainababganj:['chapai nawabganj','chapainawabganj']};
export const normalizeDistrict=(s:string)=>s.normalize('NFKC').toLowerCase().replace(/য়|য়/g,'য').replace(/ড়|ড়/g,'ড').replace(/ঢ়|ঢ়/g,'ঢ').replace(/[ীি]/g,'ি').replace(/[ূু]/g,'ু').replace(/[\u09bc\s\-.,।'’]/g,'');
export function matchDistricts(rows:District[],query:string){
 const q=normalizeDistrict(query);
 return rows.map(d=>({d,keys:[d.id,d.label_bn,...aliases[d.id]||[]].map(normalizeDistrict)})).filter(x=>!q||x.keys.some(k=>k.includes(q))).sort((a,b)=>Number(b.keys.includes(q))-Number(a.keys.includes(q))||Number(b.keys.some(k=>k.startsWith(q)))-Number(a.keys.some(k=>k.startsWith(q)))||a.d.label_bn.localeCompare(b.d.label_bn,'bn')).map(x=>x.d);
}
export default function DistrictCombobox({id,value,rows,onChange,disabled,optional}:{optional?:boolean;id:string;value:string;rows:District[];onChange:(id:string)=>void;disabled?:boolean}){
 const label=rows.find(d=>d.id===value)?.label_bn||'';
 const [query,setQuery]=useState(label);const [open,setOpen]=useState(false);const [active,setActive]=useState(0);const composing=useRef(false);const root=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(value){setQuery(label);setOpen(false);}},[label,value]);
 const matches=matchDistricts(rows,query);const selected=matches[active];
 useEffect(()=>{if(!open||!selected)return;const list=document.getElementById(id+'-list');const option=document.getElementById(id+'-option-'+selected.id);if(list&&option){const top=option.offsetTop;if(top<list.scrollTop)list.scrollTop=top;else if(top+option.offsetHeight>list.scrollTop+list.clientHeight)list.scrollTop=top+option.offsetHeight-list.clientHeight;}},[active,open,id,selected]);
 function pick(d:District){onChange(d.id);setQuery(d.label_bn);setOpen(false);setActive(0);}
 return <div className="district-combobox" ref={root} onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget)){setOpen(false);setQuery(label);}}}>
 <input id={id} role="combobox" type="text" autoComplete="off" aria-autocomplete="list" aria-expanded={open} aria-controls={id+'-list'} aria-activedescendant={open&&selected?id+'-option-'+selected.id:undefined} placeholder="জেলার নাম লিখুন" value={query} disabled={disabled} required={!optional&&!value}
 onFocus={()=>{setOpen(true);setActive(0);}} onChange={e=>{setQuery(e.target.value);setOpen(true);setActive(0);if(value)onChange('');}}
 onCompositionStart={()=>{composing.current=true;}} onCompositionEnd={()=>{composing.current=false;}}
 onKeyDown={e=>{if(e.key==='Enter'){e.preventDefault();if(composing.current||e.nativeEvent.isComposing||e.keyCode===229)return;if(open&&selected)pick(selected);}else if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();setOpen(true);setActive(n=>Math.max(0,Math.min(matches.length-1,n+(e.key==='ArrowDown'?1:-1))));}else if(e.key==='Escape'){e.preventDefault();setOpen(false);setQuery(label);}}}/>
 {optional&&value&&!disabled&&<button className="district-clear" type="button" aria-label="জেলা মুছুন"
   onClick={()=>{
     root.current?.querySelector('input')?.focus();
     onChange('');setQuery('');setOpen(false);setActive(0);
   }}><X size={18} aria-hidden="true"/></button>}
 {open&&<ul role="listbox" id={id+'-list'} aria-label="মিল পাওয়া জেলা">{matches.map((d,i)=><li role="option" aria-selected={active===i} id={id+'-option-'+d.id} key={d.id} onPointerDown={e=>e.preventDefault()} onClick={()=>pick(d)} onMouseMove={()=>setActive(i)}>{d.label_bn} <span lang="en">{d.id}</span></li>)}{!matches.length&&<li role="status">কোনো জেলা মেলেনি। নামটি আবার লিখুন।</li>}</ul>}
 </div>;
}
