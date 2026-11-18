export const bnNumber=(n:number)=>n.toLocaleString('bn-BD');
export function bangladeshDate(value?:string|null){
 if(!value||!/^\d{4}-\d{2}-\d{2}$/.test(value))return 'অজানা';
 const date=new Date(value+'T00:00:00+06:00');
 if(!Number.isFinite(date.getTime()))return 'অজানা';
 return date.toLocaleDateString('bn-BD',{timeZone:'Asia/Dhaka',year:'numeric',month:'long',day:'numeric'});
}
export function bangladeshTime(value?:string|null){
 if(!value)return 'অজানা';
 const date=new Date(value);if(!Number.isFinite(date.getTime()))return 'অজানা';
 return date.toLocaleString('bn-BD',{timeZone:'Asia/Dhaka',year:'numeric',month:'long',day:'numeric',hour:'2-digit',minute:'2-digit',hour12:false})+' (বাংলাদেশ সময়)';
}
