import { FeatureIcon } from './ApplicationShell';
import { ArrowRight, CloudSun } from 'lucide-react';
import farmer640 from './assets/bangladesh-farmer-640.webp';
import farmer1280 from './assets/bangladesh-farmer-1280.webp';
import fields640 from './assets/bangladesh-fields-640.webp';
import fields960 from './assets/bangladesh-fields-960.webp';
import healthPhoto from './assets/phase91d-health-960.webp';
import calendarPhoto from './assets/phase91d-calendar-960.webp';
import referencePhoto from './assets/reference/rice-brown.webp';
import healthSmall from './assets/phase91d-health-480.webp';
import calendarSmall from './assets/phase91d-calendar-480.webp';
import referenceSmall from './assets/reference/rice-brown-480.webp';
import landscape640 from './assets/phase91d-hero-640.webp';
import landscape1280 from './assets/phase91d-hero-1280.webp';
import landscape1920 from './assets/phase91d-hero-1920.webp';
import type { Crop } from './FarmContext';

export function HomeHero({ crops: _crops }: { crops: Crop[] }) {
 return <section className="landscape-hero" aria-labelledby="home-title"><img src={landscape1920} srcSet={`${landscape640} 640w, ${landscape1280} 1280w, ${landscape1920} 1920w`} sizes="100vw" width="1920" height="1080" fetchPriority="high" alt="বাংলাদেশের সবুজ ক্ষেত ও গাছপালার বিস্তৃত আকাশদৃশ্য"/><div className="landscape-copy"><h1 id="home-title">আবহাওয়া বুঝে,<br/>ফসলের যত্ন নিন</h1><p>জেলা ও ফসল বেছে নিন। পাওয়া গেলে স্থানীয় পূর্বাভাস এবং কৃষি তথ্যের ভিত্তিতে আগাম যত্নের করণীয় পড়ুন—সহজ বাংলায়।</p></div></section>;
}

export function FeatureOverview() {
 const panels=[
  {href:'#/assistant',title:'কৃষি সহায়ক',text:'ফসল নিয়ে বাংলায় প্রশ্ন করুন। নির্ভরযোগ্য তথ্য থেকে পরামর্শ পান; দরকার হলে আরও তথ্য জানতে চাওয়া হবে।',photo:farmer1280,small:farmer640,alt:'নারায়ণগঞ্জে চারা রোপণ করছেন কৃষক',location:'নারায়ণগঞ্জ, বাংলাদেশ',author:'Ashraful Haque Akash / Unsplash',source:'https://unsplash.com/photos/man-in-blue-t-shirt-planting-rice-on-fields-MuiC_cZL80Q'},
  {href:'#/health',title:'ফসলের স্বাস্থ্য',text:'ফসল ও দেখা লক্ষণ বেছে সতর্কতা পড়ুন। এটি রোগ নির্ণয় নয়।',photo:healthPhoto,small:healthSmall,alt:'ধানক্ষেতে আগাছা বাছাই করছেন কৃষক',location:'বাগেরহাট, বাংলাদেশ',author:'Salauddin.hossain · CC BY-SA 4.0',source:'https://commons.wikimedia.org/wiki/File:Farmer_is_picking_up_the_tares_from_paddy_field.jpg'},
  {href:'#/calendar',title:'ফসলের ক্যালেন্ডার',text:'যাচাইকৃত নথিতে আপনার জেলা থাকলেই আঞ্চলিক মৌসুম ও ধাপ দেখুন। অন্য জেলার পঞ্জিকা ধরে নেওয়া হয় না।',photo:calendarPhoto,small:calendarSmall,alt:'বাংলাদেশে ধান কাটছেন কৃষক',location:'বাংলাদেশ',author:'Balaram Mahalder · CC BY-SA 3.0',source:'https://commons.wikimedia.org/wiki/File:Farmer_of_Bangladesh.jpg'},
  {href:'#/reference',title:'ফসলের রোগের উদাহরণ',text:'তিন ফসলের উৎস-চিহ্নিত ছবিতে রোগের দৃশ্যমান পরিবর্তন সম্পর্কে জানুন। ছবির মিল রোগের প্রমাণ নয়।',photo:referencePhoto,small:referenceSmall,alt:'ধানের পাতায় বাদামি দাগের শিক্ষামূলক উদাহরণ',location:'ধানের উদাহরণ',author:'Donald Groth / Bugwood.org · CC BY 3.0 US',source:'https://commons.wikimedia.org/wiki/File:Cochliobolus_miyabeanus.jpg'},
 ];
 return <section className="feature-overview" id="features" aria-labelledby="features-title"><div className="feature-heading"><p className="section-kicker">ফসলসাথীতে যা পাবেন</p><h2 id="features-title">আবহাওয়া বুঝে যত্ন,<br/>সঙ্গে পাঁচটি সহায়তা</h2><p>ফসলের যত্নে পরামর্শ, প্রশ্নের উত্তর, মৌসুমি পঞ্জিকা, রোগের ছবি ও সারের নির্দেশিকা—এক জায়গায়।</p></div>
 <article className="feature-climate primary-feature"><div className="feature-climate-copy"><h3><CloudSun className="feature-icon" size={24} strokeWidth={1.5} aria-hidden="true"/>আবহাওয়া ও ফসলের যত্ন</h3><p>আপনার জেলা, ফসল ও বৃদ্ধির ধাপ মিলিয়ে উপলব্ধ পূর্বাভাস এবং উৎসভিত্তিক সতর্কতা দেখুন।</p><a href="#/weather">ফসলের যত্ন শুরু করুন <ArrowRight size={18} aria-hidden="true"/></a></div><figure><img src={fields960} srcSet={`${fields640} 640w, ${fields960} 960w`} sizes="(max-width:767px) 100vw, 48vw" width="960" height="540" loading="lazy" alt="বাংলাদেশের সবুজ ধানক্ষেত"/></figure></article>
 <div className="editorial-features">{panels.map(p=><article key={p.href}><figure><a href={p.href} aria-label={p.title+' খুলুন'}><img src={p.photo} srcSet={`${p.small} ${p.href==='#/assistant'?640:480}w, ${p.photo} ${p.href==='#/assistant'?1280:960}w`} sizes="(max-width:767px) calc(100vw - 32px), 44vw" width="960" height="640" loading="lazy" alt={p.alt}/></a></figure><div><h3><a href={p.href} aria-label={p.title+' খুলুন'}><FeatureIcon id={p.href.slice(2) as 'assistant'|'health'|'calendar'|'reference'}/>{p.title} <ArrowRight size={18} aria-hidden="true"/></a></h3><p>{p.text}</p></div></article>)}</div>
 <article className="inputs-feature">
   <div><h3><FeatureIcon id="inputs"/>সার ও বালাই ব্যবস্থাপনা</h3>
   <p>ফসলের ধাপ অনুযায়ী সার দেওয়ার সময়, বৃষ্টির সতর্কতা ও নিরাপদ বালাই ব্যবস্থাপনার ধাপ দেখুন।</p>
   <a href="#/inputs">নির্দেশিকা খুলুন <ArrowRight size={18} aria-hidden="true"/></a></div>
   <svg viewBox="0 0 320 192" fill="none" aria-hidden="true">
     <path fill="var(--leaf)" d="M0 192Q88 84 200 117T320 124V192Z"/>
     <path fill="#8A6B4F" d="M0 192Q88 98 196 129T320 136V192Z"/>
     <path fill="var(--lime)" d="M136 93Q74 96 64 41q62-4 72 52M140 69q-3-62 89-59-15 68-89 59"/>
     <path stroke="var(--ivory)" strokeWidth="3" strokeLinecap="round" d="M140 74q-9 18-6 51"/>
     <path stroke="var(--forest)" strokeWidth="2" d="M133 91 85 53m55 16 67-48"/>
     <path stroke="var(--ivory)" strokeLinecap="round" d="M134 121q-6 17 4 29l-7 35m2-58-16 13-29 5m29-5-12 28m30-36 29 9 25 25m-31-27 11 24m-33-5-11 14m11-2 13 16"/>
     <path stroke="var(--lime)" strokeLinecap="round" strokeDasharray=".1 14" strokeWidth="5" d="M46 157q22-14 52-19m94 8q55 17 100 10"/>
   </svg>
 </article></section>;
}
