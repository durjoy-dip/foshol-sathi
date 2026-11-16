import DistrictCombobox from './DistrictCombobox';
import type {components} from './api-schema';
export type Crop=components['schemas']['CropRegistryEntry'];
export type CropId=Crop['id'];
export type FarmProps={district:string;onDistrict:(v:string)=>void;crop:CropId;onCrop:(v:CropId)=>void;stage:string;onStage:(v:string)=>void;crops:Crop[];districts:{id:string;label_bn:string}[]};
export default function FarmContext(p:FarmProps & {prefix?:string;disabled?:boolean}){
 const current=p.crops.find(c=>c.id===p.crop);const id=p.prefix||'';
 return <div className="farm-context"><div className="farm-field farm-location"><label htmlFor={id+'district'}>আপনার জেলা</label><DistrictCombobox id={id+'district'} rows={p.districts} value={p.district} onChange={p.onDistrict} disabled={p.disabled}/><p className="quiet">৬৪ জেলার রেফারেন্স স্থানের পূর্বাভাস; মাঠের মাপ নয়।</p></div>
 <div className="farm-field"><label htmlFor={id+'crop'}>ফসল</label><select id={id+'crop'} value={p.crop} disabled={p.disabled} onChange={e=>p.onCrop(e.target.value as CropId)}>{p.crops.map(c=><option key={c.id} value={c.id}>{c.label_bn}</option>)}</select></div>
 <div className="farm-field"><label htmlFor={id+'stage'}>বৃদ্ধির ধাপ</label><select id={id+'stage'} value={p.stage} disabled={p.disabled} onChange={e=>p.onStage(e.target.value)}>{Object.entries(current?.stages||{unknown:'জানি না'}).map(([v,label])=><option key={v} value={v}>{label}</option>)}</select></div></div>;
}
