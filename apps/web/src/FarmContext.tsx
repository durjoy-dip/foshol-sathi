import DistrictCombobox from './DistrictCombobox';
import type {components} from './api-schema';
export type Crop=components['schemas']['CropRegistryEntry'];
export type CropId=Crop['id'];
type District={id:string;label_bn:string};
export type FarmProps={
  previous?:{crop:CropId;district?:District};
  district:string;
  onDistrict:(v:string)=>void;
  crop:CropId|'';
  onCrop:(v:CropId|'')=>void;
  stage:string;
  onStage:(v:string)=>void;
  crops:Crop[];
  districts:District[];
};
export default function FarmContext(p:FarmProps & {prefix?:string;disabled?:boolean;hideDistrict?:boolean;hideStage?:boolean;cropFirst?:boolean;optionalDistrict?:boolean;districtHint?:string}){
 const current=p.crops.find(c=>c.id===p.crop);const id=p.prefix||'';
 const district=!p.hideDistrict&&<div className="farm-field farm-location"><label htmlFor={id+'district'}>আপনার জেলা</label><DistrictCombobox optional={p.optionalDistrict} id={id+'district'} rows={p.districts} value={p.district} onChange={p.onDistrict} disabled={p.disabled||(p.cropFirst&&!p.crop)}/><p className="quiet">{p.districtHint||'৬৪ জেলার নির্দিষ্ট স্থানের পূর্বাভাস। এটি আপনার জমিতে মাপা আবহাওয়া নয়।'}</p></div>;
 const crop=<div className="farm-field"><label htmlFor={id+'crop'}>ফসল</label><select id={id+'crop'} value={p.crop} required disabled={p.disabled} onChange={e=>p.onCrop(e.target.value as CropId|'')}><option value="">আপনার ফসল বেছে নিন</option>{p.crops.map(c=><option key={c.id} value={c.id}>{c.label_bn}</option>)}</select></div>;
 const previous=p.previous;
 const previousLabel=p.crops.find(c=>c.id===previous?.crop)?.label_bn;
 const showPrevious=previous&&previousLabel&&!p.crop&&(p.hideDistrict||(!p.district&&previous.district));
 return <>
 {showPrevious&&<button type="button" className="farm-reuse" disabled={p.disabled} onClick={()=>{
   p.onCrop(previous.crop);
   if(!p.hideDistrict&&previous.district)p.onDistrict(previous.district.id);
 }}>
   {p.hideDistrict?`আগের ফসল বসান: ${previousLabel}`:`আগের বাছাই বসান: ${previous.district?.label_bn} · ${previousLabel}`}
 </button>}
 <div className="farm-context">{p.cropFirst?<>{crop}{district}</>:<>{district}{crop}</>}{!p.hideStage&&<div className="farm-field"><label htmlFor={id+'stage'}>বৃদ্ধির ধাপ</label><select id={id+'stage'} value={p.stage} disabled={p.disabled||!p.crop} onChange={e=>p.onStage(e.target.value)}>{Object.entries(current?.stages||{}).map(([v,label])=><option key={v} value={v}>{label}</option>)}</select></div>}</div></>;
}
