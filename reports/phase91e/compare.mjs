import {writeFileSync} from 'node:fs';
const rows=[];
for(const district of ['dhaka','sylhet'])for(const question of ['আগামীকাল বৃষ্টি হলে কী করব?','গরমে টমেটোর চারা কীভাবে লাগাব?','টমেটো গাছে কখন পানি দেব?']){
 const start=performance.now();const r=await fetch('http://127.0.0.1:8774/api/v1/assistant',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({district_id:district,crop:'tomato',growth_stage:'seedling',question,history:[]})});const b=await r.json();rows.push({district,question,http_status:r.status,status:b.status,topic:b.topic,weather:b.weather,ai:b.ai,seconds:(performance.now()-start)/1000});
}
writeFileSync('reports/phase91e/district-comparison.json',JSON.stringify(rows,null,2));console.log(rows.map(r=>({district:r.district,topic:r.topic,status:r.weather?.status,http:r.http_status})));
