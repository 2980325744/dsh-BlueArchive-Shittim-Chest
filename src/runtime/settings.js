function settingsMarkup(locale,models){
 const {ui}=locale
 const sampleDate=new Intl.DateTimeFormat(locale.language,{month:'short',day:'numeric'}).format(new Date(2026,11,28))
 const checkRow=(key,label)=>'<label>'+label+'<input type="checkbox" name="'+key+'"></label>'
 function rangeRow(key,label,min,max,step=5){
  return '<label>'+label+'<span class="sk-size"><input type="range" name="'+key+'" min="'+min+'" max="'+max+'" step="'+step+'" aria-label="'+label+'"><output></output></span></label>'
 }
 function selectRow(key,label,options){
  const entries=Array.isArray(options)?options:Object.entries(options)
  const native=entries.map(([value,title])=>'<option value="'+value+'">'+title+'</option>').join('')
  return '<label>'+label+'<span class="sk-select" data-sk-select="'+key+'"><select name="'+key+'" data-sk-select-input tabindex="-1" aria-hidden="true">'+native+'</select><button type="button" class="sk-select-trigger" data-sk-select-trigger aria-haspopup="listbox" aria-expanded="false"><span data-sk-select-value></span><i aria-hidden="true"></i></button><span class="sk-select-menu" role="listbox" hidden>'+entries.map(([value,title])=>'<button type="button" role="option" data-sk-select-option="'+value+'">'+title+'</button>').join('')+'</span></span></label>'
 }
 function periodSettings(period,title){
  const scenes=models[period].scenes.map(({id})=>[id,locale.sceneTitles[period][id]])
  const options=[['random',ui.randomScene],...scenes,['off',ui.emptyScene]]
  return '<section data-period="'+period+'"><h4>'+title+'</h4>'+
   '<div class="sk-thumb"><img alt=""><i></i><b>'+(period==='day'?'10:16':'21:05')+'</b><small>'+sampleDate+'</small><em></em></div>'+
   selectRow(period+'Style',ui.palette,ui.palettes[period])+
   selectRow(period+'Pose',ui.scene,options)+'</section>'
 }
 const modes=ui.modes
 return [
  checkRow('enabled',ui.enabled),
  checkRow('soundEnabled',ui.soundEnabled),
  selectRow('sky',ui.sky,{auto:ui.auto,day:ui.day,dusk:ui.dusk,night:ui.night,system:ui.system}),
  solarMarkup(ui.solar,selectRow),
  '<div data-sk-dusk hidden><div data-sk-dusk-view role="img" aria-label="'+ui.duskPreview+'"><img alt=""></div>',
  rangeRow('duskTime',ui.duskTime,1080,1259,1)+'</div>',
  '<p data-sk-sky-help>'+ui.skyHelp+'</p>',
  '<details data-sk-light-options><summary>'+ui.lightOptions+'</summary>',
  rangeRow('lightSun',ui.lightSun,0,200),
  rangeRow('lightChroma',ui.lightChroma,0,200),
  rangeRow('lightPeople',ui.lightPeople,0,100),
  checkRow('lightClouds',ui.lightClouds),
  '<p>'+ui.lightHelp+'</p></details>',
  selectRow('home',ui.home,modes),
  checkRow('motion',ui.motion),
  selectRow('workspace',ui.workspace,modes),
  selectRow('workspaceDuty',ui.workspaceDuty,{...locale.characterNames,...ui.dutyRoles}),
  rangeRow('workspaceDutySize',ui.dutySize,50,200),
  checkRow('workspaceGaze',ui.gaze),
  checkRow('workspaceWater',ui.workspaceWater),
  rangeRow('effectStrength',ui.effectStrength,0,100),
  '<div class="sk-placement"><span>'+ui.dragHelp+'</span><button type="button" data-sk-reset-position>'+ui.resetPosition+'</button></div>',
  '<p>'+ui.dailyHelp+'</p>',
  '<p>'+ui.sceneHelp+'</p>',
  '<div class="sk-periods">',
  periodSettings('day',ui.day),
  periodSettings('night',ui.night),
  '</div><h4>'+ui.interface+'</h4>',
  checkRow('clock',ui.clock),checkRow('date',ui.date),checkRow('sidebar',ui.sidebar),
  '<p>'+ui.sidebarHelp+'</p>',
  '<h4>'+ui.expressionTitle+'</h4>',
  selectRow('expressionMode',ui.expressionMode,{natural:ui.natural,fixed:ui.fixed,off:ui.off}),
  checkRow('expressionAuto',ui.expressionAuto),
  '<p>'+ui.expressionHelp+'</p>',
  '<div class="sk-placement"><span></span><button type="button" data-sk-open-expressions aria-haspopup="dialog">'+ui.expressionGallery+'</button></div>',
  '<h4>'+ui.voiceSubtitle+'</h4>',
  checkRow('bgm',ui.bgm),rangeRow('bgmVolume',ui.bgmVolume,0,100),
  '<p>'+ui.bgmHelp+'</p>',
  checkRow('voice',ui.voice),checkRow('voiceLipsync',ui.voiceLipsync),checkRow('subtitles',ui.subtitles),selectRow('subtitleStyle',ui.subtitleStyle,{semi:ui.semi,transparent:ui.transparent}),
  checkRow('sceneVoice',ui.sceneVoice),selectRow('voiceIdle',ui.voiceIdle,ui.voiceIdleOptions),
  '<p>'+ui.voiceHelp+'</p>',
  '<h4>'+ui.cursor+'</h4>',checkRow('cursorEnabled',ui.cursorEnabled),selectRow('cursorStyle',ui.cursorStyle,ui.cursorStyles),selectRow('cursorSize',ui.cursorSize,ui.cursorSizes),
  '<h4>'+ui.loading+'</h4>',checkRow('intro',ui.intro),
  selectRow('loading',ui.loadingStyle,ui.loadingOptions),
  '<div class="sk-actions"><button type="button" data-preview="day">'+ui.previewDay+'</button><button type="button" data-preview="night">'+ui.previewNight+'</button></div>',
  '<p>'+ui.loadingHelp+'</p>',
  '<footer><button type="button" data-reset>'+ui.reset+'</button><span role="status"></span></footer>'
 ].join('')
}
