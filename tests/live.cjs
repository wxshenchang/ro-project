// Use the upstream login health check only for our two provisioned local players.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const {checkGameLogin} = require('../upstream/app/electron/sharing/login-token.js');
const {execFileSync} = require('node:child_process');
const stack = (...args) => execFileSync('./tools/stack',args,{encoding:'utf8'});
(async () => {
  const policy = JSON.parse(stack('hosting-check'));
  assert.equal(policy.scope, 'local');
  assert.equal(policy.accountPolicyReady, true);
  assert.equal(policy.era,'renewal');
  for (const name of ['db','login','char','map']) assert.match(stack('status'),new RegExp('ragnarok-'+name+'\\s+Up'));
  for(const name of ['player01','player02']){
    const [username,password] = fs.readFileSync('runtime/credentials/'+name+'.txt','utf8').trim().split('\n');
    assert.equal(username,name);
    assert.equal(await checkGameLogin({username,password}),true,name);
    console.log('登录验证已通过', name);
  }
})().catch(err=>{console.error(err.message);process.exitCode=1});
