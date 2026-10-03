const {chromium}=require('/tmp/dietchat-eval-20260930/node_modules/playwright-core');
const {spawn}=require('child_process');const fs=require('fs');
const tmp=fs.mkdtempSync('/tmp/wireless-browser-');
const srv=spawn('python3',['tests/fixture_server.py'],{cwd:'/tmp/wirelesschat-build',env:{...process.env,WIRELESSCHAT_DB:tmp+'/db',DATABASE_URL:''}});
(async()=>{let b;try{
 b=await chromium.launch({executablePath:'/usr/bin/google-chrome',headless:true,args:['--no-sandbox']});
 const p=await b.newPage({viewport:{width:1280,height:900}});
 for(let i=0;i<30;i++){try{await p.goto('http://127.0.0.1:18789/');break}catch(e){await new Promise(r=>setTimeout(r,100))}}
 await p.click('#login');await p.fill('#email','harsh.kashyap2001@gmail.com');await p.click('#send-code');await p.locator('#otp').waitFor({state:'visible'});await p.fill('#otp','123456');await p.click('#verify');await p.locator('#auth').waitFor({state:'hidden'});
 await p.fill('#question','Explain SBFD');await p.locator('#ask button').click();await p.locator('#archive button').first().waitFor();
 await p.fill('#question','Discuss latency');await p.locator('#ask button').click();await p.waitForFunction(()=>document.querySelectorAll('.message.assistant').length===2);
 const second=await p.locator('.message.assistant').last().innerText();if(!second.includes('Earlier question: Explain SBFD')||!second.includes('Current research question: Discuss latency'))throw Error('followup context missing');
 await p.screenshot({path:'/downloads/wirelesschat-fixture-conversation-desktop.png'});
 await p.locator('#archive button').filter({hasText:'Delete'}).click();await p.waitForFunction(()=>document.querySelectorAll('#archive button').length===0);await p.locator('#choices button').click();await p.locator('#archive button').first().waitFor();
 await p.click('#temporary');await p.fill('#question','Temporary first');await p.locator('#ask button').click();await p.waitForFunction(()=>document.querySelectorAll('.message.assistant').length===2);await p.fill('#question','Temporary follow-up');await p.locator('#ask button').click();await p.waitForFunction(()=>document.querySelectorAll('.message.assistant').length===3);const temp=await p.locator('.message.assistant').last().innerText();if(!temp.includes('Earlier question: Temporary first'))throw Error('temporary context missing');
 if(await p.locator('#archive button').count()!==2)throw Error('temporary archive write');
 await p.setViewportSize({width:390,height:844});await p.screenshot({path:'/downloads/wirelesschat-fixture-conversation-mobile.png'});
 if(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('mobile overflow');
 await p.click('#login');if(await p.locator('#archive button').count())throw Error('signout retains archive');
 console.log('PASS synthetic browser: OTP, two-turn context, archive, delete/undo, temporary context/no write, signout, mobile overflow. No external research calls.');
 }finally{if(b)await b.close();srv.kill();fs.rmSync(tmp,{recursive:true,force:true})}})().catch(e=>{console.error(e);process.exitCode=1});
