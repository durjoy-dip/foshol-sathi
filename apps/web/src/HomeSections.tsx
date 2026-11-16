import { ArrowRight, CloudSun, Leaf, MessagesSquare, CalendarDays } from 'lucide-react';
import farmer640 from './assets/bangladesh-farmer-640.webp';
import farmer1280 from './assets/bangladesh-farmer-1280.webp';
import fields640 from './assets/bangladesh-fields-640.webp';
import fields960 from './assets/bangladesh-fields-960.webp';
import type { Crop } from './FarmContext';

export function HomeHero({ crops }: { crops: Crop[] }) {
  return <section className="home-hero" aria-labelledby="home-title">
    <div className="hero-copy">
      <p className="section-kicker">বাংলাদেশের কৃষকের জন্য</p>
      <h1 id="home-title">আবহাওয়া বুঝে,<br />ফসলের যত্ন নিন</h1>
      <p className="hero-description">জেলা ও ফসল বেছে নিন। পাওয়া গেলে স্থানীয় পূর্বাভাস এবং কৃষি তথ্যের ভিত্তিতে আগাম যত্নের করণীয় পড়ুন—সহজ বাংলায়।</p>
      <a className="hero-cta" href="#care">আবহাওয়াভিত্তিক যত্ন দেখুন <ArrowRight size={18} aria-hidden="true" /></a>
      <p className="hero-crops"><span>শুরু করুন আপনার ফসল দিয়ে</span>{crops.map(c => c.label_bn).join(' · ') || 'টমেটো · আমন ধান · আলু'}</p>
    </div>
    <figure className="hero-photograph">
      <img src={farmer1280} srcSet={`${farmer640} 640w, ${farmer1280} 1280w`}
        sizes="(max-width: 767px) calc(100vw - 32px), 52vw" width="1280" height="853"
        fetchPriority="high" decoding="async" alt="নারায়ণগঞ্জের ধানক্ষেতে চারা রোপণ করছেন একজন কৃষক" />
      <figcaption>নারায়ণগঞ্জ, বাংলাদেশ <span>ছবি: <a href="https://unsplash.com/photos/man-in-blue-t-shirt-planting-rice-on-fields-MuiC_cZL80Q" target="_blank" rel="noreferrer">Ashraful Haque Akash / Unsplash</a></span></figcaption>
    </figure>
  </section>;
}

export function FeatureOverview() {
  return <section className="feature-overview" id="features" aria-labelledby="features-title">
    <div className="feature-heading"><p className="section-kicker">ফসলসাথীতে যা পাবেন</p><h2 id="features-title">চাষের প্রয়োজনে,<br />চারটি সহায়তা</h2><p>আবহাওয়ার প্রেক্ষাপট থেকে শুরু। সঙ্গে কৃষি প্রশ্ন, মাঠের পর্যবেক্ষণ আর আঞ্চলিক পঞ্জিকা।</p></div>
    <div className="feature-directory">
      <article className="feature-climate">
        <div className="feature-climate-copy"><span className="feature-number">০১</span><CloudSun size={18} aria-hidden="true" /><h3>আবহাওয়া ও ফসলের যত্ন</h3><p>উপলব্ধ পূর্বাভাস, আপনার ফসল ও বৃদ্ধির ধাপ মিলিয়ে তথ্যসূত্রসহ সতর্কতা ও করণীয়।</p><a href="#care">ফসলের যত্ন শুরু করুন <ArrowRight size={18} aria-hidden="true" /></a></div>
        <figure><img src={fields960} srcSet={`${fields640} 640w, ${fields960} 960w`} sizes="(max-width: 767px) calc(100vw - 32px), 48vw" width="960" height="540" loading="lazy" decoding="async" alt="বাংলাদেশের সবুজ ধানক্ষেত ও দূরের গাছপালা" /><figcaption>ছবি: <a href="https://unsplash.com/photos/vast-green-rice-fields-under-a-clear-sky-9on4UaUc4i8" target="_blank" rel="noreferrer">Tulsie Chandra Barman / Unsplash</a></figcaption></figure>
      </article>
      <div className="feature-supporting">
        <article><span className="feature-number">০২</span><MessagesSquare size={18} aria-hidden="true" /><div><h3><a href="#/assistant" aria-label="কৃষি সহায়ক খুলুন">কৃষি সহায়ক <ArrowRight size={18} aria-hidden="true" /></a></h3><p>বাংলায় কৃষি প্রশ্ন করুন। সমর্থিত বিষয়ে উৎসভিত্তিক সহায়তা, প্রয়োজনে আরও তথ্যের প্রশ্ন।</p></div></article>
        <article><span className="feature-number">০৩</span><Leaf size={18} aria-hidden="true" /><div><h3><a href="#/health" aria-label="ফসলের স্বাস্থ্য খুলুন">ফসলের স্বাস্থ্য <ArrowRight size={18} aria-hidden="true" /></a></h3><p>গাছ বা জমিতে যা দেখছেন, তা জানান। লক্ষণভিত্তিক সতর্কতা পড়ুন; এটি রোগ শনাক্তকরণ নয়।</p></div></article>
        <article><span className="feature-number">০৪</span><CalendarDays size={18} aria-hidden="true" /><div><h3><a href="#/calendar" aria-label="ফসলের ক্যালেন্ডার খুলুন">ফসলের ক্যালেন্ডার <ArrowRight size={18} aria-hidden="true" /></a></h3><p>ফসলের ধাপ ও ঢাকা অঞ্চলের সাধারণ মৌসুমি পঞ্জিকা দেখুন। এটি আপনার জমির ব্যক্তিগত সময়সূচি নয়।</p></div></article>
      </div>
    </div>
  </section>;
}
