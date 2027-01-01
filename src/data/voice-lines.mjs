export const expressions={
 Arona_Default_TTS:'31',
 Arona_Work_In_1:'32',
 Arona_Work_In_2:'20',
 Arona_Work_In_3:'02',
 Arona_Work_In_4:'03',
 Arona_Work_Talk_1:'31',
 Arona_Work_Talk_2:'03',
 Arona_Work_Talk_3:'15',
 Arona_Work_Talk_4:'32',
 Arona_Work_Talk_5:'15',
 Arona_Work_Talk_6:'04',
 Arona_Work_Talk_7_1:'12',
 NP0035_Default_TTS:'01',
 NP0035_Work_In_1_1:'00',
 NP0035_Work_In_1_2:'03',
 NP0035_Work_In_2:'02',
 NP0035_Work_In_3:'08',
 NP0035_Work_In_4:'01',
 NP0035_Work_Talk_1:'03',
 NP0035_Work_Talk_2:'02',
 NP0035_Work_Talk_3:'15',
 NP0035_Work_Talk_4:'11',
 NP0035_Work_Talk_5:'06'
}
function series(prefix,count){
 return Array.from({length:count},(_,i)=>prefix+'_'+(i+1))
}

const arona='Arona_Default_TTS'
const plana='NP0035_Default_TTS'
export const foreground={
 arona:{
  greeting:[
   [arona,'Arona_Work_In_1'],
   'Arona_Work_In_2',
   'Arona_Work_In_3',
   'Arona_Work_In_4'
  ],
  reply:[
   ...series('Arona_Work_Talk',6),
   'Arona_Work_Talk_7_1'
  ]
 },
 plana:{
  greeting:[
   ['NP0035_Work_In_1_1',plana,'NP0035_Work_In_1_2'],
   'NP0035_Work_In_2',
   'NP0035_Work_In_3',
   'NP0035_Work_In_4'
  ],
  reply:series('NP0035_Work_Talk',5)
 }
}

const sleep={
 enter:series('Arona_Work_Sleep_In',2),
 idle:series('Arona_Work_Sleep_Talk',6),
 arona:series('Arona_Work_Sleep_Exit',3)
}
const sitIn=series('NP0035_Work_Sit_In',2)
const sit={
 enter:sitIn,
 idle:[...sitIn,'NP0035_Work_Sit_Talk_1'],
 plana:series('NP0035_Work_Sit_Exit',1)
}
const peek='Arona_Work_PlanaSitPeek_In_1_1'
const surprise=series('Arona_Work_Watch_Exit',2)
const peeking={
 enter:[[peek,'NP0035_Work_PlanaSitPeek_In_1_2']],
 idle:series('NP0035_Work_PlanaSitPeek_Talk',2),
 plana:series('NP0035_Work_PlanaSitPeek_Exit',1),arona:surprise
}
export const rooms={
 day:{
  '00':sleep,
  '01':{
   enter:series('Arona_Work_Watch_In',2),
   idle:['Arona_Work_Watch_Talk_1','Arona_Work_Watch_Talk_3'],
   arona:surprise
  },
  '02':{
   enter:series('Arona_Work_Sit_In',1),
   idle:series('Arona_Work_Sit_Talk',3),
   arona:series('Arona_Work_Sit_Exit',3)
  },
  '03':{
   enter:series('Arona_Work_Watering_In',1),
   idle:series('Arona_Work_Watering_Talk',2),
   arona:series('Arona_Work_Watering_Exit',1)
  },
  '11':sit,
  extra:sit,
  '00-11':{
   enter:[
    [sleep.enter[0],'NP0035_Work_AronaSleepSit_In_1_2'],
    [sleep.enter[1],'NP0035_Work_AronaSleepSit_In_2_2']
   ],
   idle:sleep.idle.map((id,i)=>i===3?[id,'NP0035_Work_AronaSleepSit_Talk_4_2']:id),
   arona:sleep.arona,plana:sit.plana
  },
  '00-12':{
   enter:[
    [sleep.enter[0],'NP0035_Work_AronaSleepPeek_In_1_2'],
    [sleep.enter[1],'NP0035_Work_AronaSleepPeek_In_2_2']
   ],
   idle:sleep.idle,arona:sleep.arona,plana:sit.plana
  }
 },
 night:{
  '00':{
   enter:series('NP0035_Work_Cabinet_In',2),
   idle:series('NP0035_Work_Cabinet_Talk',2),
   plana:series('NP0035_Work_Cabinet_Exit',1)
  },
  '01':sit,
  '02':{
   enter:series('NP0035_Work_Umbrella_In',1),
   idle:series('NP0035_Work_Umbrella_Talk',2),
   plana:series('NP0035_Work_Umbrella_Exit',1)
  },
  '03':{
   enter:[[
    'Arona_Work_PlanaWatchSky_In_1_1',
    'NP0035_Work_PlanaWatchSky_In_1_2',
    'Arona_Work_PlanaWatchSky_In_1_3'
   ]],
   idle:[['Arona_Work_PlanaWatchSky_Talk_1_1','NP0035_Work_PlanaWatchSky_Talk_1_2']],
   plana:series('NP0035_Work_PlanaWatchSky_Exit',1),arona:surprise
  },
  '11':{enter:[peek],idle:[peek],arona:surprise},
  extra:{
   enter:series('Arona_Work_WatchPot_In',1),
   idle:[['Arona_Work_WatchPot_Talk_1','NP0035_Work_WatchPot_Talk_1']],
   plana:series('NP0035_Work_WatchPot_Exit',1),arona:surprise
  },
  '01-11':peeking
 }
}
