import {TriangleAlert} from 'lucide-react';
import type {CropId} from './FarmContext';

function Roots() {
  return <path fill="none" stroke="var(--ivory)" strokeLinecap="round"
    d="M0 0q-2 13 4 22l-5 20M1 10l-17 8-10 12m17-15-4 18M2 17l11 5 10 11m-7-8 11 2M2 30l7 8"/>;
}

function Plant() {
  return <g fill="var(--leaf)">
    <path stroke="var(--forest)" strokeWidth="3" fill="none" d="M0 2Q-6-32 3-66M-2-21l-22-16M-1-33l24-17"/>
    <path d="M2-59q-29-4-26-28Q5-85 2-59M2-62q0-26 31-22Q29-59 2-62M-16-30q-29 5-37-20 27-7 37 20M16-44q8-25 40-17-12 24-40 17"/>
    <path fill="var(--forest)" d="M-2-46q-24 2-33-18 25-6 33 18M0-18q12-22 39-14-15 22-39 14"/>
    <path stroke="var(--ivory)" fill="none" d="M-20-34l-22-11m64-2 24-11M6-66l16-12"/>
    <Roots/>
  </g>;
}

const grains={stroke:'var(--lime)',strokeWidth:5,strokeDasharray:'0.1 12',strokeLinecap:'round',fill:'none'} as const;
const arrow='M0 0v20m-6-6 6 6 6-6';

function Field({rice,pit}:{rice:boolean;pit:boolean}) {
  return <>
    <path fill="#8A6B4F" d={pit?'M0 98H120Q160 162 200 98H320V156H0Z':'M0 98H320V156H0Z'}/>
    {rice&&[60,160,260].map(x=><g key={x} transform={`translate(${x} 98)`}>
      <path fill="var(--leaf)" d="M-3 0Q-16-49-45-58-17-57-6-22Q-7-60 7-78-1-46 2-18 10-56 41-68 11-42 5 0Z"/>
      <path fill="var(--forest)" d="M0 0Q-18-35-35-31-16-23-4 0M4 0q7-36 37-41Q17-27 9 0"/>
      <g transform="scale(1 .65)"><Roots/></g>
    </g>)}
    {pit&&<path stroke="#8A6B4F" strokeWidth="12" d="M140 116q20 15 40 0"/>}
    <path {...grains} d={pit?'M12 110h100m96 0h100M140 116q20 15 40 0':'M12 110H312M18 123H312'}/>
    {[16,108,208,304].map(x=><path key={x} d={arrow} transform={`translate(${x} 68)`}/>)}
    {!rice&&<text x="160" y="42" textAnchor="middle">{pit?'গর্তে বাকি জৈব সার':'শেষ চাষে মেশান'}</text>}
    {pit&&<path d={arrow} transform="translate(160 72)"/>}
    {rice&&<text x="160" y="148" textAnchor="middle" fill="white">আর্দ্র মাটি</text>}
  </>;
}

function Row({potato,flowering}:{potato:boolean;flowering:boolean}) {
  return <>
    <path fill="#8A6B4F" d={potato?'M0 140Q42 139 78 100T174 96T320 140V156H0Z':'M0 80H320V156H0Z'}/>
    {potato?<g>
      <path {...grains} d="M66 125l32-18m64 0 32 18"/>
      <path d="M28 110q4-21 40-25m-12-7 12 7-9 10M232 110q-4-21-40-25m12-7-12 7 9 10"/>
    </g>:<>
      <ellipse cx="130" cy="101" rx="90" ry="19" stroke="#694D38" strokeWidth="10"/>
      <ellipse cx="130" cy="101" rx="90" ry="19" {...grains}/>
      <text x="308" y="143" textAnchor="end" fill="white">আর্দ্র মাটি</text>
    </>}
    <g transform={potato?'translate(130 80) scale(.82)':'translate(130 101)'}>
      <Plant/>
      {flowering&&<>
        <path d="M-16-30l-14 5-3 3m3-3 4 3"/>
        <circle cx="-30" cy="-17" r="8" fill="var(--lime)"/>
      </>}
    </g>
    <path d="M182 42h16l12-12h92"/>
    <text x="308" y="23" textAnchor="end">পাতায় ফেলবেন না</text>
  </>;
}

export default function FertilizerDiagram({crop,stage}:{crop:CropId;stage:string}) {
  const basal=stage==='seedling';
  const rice=crop==='aman';
  const label=rice?'আর্দ্র মাটিতে সমানভাবে মিশিয়ে দিন':
    basal?(crop==='tomato'?'শেষ চাষে মাটিতে ও গর্তে':'শেষ চাষে মাটিতে মেশান'):
    crop==='potato'?'সারির পাশে দিয়ে মাটি তুলে ঢেকে দিন':'গাছের চারদিকে রিং করে মাটিতে মেশান';
  const name={tomato:'টমেটো',aman:'রোপা আমন',potato:'আলু'}[crop];
  const caution='টিএসপি ও জিংক সংরক্ষণে একসঙ্গে মেশাবেন না';
  return <figure className="placement">
    <svg viewBox="0 0 320 156" role="img" aria-label={name+' · '+label+(!basal&&!rice?'। পাতায় ফেলবেন না':'')}>
      <g stroke="var(--forest)" strokeWidth="2" fill="none" strokeLinejoin="round" strokeLinecap="round">
        {rice||basal?<Field rice={rice} pit={crop==='tomato'}/>:<Row potato={crop==='potato'} flowering={stage==='flowering'}/>}
      </g>
    </svg>
    <figcaption>
      <span>{name} · সার প্রয়োগের পদ্ধতি</span>
      <strong>{label}</strong>
      {rice&&basal&&<span className="storage-warning"><TriangleAlert size={18} aria-hidden="true"/>{caution}</span>}
    </figcaption>
  </figure>;
}
