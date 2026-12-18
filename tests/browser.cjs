// Exercise the compiled mod through upstream asset assembly and the real Rust file server.
// The archive contains only a one-line test file. There are no game textures or maps.
const assert=require('node:assert/strict');
const fs=require('node:fs'), path=require('node:path'), net=require('node:net');
const {execFileSync}=require('node:child_process');
const {AssetServer}=require('../upstream/app/electron/asset-server');
const grf=require('../upstream/app/tests/fixtures/grf.cjs');
const {chromium}=require('../runtime/browser/node_modules/playwright-core');
const app=path.resolve('runtime/world/runtime');
const work=fs.mkdtempSync(path.resolve('runtime/scratch/fixture-'));
const server=new AssetServer();
let browser;
async function test(){
  const archive=path.join(work,'data.grf');
  fs.writeFileSync(archive,grf());
  fs.cpSync('runtime/build/ro-zh-cn',path.join(work,'mods/ro-zh-cn'),{recursive:true});
  fs.writeFileSync(path.join(work,'mods/enabled.txt'),'ro-zh-cn\n');
  execFileSync(path.join(app,'bin/ragnarok-stack'),['link-assets',archive],{
    cwd:app,env:{...process.env,RAGNAROKMAC_STATE:work,RAGNAROK_OFFLINE_HOME:work}
  });
  const listener=net.createServer();
  await new Promise(r=>listener.listen(0,'127.0.0.1',r));
  const port=listener.address().port;
  await new Promise(r=>listener.close(r));
  const base='http://127.0.0.1:'+port;
  await server.start({executable:path.join(app,'bin/robrowser-remoteclient'),cwd:app,stateRoot:work,environment:{
    PORT:String(port),HOST:'127.0.0.1',NODE_ENV:'production',SERVER_ROOT:path.join(work,'assets'),
    CLIENT_PUBLIC_URL:base, CLIENT_RESPATH:'resources/', CLIENT_DATAINI:path.join(work,'asset-config/DATA.INI'),
    CLIENT_AUTOEXTRACT:'false',ENABLE_STATIC_SERVE:'true',ENABLE_WSPROXY:'false',
    ROBROWSER_PATH:path.join(app,'vendor/roBrowserLegacy/dist/Web'),
    DATA_OVERRIDE_PATH:path.join(work,'assets/.translation/data')
  }});
  assert.equal(await (await fetch(base+'/data/fixture.txt')).text(),'synthetic archive bytes');
  const config=await (await fetch(base+'/Config.local.js')).text();
  assert.match(config,/ro-zh-cn/);
  const js=await (await fetch(base+'/Online.js')).text();
  assert.ok(js.includes('fpslimit:60,performanceMode:') && js.includes('roZH.skills[a]'));
  assert.equal((await fetch(base+'/resources/data.grf')).status,404);
  browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:true});
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'/data/fixture.txt');
  const html=fs.readFileSync('upstream/client/src/UI/Components/WinLogin/WinLoginV2/WinLoginV2.html','utf8');
  const actual=await page.evaluate(async ({html,base})=>{
    const {default:init}=await import(base+'/plugins/ro-zh-cn/index.js');
    const hooks={},clean=[];
    init({}, {version:1,on(name,fn){hooks[name]=fn;return ()=>delete hooks[name]},cleanup(fn){clean.push(fn)}});
    const mount=(name,markup)=>{
      const host=document.body.appendChild(document.createElement('section'));
      const root=host.attachShadow({mode:'open'});
      root.innerHTML=markup;
      hooks['ui:append']({name,host,root});
      return root;
    };
    const login=mount('WinLoginV3',html), ui=mount('Inventory','<b>Inventory</b><input value="Login"><span class="player-name">Login</span>'), chat=mount('ChatBox','<p>Login</p>');
    const bar=mount('BasicInfoV4','<span class="name">Inventory</span><button class="event_add_cursor"><span class="name">Inventory (Alt + E)</span></button>');
    const quest=mount('Quest','<span>Quest Information</span><span>Show Quest</span>');
    const dynamic=document.createElement('em');
    dynamic.textContent='Save';ui.append(dynamic);
    const input=ui.querySelector('input');
    input.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));
    input.value='输入中文Login';
    input.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true}));
    await new Promise(r=>setTimeout(r,20));
    const out=[login.querySelector('.connect').textContent,login.querySelector('#user').placeholder,
      login.querySelector('.signup').hidden,login.querySelector('.signup').textContent,ui.querySelector('b').textContent,input.value,
      ui.querySelector('span').textContent,chat.querySelector('p').textContent,dynamic.textContent];
    hooks['ui:remove']({host:ui.host});
    dynamic.textContent='Help';await new Promise(r=>setTimeout(r,10));
    clean.forEach(cb=>cb());
    return [...out,dynamic.textContent,bar.textContent,quest.textContent];
  },{html,base});
  assert.deepEqual(actual,['登录','请输入账号',false,'注册账号','物品栏','输入中文Login','Login','Login','保存','Help','Inventory物品栏 (Alt + E)','任务信息显示任务']);
  assert.deepEqual(errors,[]);
  console.log('PASS Chrome • real asset server • mock GRF • login • dynamic UI • IME value • player/chat text • cleanup • patched bundle');
}
test().catch(e=>{console.error(String(e).slice(0,700));process.exitCode=1;}).finally(async()=>{
  if(browser) await browser.close();
  await server.stop();
  fs.rmSync(work,{recursive:true,force:true});
});
