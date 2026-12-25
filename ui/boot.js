penP();look(pref('look')||'Orange');if(SITE&&location.hash==='#try')document.fonts.load('20px Pixel').then(()=>attach(new Demo,true));
adv();go('home');paint();document.fonts.ready.then(idle);document.fonts.load('20px Pixel').then(idle);
if(HELP)helper();else{say(navigator.serial?'Press Connect to find your Flipper':'Open this page in Chrome or Edge to use USB');if(navigator.serial){navigator.serial.addEventListener('connect',()=>setTimeout(autoSerial,700));autoSerial()}}
