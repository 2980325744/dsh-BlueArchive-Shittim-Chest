export const subtitles={}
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
function line(id,text){
 if(subtitles[id]||!text)throw new Error('Invalid subtitle: '+id)
 subtitles[id]=text
 return id
}
function series(prefix,...texts){
 return texts.map((text,i)=>line(prefix+'_'+(i+1),text))
}

const arona=line('Arona_Default_TTS','老师！')
const plana=line('NP0035_Default_TTS','老师。')
export const foreground={
 arona:{
  greeting:[
   [arona,line('Arona_Work_In_1','我等您很久啦！')],
   line('Arona_Work_In_2','来，该处理工作了！'),
   line('Arona_Work_In_3','您想先从哪件事开始做起呢，老师？'),
   line('Arona_Work_In_4','我会帮老师一起处理工作的！')
  ],
  reply:[
   ...series('Arona_Work_Talk',
    '老师可以在这里处理各种工作哦！',
    '选择您想处理的工作吧。我会在一旁帮您的！',
    '还有那么多工作要处理啊。大人可真辛苦。',
    '还有很多事情需要处理哦。加油吧！',
    '偶尔也要为自己的健康着想哦。老师，我会很担心的！',
    '哇……还有这么多工作需要处理啊。'),
   line('Arona_Work_Talk_7_1','来，加油吧！老师！')
  ]
 },
 plana:{
  greeting:[
   [line('NP0035_Work_In_1_1','确认连接。'),plana,line('NP0035_Work_In_1_2','等您很久了。')],
   line('NP0035_Work_In_2','该工作了。'),
   line('NP0035_Work_In_3','您要做哪些工作呢，老师？'),
   line('NP0035_Work_In_4','正在待命。需要解决的任务还有很多。')
  ],
  reply:series('NP0035_Work_Talk',
   '老师可以在这里处理各种各样的工作。',
   '请选择您需要执行的工作。',
   '这些是需要解决的工作。那就拜托您了。',
   '混乱。该行动无法理解。请不要戳我。会出现故障。',
   '我明白了。老师现在无事可做，很无聊。')
 }
}

const sleep={
 enter:series('Arona_Work_Sleep_In','唔，草莓牛奶……嘿嘿嘿。','我吃不下那么多了……'),
 idle:series('Arona_Work_Sleep_Talk','……唔嘿，老师你真是的～','……唔嘿嘿嘿嘿。','唔唔。','我才没有打瞌睡呢……唔唔。','唔嘻，喵……','老师，请你正经点……'),
 arona:series('Arona_Work_Sleep_Exit','嗯，呀？','啊呀？！','……咿？！')
}
const sitIn=series('NP0035_Work_Sit_In','嗯……','唔……')
const sit={
 enter:sitIn,
 idle:[...sitIn,line('NP0035_Work_Sit_Talk_1','……')],
 plana:series('NP0035_Work_Sit_Exit','啊……！')
}
const peek=line('Arona_Work_PlanaSitPeek_In_1_1','盯——')
const surprise=series('Arona_Work_Watch_Exit','啊！','咦？')
const peeking={
 enter:[[peek,line('NP0035_Work_PlanaSitPeek_In_1_2','嗯……')]],
 idle:series('NP0035_Work_PlanaSitPeek_Talk','……我感觉到有人在注视我。','……有点为难。'),
 plana:series('NP0035_Work_PlanaSitPeek_Exit','啊……！'),arona:surprise
}
export const rooms={
 day:{
  '00':sleep,
  '01':{
   enter:series('Arona_Work_Watch_In','嗯，不错！今天也是个好天气。','唔……是不是要下雨啊。'),
   idle:[line('Arona_Work_Watch_Talk_1','天空真是广袤。另一边会有些什么呢……'),line('Arona_Work_Watch_Talk_3','……嗯——')],
   arona:surprise
  },
  '02':{
   enter:series('Arona_Work_Sit_In','啦啦～♬'),
   idle:series('Arona_Work_Sit_Talk','啦啦啦啦啦♪','哼哼哼～♩','今天又会♬有什么事情♬在等着我呢～♪'),
   arona:series('Arona_Work_Sit_Exit','啊？','啊！','咦？')
  },
  '03':{
   enter:series('Arona_Work_Watering_In','要快快长大哦～'),
   idle:series('Arona_Work_Watering_Talk','来，喝水啦～','会开出什么样的花呢？'),
   arona:series('Arona_Work_Watering_Exit','啊？')
  },
  '11':sit,
  extra:sit,
  '00-11':{
   enter:[
    [sleep.enter[0],line('NP0035_Work_AronaSleepSit_In_1_2','草莓牛奶……？')],
    [sleep.enter[1],line('NP0035_Work_AronaSleepSit_In_2_2','前辈，好像该起床了……')]
   ],
   idle:sleep.idle.map((id,i)=>i===3?[id,line('NP0035_Work_AronaSleepSit_Talk_4_2','真的吗……？')]:id),
   arona:sleep.arona,plana:sit.plana
  },
  '00-12':{
   enter:[
    [sleep.enter[0],line('NP0035_Work_AronaSleepPeek_In_1_2','在睡觉吗……')],
    [sleep.enter[1],line('NP0035_Work_AronaSleepPeek_In_2_2','果然在睡觉……')]
   ],
   idle:sleep.idle,arona:sleep.arona,plana:sit.plana
  }
 },
 night:{
  '00':{
   enter:series('NP0035_Work_Cabinet_In','这个地方……是这样吗？','……是这样啊。'),
   idle:series('NP0035_Work_Cabinet_Talk','嗯……果然如此。','呃……是这样的结构啊。'),
   plana:series('NP0035_Work_Cabinet_Exit','……啊。')
  },
  '01':sit,
  '02':{
   enter:series('NP0035_Work_Umbrella_In','下雨的话就用这个……'),
   idle:series('NP0035_Work_Umbrella_Talk','应该有用吧……？','我也……一起……'),
   plana:series('NP0035_Work_Umbrella_Exit','啊。')
  },
  '03':{
   enter:[[
    line('Arona_Work_PlanaWatchSky_In_1_1','看到那个了吗？小普拉纳？'),
    line('NP0035_Work_PlanaWatchSky_In_1_2','是说那个吗，前辈？'),
    line('Arona_Work_PlanaWatchSky_In_1_3','对！就是那个！')
   ]],
   idle:[[line('Arona_Work_PlanaWatchSky_Talk_1_1','那边怎么样？'),line('NP0035_Work_PlanaWatchSky_Talk_1_2','……啊。')]],
   plana:series('NP0035_Work_PlanaWatchSky_Exit','啊。'),arona:surprise
  },
  '11':{enter:[peek],idle:[peek],arona:surprise},
  extra:{
   enter:series('Arona_Work_WatchPot_In','嗯……'),
   idle:[[line('Arona_Work_WatchPot_Talk_1','什么时候才会发芽呢？'),line('NP0035_Work_WatchPot_Talk_1','……再耐心守候一会儿吧。')]],
   plana:series('NP0035_Work_WatchPot_Exit','啊。'),arona:surprise
  },
  '01-11':peeking
 }
}
