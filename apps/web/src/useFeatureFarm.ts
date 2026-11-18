import {useState} from 'react';
import type {FarmProps,CropId} from './FarmContext';
export function useFeatureFarm(options:Pick<FarmProps,'crops'|'districts'>|null):FarmProps{
 const [district,onDistrict]=useState('');const [crop,setCrop]=useState<CropId|''>('');const [stage,onStage]=useState('unknown');
 return {district,onDistrict,crop,onCrop:value=>{setCrop(value);onStage('unknown');},stage,onStage,crops:options?.crops||[],districts:options?.districts||[]};
}
