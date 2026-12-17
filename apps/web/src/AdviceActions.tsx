import {useImperativeHandle, type Ref} from 'react';
import {Phone, Square, Volume2} from 'lucide-react';
import {formatSpokenText, useBanglaSpeech} from './useBanglaSpeech';

export function CallCenter() {
  return <a className="call-center" href="tel:16123">
    <Phone size={18} aria-hidden="true"/>কৃষি কল সেন্টার ১৬১২৩ (কল চার্জ প্রযোজ্য)
  </a>;
}

export function VoiceNote() {
  return <p className="quiet voice-note">এই ব্রাউজারে বাংলা কণ্ঠস্বর না থাকায় পড়ে শোনানো বন্ধ আছে।</p>;
}

export function ReadAloud({parts,ref}:{
  parts:(string|null|undefined)[];
  ref?:Ref<{stop:()=>void}>;
}) {
  const speech=useBanglaSpeech();
  useImperativeHandle(ref,()=>({stop:speech.reset}));
  if(!speech.canRead)return <VoiceNote/>;
  const reading=speech.reading!==null;
  return <button className="speech-control" type="button" aria-pressed={reading}
    onClick={()=>speech.read(0,formatSpokenText(parts))}>
    {reading ? <><Square size={18} aria-hidden="true"/>থামান</> :
      <><Volume2 size={18} aria-hidden="true"/>পরামর্শ শুনুন</>}
  </button>;
}
