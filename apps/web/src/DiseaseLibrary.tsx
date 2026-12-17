import {useEffect,useRef,useState} from 'react';
import {bnNumber} from './dates';
import {ArrowUp,X,ZoomIn} from 'lucide-react';
import { FeatureIcon } from './ApplicationShell';
import type {FarmProps} from './FarmContext';
import FarmContext from './FarmContext';
import records from '../../../content/disease_library.json';
import health from '../../../content/health_guidance.json';
const images=import.meta.glob('./assets/reference/*.webp',{eager:true,query:'?url',import:'default'}) as Record<string,string>;
type RecordEntry=typeof records[number];
const src=(file:string)=>images['./assets/reference/'+file];

type Photo=RecordEntry['images'][number];

function Credit({photo}:{photo:Photo}) {
  return <span>{photo.author} · <a href={photo.page} target="_blank" rel="noreferrer">মূল ছবি</a>
    {' · '}<a href={photo.licence_url} target="_blank" rel="noreferrer">লাইসেন্স</a>
  </span>;
}

function PhotoGallery({record,onZoom}:{record:RecordEntry;onZoom:(photo:Photo)=>void}){
  const [index,setIndex]=useState(0);
  const photos=record.images;
  const current=photos[index];
  return <figure className="disease-gallery">
    <a className="gallery-zoom" href={src(current.file)} aria-haspopup="dialog"
      aria-label={record.name_bn+' বড় করে দেখুন'}
      onClick={e=>{
        if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
        e.preventDefault();
        onZoom(current);
      }}>
      <img className="gallery-main" src={src(current.file)} width={current.width} height={current.height}
        loading="lazy" alt={current.alt_bn}/>
      <span><ZoomIn size={18} aria-hidden="true"/>বড় করে দেখুন</span>
    </a>
    {photos.length>1&&<div className="gallery-picker" role="radiogroup" aria-label={record.name_bn+' ছবির তালিকা'}>
      {photos.map((photo,i)=><label className="gallery-thumb" key={photo.id}>
        <input type="radio" name={'photo-'+record.id} checked={index===i}
          aria-label={'ছবি '+bnNumber(i+1)+' · '+photo.caption_bn} onChange={()=>setIndex(i)}/>
        <img src={src(photo.file)} loading="lazy" alt={photo.alt_bn} width={64} height={48}/>
      </label>)}
    </div>}
    <figcaption aria-live="polite" aria-atomic="true">
      <strong>{bnNumber(index+1)} / {bnNumber(photos.length)}</strong> · {current.caption_bn}
      <Credit photo={current}/>
    </figcaption>
  </figure>;
}

export default function DiseaseLibrary({farm}:{farm:FarmProps}){
 const [zoom,setZoom]=useState<Photo>();
 const dialog=useRef<HTMLDialogElement>(null);
 useEffect(()=>{if(zoom)dialog.current?.showModal();},[zoom]);
 function changeCrop(){const select=document.getElementById('crop');select?.scrollIntoView({block:'start',behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});select?.focus({preventScroll:true});}
 return <main id="main-content" className="app-main assistant-page reference-page" tabIndex={-1}><a className="page-return" href="#/weather">আবহাওয়া ও যত্ন</a><h1><FeatureIcon id="reference"/>ফসলের রোগের উদাহরণ</h1><p>শেখার জন্য উৎসে চিহ্নিত রোগের ছবি। আপনার গাছের সঙ্গে মিল মানেই একই রোগ নয়। এখানে ছবি আপলোড বা স্বয়ংক্রিয় রোগ শনাক্তকরণ নেই।</p><FarmContext {...farm} hideDistrict hideStage/>
 {!farm.crop&&<div className="crop-picks" role="group" aria-label="ছবি দেখতে ফসল বেছে নিন">
   {farm.crops.map(crop=>{
     const total=records.filter(r=>r.crop===crop.id).reduce((n,r)=>n+r.images.length,0);
     return <button key={crop.id} type="button" onClick={()=>farm.onCrop(crop.id)}>
       {crop.label_bn} · {bnNumber(total)} ছবি
     </button>;
   })}
 </div>}
 <div className="reference-list">{records.filter(r=>r.crop===farm.crop).map(r=><article key={r.id} className="reference-entry"><PhotoGallery record={r} onZoom={setZoom}/><div><h2>{r.name_bn}</h2><p lang="en">{r.name_en}</p><p>{r.description_bn}</p><p>{r.precaution_bn}</p><p className="quiet">{r.scope_bn}</p>{r.source_ids.map(id=>{const s=health.sources.find(s=>s.id===id);return s&&<p key={id}><a href={s.url} target="_blank" rel="noreferrer">{s.title}</a></p>;})}</div></article>)}</div>{farm.crop&&<button type="button" className="secondary-action reference-change-crop" onClick={changeCrop}><ArrowUp size={18} strokeWidth={1.5} aria-hidden="true"/>ফসল পরিবর্তন করুন</button>}
 {zoom&&<dialog className="photo-dialog" ref={dialog} aria-labelledby="zoom-caption"
   onClose={()=>setZoom(undefined)} onClick={e=>{if(e.target===e.currentTarget)e.currentTarget.close();}}>
   <div>
     <button type="button" onClick={()=>dialog.current?.close()}><X size={18} aria-hidden="true"/>বন্ধ করুন</button>
     <img src={src(zoom.file)} alt={zoom.alt_bn} width={zoom.width} height={zoom.height}/>
     <p id="zoom-caption">{zoom.caption_bn}</p>
     <Credit photo={zoom}/>
   </div>
 </dialog>}
 </main>;
}
